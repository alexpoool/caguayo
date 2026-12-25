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
from sqlalchemy import func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.pool import NullPool

from src.models.pago import (
    Pago, FacturaCobro, DistribucionPago, ReversionDistribucionPago,
    DevolucionPago, EntregaDevolucion,
)
from src.dto.pago_dto import PagoCreate, DevolucionCreate, EntregaDevolucionCreate
from src.services.pago_service import PagoService
from src.models.servicio import FacturaServicio
from src.models.movimiento_monetario_cliente import MovimientoMonetarioClienteEvento
from src.dto.movimiento_monetario_cliente_dto import MovimientoMonetarioClienteCreate
from src.services.movimiento_monetario_cliente_service import MovimientoMonetarioClienteService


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


async def _crear_cobro_servicio_adicional(
    db, *, usuario_id, moneda_id, token, cliente_id=None
):
    """Crea una obligación de servicio aislada para probar restricciones entre facturas."""
    hoy = date.today()
    if cliente_id is None:
        cliente_id = (await db.execute(text("""
            INSERT INTO clientes
                (nombre, nit, fecha_registro, codigo, tipo_relacion, estado)
            VALUES (:nombre, :nit, :fecha, :codigo, 'CLIENTE', 'ACTIVO')
            RETURNING id_cliente
        """), {
            "nombre": "Cliente adicional " + token[:8],
            "nit": "X" + token[:18],
            "fecha": hoy,
            "codigo": "PYTEST-X-" + token[:25],
        })).scalar_one()

    proyecto_id = (await db.execute(text("""
        INSERT INTO proyectos_servicio
            (id_cliente, fecha_solicitud, material_asumido_x, aprobado)
        VALUES (:cliente, :fecha, false, true)
        RETURNING id_proyecto_servicio
    """), {"cliente": cliente_id, "fecha": hoy})).scalar_one()

    etapa_id = (await db.execute(text("""
        INSERT INTO etapas
            (id_proyecto_servicio, numero_etapa, nombre_etapa,
             valor, id_moneda, pagada, trabajo_concluido)
        VALUES (:proyecto, 1, 'Etapa adicional', 100.00,
                :moneda, false, false)
        RETURNING id_etapa
    """), {"proyecto": proyecto_id, "moneda": moneda_id})).scalar_one()

    factura_id = (await db.execute(text("""
        INSERT INTO factura_servicio
            (id_etapa, codigo_factura, id_moneda, fecha,
             descripcion, cantidad, precio, id_usuario, monto,
             estado, tipo, importe, pagado)
        VALUES (:etapa, :codigo, :moneda, :fecha,
                'Factura adicional para integración de pagos',
                1.00, 100.00, :usuario, 100.00,
                'APROBADA', 'FACTURA', 100.00, 0.00)
        RETURNING id_factura_servicio
    """), {
        "etapa": etapa_id,
        "codigo": "PYTEST-X-" + token[:25],
        "moneda": moneda_id,
        "fecha": hoy,
        "usuario": usuario_id,
    })).scalar_one()

    cobro = FacturaCobro(
        tipo_origen="FACTURA_SERVICIO",
        id_factura_servicio=factura_id,
    )
    db.add(cobro)
    await db.flush()
    return cobro.id_factura_cobro, factura_id, cliente_id


@pytest.mark.asyncio
async def test_pago_rechaza_mezclar_clientes(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)
    otro_cobro, _, _ = await _crear_cobro_servicio_adicional(
        db, usuario_id=usuario, moneda_id=factura.id_moneda,
        token=uuid4().hex,
    )
    payload = _payload_pago(
        id_cobro, cliente_id, factura.id_moneda, monto="2.00",
        aplicaciones=[
            {"id_factura_cobro": id_cobro, "monto_aplicado": "1.00"},
            {"id_factura_cobro": otro_cobro, "monto_aplicado": "1.00"},
        ],
    )

    with pytest.raises(ValueError, match="No se pueden mezclar clientes"):
        await PagoService.create(db, payload, usuario)


@pytest.mark.asyncio
async def test_pago_rechaza_mezclar_monedas(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)
    token = uuid4().hex
    otra_moneda = (await db.execute(text("""
        INSERT INTO moneda (nombre, denominacion, simbolo)
        VALUES (:nombre, 'Segunda moneda de prueba', 'P2')
        RETURNING id_moneda
    """), {"nombre": "pytest-m2-" + token[:30]})).scalar_one()
    otro_cobro, _, _ = await _crear_cobro_servicio_adicional(
        db, usuario_id=usuario, moneda_id=otra_moneda,
        token=token, cliente_id=cliente_id,
    )
    payload = _payload_pago(
        id_cobro, cliente_id, factura.id_moneda, monto="2.00",
        aplicaciones=[
            {"id_factura_cobro": id_cobro, "monto_aplicado": "1.00"},
            {"id_factura_cobro": otro_cobro, "monto_aplicado": "1.00"},
        ],
    )

    with pytest.raises(ValueError, match="No se pueden mezclar monedas"):
        await PagoService.create(db, payload, usuario)


