"""Agregaciones autorizadas: contratos y cálculos sin un LLM."""
from contextlib import asynccontextmanager
from decimal import Decimal
from unittest.mock import AsyncMock

import pytest

from src.agent.application.tool_catalog import ToolCatalog, tool_spec
from src.agent.domain.tools import (
    StockArguments, ToolDenied, ToolInvalid, ToolName, ToolUnavailable, decimal_text,
)
from src.agent.infrastructure.erp_tool_source import ErpToolSource


class Source:
    def __init__(self, grants=(), row=None):
        self.permissions = AsyncMock(return_value=frozenset(grants))
        self.aggregate_authorized = AsyncMock(return_value=row)
        self.read_authorized = AsyncMock()
        self.search_authorized = AsyncMock()


TOTAL_ARGS = {"id_moneda": 2, "estado": "VIGENTE", "en_fecha": "2026-12-01"}
TOTAL_ROW = {"cantidad": 3, "id_moneda": 2, "moneda": "CUP", "monto_total": "1200.50"}


@pytest.mark.asyncio
@pytest.mark.parametrize("name,args,grants,row,tables", [
    ("contar_clientes", {"estado": "ACTIVO"}, ["clientes"], {"cantidad": 0}, ("clientes",)),
    ("contar_contratos_por_vencer", {"desde": "2026-12-01", "hasta": "2026-12-31"},
     ["contratos"], {"cantidad": 23}, ("contrato",)),
    ("total_contratos", TOTAL_ARGS, ["contratos"], TOTAL_ROW, ("contrato", "estado_contrato", "moneda")),
    ("consultar_stock_producto", {"id_producto": 9}, ["productos", "reporte_existencias"],
     {"id_producto": 9, "stock_fisico": "2.50"}, ("productos", "item_anexo", "movimiento", "tipo_movimiento")),
])
async def test_aggregate_evidence(name, args, grants, row, tables):
    source = Source(grants, row)
    result = await ToolCatalog(source).invoke(name, args)
    ev = result.aggregate
    assert ev.facts.model_dump() == row
    assert ev.filters.model_dump() == args
    assert ev.source_tables == tables
    assert ev.reference.startswith("aggregate:") and len(ev.reference) == 74
    assert ev.observed_at.utcoffset().total_seconds() == 0
    assert result.evidence is None and result.matches == () and not result.truncated
    source.read_authorized.assert_not_awaited()
    source.search_authorized.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("grants", [[], ["productos"], ["reporte_existencias"]])
async def test_stock_requires_both_permissions(grants):
    source = Source(grants)
    catalog = ToolCatalog(source)
    assert "consultar_stock_producto" not in [s["name"] for s in await catalog.available()]
    with pytest.raises(ToolDenied):
        await catalog.invoke("consultar_stock_producto", {"id_producto": 9})
    source.aggregate_authorized.assert_not_awaited()


@pytest.mark.asyncio
async def test_stock_announced_with_both_permissions():
    names = [x["name"] for x in await ToolCatalog(
        Source(["productos", "reporte_existencias"])
    ).available()]
    assert "consultar_stock_producto" in names


@pytest.mark.asyncio
@pytest.mark.parametrize("name,args", [
    ("contar_clientes", {"estado": "X"}),
    ("contar_clientes", {"tenant_id": "otro"}),
    ("contar_contratos_por_vencer", {"desde": "2026-12-31", "hasta": "2026-12-01"}),
    ("contar_contratos_por_vencer", {"desde": "2026-02-30", "hasta": "2026-03-01"}),
    ("total_contratos", {**TOTAL_ARGS, "id_moneda": True}),
    ("total_contratos", {**TOTAL_ARGS, "estado": " "}),
    ("total_contratos", {**TOTAL_ARGS, "en_fecha": "2026-02-30"}),
    ("total_contratos", {**TOTAL_ARGS, "sql": "SELECT 1"}),
    ("consultar_stock_producto", {"id_producto": "9"}),
    ("consultar_stock_producto", {"id_producto": 9, "id_dependencia": 4}),
])
async def test_invalid_arguments(name, args):
    source = Source(["clientes", "contratos", "productos", "reporte_existencias"])
    with pytest.raises(ToolInvalid):
        await ToolCatalog(source).invoke(name, args)
    source.permissions.assert_not_awaited()
    source.aggregate_authorized.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("row", [
    {**TOTAL_ROW, "id_moneda": 3},
    {**TOTAL_ROW, "monto_total": 1200.50},
    {**TOTAL_ROW, "monto_total": "NaN"},
    {**TOTAL_ROW, "cantidad": 0},
    {**TOTAL_ROW, "cuenta": "dato-ficticio"},
])
async def test_reject_invalid_total_evidence(row):
    with pytest.raises(ToolUnavailable):
        await ToolCatalog(Source(["contratos"], row)).invoke("total_contratos", TOTAL_ARGS)


@pytest.mark.asyncio
async def test_missing_currency_vs_empty_valid_total():
    result = await ToolCatalog(Source(["contratos"])).invoke("total_contratos", TOTAL_ARGS)
    assert result.aggregate is None
    result = await ToolCatalog(Source(["contratos"], {**TOTAL_ROW, "cantidad": 0, "monto_total": "0.00"})).invoke(
        "total_contratos", TOTAL_ARGS,
    )
    assert result.aggregate.facts.cantidad == 0


@pytest.mark.asyncio
async def test_missing_count_is_not_zero():
    with pytest.raises(ToolUnavailable):
        await ToolCatalog(Source(["clientes"])).invoke("contar_clientes", {})


@pytest.mark.asyncio
async def test_adapter_rechecks_additional_permission(monkeypatch):
    source = ErpToolSource(token="ficticio", tenant_id="test", user_id=1)

    @asynccontextmanager
    async def revoked():
        yield object(), frozenset(["productos"])

    monkeypatch.setattr(source, "_authorized_transaction", revoked)
    aggregate = AsyncMock()
    monkeypatch.setattr(source, "_aggregate", aggregate)
    with pytest.raises(ToolDenied):
        await source.aggregate_authorized(tool_spec(ToolName.STOCK_PRODUCTO), StockArguments(id_producto=9))
    aggregate.assert_not_awaited()


def test_decimal_serialization_without_float_or_rounding():
    assert decimal_text(Decimal("123456789012345678901234567890.12")) == "123456789012345678901234567890.12"
    assert decimal_text(Decimal("-0.50")) == "-0.50"
    assert decimal_text(0) == "0"
    for invalid in (True, 0.1, Decimal("NaN"), Decimal("Infinity")):
        with pytest.raises(ValueError):
            decimal_text(invalid)
