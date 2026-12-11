"""Seed a disposable employee before the employee-contract migration."""
import os
from sqlalchemy import create_engine, text

CODE = "EMP-CONTRATOS-MIGRATION-CI"


def main() -> None:
    url = os.environ["DATABASE_URL"].replace(
        "postgresql+asyncpg://", "postgresql+psycopg2://"
    )
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(
            text("DELETE FROM empleados WHERE codigo_empleado = :codigo"),
            {"codigo": CODE},
        )
        connection.execute(text("""
            INSERT INTO empleados (
                codigo_empleado, nombre, apellido, fecha_contratacion,
                salario, estado, tipo_asistencia, horas_a_trabajar,
                dias_a_trabajar, activo
            ) VALUES (
                :codigo, 'Prueba', 'Migración', '2024-01-15',
                1234.56, 'activo', 'NO_LIBRE', 8.00, 30.00, TRUE
            )
        """), {"codigo": CODE})
    engine.dispose()


if __name__ == "__main__":
    main()
