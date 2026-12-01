"""Catálogo aislado: sin token real, ERP, Kafka ni modelo."""
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock

import pytest

from src.agent.application.tool_catalog import ToolCatalog, tool_spec
from src.agent.domain.tools import ToolDenied, ToolInvalid, ToolName, ToolUnavailable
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
    def __init__(self, permissions=(), row=None):
        self.grants = frozenset(permissions)
        self.read_authorized = AsyncMock(return_value=row)
        self.search_authorized = AsyncMock(return_value=[])

    async def permissions(self):
        return self.grants


@pytest.mark.asyncio
async def test_catalog_only_lists_authorized_tools():
    source = Source(["productos"])
    specs = await ToolCatalog(source).available()
    assert [s["name"] for s in specs] == ["consultar_producto", "buscar_productos"]
    assert specs[0]["parameters"]["additionalProperties"] is False
    assert list(specs[0]["parameters"]["properties"]) == ["id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("tool,permission,table,row", [
    (ToolName.CLIENTE, "clientes", "clientes", CLIENT),
    (ToolName.CONTRATO, "contratos", "contrato", CONTRACT),
    (ToolName.PRODUCTO, "productos", "productos", PRODUCT),
])
async def test_evidence_from_allowlisted_projection(tool, permission, table, row):
    source = Source([permission], row)
    result = await ToolCatalog(source).invoke(tool.value, {"id": 1})
    assert result.evidence.reference == f"{table}:1"
    assert result.evidence.facts.model_dump() == row
    source.read_authorized.assert_awaited_once_with(tool_spec(tool), 1)


@pytest.mark.asyncio
async def test_denied_before_record_lookup():
    source = Source(["productos"], CLIENT)
    with pytest.raises(ToolDenied):
        await ToolCatalog(source).invoke("consultar_cliente", {"id": 1})
    source.read_authorized.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("name,args", [
    ("sql", {"id": 1}), ("consultar_cliente", {"id": "1"}),
    ("consultar_cliente", {"id": True}), ("consultar_cliente", {"id": 0}),
    ("consultar_cliente", {"id": -1}), ("consultar_cliente", {"id": 2**31}),
    ("consultar_cliente", {"id": 1, "tenant_id": "otro"}),
    ("consultar_cliente", {"id": 1, "user_id": 7}),
    ("consultar_cliente", {"id": 1, "sql": "SELECT *"}),
])
async def test_invalid_input_never_reaches_source(name, args):
    source = Source(["clientes"], CLIENT)
    with pytest.raises(ToolInvalid):
        await ToolCatalog(source).invoke(name, args)
    source.read_authorized.assert_not_awaited()


@pytest.mark.asyncio
async def test_missing_record_has_no_reference():
    result = await ToolCatalog(Source(["clientes"])).invoke("consultar_cliente", {"id": 1})
    assert result.evidence is None


@pytest.mark.asyncio
async def test_extra_sensitive_fields_rejected():
    source = Source(["clientes"], {**CLIENT, "nit": "dato-ficticio"})
    with pytest.raises(ToolUnavailable) as exc:
        await ToolCatalog(source).invoke("consultar_cliente", {"id": 1})
    assert "dato-ficticio" not in str(exc.value)


@pytest.mark.asyncio
async def test_database_error_sanitized():
    source = Source(["clientes"])
    source.read_authorized.side_effect = RuntimeError("token-ficticio")
    with pytest.raises(ToolUnavailable) as exc:
        await ToolCatalog(source).invoke("consultar_cliente", {"id": 1})
    assert "token-ficticio" not in str(exc.value)


@pytest.mark.asyncio
async def test_adapter_rechecks_permissions_before_query(monkeypatch):
    source = ErpToolSource(token="ficticio", tenant_id="test", user_id=1)

    @asynccontextmanager
    async def revoked():
        yield object(), frozenset()

    monkeypatch.setattr(source, "_authorized_transaction", revoked)
    read = AsyncMock()
    monkeypatch.setattr(source, "_read", read)
    with pytest.raises(ToolDenied):
        await source.read_authorized(tool_spec(ToolName.CLIENTE), 1)
    read.assert_not_awaited()


@pytest.mark.asyncio
async def test_adapter_rejects_forged_permission(monkeypatch):
    source = ErpToolSource(token="ficticio", tenant_id="test", user_id=1)
    transaction = AsyncMock()
    monkeypatch.setattr(source, "_authorized_transaction", transaction)
    forged = tool_spec(ToolName.CLIENTE).model_copy(update={"permission": "productos"})
    with pytest.raises(ToolDenied):
        await source.read_authorized(forged, 1)
    transaction.assert_not_called()