@pytest.mark.asyncio
async def test_varios_pagos_parciales_se_aplican_a_una_factura(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)

    primero = await PagoService.create(
        db, _payload_pago(id_cobro, cliente_id, factura.id_moneda, monto="25.00"),
        usuario,
    )
    segundo = await PagoService.create(
        db, _payload_pago(id_cobro, cliente_id, factura.id_moneda, monto="25.00"),
        usuario,
    )

    await db.refresh(factura)
    assert primero["id_pago"] != segundo["id_pago"]
    assert factura.pagado == Decimal("50.00")
    assert len((await db.execute(select(DistribucionPago).where(
        DistribucionPago.id_factura_cobro == id_cobro
    ))).scalars().all()) == 2
    estado_cobro = await PagoService.get(db, primero["id_pago"])
    assert estado_cobro["monto_sin_distribuir"] == Decimal("0.00")


def test_devolucion_rechaza_razon_vacia_o_solo_espacios():
    from pydantic import ValidationError

    with pytest.raises(ValidationError, match="razón de la devolución es obligatoria"):
        DevolucionCreate(
            fecha=date.today(), monto=Decimal("1.00"), razon="   ",
            tipo="PARCIAL",
            reversiones=[{"id_distribucion": 1, "monto_revertido": "1.00"}],
        )


@pytest.mark.asyncio
async def test_anulacion_revierte_todas_las_distribuciones_del_pago(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)
    otro_cobro, otro_factura_id, _ = await _crear_cobro_servicio_adicional(
        db, usuario_id=usuario, moneda_id=factura.id_moneda,
        token=uuid4().hex, cliente_id=cliente_id,
    )
    pago = await PagoService.create(
        db,
        _payload_pago(
            id_cobro, cliente_id, factura.id_moneda, monto="2.00",
            aplicaciones=[
                {"id_factura_cobro": id_cobro, "monto_aplicado": "1.00"},
                {"id_factura_cobro": otro_cobro, "monto_aplicado": "1.00"},
            ],
        ),
        usuario,
    )
    distribuciones = (await db.execute(select(DistribucionPago).where(
        DistribucionPago.id_pago == pago["id_pago"]
    ))).scalars().all()
    assert len(distribuciones) == 2

    devolucion = await PagoService.crear_devolucion(
        db, pago["id_pago"],
        DevolucionCreate(
            fecha=date.today(), monto=Decimal("2.00"), razon="Anulación completa de prueba",
            tipo="ANULACION",
            reversiones=[{
                "id_distribucion": d.id_distribucion,
                "monto_revertido": d.monto_aplicado,
            } for d in distribuciones],
        ),
        usuario,
    )

    await db.refresh(factura)
    otra_factura = await db.get(FacturaServicio, otro_factura_id)
    assert factura.pagado == Decimal("0.00")
    assert otra_factura.pagado == Decimal("0.00")
    assert len(devolucion["reversiones"]) == 2
    assert (await db.get(Pago, pago["id_pago"])).estado == "ANULADO"



def test_pago_no_expone_rutas_de_modificacion():
    """Los pagos registrados no tienen endpoints HTTP de edición o borrado."""
    from src.routes.pagos import router

    rutas_pago = [
        ruta for ruta in router.routes
        if getattr(ruta, "path", None) in {"/pagos", "/pagos/{id_pago}"}
    ]
    metodos = {
        metodo
        for ruta in rutas_pago
        for metodo in (getattr(ruta, "methods", None) or set())
    }

    assert "POST" in metodos
    assert "GET" in metodos
    assert not ({"PUT", "PATCH", "DELETE"} & metodos)


@pytest.mark.asyncio
async def test_devolucion_parcial_actualiza_pago_y_factura(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)

    pago = await PagoService.create(
        db,
        _payload_pago(id_cobro, cliente_id, factura.id_moneda, monto="10.00"),
        usuario,
    )
    distribucion = (await db.execute(
        select(DistribucionPago).where(
            DistribucionPago.id_pago == pago["id_pago"]
        )
    )).scalar_one()

    devolucion = await PagoService.crear_devolucion(
        db,
        pago["id_pago"],
        DevolucionCreate(
            fecha=date.today(),
            monto=Decimal("4.00"),
            razon="Devolución parcial de prueba",
            tipo="PARCIAL",
            reversiones=[{
                "id_distribucion": distribucion.id_distribucion,
                "monto_revertido": Decimal("4.00"),
            }],
        ),
        usuario,
    )

    await db.refresh(factura)
    pago_actualizado = await PagoService.get(db, pago["id_pago"])

    assert devolucion["tipo"] == "PARCIAL"
    assert devolucion["monto"] == Decimal("4.00")
    assert pago_actualizado["estado"] == "DEVOLUCION_PARCIAL"
    assert factura.pagado == Decimal("6.00")


@pytest.mark.asyncio
async def test_anulacion_rechaza_devolver_solo_una_parte_del_pago(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)

    pago = await PagoService.create(
        db,
        _payload_pago(id_cobro, cliente_id, factura.id_moneda, monto="5.00"),
        usuario,
    )
    distribucion = (await db.execute(
        select(DistribucionPago).where(
            DistribucionPago.id_pago == pago["id_pago"]
        )
    )).scalar_one()

    with pytest.raises(ValueError, match="debe devolver todo el importe pendiente"):
        await PagoService.crear_devolucion(
            db,
            pago["id_pago"],
            DevolucionCreate(
                fecha=date.today(),
                monto=Decimal("4.00"),
                razon="Intento de anulación incompleta",
                tipo="ANULACION",
                reversiones=[{
                    "id_distribucion": distribucion.id_distribucion,
                    "monto_revertido": Decimal("4.00"),
                }],
            ),
            usuario,
        )

    await db.refresh(factura)
    pago_actualizado = await PagoService.get(db, pago["id_pago"])
    assert factura.pagado == Decimal("5.00")
    assert pago_actualizado["estado"] == "APLICADO"


