"""Verify employee-contract migration and downgrade preservation."""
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
        if "rrhh_contratos" not in tables:
            raise RuntimeError("rrhh_contratos was not created")
        row = connection.execute(text("""
            SELECT e.salario, e.fecha_contratacion, c.salario, c.fecha_inicio
            FROM empleados e JOIN rrhh_contratos c ON c.empleado_id = e.id
            WHERE e.codigo_empleado = :codigo
        """), {"codigo": CODE}).one()
        if row[0] != row[2] or row[1] != row[3]:
            raise RuntimeError(f"Backfill mismatch: {row}")
        revision = connection.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar_one()
        if revision != "rrhh_perfil_puesto_sin_versiones":
            raise RuntimeError(f"Unexpected revision: {revision}")
        if "rrhh_perfiles_puesto" not in tables or "rrhh_versiones_perfil_puesto" in tables:
            raise RuntimeError("Position profiles were not migrated to the single-profile schema")
        pdi_columns = {column["name"] for column in inspect(connection).get_columns("rrhh_planes_desarrollo")}
        if "perfil_puesto_snapshot" not in pdi_columns or "version_perfil_id" in pdi_columns:
            raise RuntimeError("PDI profile snapshot migration was not applied")
    engine.dispose()


if __name__ == "__main__":
    main()
