"""Búsquedas acotadas, sin conexión real a una base de datos."""
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import column, select
from sqlalchemy.dialects import postgresql

from src.agent.application.tool_catalog import ToolCatalog, tool_spec
from src.agent.domain.tools import (
    ContractSearchArguments, ExpirySearchArguments, TextSearchArguments,
    ToolDenied, ToolInvalid, ToolName, ToolUnavailable,
)
from src.agent.infrastructure.erp_tool_source import ErpToolSource

CLIENT = {
    "codigo": "C-001", "nombre": "Cliente ficticio", "tipo_persona": "JURIDICA",
    "tipo_relacion": "CLIENTE", "estado": "ACTIVO", "valido": True,
}
CONTRACT = {
    "codigo": "CT-001", "nombre": "Contrato ficticio", "id_cliente": 1,
    "estado": "VIGENTE", "fecha": "2026-01-01", "vigencia": "2026-12-31",
    "monto": "120.50", "moneda": "CUP",
}
PRODUCT = {
    "codigo": "P-001", "nombre": "Producto ficticio", "id_subcategoria": 4,
    "precio_venta": "10.50", "moneda": "CUP",
}


class Source:
    def __init__(self, grants=(), rows=()):
        self.grants = frozenset(grants)
        self.permissions = AsyncMock(return_value=self.grants)
        self.read_authorized = AsyncMock()
        self.search_authorized = AsyncMock(return_value=list(rows))


@pytest.mark.asyncio
@pytest.mark.parametrize("tool,permission,table,args,row", [
    ("buscar_clientes", "clientes", "clientes", {"query": "Arte"}, CLIENT),
    ("buscar_contratos", "contratos", "contrato", {"id_cliente": 1}, CONTRACT),
    ("buscar_productos", "productos", "productos", {"query": "P-001", "field": "codigo"}, PRODUCT),
    ("contratos_por_vencer", "contratos", "contrato",
     {"desde": "2026-12-01", "hasta": "2026-12-31"}, CONTRACT),
])
async def test_search_returns_actual_record_references(tool, permission, table, args, row):
    source = Source([permission], [(19, row), (26, row)])
    result = await ToolCatalog(source).invoke(tool, args)
    assert result.evidence is None
    assert [x.reference for x in result.matches] == [f"{table}:19", f"{table}:26"]
    assert result.matches[0].facts.model_dump() == row
    assert result.truncated is False
    source.read_authorized.assert_not_awaited()


@pytest.mark.asyncio
async def test_limit_and_truncated_flag():
    source = Source(["clientes"], [(1, CLIENT), (2, CLIENT), (3, CLIENT)])
    result = await ToolCatalog(source).invoke("buscar_clientes", {"query": "  Arte ", "limit": 2})
    assert result.truncated is True
    assert [x.record_id for x in result.matches] == [1, 2]
    source.search_authorized.assert_awaited_once_with(
        tool_spec(ToolName.BUSCAR_CLIENTES), TextSearchArguments(query="Arte", limit=2),
    )


@pytest.mark.asyncio
async def test_empty_search_does_not_invent_evidence():
    result = await ToolCatalog(Source(["productos"])).invoke("buscar_productos", {"query": "abc"})
    assert result.matches == ()
    assert result.truncated is False and result.evidence is None


@pytest.mark.asyncio
@pytest.mark.parametrize("tool,args", [
    ("buscar_clientes", {"query": " "}),
    ("buscar_clientes", {"query": "a"}),
    ("buscar_productos", {"query": "abc", "limit": 11}),
    ("buscar_productos", {"query": "abc", "limit": True}),
    ("buscar_productos", {"query": "abc", "field": "nit"}),
    ("buscar_clientes", {"query": "abc", "tenant_id": "otro"}),
    ("buscar_clientes", {"query": "abc", "sql": "SELECT *"}),
    ("buscar_clientes", {"query": "abc\x00"}),
    ("buscar_contratos", {}),
    ("buscar_contratos", {"id_cliente": "1"}),
    ("buscar_contratos", {"id_cliente": 0}),
    ("contratos_por_vencer", {"desde": "2026-02-30", "hasta": "2026-03-01"}),
    ("contratos_por_vencer", {"desde": "2026-03-02", "hasta": "2026-03-01"}),
    ("contratos_por_vencer", {"desde": "2026-01-01", "hasta": "2027-01-02"}),
    ("contratos_por_vencer", {"desde": "2026-1-01", "hasta": "2026-01-02"}),
])
async def test_invalid_arguments_do_not_access_source(tool, args):
    source = Source(["clientes", "contratos", "productos"])
    with pytest.raises(ToolInvalid):
        await ToolCatalog(source).invoke(tool, args)
    source.permissions.assert_not_awaited()
    source.search_authorized.assert_not_awaited()


