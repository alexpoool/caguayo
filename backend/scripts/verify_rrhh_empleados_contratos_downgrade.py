"""Verify downgrade restores the latest employment fields."""
import os
from sqlalchemy import create_engine, inspect, text

CODE = "EMP-CONTRATOS-MIGRATION-CI"


def main() -> None:
    url = os.environ["DATABASE_URL"].replace(
        "postgresql+asyncpg://", "postgresql+psycopg2://"
    )
    engine = create_engine(url)
    with engine.connect() as connection:
        if "rrhh_contratos" in inspect(connection).get_table_names():
            raise RuntimeError("rrhh_contratos should be removed after downgrade")
        row = connection.execute(text("""
            SELECT salario, fecha_contratacion, estado
            FROM empleados WHERE codigo_empleado = :codigo
        """), {"codigo": CODE}).one()
        if str(row[0]) != "1234.56" or str(row[1]) != "2024-01-15" or row[2] != "activo":
            raise RuntimeError(f"Legacy fields were not restored: {row}")
        revision = connection.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar_one()
        if revision != "rrhh_capacitacion_fase2":
            raise RuntimeError(f"Unexpected downgrade revision: {revision}")
    engine.dispose()


if __name__ == "__main__":
    main()
