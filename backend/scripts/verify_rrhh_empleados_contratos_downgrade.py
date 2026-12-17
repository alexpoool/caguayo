"""Verify downgrade restores the latest employment fields."""
import os
from sqlalchemy import create_engine, inspect, text

CODE = "CTR-MIG-TEST-01"


def main() -> None:
    url = os.environ["DATABASE_URL"].replace(
        "postgresql+asyncpg://", "postgresql+psycopg2://"
    )
    engine = create_engine(url)
    with engine.connect() as connection:
        tables = set(inspect(connection).get_table_names())
        if "rrhh_contratos" in tables:
            raise RuntimeError("rrhh_contratos should be removed after downgrade")
        if "rrhh_versiones_perfil_puesto" not in tables:
            raise RuntimeError("Legacy position profile table should be restored at the Fase 2 revision")
        row = connection.execute(text("""
            SELECT salario, fecha_contratacion, estado
            FROM empleados WHERE codigo_empleado = :codigo
        """), {"codigo": CODE}).one()
        if str(row[0]) != "1234.56" or str(row[1]) != "2024-01-15" or row[2] != "activo":
            raise RuntimeError(f"Legacy fields were not restored: {row}")
        revisions = set(connection.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalars().all())
        if "rrhh_capacitacion_fase2" not in revisions:
            raise RuntimeError(f"Unexpected downgrade revisions: {sorted(revisions)}")
        pdi_columns = {column["name"] for column in inspect(connection).get_columns("rrhh_planes_desarrollo")}
        if "version_perfil_id" not in pdi_columns or "perfil_puesto_snapshot" in pdi_columns:
            raise RuntimeError("Downgrade did not restore the legacy PDI profile reference")
    engine.dispose()


if __name__ == "__main__":
    main()
