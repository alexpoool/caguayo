"""Integración de pagos sobre PostgreSQL desechable.

Requiere una factura cobrable y un usuario existentes en la BD de pruebas.
No crea datos maestros ni modifica RRHH. Los commits del servicio se
contienen en una transacción externa que se revierte al terminar.
"""
import os
from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from src.models.pago import (
    Pago, FacturaCobro, DistribucionPago, ReversionDistribucionPago,
    DevolucionPago, EntregaDevolucion,
)
from src.dto.pago_dto import PagoCreate, DevolucionCreate, EntregaDevolucionCreate
from src.services.pago_service import PagoService


@pytest_asyncio.fixture
async def pago_db():
    url = os.environ.get("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL no configurada")
    parsed = make_url(url)
    if parsed.get_backend_name() != "postgresql" or parsed.database != "caguayo_documental_test":
        pytest.fail("Solo se permite PostgreSQL caguayo_documental_test")
    engine = create_async_engine(url, poolclass=NullPool)
    try:
        async with engine.connect() as conn:
            outer = await conn.begin()
            try:
                async with AsyncSession(
                    bind=conn, expire_on_commit=False,
                    join_transaction_mode="create_savepoint",
                ) as session:
                    yield session
            finally:
                if outer.is_active:
                    await outer.rollback()
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_pago_distribucion_anulacion_y_entrega_postgres(pago_db):
    db = pago_db
    usuario = (await db.execute(text("SELECT id_usuario FROM usuarios ORDER BY id_usuario LIMIT 1"))).scalar_one_or_none()
    if usuario is None:
        pytest.skip("Falta un usuario en la BD de pruebas")
    cobros = (await db.execute(select(FacturaCobro).order_by(FacturaCobro.id_factura_cobro))).scalars().all()
    elegido = None
    for cobro in cobros:
        try:
            factura, cliente, moneda, importe, pagado, _ = await PagoService._resolver_factura(db, cobro)
        except ValueError:
            continue
        if importe - pagado >= Decimal("1.00"):
            elegido = (cobro, factura, cliente, moneda, pagado)
            break
    if elegido is None:
        pytest.skip("Falta una factura cobrable con saldo en la BD de pruebas")
    cobro, factura, cliente, moneda, pagado = elegido
    identificador = uuid4().hex
    monto = Decimal("1.00")
    payload = PagoCreate(
        id_cliente=cliente, id_moneda=moneda, fecha=date.today(),
        monto=monto, referencia="TEST-" + identificador,
        clave_idempotencia=identificador,
        aplicaciones=[{"id_factura_cobro": cobro.id_factura_cobro, "monto_aplicado": monto}],
    )
    resultado = await PagoService.create(db, payload, usuario)
    id_pago = resultado["id_pago"]
    assert resultado["monto_distribuido"] == monto
    assert resultado["monto_sin_distribuir"] == 0
    assert len(resultado["aplicaciones"]) == 1
    distribucion = (await db.execute(select(DistribucionPago).where(
        DistribucionPago.id_pago == id_pago
    ))).scalar_one()
    await db.refresh(factura)
    campo = "pago_actual" if cobro.tipo_origen == "FACTURA" else "pagado"
    assert getattr(factura, campo) == pagado + monto
    repetido = await PagoService.create(db, payload, usuario)
    assert repetido["id_pago"] == id_pago
    assert (await db.execute(select(DistribucionPago).where(
        DistribucionPago.id_pago == id_pago
    ))).scalars().all() == [distribucion]

    devolucion = await PagoService.crear_devolucion(db, id_pago, DevolucionCreate(
        fecha=date.today(), monto=monto, razon="Prueba de anulación",
        tipo="ANULACION",
        reversiones=[{"id_distribucion": distribucion.id_distribucion, "monto_revertido": monto}],
    ), usuario)
    assert devolucion["estado"] == "PENDIENTE"
    await db.refresh(factura)
    assert getattr(factura, campo) == pagado
    assert (await db.get(Pago, id_pago)).estado == "ANULADO"
    assert (await db.execute(select(ReversionDistribucionPago).where(
        ReversionDistribucionPago.id_distribucion == distribucion.id_distribucion
    ))).scalar_one().monto_revertido == monto
    id_devolucion = devolucion["id_devolucion"]
    assert await db.get(DevolucionPago, id_devolucion) is not None
    entrega = await PagoService.registrar_entrega_devolucion(db, id_devolucion,
        EntregaDevolucionCreate(fecha=date.today(), monto=monto, tipo_pago="EFECTIVO"), usuario)
    assert entrega["estado"] == "EJECUTADA"
    assert entrega["saldo_pendiente"] == 0
    assert (await db.execute(select(EntregaDevolucion).where(
        EntregaDevolucion.id_devolucion == id_devolucion
    ))).scalar_one().monto == monto