@pytest.mark.asyncio
async def test_entrega_devolucion_rechaza_superar_saldo_pendiente(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)

    pago = await PagoService.create(
        db,
        _payload_pago(id_cobro, cliente_id, factura.id_moneda, monto="3.00"),
        usuario,
    )
    distribucion = (await db.execute(
        select(DistribucionPago).where(
            DistribucionPago.id_pago == pago["id_pago"]
        )
    )).scalar_one()
    devolucion = await PagoService.crear_devolucion(
        db,
        pago["id_pago"],
        DevolucionCreate(
            fecha=date.today(),
            monto=Decimal("2.00"),
            razon="Devolución para probar límite de entrega",
            tipo="PARCIAL",
            reversiones=[{
                "id_distribucion": distribucion.id_distribucion,
                "monto_revertido": Decimal("2.00"),
            }],
        ),
        usuario,
    )

    with pytest.raises(ValueError, match="supera el saldo pendiente"):
        await PagoService.registrar_entrega_devolucion(
            db,
            devolucion["id_devolucion"],
            EntregaDevolucionCreate(
                fecha=date.today(),
                monto=Decimal("2.01"),
                tipo_pago="EFECTIVO",
            ),
            usuario,
        )

    detalle = await PagoService.listar_devoluciones(db, pago["id_pago"])
    assert len(detalle) == 1
    assert detalle[0]["monto_entregado"] == Decimal("0.00")
    assert detalle[0]["saldo_pendiente"] == Decimal("2.00")

# ---------------------------------------------------------------------------
# Cobertura adicional: validaciones de DTO, reversiones y entregas acumuladas.
# ---------------------------------------------------------------------------

def test_pago_dto_rechaza_importes_no_positivos():
    from pydantic import ValidationError

    base = {
        "id_cliente": 1,
        "id_moneda": 1,
        "fecha": date.today(),
        "referencia": "REF-DTO-" + uuid4().hex,
        "clave_idempotencia": uuid4().hex,
        "aplicaciones": [{"id_factura_cobro": 1, "monto_aplicado": "1.00"}],
    }
    for importe in ("0.00", "-0.01"):
        with pytest.raises(ValidationError):
            PagoCreate(**base, monto=Decimal(importe))


def test_pago_dto_rechaza_referencias_y_claves_vacias():
    from pydantic import ValidationError

    base = {
        "id_cliente": 1,
        "id_moneda": 1,
        "fecha": date.today(),
        "monto": Decimal("1.00"),
        "aplicaciones": [{"id_factura_cobro": 1, "monto_aplicado": "1.00"}],
    }
    with pytest.raises(ValidationError):
        PagoCreate(**base, referencia="   ", clave_idempotencia="clave")
    with pytest.raises(ValidationError):
        PagoCreate(**base, referencia="referencia", clave_idempotencia="   ")


def test_devolucion_dto_rechaza_tipo_no_admitido_e_importe_no_positivo():
    from pydantic import ValidationError

    reversiones = [{"id_distribucion": 1, "monto_revertido": "1.00"}]
    with pytest.raises(ValidationError):
        DevolucionCreate(
            fecha=date.today(), monto=Decimal("1.00"), razon="Prueba",
            tipo="TOTAL", reversiones=reversiones,
        )
    for importe in ("0.00", "-0.01"):
        with pytest.raises(ValidationError):
            DevolucionCreate(
                fecha=date.today(), monto=Decimal(importe), razon="Prueba",
                tipo="PARCIAL", reversiones=reversiones,
            )


@pytest.mark.asyncio
async def test_devolucion_rechaza_revertir_mas_de_lo_aplicado(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)
    otro_cobro, _, _ = await _crear_cobro_servicio_adicional(
        db, usuario_id=usuario, moneda_id=factura.id_moneda,
        token=uuid4().hex, cliente_id=cliente_id,
    )
    pago = await PagoService.create(
        db,
        _payload_pago(
            id_cobro, cliente_id, factura.id_moneda, monto="3.00",
            aplicaciones=[
                {"id_factura_cobro": id_cobro, "monto_aplicado": "1.00"},
                {"id_factura_cobro": otro_cobro, "monto_aplicado": "2.00"},
            ],
        ),
        usuario,
    )
    distribucion = (await db.execute(select(DistribucionPago).where(
        DistribucionPago.id_pago == pago["id_pago"],
        DistribucionPago.id_factura_cobro == id_cobro,
    ))).scalar_one()

    with pytest.raises(ValueError, match="supera el importe aún aplicado"):
        await PagoService.crear_devolucion(
            db, pago["id_pago"],
            DevolucionCreate(
                fecha=date.today(), monto=Decimal("1.01"), razon="Reversión excesiva",
                tipo="PARCIAL",
                reversiones=[{
                    "id_distribucion": distribucion.id_distribucion,
                    "monto_revertido": Decimal("1.01"),
                }],
            ),
            usuario,
        )

    await db.refresh(factura)
    assert factura.pagado == Decimal("1.00")
    assert (await PagoService.get(db, pago["id_pago"]))["estado"] == "APLICADO"


