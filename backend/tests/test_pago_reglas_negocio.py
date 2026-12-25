"""Reglas de negocio de pagos: pruebas unitarias sin escritura en PostgreSQL."""
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.dto.pago_dto import AplicacionPagoInput, PagoCreate
from src.services.pago_service import PagoService


def solicitud(aplicaciones=((1, "100.00"),), monto="100.00"):
    return PagoCreate(
        id_cliente=1, id_moneda=2, fecha=date(2026, 12, 25),
        monto=Decimal(monto), referencia=" REF-TEST ",
        clave_idempotencia="test-001",
        aplicaciones=[AplicacionPagoInput(id_factura_cobro=i, monto_aplicado=Decimal(v))
                      for i, v in aplicaciones],
    )


@pytest.mark.asyncio
async def test_no_repite_factura_en_distribucion():
    db = MagicMock()
    with pytest.raises(ValueError, match="repetirse"):
        await PagoService.create(db, solicitud(((1, "50"), (1, "50"))), 1)
    db.add.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("monto", ["99.99", "100.01"])
async def test_suma_distribuida_debe_igualar_pago(monto):
    db = MagicMock()
    with patch.object(PagoService, "_resolver_reintento_idempotente", new_callable=AsyncMock, return_value=None):
        with pytest.raises(ValueError, match="suma distribuida"):
            await PagoService.create(db, solicitud(monto=monto), 1)
    db.add.assert_not_called()


@pytest.mark.asyncio
async def test_reintento_devuelve_pago_sin_crear_otro():
    db = MagicMock()
    original = object()
    with patch.object(PagoService, "_resolver_reintento_idempotente", new_callable=AsyncMock, return_value=original):
        assert await PagoService.create(db, solicitud(), 1) is original
    db.add.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize(("cliente", "moneda", "pagado", "error"), [
    (9, 2, "0", "clientes"),
    (1, 9, "0", "monedas"),
    (1, 2, "0.01", "excede el saldo"),
])
async def test_rechaza_cliente_moneda_o_exceso(cliente, moneda, pagado, error):
    db = MagicMock()
    db.flush = AsyncMock()
    cobro = SimpleNamespace(id_factura_cobro=1, tipo_origen="FACTURA")
    factura = SimpleNamespace()
    with (
        patch.object(PagoService, "_resolver_reintento_idempotente", new_callable=AsyncMock, return_value=None),
        patch("src.services.pago_service.pago_repo.get_factura_cobro", new_callable=AsyncMock, return_value=cobro),
        patch.object(PagoService, "_resolver_factura", new_callable=AsyncMock,
                     return_value=(factura, cliente, moneda, Decimal("100"), Decimal(pagado), "F-1")),
    ):
        with pytest.raises(ValueError, match=error):
            await PagoService.create(db, solicitud(), 1)
    assert not hasattr(factura, "pago_actual")
