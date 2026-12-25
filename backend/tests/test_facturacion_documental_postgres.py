"""Verificación de la migración documental sobre PostgreSQL real de CI.

La suite solo debe ejecutarse contra la instancia desechable definida en GitHub Actions.
"""
import os

import pytest
import sqlalchemy as sa
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError


@pytest.fixture(scope="module")
def engine():
    url = os.environ.get("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL no configurada; requiere PostgreSQL de CI")
    parsed = make_url(url)
    # Estas pruebas consultan el esquema real; no deben ejecutarse contra
    # caguayo_sa ni contra ninguna base de datos de trabajo.
    esperado = "caguayo_documental_test"
    if parsed.get_backend_name() != "postgresql" or parsed.database != esperado:
        pytest.fail(
            "Por seguridad, estas pruebas solo admiten PostgreSQL "
            f"{esperado}; base recibida: {parsed.database or '(sin nombre)'}, "
            f"backend: {parsed.get_backend_name()}."
        )
    if os.environ.get("CAGUAYO_TEST_DB_NAME") != esperado:
        pytest.fail(
            f"CAGUAYO_TEST_DB_NAME debe estar definida exactamente como {esperado}."
        )
    # Normaliza cualquier driver async/sync a psycopg2, que ya forma parte
    # de las dependencias del proyecto (psycopg2-binary).
    engine = sa.create_engine(parsed.set(drivername="postgresql+psycopg2"))
    try:
        with engine.connect() as connection:
            connection.execute(sa.text("SELECT 1"))
        yield engine
    finally:
        engine.dispose()


def test_migracion_crea_tablas_documentales(engine):
    inspector = sa.inspect(engine)
    tablas = set(inspector.get_table_names())
    assert {"oferta_version", "items_oferta_version", "auditoria_documental", "factura_version"} <= tablas


def test_migracion_agrega_campos_y_restricciones_documentales(engine):
    inspector = sa.inspect(engine)
    assert "trabajo_concluido" in {
        c["name"] for c in inspector.get_columns("etapas")
    }
    assert {"id_oferta", "id_oferta_version", "id_prefactura_origen"} <= {
        c["name"] for c in inspector.get_columns("factura_servicio")
    }
    assert "id_tarea_etapa_origen" in {
        c["name"] for c in inspector.get_columns("items_oferta")
    }
    assert "id_tarea_etapa_origen" in {
        c["name"] for c in inspector.get_columns("items_factura_servicio")
    }
    indices = inspector.get_indexes("factura_servicio")
    assert any(
        i["name"] == "uq_factura_servicio_oferta_emitida" and i["unique"]
        for i in indices
    )
    constraints = inspector.get_unique_constraints("factura_servicio")
    assert any(
        c["name"] == "uq_factura_servicio_prefactura_origen"
        for c in constraints
    )


def test_migracion_instala_triggers_append_only(engine):
    with engine.connect() as connection:
        triggers = set(connection.execute(sa.text("""
            SELECT tgname
            FROM pg_trigger
            WHERE NOT tgisinternal
              AND tgname IN (
                'trg_oferta_version_append_only',
                'trg_items_oferta_version_append_only',
                'trg_auditoria_documental_append_only',
                'trg_factura_version_append_only'
              )
        """)).scalars())
    assert triggers == {
        "trg_oferta_version_append_only",
        "trg_items_oferta_version_append_only",
        "trg_auditoria_documental_append_only",
        "trg_factura_version_append_only",
    }


def test_auditoria_documental_rechaza_update_y_delete(engine):
    with pytest.raises(DBAPIError):
        with engine.begin() as connection:
            audit_id = connection.execute(sa.text("""
                INSERT INTO auditoria_documental
                    (entidad_tipo, entidad_id, evento, motivo)
                VALUES ('TEST', -1, 'PRUEBA_APPEND_ONLY', 'Prueba transaccional')
                RETURNING id_auditoria
            """)).scalar_one()
            connection.execute(sa.text("""
                UPDATE auditoria_documental
                SET motivo = 'No debe permitirse'
                WHERE id_auditoria = :id
            """), {"id": audit_id})


def test_auditoria_documental_rechaza_delete(engine):
    with pytest.raises(DBAPIError):
        with engine.begin() as connection:
            audit_id = connection.execute(sa.text("""
                INSERT INTO auditoria_documental
                    (entidad_tipo, entidad_id, evento, motivo)
                VALUES ('TEST', -2, 'PRUEBA_APPEND_ONLY_DELETE', 'Prueba transaccional')
                RETURNING id_auditoria
            """)).scalar_one()
            connection.execute(sa.text("""
                DELETE FROM auditoria_documental
                WHERE id_auditoria = :id
            """), {"id": audit_id})



def test_factura_version_rechaza_update_y_delete(engine):
    with pytest.raises(DBAPIError):
        with engine.begin() as connection:
            version_id = connection.execute(sa.text("""
                INSERT INTO factura_version
                    (entidad_tipo, entidad_id, numero_version, snapshot, tipo_evento)
                VALUES ('TEST', -10, 1, '{}'::json, 'PRUEBA_APPEND_ONLY')
                RETURNING id_factura_version
            """)).scalar_one()
            connection.execute(sa.text("""
                UPDATE factura_version
                SET motivo = 'No debe permitirse'
                WHERE id_factura_version = :id
            """), {"id": version_id})

    with pytest.raises(DBAPIError):
        with engine.begin() as connection:
            version_id = connection.execute(sa.text("""
                INSERT INTO factura_version
                    (entidad_tipo, entidad_id, numero_version, snapshot, tipo_evento)
                VALUES ('TEST', -11, 1, '{}'::json, 'PRUEBA_APPEND_ONLY_DELETE')
                RETURNING id_factura_version
            """)).scalar_one()
            connection.execute(sa.text("""
                DELETE FROM factura_version
                WHERE id_factura_version = :id
            """), {"id": version_id})



def test_factura_version_impide_repetir_numero_en_mismo_documento(engine):
    with pytest.raises(DBAPIError):
        with engine.begin() as connection:
            connection.execute(sa.text("""
                INSERT INTO factura_version
                    (entidad_tipo, entidad_id, numero_version, snapshot, tipo_evento)
                VALUES ('TEST_UNICIDAD', -20, 1, '{}'::json, 'PRUEBA_UNICIDAD')
            """))
            connection.execute(sa.text("""
                INSERT INTO factura_version
                    (entidad_tipo, entidad_id, numero_version, snapshot, tipo_evento)
                VALUES ('TEST_UNICIDAD', -20, 1, '{}'::json, 'PRUEBA_UNICIDAD_DUPLICADA')
            """))
