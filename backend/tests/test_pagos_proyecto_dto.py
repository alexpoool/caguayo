from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.dto.pagos_proyecto_dto import (
    PagoProyectoCreate,
    DistribucionPagoCreate,
)


def test_pago_requiere_referencia_no_vacia():
    with pytest.raises(ValidationError):
        PagoProyectoCreate(
            id_cliente=1,
            id_moneda=1,
            fecha=date(2026, 12, 17),
            monto=Decimal("10.00"),
            referencia="   ",
            clave_idempotencia=uuid4(),
        )


def test_pago_admite_importe_decimal_a_dos_cifras():
    pago = PagoProyectoCreate(
        id_cliente=1,
        id_moneda=1,
        fecha=date(2026, 12, 17),
        monto=Decimal("10.25"),
        referencia=" tr-001 ",
        clave_idempotencia=uuid4(),
    )
    assert pago.referencia == "tr-001"
    assert pago.monto == Decimal("10.25")


def test_distribucion_no_repite_una_factura_en_la_misma_operacion():
    with pytest.raises(ValidationError):
        DistribucionPagoCreate(
            fecha_aplicacion=date(2026, 12, 17),
            clave_idempotencia=uuid4(),
            aplicaciones=[
                {"id_factura": 10, "monto_aplicado": "5.00"},
                {"id_factura": 10, "monto_aplicado": "2.00"},
            ],
        )
