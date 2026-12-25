from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from src.dto.movimiento_monetario_cliente_dto import (
    MovimientoMonetarioClienteCreate,
    MovimientoMotivoInput,
)
from src.services.movimiento_monetario_cliente_service import (
    MovimientoMonetarioClienteService,
)


class _Result:
    def __init__(self, row):
        self.row = row

    def scalar_one_or_none(self):
        return self.row


class _Session:
    def __init__(self, row):
        self.row = row
        self.added = []
        self.commits = 0

    async def execute(self, statement):
        return _Result(self.row)

    def add(self, row):
        self.added.append(row)

    async def commit(self):
        self.commits += 1

    async def refresh(self, row):
        return None


def test_dto_entrada_exige_factura_en_registro_de_servicio():
    data = MovimientoMonetarioClienteCreate(
        id_cliente=1,
        id_moneda=1,
        id_factura_servicio=10,
        tipo="entrada",
        concepto="Cobro de servicio",
        monto=Decimal("25.00"),
        fecha_efectiva=date(2026, 12, 25),
        medio_pago="transferencia",
        justificante="Comprobante bancario",
        clave_idempotencia="mov-10",
    )
    assert data.tipo == "ENTRADA"
    assert data.medio_pago == "TRANSFERENCIA"


def test_dto_rechaza_medio_pago_no_soportado():
    with pytest.raises(ValueError):
        MovimientoMonetarioClienteCreate(
            id_cliente=1,
            id_moneda=1,
            id_factura_servicio=10,
            tipo="ENTRADA",
            concepto="Cobro",
            monto=Decimal("25.00"),
            fecha_efectiva=date(2026, 12, 25),
            medio_pago="CRIPTO",
            justificante="Comprobante",
            clave_idempotencia="mov-11",
        )


def test_motivo_de_rechazo_no_puede_ser_vacio():
    with pytest.raises(ValueError):
        MovimientoMotivoInput(motivo="   ")


@pytest.mark.asyncio
async def test_confirmacion_repetida_no_genera_otro_pago():
    movimiento = SimpleNamespace(id_movimiento=5, estado="CONFIRMADO")
    db = _Session(movimiento)
    resultado = await MovimientoMonetarioClienteService.confirmar(db, 5, 9)
    assert resultado is movimiento
    assert db.commits == 0
    assert db.added == []


@pytest.mark.asyncio
async def test_anulacion_repetida_no_crea_pago_compensatorio_duplicado():
    movimiento = SimpleNamespace(
        id_movimiento=8,
        estado="ANULADO",
        motivo_anulacion="Error documental",
    )
    db = _Session(movimiento)
    resultado = await MovimientoMonetarioClienteService.anular(
        db, 8, "Error documental", 9
    )
    assert resultado is movimiento
    assert db.commits == 0
    assert db.added == []


@pytest.mark.asyncio
async def test_rechazo_registra_motivo_y_evento_append_only():
    movimiento = SimpleNamespace(
        id_movimiento=12,
        estado="PENDIENTE",
        motivo_rechazo=None,
        id_usuario_rechazo=None,
        rechazado_en=None,
    )
    db = _Session(movimiento)
    resultado = await MovimientoMonetarioClienteService.rechazar(
        db, 12, "Comprobante insuficiente", 9
    )
    assert resultado.estado == "RECHAZADO"
    assert resultado.motivo_rechazo == "Comprobante insuficiente"
    assert resultado.id_usuario_rechazo == 9
    assert db.commits == 1
    assert len(db.added) == 2
    assert db.added[-1].evento == "RECHAZADO"
    assert db.added[-1].estado_anterior == "PENDIENTE"
