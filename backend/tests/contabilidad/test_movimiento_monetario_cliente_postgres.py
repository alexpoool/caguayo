"""Integridad de movimientos monetarios de clientes en PostgreSQL."""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from src.models.movimiento_monetario_cliente import MovimientoMonetarioCliente


def _salida(usuario_id, cliente_id, moneda_id, clave, *, fecha=None, monto="25.00"):
    return MovimientoMonetarioCliente(
        id_cliente=cliente_id,
        id_moneda=moneda_id,
        tipo="SALIDA",
        estado="PENDIENTE",
        concepto="Devolución manual pendiente",
        monto=Decimal(monto),
        fecha_efectiva=fecha or date.today(),
        fecha_prevista=date.today() + timedelta(days=5),
        medio_pago="TRANSFERENCIA",
        referencia="REF-" + clave[:20],
        justificante="Justificante de prueba",
        origen="Caja",
        destino="Cliente",
        clave_idempotencia=clave,
        id_usuario_creador=usuario_id,
    )


@pytest.mark.asyncio
async def test_movimiento_pendiente_se_conserva_aunque_sea_antiguo(contabilidad_db):
    db, usuario_id, cliente_id, moneda_id = contabilidad_db
    fecha_antigua = date.today() - timedelta(days=900)
    movimiento = _salida(
        usuario_id, cliente_id, moneda_id, "mov-antiguo-001",
        fecha=fecha_antigua,
    )
    db.add(movimiento)
    await db.flush()

    recuperado = (await db.execute(
        select(MovimientoMonetarioCliente).where(
            MovimientoMonetarioCliente.id_movimiento == movimiento.id_movimiento,
            MovimientoMonetarioCliente.estado == "PENDIENTE",
        )
    )).scalar_one()
    assert recuperado.fecha_efectiva == fecha_antigua
    assert recuperado.estado == "PENDIENTE"
    assert recuperado.fecha_prevista == date.today() + timedelta(days=5)


@pytest.mark.asyncio
async def test_movimiento_rechaza_clave_idempotencia_duplicada(contabilidad_db):
    db, usuario_id, cliente_id, moneda_id = contabilidad_db
    db.add(_salida(usuario_id, cliente_id, moneda_id, "mov-dup-001"))
    await db.flush()

    with pytest.raises(IntegrityError):
        async with db.begin_nested():
            db.add(_salida(usuario_id, cliente_id, moneda_id, "mov-dup-001"))
            await db.flush()


@pytest.mark.asyncio
@pytest.mark.parametrize("monto", ["0.00", "-0.01"])
async def test_movimiento_rechaza_importe_no_positivo(contabilidad_db, monto):
    db, usuario_id, cliente_id, moneda_id = contabilidad_db
    with pytest.raises(IntegrityError):
        async with db.begin_nested():
            db.add(_salida(
                usuario_id, cliente_id, moneda_id,
                "mov-monto-" + monto.replace(".", "-"),
                monto=monto,
            ))
            await db.flush()


@pytest.mark.asyncio
async def test_entrada_monetaria_exige_factura_de_servicio(contabilidad_db):
    db, usuario_id, cliente_id, moneda_id = contabilidad_db
    entrada = MovimientoMonetarioCliente(
        id_cliente=cliente_id,
        id_moneda=moneda_id,
        tipo="ENTRADA",
        estado="PENDIENTE",
        concepto="Entrada sin factura",
        monto=Decimal("10.00"),
        fecha_efectiva=date.today(),
        medio_pago="TRANSFERENCIA",
        justificante="Prueba",
        clave_idempotencia="mov-entrada-sin-factura",
        id_usuario_creador=usuario_id,
    )
    with pytest.raises(IntegrityError):
        async with db.begin_nested():
            db.add(entrada)
            await db.flush()


@pytest.mark.asyncio
async def test_movimiento_rechaza_tipo_y_estado_fuera_del_catalogo(contabilidad_db):
    db, usuario_id, cliente_id, moneda_id = contabilidad_db
    for campo, valor, clave in (
        ("tipo", "AJUSTE", "mov-tipo-invalido"),
        ("estado", "VENCIDO", "mov-estado-invalido"),
    ):
        with pytest.raises(IntegrityError):
            async with db.begin_nested():
                movimiento = _salida(
                    usuario_id, cliente_id, moneda_id, clave
                )
                setattr(movimiento, campo, valor)
                db.add(movimiento)
                await db.flush()