@pytest.mark.asyncio
async def test_devolucion_rechaza_distribucion_de_otro_pago(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)
    primero = await PagoService.create(
        db, _payload_pago(id_cobro, cliente_id, factura.id_moneda, monto="2.00"), usuario
    )
    segundo = await PagoService.create(
        db, _payload_pago(id_cobro, cliente_id, factura.id_moneda, monto="3.00"), usuario
    )
    distribucion_ajena = (await db.execute(select(DistribucionPago).where(
        DistribucionPago.id_pago == segundo["id_pago"]
    ))).scalar_one()

    with pytest.raises(ValueError, match="deben pertenecer al pago indicado"):
        await PagoService.crear_devolucion(
            db, primero["id_pago"],
            DevolucionCreate(
                fecha=date.today(), monto=Decimal("1.00"), razon="Distribución ajena",
                tipo="PARCIAL",
                reversiones=[{
                    "id_distribucion": distribucion_ajena.id_distribucion,
                    "monto_revertido": Decimal("1.00"),
                }],
            ),
            usuario,
        )

    await db.refresh(factura)
    assert factura.pagado == Decimal("5.00")


@pytest.mark.asyncio
async def test_anulacion_repetida_se_rechaza_sin_nueva_devolucion(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)
    pago = await PagoService.create(
        db, _payload_pago(id_cobro, cliente_id, factura.id_moneda, monto="2.00"), usuario
    )
    distribucion = (await db.execute(select(DistribucionPago).where(
        DistribucionPago.id_pago == pago["id_pago"]
    ))).scalar_one()
    solicitud = DevolucionCreate(
        fecha=date.today(), monto=Decimal("2.00"), razon="Anulación de prueba",
        tipo="ANULACION",
        reversiones=[{
            "id_distribucion": distribucion.id_distribucion,
            "monto_revertido": Decimal("2.00"),
        }],
    )
    await PagoService.crear_devolucion(db, pago["id_pago"], solicitud, usuario)

    with pytest.raises(ValueError, match="supera el importe todavía no devuelto|ya fue anulado"):
        await PagoService.crear_devolucion(db, pago["id_pago"], solicitud, usuario)

    devoluciones = await PagoService.listar_devoluciones(db, pago["id_pago"])
    assert len(devoluciones) == 1
    assert (await PagoService.get(db, pago["id_pago"]))["estado"] == "ANULADO"


@pytest.mark.asyncio
async def test_entregas_parciales_completan_devolucion_sin_excederla(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)
    pago = await PagoService.create(
        db, _payload_pago(id_cobro, cliente_id, factura.id_moneda, monto="5.00"), usuario
    )
    distribucion = (await db.execute(select(DistribucionPago).where(
        DistribucionPago.id_pago == pago["id_pago"]
    ))).scalar_one()
    devolucion = await PagoService.crear_devolucion(
        db, pago["id_pago"],
        DevolucionCreate(
            fecha=date.today(), monto=Decimal("3.00"), razon="Devolución por partes",
            tipo="PARCIAL",
            reversiones=[{
                "id_distribucion": distribucion.id_distribucion,
                "monto_revertido": Decimal("3.00"),
            }],
        ),
        usuario,
    )

    parcial = await PagoService.registrar_entrega_devolucion(
        db, devolucion["id_devolucion"],
        EntregaDevolucionCreate(fecha=date.today(), monto=Decimal("1.00")),
        usuario,
    )
    assert parcial["estado"] == "PARCIALMENTE_EJECUTADA"
    assert parcial["monto_entregado"] == Decimal("1.00")
    assert parcial["saldo_pendiente"] == Decimal("2.00")

    completa = await PagoService.registrar_entrega_devolucion(
        db, devolucion["id_devolucion"],
        EntregaDevolucionCreate(fecha=date.today(), monto=Decimal("2.00")),
        usuario,
    )
    assert completa["estado"] == "EJECUTADA"
    assert completa["monto_entregado"] == Decimal("3.00")
    assert completa["saldo_pendiente"] == Decimal("0.00")

