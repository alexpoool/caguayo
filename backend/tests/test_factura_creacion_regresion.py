"""Regresión del contrato de creación: una factura nace sin pagos aplicados."""
from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.dto.contratos_dto import FacturaCreate
from src.repository.contratos_repo import FacturaRepository


@pytest.mark.asyncio
@pytest.mark.parametrize("tipo", ["FACTURA", "PREFACTURA"])
async def test_creacion_inicializa_pago_actual_en_cero(tipo):
    datos = FacturaCreate(
        id_contrato=1,
        codigo_factura="TEST-001",
        fecha=date(2026, 1, 1),
        monto=Decimal("125.00"),
        tipo=tipo,
    )
    db = MagicMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    factura = await FacturaRepository().create(db, datos)
    assert factura.monto == Decimal("125.00")
    assert factura.pago_actual == Decimal("0.00")
    assert factura.tipo == tipo
    db.add.assert_called_once_with(factura)
    db.flush.assert_awaited_once()
    db.refresh.assert_awaited_once_with(factura)
