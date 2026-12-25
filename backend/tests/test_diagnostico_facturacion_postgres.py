"""Diagnóstico funcional de facturación sobre PostgreSQL desechable.

Ejecutar mediante ejecutar_diagnostico_facturacion.py. No crea ni migra bases.
Las escrituras de prueba se revierten incluso cuando una aserción falla.
"""
import os

import pytest
import sqlalchemy as sa
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError


@pytest.fixture(scope="module")
def engine():
    url = make_url(os.environ["DATABASE_URL"])
    esperado = os.environ.get("CAGUAYO_TEST_DB_NAME")
    if not esperado or url.database != esperado or not any(
        marca in esperado.lower() for marca in ("test", "prueba", "diagnostico")
    ):
        pytest.fail("Se requiere una base desechable identificada explícitamente.")
    if os.environ.get("AUTH_DATABASE") != esperado:
        pytest.fail("AUTH_DATABASE debe apuntar a la misma base de prueba.")
    if url.get_backend_name() != "postgresql":
        pytest.fail("Estas pruebas requieren PostgreSQL.")
    engine = sa.create_engine(url.set(drivername="postgresql+psycopg2"))
    try:
        with engine.connect() as conn:
            assert conn.execute(sa.text("SELECT current_database()")).scalar_one() == esperado
        yield engine
    finally:
        engine.dispose()


def test_tablas_documentales_y_pagos(engine):
    tablas = set(sa.inspect(engine).get_table_names())
    assert {
        "factura_version", "oferta_version", "items_oferta_version",
        "auditoria_documental", "pago", "factura_cobro", "distribucion_pago",
        "devolucion_pago", "reversion_distribucion_pago", "entrega_devolucion",
    } <= tablas


@pytest.mark.parametrize("tabla,campos", [
    ("factura_version", {"entidad_tipo", "entidad_id", "numero_version", "snapshot", "tipo_evento", "id_usuario", "motivo"}),
    ("auditoria_documental", {"entidad_tipo", "entidad_id", "evento", "id_usuario", "motivo", "valores_anteriores", "valores_nuevos"}),
    ("factura_servicio", {"id_oferta", "id_oferta_version", "id_prefactura_origen"}),
    ("pago", {"id_cliente", "id_moneda", "monto", "referencia_normalizada", "clave_idempotencia", "id_usuario"}),
    ("distribucion_pago", {"id_pago", "id_factura_cobro", "monto_aplicado", "clave_idempotencia"}),
    ("devolucion_pago", {"id_pago", "monto", "razon", "id_usuario"}),
    ("reversion_distribucion_pago", {"id_devolucion", "id_distribucion", "monto_revertido"}),
    ("entrega_devolucion", {"id_devolucion", "monto", "fecha"}),
])
def test_campos_necesarios_para_trazabilidad(engine, tabla, campos):
    assert campos <= {c["name"] for c in sa.inspect(engine).get_columns(tabla)}


@pytest.mark.parametrize("tabla,campos", [
    ("factura_version", ("entidad_tipo", "entidad_id", "numero_version")),
    ("pago", ("referencia_normalizada",)),
    ("pago", ("clave_idempotencia",)),
    ("distribucion_pago", ("id_pago", "id_factura_cobro")),
    ("distribucion_pago", ("clave_idempotencia",)),
    ("reversion_distribucion_pago", ("id_devolucion", "id_distribucion")),
    ("factura_cobro", ("id_factura",)),
    ("factura_cobro", ("id_factura_servicio",)),
])
def test_unicidad_de_documentos_y_pagos(engine, tabla, campos):
    inspector = sa.inspect(engine)
    restricciones = inspector.get_unique_constraints(tabla)
    indices = inspector.get_indexes(tabla)
    conjuntos = [tuple(r["column_names"]) for r in restricciones]
    conjuntos += [tuple(i["column_names"]) for i in indices if i["unique"]]
    assert campos in conjuntos


@pytest.mark.parametrize("tabla", [
    "factura_version", "oferta_version", "items_oferta_version", "auditoria_documental",
])
def test_trigger_historial_append_only(engine, tabla):
    with engine.connect() as conn:
        existe = conn.execute(sa.text("""
            SELECT EXISTS (
                SELECT 1 FROM pg_trigger t
                JOIN pg_class c ON c.oid = t.tgrelid
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE c.relname = :tabla AND n.nspname = current_schema()
                  AND t.tgname = :trigger AND NOT t.tgisinternal
                  AND t.tgenabled IN ('O', 'A')
            )
        """), {"tabla": tabla, "trigger": f"trg_{tabla}_append_only"}).scalar_one()
    assert existe


@pytest.mark.parametrize("operacion", ["UPDATE", "DELETE"])
def test_auditoria_no_se_puede_mutar(engine, operacion):
    with engine.connect() as conn:
        tx = conn.begin()
        try:
            id_auditoria = conn.execute(sa.text("""
                INSERT INTO auditoria_documental
                    (entidad_tipo, entidad_id, evento, motivo)
                VALUES ('TEST_DIAGNOSTICO', -1, 'PRUEBA', 'Prueba transaccional')
                RETURNING id_auditoria
            """)).scalar_one()
            sql = (
                "UPDATE auditoria_documental SET motivo = 'cambio' WHERE id_auditoria = :id"
                if operacion == "UPDATE" else
                "DELETE FROM auditoria_documental WHERE id_auditoria = :id"
            )
            with pytest.raises(DBAPIError) as exc:
                conn.execute(sa.text(sql), {"id": id_auditoria})
            assert "append-only" in str(exc.value).lower()
        finally:
            tx.rollback()


def test_version_factura_no_admite_numero_duplicado(engine):
    with engine.connect() as conn:
        tx = conn.begin()
        try:
            # Identificador negativo reservado para esta transacción.
            sql = sa.text("""
                INSERT INTO factura_version
                    (entidad_tipo, entidad_id, numero_version, snapshot, tipo_evento)
                VALUES ('TEST_DIAGNOSTICO', -1, 1, '{}'::json, 'PRUEBA')
            """)
            conn.execute(sql)
            with pytest.raises(DBAPIError) as exc:
                conn.execute(sql)
            assert getattr(exc.value.orig, "pgcode", None) == "23505"
        finally:
            tx.rollback()


@pytest.mark.parametrize("tabla,columna", [
    ("pago", "monto"), ("distribucion_pago", "monto_aplicado"),
    ("devolucion_pago", "monto"), ("reversion_distribucion_pago", "monto_revertido"),
    ("entrega_devolucion", "monto"),
])
def test_importes_persistidos_son_decimales(engine, tabla, columna):
    columnas = {c["name"]: c for c in sa.inspect(engine).get_columns(tabla)}
    tipo = columnas[columna]["type"]
    assert isinstance(tipo, sa.Numeric)
    assert tipo.scale == 2
