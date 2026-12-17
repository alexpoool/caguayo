"""Prepare a disposable schema at the Fase 1 revision for the Fase 2 migration test."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine, text
from sqlmodel import SQLModel

from src.models import SQLModel as _registered_models  # noqa: F401

NEW_TABLES = (
    "rrhh_asistencias_convocatoria",
    "rrhh_acreditaciones_empleado",
    "rrhh_tipos_acreditacion",
    "rrhh_contratos",
    "rrhh_acciones_desarrollo",
    "rrhh_planes_desarrollo",
    "rrhh_certificaciones_empleado",
    "rrhh_resultados_capacitacion",
    "rrhh_asistencias_capacitacion",
    "rrhh_inscripciones_capacitacion",
    "rrhh_sesiones_capacitacion",
    "rrhh_convocatorias_instructores",
    "rrhh_convocatorias",
    "rrhh_instructores",
    "rrhh_cursos_competencias",
    "rrhh_cursos",
)
PARENT_REVISION = "rrhh_competencias_fase1"


def main() -> None:
    url = os.environ["DATABASE_URL"]
    url = url.replace("postgresql+asyncpg://", "postgresql+psycopg2://")
    url = url.replace("postgresql://", "postgresql+psycopg2://")
    engine = create_engine(url)
    with engine.begin() as connection:
        SQLModel.metadata.create_all(connection)

        # Rebuild the legacy Fase 1 profile schema. Current SQLModel metadata
        # describes the new single-profile schema, while this test intentionally
        # starts from the historical schema consumed by the Fase 2 migration.
        connection.execute(text(
            "ALTER TABLE rrhh_competencias_empleado DROP COLUMN IF EXISTS activo"
        ))
        connection.execute(text(
            "ALTER TABLE rrhh_perfil_puesto_competencias "
            "DROP CONSTRAINT IF EXISTS rrhh_perfil_puesto_competencias_perfil_puesto_id_fkey"
        ))
        connection.execute(text(
            "ALTER TABLE rrhh_perfil_puesto_competencias "
            "DROP CONSTRAINT IF EXISTS uq_rrhh_perfil_competencia"
        ))
        connection.execute(text(
            "DROP INDEX IF EXISTS ix_rrhh_perfil_puesto_competencias_perfil_puesto_id"
        ))
        connection.execute(text(
            "ALTER TABLE rrhh_perfil_puesto_competencias "
            "RENAME COLUMN perfil_puesto_id TO version_perfil_id"
        ))
        connection.execute(text(
            "ALTER TABLE rrhh_perfiles_puesto DROP CONSTRAINT IF EXISTS uq_rrhh_perfil_puesto"
        ))
        connection.execute(text(
            "DROP INDEX IF EXISTS ix_rrhh_perfiles_puesto_puesto_id"
        ))
        connection.execute(text(
            "ALTER TABLE rrhh_perfiles_puesto RENAME TO rrhh_versiones_perfil_puesto"
        ))
        connection.execute(text(
            "ALTER TABLE rrhh_versiones_perfil_puesto RENAME CONSTRAINT "
            "rrhh_perfiles_puesto_puesto_id_fkey TO "
            "rrhh_versiones_perfil_puesto_puesto_id_fkey"
        ))
        connection.execute(text(
            "ALTER SEQUENCE IF EXISTS rrhh_perfiles_puesto_id_seq "
            "RENAME TO rrhh_versiones_perfil_puesto_id_seq"
        ))
        connection.execute(text("""
            ALTER TABLE rrhh_versiones_perfil_puesto
            ADD COLUMN numero_version INTEGER NOT NULL DEFAULT 1,
            ADD COLUMN fecha_inicio DATE NOT NULL DEFAULT CURRENT_DATE,
            ADD COLUMN fecha_fin DATE,
            ADD COLUMN estado VARCHAR(20) NOT NULL DEFAULT 'VIGENTE',
            ADD CONSTRAINT uq_rrhh_perfil_puesto_version
                UNIQUE (puesto_id, numero_version),
            ADD CONSTRAINT ck_rrhh_perfil_vigencia
                CHECK (fecha_fin IS NULL OR fecha_fin >= fecha_inicio)
        """))
        connection.execute(text(
            "CREATE INDEX ix_rrhh_versiones_perfil_puesto_puesto_id "
            "ON rrhh_versiones_perfil_puesto (puesto_id)"
        ))
        connection.execute(text(
            "CREATE INDEX ix_rrhh_versiones_perfil_puesto_estado "
            "ON rrhh_versiones_perfil_puesto (estado)"
        ))
        connection.execute(text(
            "ALTER TABLE rrhh_perfil_puesto_competencias "
            "ADD CONSTRAINT uq_rrhh_perfil_competencia "
            "UNIQUE (version_perfil_id, competencia_id)"
        ))
        connection.execute(text(
            "ALTER TABLE rrhh_perfil_puesto_competencias "
            "ADD CONSTRAINT rrhh_perfil_puesto_competencias_version_perfil_id_fkey "
            "FOREIGN KEY (version_perfil_id) REFERENCES rrhh_versiones_perfil_puesto (id) "
            "ON DELETE CASCADE"
        ))
        connection.execute(text(
            "CREATE INDEX ix_rrhh_perfil_puesto_competencias_version_perfil_id "
            "ON rrhh_perfil_puesto_competencias (version_perfil_id)"
        ))

        for table in NEW_TABLES:
            connection.execute(text(f'DROP TABLE IF EXISTS "{table}" CASCADE'))
        connection.execute(text(
            "CREATE TABLE IF NOT EXISTS alembic_version "
            "(version_num VARCHAR(32) NOT NULL)"
        ))
        connection.execute(text("DELETE FROM alembic_version"))
        connection.execute(
            text("INSERT INTO alembic_version (version_num) VALUES (:revision)"),
            {"revision": PARENT_REVISION},
        )
    engine.dispose()
    print(f"Disposable schema stamped at {PARENT_REVISION}")


if __name__ == "__main__":
    main()
