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