# ---------------------------------------------------------------------------
# Rectificación de facturas de servicios, auditoría y versionado documental.
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_rectificacion_servicio_registra_auditoria_y_version(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    from src.models.facturacion_documental import AuditoriaDocumental, FacturaVersion

    resultado = await PagoService.rectificar_factura_servicio(
        db, id_factura, Decimal("80.00"), "Corrección del importe",
        "rectif-" + uuid4().hex, usuario,
    )
    assert resultado["evento"] == "RECTIFICACION"
    assert resultado["valores_nuevos"]["importe_rectificado"] == "80.00"

    auditoria = (await db.execute(select(AuditoriaDocumental).where(
        AuditoriaDocumental.entidad_tipo == "FACTURA_SERVICIO",
        AuditoriaDocumental.entidad_id == id_factura,
        AuditoriaDocumental.evento == "RECTIFICACION",
    ))).scalar_one()
    version = (await db.execute(select(FacturaVersion).where(
        FacturaVersion.entidad_tipo == "FACTURA_SERVICIO",
        FacturaVersion.entidad_id == id_factura,
    ))).scalar_one()
    assert auditoria.motivo == "Corrección del importe"
    assert version.numero_version == 1
    assert version.tipo_evento == "RECTIFICACION"
    assert version.snapshot["importe_vigente"] == "80.00"
    assert await PagoService._importe_servicio(db, await db.get(FacturaServicio, id_factura)) == Decimal("80.00")


@pytest.mark.asyncio
async def test_rectificacion_servicio_es_idempotente_y_detecta_conflicto(pago_db):
    from src.services.pago_service import IdempotencyConflictError
    from src.models.facturacion_documental import AuditoriaDocumental, FacturaVersion

    db, usuario, id_cobro, id_factura = pago_db
    clave = "rectif-idem-" + uuid4().hex
    primera = await PagoService.rectificar_factura_servicio(
        db, id_factura, Decimal("90.00"), "Rectificación idempotente", clave, usuario,
    )
    repetida = await PagoService.rectificar_factura_servicio(
        db, id_factura, Decimal("90.00"), "Rectificación idempotente", clave, usuario,
    )
    assert primera["id_auditoria"] == repetida["id_auditoria"]

    with pytest.raises(IdempotencyConflictError):
        await PagoService.rectificar_factura_servicio(
            db, id_factura, Decimal("85.00"), "Rectificación idempotente", clave, usuario,
        )

    auditorias = (await db.execute(select(AuditoriaDocumental).where(
        AuditoriaDocumental.entidad_tipo == "FACTURA_SERVICIO",
        AuditoriaDocumental.entidad_id == id_factura,
        AuditoriaDocumental.evento == "RECTIFICACION",
    ))).scalars().all()
    versiones = (await db.execute(select(FacturaVersion).where(
        FacturaVersion.entidad_tipo == "FACTURA_SERVICIO",
        FacturaVersion.entidad_id == id_factura,
    ))).scalars().all()
    assert len(auditorias) == 1
    assert len(versiones) == 1


@pytest.mark.asyncio
async def test_rectificacion_servicio_reversa_pago_indebido_y_versiona(pago_db):
    from src.models.facturacion_documental import FacturaVersion
    from src.models.pago import DevolucionPago, ReversionDistribucionPago

    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)
    pago = await PagoService.create(
        db, _payload_pago(id_cobro, cliente_id, factura.id_moneda, monto="30.00"), usuario
    )

    resultado = await PagoService.rectificar_factura_servicio(
        db, id_factura, Decimal("20.00"), "Importe rectificado por debajo de lo cobrado",
        "rectif-exceso-" + uuid4().hex, usuario,
    )
    await db.refresh(factura)
    assert factura.pagado == Decimal("20.00")
    assert resultado["valores_nuevos"]["pago_indebido"] == "10.00"

    devoluciones = (await db.execute(select(DevolucionPago).where(
        DevolucionPago.id_pago == pago["id_pago"]
    ))).scalars().all()
    reversiones = (await db.execute(select(ReversionDistribucionPago).where(
        ReversionDistribucionPago.id_devolucion == devoluciones[0].id_devolucion
    ))).scalars().all()
    versiones = (await db.execute(select(FacturaVersion).where(
        FacturaVersion.entidad_tipo == "FACTURA_SERVICIO",
        FacturaVersion.entidad_id == id_factura,
    ))).scalars().all()
    assert len(devoluciones) == 1
    assert devoluciones[0].monto == Decimal("10.00")
    assert sum((r.monto_revertido for r in reversiones), Decimal("0.00")) == Decimal("10.00")
    assert len(versiones) == 1
    assert versiones[0].snapshot["importe_vigente"] == "20.00"


@pytest.mark.asyncio
async def test_rectificacion_servicio_rechaza_motivo_clave_o_importe_invalidos(pago_db):
    db, usuario, _, id_factura = pago_db
    for importe, motivo, clave in (
        (Decimal("-0.01"), "Motivo", "clave-1"),
        (Decimal("10.00"), "   ", "clave-2"),
        (Decimal("10.00"), "Motivo", "   "),
    ):
        with pytest.raises(ValueError):
            await PagoService.rectificar_factura_servicio(
                db, id_factura, importe, motivo, clave, usuario,
            )

