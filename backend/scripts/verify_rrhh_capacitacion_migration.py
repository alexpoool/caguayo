"""Verify the Fase 2 migration created its tables and permission catalog."""
import os

from sqlalchemy import create_engine, inspect, text


EXPECTED_TABLES = {
    "rrhh_cursos", "rrhh_cursos_competencias", "rrhh_instructores",
    "rrhh_convocatorias", "rrhh_convocatorias_instructores",
    "rrhh_sesiones_capacitacion", "rrhh_inscripciones_capacitacion",
    "rrhh_asistencias_capacitacion", "rrhh_asistencias_convocatoria", "rrhh_resultados_capacitacion",
    "rrhh_certificaciones_empleado", "rrhh_planes_desarrollo",
    "rrhh_acciones_desarrollo",
}
EXPECTED_PERMISSIONS = {
    "rrhh_cursos", "rrhh_cursos_admin", "rrhh_capacitacion",
    "rrhh_capacitacion_admin", "rrhh_capacitacion_aprobar",
    "rrhh_capacitacion_impartir", "rrhh_pdi", "rrhh_pdi_admin",
    "rrhh_certificaciones", "rrhh_certificaciones_admin",
}


def main() -> None:
    url = os.environ["DATABASE_URL"].replace(
        "postgresql+asyncpg://", "postgresql+psycopg2://"
    )
    engine = create_engine(url)
    with engine.connect() as connection:
        tables = set(inspect(connection).get_table_names())
        missing_tables = EXPECTED_TABLES - tables
        if missing_tables:
            raise RuntimeError(f"Missing Fase 2 tables: {sorted(missing_tables)}")
        revision = connection.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar_one()
        if revision not in {"rrhh_cap_sin_sesiones_f2", "rrhh_acreditaciones_fase1", "rrhh_merge_cap_pago_20261211", "rrhh_cap_modal_roles", "rrhh_pago_resultado_indep", "rrhh_capacitacion_fase2", "rrhh_empleados_contratos_fase1"}:
            raise RuntimeError(f"Unexpected Alembic revision: {revision}")
        permissions = set(connection.execute(
            text("SELECT nombre FROM funcionalidad")
        ).scalars().all())
        missing_permissions = EXPECTED_PERMISSIONS - permissions
        if missing_permissions:
            raise RuntimeError(
                f"Missing Fase 2 permissions: {sorted(missing_permissions)}"
            )
    engine.dispose()
    print("Fase 2 migration tables, permissions and Alembic revision verified.")


if __name__ == "__main__":
    main()
