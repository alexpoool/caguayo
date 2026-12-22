from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.dto.pago_dto import AplicacionPagoInput, PagoCreate
from src.services.pago_service import _normalizar_referencia


def test_referencia_se_recorta_y_normaliza_sin_alterar_caracteres_internos():
    pago = PagoCreate(
        id_cliente=1,
        id_moneda=1,
        fecha=date(2026, 12, 18),
        monto=Decimal("100.00"),
        referencia="  ab-123 / xy  ",
        clave_idempotencia="req-001",
        aplicaciones=[AplicacionPagoInput(id_factura_cobro=10, monto_aplicado=Decimal("100.00"))],
    )
    assert pago.referencia == "ab-123 / xy"
    assert _normalizar_referencia(pago.referencia) == "AB-123 / XY"


def test_pago_exige_referencia_no_vacia():
    with pytest.raises(ValidationError):
        PagoCreate(
            id_cliente=1,
            id_moneda=1,
            fecha=date(2026, 12, 18),
            monto=Decimal("100.00"),
            referencia="   ",
            clave_idempotencia="req-002",
            aplicaciones=[AplicacionPagoInput(id_factura_cobro=10, monto_aplicado=Decimal("100.00"))],
        )


def test_pago_no_acepta_importes_no_positivos():
    with pytest.raises(ValidationError):
        AplicacionPagoInput(id_factura_cobro=10, monto_aplicado=Decimal("0.00"))


def test_pago_no_acepta_tipo_no_soportado():
    with pytest.raises(ValidationError):
        PagoCreate(
            id_cliente=1,
            id_moneda=1,
            fecha=date(2026, 12, 18),
            monto=Decimal("100.00"),
            tipo_pago="CRIPTOMONEDA",
            referencia="ref-003",
            clave_idempotencia="req-003",
            aplicaciones=[AplicacionPagoInput(id_factura_cobro=10, monto_aplicado=Decimal("100.00"))],
        )