# ---------------------------------------------------------------------------
# Ciclo documental de prefacturas de servicios con pagos previos.
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_prefactura_servicio_con_pago_se_convierte_sin_perder_saldo(pago_db):
    from src.models.servicio import Etapa, ItemFacturaServicio
    from src.services.servicio_service import FacturaServicioService
    from src.core.exceptions import BusinessLogicError

    db, usuario, id_cobro, id_factura = pago_db
    prefactura = await db.get(FacturaServicio, id_factura)
    cobro = await db.get(FacturaCobro, id_cobro)
    assert prefactura is not None and cobro is not None

    prefactura.tipo = "PREFACTURA"
    prefactura.estado = "EMITIDA"
    prefactura.fecha_vencimiento = date(2027, 1, 15)
    prefactura.plazo_pago_dias = 21
    db.add(prefactura)
    db.add(ItemFacturaServicio(
        id_factura_servicio=id_factura,
        concepto="Trabajo de prueba",
        unidad_medida="servicio",
        cantidad=Decimal("1.00"),
        precio=Decimal("100.00"),
        ajuste_porciento=Decimal("0.00"),
        ajuste_valor=Decimal("0.00"),
    ))
    await db.flush()

    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    pago = await PagoService.create(
        db,
        _payload_pago(id_cobro, cliente_id, prefactura.id_moneda, monto="25.00"),
        usuario,
    )
    await db.refresh(prefactura)
    assert prefactura.tipo == "PREFACTURA"
    assert prefactura.pagado == Decimal("25.00")

    etapa = await db.get(Etapa, prefactura.id_etapa)
    etapa.trabajo_concluido = True
    db.add(etapa)
    await db.flush()

    definitiva = await FacturaServicioService.aprobar_prefactura(
        db, id_factura, denominacion="PY", id_usuario=usuario,
    )
    assert definitiva.tipo == "FACTURA"
    assert definitiva.id_prefactura_origen == id_factura
    assert definitiva.pagado == Decimal("25.00")
    assert definitiva.fecha_vencimiento == date(2027, 1, 15)
    assert definitiva.plazo_pago_dias == 21

    await db.refresh(prefactura)
    assert prefactura.tipo == "PREFACTURA"
    assert prefactura.estado == "CONVERTIDA"
    assert prefactura.pagado == Decimal("25.00")
    assert (await db.get(Pago, pago["id_pago"])).estado == "APLICADO"

    cobros = (await db.execute(select(FacturaCobro).where(
        FacturaCobro.id_factura_servicio == id_factura
    ))).scalars().all()
    cobros_definitiva = (await db.execute(select(FacturaCobro).where(
        FacturaCobro.id_factura_servicio == definitiva.id_factura_servicio
    ))).scalars().all()
    assert len(cobros) == 1
    assert cobros_definitiva == []
    assert await PagoService._pagado_cobro(db, id_cobro) == Decimal("25.00")

    # Los campos pagado son proyecciones: una discrepancia no altera el saldo real.
    factura_definitiva_db = await db.get(FacturaServicio, definitiva.id_factura_servicio)
    prefactura.pagado = Decimal("999.00")
    factura_definitiva_db.pagado = Decimal("999.00")
    db.add(prefactura)
    db.add(factura_definitiva_db)
    await db.flush()
    pendientes = await PagoService.listar_facturas_pendientes(
        db, (await PagoService._resolver_factura(db, cobro))[1], prefactura.id_moneda
    )
    pendientes_obligacion = [x for x in pendientes if x["id_factura_cobro"] == id_cobro]
    assert len(pendientes_obligacion) == 1
    assert pendientes_obligacion[0]["pagado"] == Decimal("25.00")
    assert pendientes_obligacion[0]["saldo"] == Decimal("75.00")

    with pytest.raises(BusinessLogicError, match="ya fue convertida"):
        await FacturaServicioService.aprobar_prefactura(
            db, id_factura, denominacion="PY", id_usuario=usuario,
        )


@pytest.mark.asyncio
async def test_prefactura_servicio_no_se_convierte_antes_de_concluir_trabajo(pago_db):
    from src.models.servicio import Etapa, ItemFacturaServicio
    from src.services.servicio_service import FacturaServicioService
    from src.core.exceptions import BusinessLogicError

    db, usuario, _, id_factura = pago_db
    prefactura = await db.get(FacturaServicio, id_factura)
    prefactura.tipo = "PREFACTURA"
    prefactura.estado = "EMITIDA"
    db.add(prefactura)
    db.add(ItemFacturaServicio(
        id_factura_servicio=id_factura,
        concepto="Trabajo pendiente",
        unidad_medida="servicio",
        cantidad=Decimal("1.00"),
        precio=Decimal("100.00"),
        ajuste_porciento=Decimal("0.00"),
        ajuste_valor=Decimal("0.00"),
    ))
    await db.flush()

    etapa = await db.get(Etapa, prefactura.id_etapa)
    etapa.trabajo_concluido = False
    db.add(etapa)
    await db.flush()

    with pytest.raises(BusinessLogicError, match="trabajo de la etapa"):
        await FacturaServicioService.aprobar_prefactura(
            db, id_factura, denominacion="PY", id_usuario=usuario,
        )

    await db.refresh(prefactura)
    assert prefactura.tipo == "PREFACTURA"
    assert prefactura.estado == "EMITIDA"
    count = (await db.execute(select(func.count()).select_from(FacturaServicio).where(
        FacturaServicio.id_prefactura_origen == id_factura
    ))).scalar_one()
    assert count == 0

@pytest.mark.asyncio
async def test_listar_facturas_pendientes_incluye_servicio_con_saldo_correcto(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)

    pendientes = await PagoService.listar_facturas_pendientes(
        db, cliente_id, factura.id_moneda
    )
    fila = next(
        item for item in pendientes
        if item["id_factura_cobro"] == id_cobro
    )
    assert fila["tipo_origen"] == "FACTURA_SERVICIO"
    assert fila["importe"] == Decimal("100.00")
    assert fila["pagado"] == Decimal("0.00")
    assert fila["saldo"] == Decimal("100.00")


@pytest.mark.asyncio
async def test_pago_rechaza_factura_servicio_anulada(pago_db):
    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    cliente_id = (await PagoService._resolver_factura(db, cobro))[1]
    factura = await db.get(FacturaServicio, id_factura)
    factura.estado = "ANULADA"
    db.add(factura)
    await db.flush()

    with pytest.raises(ValueError, match="emitidos y vigentes"):
        await PagoService.create(
            db, _payload_pago(id_cobro, cliente_id, factura.id_moneda), usuario
        )


@pytest.mark.asyncio
async def test_factura_cobro_rechaza_origen_inconsistente_y_duplicado(pago_db):
    from sqlalchemy.exc import IntegrityError

    db, usuario, id_cobro, id_factura = pago_db

    with pytest.raises(IntegrityError):
        async with db.begin_nested():
            db.add(FacturaCobro(
                tipo_origen="FACTURA",
                id_factura_servicio=id_factura,
            ))
            await db.flush()

    with pytest.raises(IntegrityError):
        async with db.begin_nested():
            db.add(FacturaCobro(
                tipo_origen="FACTURA_SERVICIO",
                id_factura_servicio=id_factura,
            ))
            await db.flush()


