"""Integración real del ciclo de pagos sobre PostgreSQL desechable.

Todos los datos maestros y documentales se crean dentro de una transacción
externa que se revierte al finalizar. No depende de datos preexistentes y no
consulta ni modifica tablas de RRHH.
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
from src.models.servicio import FacturaServicio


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
                    token = uuid4().hex
                    hoy = date.today()

                    grupo_id = (await session.execute(text("""
                        INSERT INTO grupo (nombre, descripcion)
                        VALUES (:nombre, 'Grupo temporal de pruebas de pagos')
                        RETURNING id_grupo
                    """), {"nombre": "pytest-pagos-" + token})).scalar_one()

                    usuario_id = (await session.execute(text("""
                        INSERT INTO usuarios
                            (ci, nombre, primer_apellido, cargo, alias,
                             contrasenia, id_grupo)
                        VALUES (:ci, 'Usuario', 'Pruebas', 'Pruebas automatizadas',
                                :alias, 'hash-no-utilizable', :grupo)
                        RETURNING id_usuario
                    """), {
                        "ci": "T" + token[:18],
                        "alias": "pytest-" + token[:40],
                        "grupo": grupo_id,
                    })).scalar_one()

                    moneda_id = (await session.execute(text("""
                        INSERT INTO moneda (nombre, denominacion, simbolo)
                        VALUES (:nombre, 'Moneda de prueba', 'PT')
                        RETURNING id_moneda
                    """), {"nombre": "pytest-" + token[:40]})).scalar_one()

                    cliente_id = (await session.execute(text("""
                        INSERT INTO clientes
                            (nombre, nit, fecha_registro, codigo,
                             tipo_relacion, estado)
                        VALUES (:nombre, :nit, :fecha, :codigo, 'CLIENTE', 'ACTIVO')
                        RETURNING id_cliente
                    """), {
                        "nombre": "Cliente de pruebas " + token[:8],
                        "nit": "T" + token[:18],
                        "fecha": hoy,
                        "codigo": "PYTEST-" + token[:30],
                    })).scalar_one()

                    proyecto_id = (await session.execute(text("""
                        INSERT INTO proyectos_servicio
                            (id_cliente, fecha_solicitud, material_asumido_x, aprobado)
                        VALUES (:cliente, :fecha, false, true)
                        RETURNING id_proyecto_servicio
                    """), {"cliente": cliente_id, "fecha": hoy})).scalar_one()

                    etapa_id = (await session.execute(text("""
                        INSERT INTO etapas
                            (id_proyecto_servicio, numero_etapa, nombre_etapa,
                             valor, id_moneda, pagada, trabajo_concluido)
                        VALUES (:proyecto, 1, 'Etapa de prueba', 100.00,
                                :moneda, false, false)
                        RETURNING id_etapa
                    """), {"proyecto": proyecto_id, "moneda": moneda_id})).scalar_one()

                    factura_id = (await session.execute(text("""
                        INSERT INTO factura_servicio
                            (id_etapa, codigo_factura, id_moneda, fecha,
                             descripcion, cantidad, precio, id_usuario, monto,
                             estado, tipo, importe, pagado)
                        VALUES (:etapa, :codigo, :moneda, :fecha,
                                'Factura temporal para integración de pagos',
                                1.00, 100.00, :usuario, 100.00,
                                'APROBADA', 'FACTURA', 100.00, 0.00)
                        RETURNING id_factura_servicio
                    """), {
                        "etapa": etapa_id,
                        "codigo": "PYTEST-" + token[:30],
                        "moneda": moneda_id,
                        "fecha": hoy,
                        "usuario": usuario_id,
                    })).scalar_one()

                    cobro = FacturaCobro(
                        tipo_origen="FACTURA_SERVICIO",
                        id_factura_servicio=factura_id,
                    )
                    session.add(cobro)
                    await session.flush()
                    yield session, usuario_id, cobro.id_factura_cobro, factura_id

            finally:
                if outer.is_active:
                    await outer.rollback()
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_pago_distribucion_anulacion_y_entrega_postgres(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    factura = await db.get(FacturaServicio, id_factura)
    assert cobro is not None
    assert factura is not None

    identificador = uuid4().hex
    monto = Decimal("1.00")
    payload = PagoCreate(
        id_cliente=(await PagoService._resolver_factura(db, cobro))[1],
        id_moneda=factura.id_moneda,
        fecha=date.today(),
        monto=monto,
        referencia="TEST-" + identificador,
        clave_idempotencia=identificador,
        aplicaciones=[{
            "id_factura_cobro": cobro.id_factura_cobro,
            "monto_aplicado": monto,
        }],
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
    assert factura.pagado == monto

    repetido = await PagoService.create(db, payload, usuario)
    assert repetido["id_pago"] == id_pago
    assert len((await db.execute(select(DistribucionPago).where(
        DistribucionPago.id_pago == id_pago
    ))).scalars().all()) == 1

    devolucion = await PagoService.crear_devolucion(
        db, id_pago,
        DevolucionCreate(
            fecha=date.today(), monto=monto, razon="Prueba de anulación",
            tipo="ANULACION",
            reversiones=[{
                "id_distribucion": distribucion.id_distribucion,
                "monto_revertido": monto,
            }],
        ),
        usuario,
    )
    assert devolucion["estado"] == "PENDIENTE"
    await db.refresh(factura)
    assert factura.pagado == Decimal("0.00")
    assert (await db.get(Pago, id_pago)).estado == "ANULADO"

    reversion = (await db.execute(select(ReversionDistribucionPago).where(
        ReversionDistribucionPago.id_distribucion == distribucion.id_distribucion
    ))).scalar_one()
    assert reversion.monto_revertido == monto

    id_devolucion = devolucion["id_devolucion"]
    assert await db.get(DevolucionPago, id_devolucion) is not None
    entrega = await PagoService.registrar_entrega_devolucion(
        db, id_devolucion,
        EntregaDevolucionCreate(
            fecha=date.today(), monto=monto, tipo_pago="EFECTIVO"
        ),
        usuario,
    )
    assert entrega["estado"] == "EJECUTADA"
    assert entrega["saldo_pendiente"] == 0
    registro_entrega = (await db.execute(select(EntregaDevolucion).where(
        EntregaDevolucion.id_devolucion == id_devolucion
    ))).scalar_one()
    assert registro_entrega.monto == monto


def _payload_pago(cobro_id, cliente_id, moneda_id, *, monto="1.00",
                  referencia=None, clave=None, aplicaciones=None):
    token = uuid4().hex
    valor = Decimal(monto)
    return PagoCreate(
        id_cliente=cliente_id,
        id_moneda=moneda_id,
        fecha=date.today(),
        monto=valor,
        referencia=referencia or "TEST-" + token,
        clave_idempotencia=clave or token,
        aplicaciones=aplicaciones or [{
            "id_factura_cobro": cobro_id,
            "monto_aplicado": valor,
        }],
    )


@pytest.mark.asyncio
async def test_pago_rechaza_distribucion_menor_que_el_importe(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)
    payload = _payload_pago(
        id_cobro, cliente_id, factura.id_moneda,
        monto="2.00",
        aplicaciones=[{"id_factura_cobro": id_cobro, "monto_aplicado": "1.00"}],
    )

    with pytest.raises(ValueError, match="suma distribuida debe coincidir"):
        await PagoService.create(db, payload, usuario)


@pytest.mark.asyncio
async def test_pago_rechaza_importe_superior_al_saldo(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)
    payload = _payload_pago(
        id_cobro, cliente_id, factura.id_moneda,
        monto="100.01",
    )

    with pytest.raises(ValueError, match="excede el saldo pendiente"):
        await PagoService.create(db, payload, usuario)


@pytest.mark.asyncio
async def test_pago_rechaza_factura_repetida_en_distribucion(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)
    payload = _payload_pago(
        id_cobro, cliente_id, factura.id_moneda,
        monto="2.00",
        aplicaciones=[
            {"id_factura_cobro": id_cobro, "monto_aplicado": "1.00"},
            {"id_factura_cobro": id_cobro, "monto_aplicado": "1.00"},
        ],
    )

    with pytest.raises(ValueError, match="no puede repetirse"):
        await PagoService.create(db, payload, usuario)


@pytest.mark.asyncio
async def test_pago_rechaza_reutilizar_clave_idempotencia_con_otros_datos(pago_db):
    from src.services.pago_service import IdempotencyConflictError

    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)
    payload = _payload_pago(
        id_cobro, cliente_id, factura.id_moneda,
        monto="1.00", referencia="IDEMPOTENCIA-" + uuid4().hex,
    )
    primero = await PagoService.create(db, payload, usuario)
    alterado = PagoCreate.model_validate({
        **payload.model_dump(),
        "monto": Decimal("2.00"),
        "aplicaciones": [{
            "id_factura_cobro": id_cobro,
            "monto_aplicado": Decimal("2.00"),
        }],
    })

    with pytest.raises(IdempotencyConflictError, match="datos diferentes"):
        await PagoService.create(db, alterado, usuario)

    assert (await PagoService.get(db, primero["id_pago"]))["monto"] == Decimal("1.00")


@pytest.mark.asyncio
async def test_pago_rechaza_reutilizar_referencia_normalizada(pago_db):
    from src.services.pago_service import PagoReferenciaDuplicadaError

    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)
    referencia = "REF-" + uuid4().hex
    primero = _payload_pago(
        id_cobro, cliente_id, factura.id_moneda,
        referencia=referencia,
    )
    await PagoService.create(db, primero, usuario)

    segundo = _payload_pago(
        id_cobro, cliente_id, factura.id_moneda,
        referencia="  " + referencia.lower() + "  ",
    )
    with pytest.raises(PagoReferenciaDuplicadaError, match="No se puede reutilizar"):
        await PagoService.create(db, segundo, usuario)
