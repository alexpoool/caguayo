"""Pruebas transaccionales de versionado documental sobre PostgreSQL."""
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError, IntegrityError
import pytest

from src.models.facturacion_documental import FacturaVersion, crear_version_factura


@pytest.mark.asyncio
async def test_versionado_asigna_secuencia_y_conserva_snapshots(contabilidad_db):
    db, usuario_id, _, _ = contabilidad_db
    primera = await crear_version_factura(
        db, "FACTURA_SERVICIO", 910001,
        {"importe": "100.00", "estado": "EMITIDA"},
        "CREACION", "Emisión inicial", usuario_id,
    )
    segunda = await crear_version_factura(
        db, "FACTURA_SERVICIO", 910001,
        {"importe": "125.00", "estado": "RECTIFICADA"},
        "RECTIFICACION", "Corrección de importe", usuario_id,
    )
    assert primera.numero_version == 1
    assert segunda.numero_version == 2
    assert primera.snapshot == {"importe": "100.00", "estado": "EMITIDA"}
    assert segunda.snapshot == {"importe": "125.00", "estado": "RECTIFICADA"}
    filas = (await db.execute(
        select(FacturaVersion)
        .where(
            FacturaVersion.entidad_tipo == "FACTURA_SERVICIO",
            FacturaVersion.entidad_id == 910001,
        )
        .order_by(FacturaVersion.numero_version)
    )).scalars().all()
    assert [fila.numero_version for fila in filas] == [1, 2]


@pytest.mark.asyncio
async def test_versionado_numera_independientemente_cada_documento(contabilidad_db):
    db, usuario_id, _, _ = contabilidad_db
    a = await crear_version_factura(
        db, "FACTURA", 910002, {"monto": "10.00"}, "CREACION",
        id_usuario=usuario_id,
    )
    b = await crear_version_factura(
        db, "FACTURA", 910003, {"monto": "20.00"}, "CREACION",
        id_usuario=usuario_id,
    )
    a2 = await crear_version_factura(
        db, "FACTURA", 910002, {"monto": "11.00"}, "RECTIFICACION",
        id_usuario=usuario_id,
    )
    assert (a.numero_version, b.numero_version, a2.numero_version) == (1, 1, 2)


@pytest.mark.asyncio
async def test_versionado_rechaza_numero_duplicado(contabilidad_db):
    db, usuario_id, _, _ = contabilidad_db
    await crear_version_factura(
        db, "FACTURA", 910004, {"monto": "10.00"}, "CREACION",
        id_usuario=usuario_id,
    )
    with pytest.raises(IntegrityError):
        async with db.begin_nested():
            db.add(FacturaVersion(
                entidad_tipo="FACTURA", entidad_id=910004, numero_version=1,
                snapshot={"monto": "999.00"}, tipo_evento="DUPLICADA",
                id_usuario=usuario_id,
            ))
            await db.flush()


@pytest.mark.asyncio
async def test_versionado_es_append_only_en_postgresql(contabilidad_db):
    db, usuario_id, _, _ = contabilidad_db
    version = await crear_version_factura(
        db, "FACTURA", 910005, {"monto": "10.00"}, "CREACION",
        id_usuario=usuario_id,
    )
    with pytest.raises(DBAPIError):
        async with db.begin_nested():
            await db.execute(
                FacturaVersion.__table__.update()
                .where(FacturaVersion.id_factura_version == version.id_factura_version)
                .values(motivo="Alteración prohibida")
            )
            await db.flush()