@pytest.mark.asyncio
async def test_estado_cuenta_servicios_resume_obligacion_sin_duplicar_prefactura(pago_db):
    from src.services.estado_cuenta_servicios_service import EstadoCuentaServiciosService

    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    _, cliente_id, _, _, _, _ = await PagoService._resolver_factura(db, cobro)

    estado = await EstadoCuentaServiciosService.consultar(
        db, id_cliente=cliente_id
    )

    assert estado["cliente"]["id_cliente"] == cliente_id
    assert len(estado["documentos"]) == 1
    documento = estado["documentos"][0]
    assert documento["id_factura_servicio"] == id_factura
    assert documento["importe_vigente"] == Decimal("100.00")
    assert documento["pagado"] == Decimal("0.00")
    assert documento["saldo_pendiente"] == Decimal("100.00")
    assert documento["estado_financiero"] == "PENDIENTE"
    assert len(estado["resumen_por_moneda"]) == 1
    assert estado["resumen_por_moneda"][0]["saldo_pendiente"] == Decimal("100.00")
    assert estado["pagos"] == []


@pytest.mark.asyncio
async def test_estado_cuenta_servicios_rechaza_rango_de_fechas_invertido(pago_db):
    from src.services.estado_cuenta_servicios_service import EstadoCuentaServiciosService

    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    _, cliente_id, _, _, _, _ = await PagoService._resolver_factura(db, cobro)

    with pytest.raises(ValueError, match="fecha inicial"):
        await EstadoCuentaServiciosService.consultar(
            db,
            id_cliente=cliente_id,
            fecha_desde=date(2026, 12, 25),
            fecha_hasta=date(2026, 12, 1),
        )


@pytest.mark.asyncio
async def test_estado_cuenta_servicios_calcula_tramo_de_31_a_60_dias(pago_db):
    from src.services.estado_cuenta_servicios_service import EstadoCuentaServiciosService

    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    factura = await db.get(FacturaServicio, id_factura)
    _, cliente_id, _, _, _, _ = await PagoService._resolver_factura(db, cobro)

    factura.fecha_vencimiento = date(2026, 11, 24)
    await db.flush()

    estado = await EstadoCuentaServiciosService.consultar(
        db,
        id_cliente=cliente_id,
        fecha_corte=date(2026, 12, 25),
    )

    documento = estado["documentos"][0]
    assert documento["dias_vencida"] == 31
    assert documento["situacion_vencimiento"] == "VENCIDA"
    assert documento["tramo_antiguedad"] == "TRAMO_2"
    assert estado["resumen_por_moneda"][0]["saldo_vencido"] == Decimal("100.00")
    assert estado["resumen_por_moneda"][0]["antiguedad"]["TRAMO_2"] == Decimal("100.00")


@pytest.mark.asyncio
async def test_estado_cuenta_servicios_no_asigna_vencimiento_automatico(pago_db):
    from src.services.estado_cuenta_servicios_service import EstadoCuentaServiciosService

    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    factura = await db.get(FacturaServicio, id_factura)
    _, cliente_id, _, _, _, _ = await PagoService._resolver_factura(db, cobro)

    factura.fecha_vencimiento = None
    factura.plazo_pago_dias = None
    await db.flush()

    estado = await EstadoCuentaServiciosService.consultar(
        db,
        id_cliente=cliente_id,
        fecha_corte=date(2026, 12, 25),
    )

    documento = estado["documentos"][0]
    assert documento["fecha_vencimiento"] is None
    assert documento["situacion_vencimiento"] == "SIN_VENCIMIENTO"
    assert documento["tramo_antiguedad"] == "SIN_VENCIMIENTO"
    assert estado["resumen_por_moneda"][0]["saldo_vencido"] == Decimal("0.00")


@pytest.mark.asyncio
async def test_estado_cuenta_calcula_vencimiento_desde_plazo_capturado(pago_db):
    from src.services.estado_cuenta_servicios_service import EstadoCuentaServiciosService

    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    factura = await db.get(FacturaServicio, id_factura)
    _, cliente_id, _, _, _, _ = await PagoService._resolver_factura(db, cobro)

    factura.fecha = date(2026, 11, 25)
    factura.fecha_vencimiento = None
    factura.plazo_pago_dias = 30
    await db.flush()

    estado = await EstadoCuentaServiciosService.consultar(
        db,
        id_cliente=cliente_id,
        fecha_corte=date(2026, 12, 25),
    )

    documento = estado["documentos"][0]
    assert documento["fecha_vencimiento"] == date(2026, 12, 25)
    assert documento["situacion_vencimiento"] == "NO_VENCIDA"
    assert documento["tramo_antiguedad"] == "NO_VENCIDO"
    assert estado["resumen_por_moneda"][0]["saldo_vencido"] == Decimal("0.00")


@pytest.mark.asyncio
async def test_estado_cuenta_usa_limites_de_antiguedad_configurados(pago_db):
    from src.services.estado_cuenta_servicios_service import EstadoCuentaServiciosService

    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    factura = await db.get(FacturaServicio, id_factura)
    _, cliente_id, _, _, _, _ = await PagoService._resolver_factura(db, cobro)
    factura.fecha_vencimiento = date(2026, 12, 1)
    await db.flush()

    estado = await EstadoCuentaServiciosService.consultar(
        db,
        id_cliente=cliente_id,
        fecha_corte=date(2026, 12, 25),
        dias_tramo_1=10,
        dias_tramo_2=20,
        dias_tramo_3=30,
    )

    documento = estado["documentos"][0]
    assert documento["dias_vencida"] == 24
    assert documento["tramo_antiguedad"] == "TRAMO_3"
    assert estado["resumen_por_moneda"][0]["antiguedad"]["TRAMO_3"] == Decimal("100.00")