@pytest.mark.asyncio
async def test_denied_search_never_reads():
    source = Source(["productos"])
    with pytest.raises(ToolDenied):
        await ToolCatalog(source).invoke("buscar_contratos", {"id_cliente": 1})
    source.search_authorized.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("rows", [
    [(1, CLIENT), (2, CLIENT), (3, CLIENT)],
    [(1, CLIENT), (1, CLIENT)],
    [(True, CLIENT)],
    [(1, {**CLIENT, "nit": "sensible-ficticio"})],
])
async def test_bad_source_fails_closed(rows):
    source = Source(["clientes"], rows)
    with pytest.raises(ToolUnavailable):
        await ToolCatalog(source).invoke("buscar_clientes", {"query": "Arte", "limit": 1})


@pytest.mark.asyncio
async def test_available_search_schema():
    specs = await ToolCatalog(Source(["contratos"])).available()
    assert {spec["name"] for spec in specs} == {
        "consultar_contrato", "buscar_contratos", "contratos_por_vencer",
        "contar_contratos_por_vencer", "total_contratos",
    }
    for spec in specs:
        assert spec["parameters"]["additionalProperties"] is False
        assert "tenant_id" not in spec["parameters"]["properties"]


@pytest.mark.asyncio
async def test_adapter_revalidates_permission(monkeypatch):
    source = ErpToolSource(token="ficticio", tenant_id="test", user_id=1)

    @asynccontextmanager
    async def revoked():
        yield object(), frozenset()

    monkeypatch.setattr(source, "_authorized_transaction", revoked)
    search = AsyncMock()
    monkeypatch.setattr(source, "_search", search)
    with pytest.raises(ToolDenied):
        await source.search_authorized(tool_spec(ToolName.BUSCAR_CLIENTES),
                                       TextSearchArguments(query="Arte"))
    search.assert_not_awaited()


@pytest.mark.asyncio
async def test_adapter_rejects_wrong_argument_type_before_transaction(monkeypatch):
    source = ErpToolSource(token="ficticio", tenant_id="test", user_id=1)
    transaction = AsyncMock()
    monkeypatch.setattr(source, "_authorized_transaction", transaction)
    with pytest.raises(ToolDenied):
        await source.search_authorized(tool_spec(ToolName.BUSCAR_CONTRATOS),
                                       TextSearchArguments(query="Arte"))
    transaction.assert_not_called()


def test_sql_text_is_bound_and_wildcards_are_literal():
    name, code = column("nombre"), column("codigo")
    raw = "a%_/' OR 1=1"
    compiled = select(name).where(
        ErpToolSource._text_filter(name, code, raw, "nombre")
    ).compile(dialect=postgresql.dialect())
    assert raw not in str(compiled)
    assert "ESCAPE" in str(compiled)
    assert list(compiled.params.values()) == ["a/%/_//' or 1=1"]
    exact = select(code).where(
        ErpToolSource._text_filter(name, code, "AB-01", "codigo")
    ).compile(dialect=postgresql.dialect())
    assert "LIKE" not in str(exact)
    assert list(exact.params.values()) == ["ab-01"]


def test_inclusive_date_range_and_combined_contract_filter():
    args = ExpirySearchArguments(desde="2026-01-01", hasta="2026-12-31")
    assert args.limit == 5
    contract = ContractSearchArguments(query="Arte", id_cliente=1)
    assert contract.id_cliente == 1 and contract.query == "Arte"