@pytest.mark.asyncio
async def test_estado_cuenta_rechaza_limites_antiguedad_no_crecientes(pago_db):
    from src.services.estado_cuenta_servicios_service import EstadoCuentaServiciosService

    db, usuario, id_cobro, id_factura = pago_db
    cobro = await db.get(FacturaCobro, id_cobro)
    _, cliente_id, _, _, _, _ = await PagoService._resolver_factura(db, cobro)

    with pytest.raises(ValueError, match="positivos y crecientes"):
        await EstadoCuentaServiciosService.consultar(
            db,
            id_cliente=cliente_id,
            dias_tramo_1=30,
            dias_tramo_2=20,
            dias_tramo_3=90,
        )


@pytest.mark.asyncio
async def test_movimiento_entrada_confirma_pago_y_anula_en_transaccion(pago_db):
    db, usuario, id_cobro, factura_id = pago_db
    factura = await db.get(FacturaServicio, factura_id)
    cliente_id = (await PagoService._resolver_factura(
        db, await db.get(FacturaCobro, id_cobro)
    ))[1]
    token = uuid4().hex
    movimiento = await MovimientoMonetarioClienteService.crear(
        db,
        MovimientoMonetarioClienteCreate(
            id_cliente=cliente_id,
            id_moneda=factura.id_moneda,
            id_factura_servicio=factura_id,
            tipo="ENTRADA",
            concepto="Cobro confirmado desde movimiento",
            monto=Decimal("3.00"),
            fecha_efectiva=date.today(),
            medio_pago="TRANSFERENCIA",
            justificante="Comprobante de prueba",
            clave_idempotencia="MOV-" + token,
        ),
        usuario,
    )

    confirmado = await MovimientoMonetarioClienteService.confirmar(
        db, movimiento.id_movimiento, usuario
    )
    repetido = await MovimientoMonetarioClienteService.confirmar(
        db, movimiento.id_movimiento, usuario
    )
    assert confirmado.estado == "CONFIRMADO"
    assert repetido.id_pago == confirmado.id_pago
    assert confirmado.id_pago is not None
    assert await db.get(Pago, confirmado.id_pago) is not None
    assert len((await db.execute(
        select(MovimientoMonetarioClienteEvento).where(
            MovimientoMonetarioClienteEvento.id_movimiento == movimiento.id_movimiento,
            MovimientoMonetarioClienteEvento.evento == "CONFIRMADO",
        )
    )).scalars().all()) == 1

    anulado = await MovimientoMonetarioClienteService.anular(
        db, movimiento.id_movimiento, "Registro duplicado", usuario
    )
    assert anulado.estado == "ANULADO"
    assert anulado.id_devolucion is not None
    assert await db.get(DevolucionPago, anulado.id_devolucion) is not None
    assert await PagoService._pagado_cobro(db, id_cobro) == Decimal("0.00")


@pytest.mark.asyncio
async def test_movimiento_salida_devuelve_y_anulacion_crea_pago_compensatorio(pago_db):
    db, usuario, id_cobro, factura_id = pago_db
    factura = await db.get(FacturaServicio, factura_id)
    cliente_id = (await PagoService._resolver_factura(
        db, await db.get(FacturaCobro, id_cobro)
    ))[1]
    token = uuid4().hex
    pago = await PagoService.create(
        db,
        PagoCreate(
            id_cliente=cliente_id,
            id_moneda=factura.id_moneda,
            fecha=date.today(),
            monto=Decimal("5.00"),
            referencia="ORIG-" + token[:30],
            clave_idempotencia="ORIG-" + token,
            aplicaciones=[{
                "id_factura_cobro": id_cobro,
                "monto_aplicado": Decimal("5.00"),
            }],
        ),
        usuario,
    )
    movimiento = await MovimientoMonetarioClienteService.crear(
        db,
        MovimientoMonetarioClienteCreate(
            id_cliente=cliente_id,
            id_moneda=factura.id_moneda,
            id_pago=pago["id_pago"],
            tipo="SALIDA",
            concepto="Devolución de pago",
            monto=Decimal("2.00"),
            fecha_efectiva=date.today(),
            medio_pago="TRANSFERENCIA",
            justificante="Autorización de devolución",
            clave_idempotencia="SAL-" + token,
        ),
        usuario,
    )

    confirmado = await MovimientoMonetarioClienteService.confirmar(
        db, movimiento.id_movimiento, usuario
    )
    assert confirmado.estado == "CONFIRMADO"
    assert confirmado.id_devolucion is not None
    assert await PagoService._pagado_cobro(db, id_cobro) == Decimal("3.00")

    anulado = await MovimientoMonetarioClienteService.anular(
        db, movimiento.id_movimiento, "Devolución revertida", usuario
    )
    assert anulado.estado == "ANULADO"
    assert anulado.id_pago_compensatorio is not None
    compensatorio = await PagoService.get(db, anulado.id_pago_compensatorio)
    assert compensatorio["monto"] == Decimal("2.00")
    assert await PagoService._pagado_cobro(db, id_cobro) == Decimal("5.00")
