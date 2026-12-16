"""Verify the Fase 2 migration created its tables and permission catalog."""
import os

from sqlalchemy import create_engine, inspect, text


EXPECTED_TABLES = {
    "rrhh_cursos", "rrhh_cursos_competencias", "rrhh_instructores",
    "rrhh_convocatorias", "rrhh_convocatorias_instructores",
    "rrhh_sesiones_capacitacion", "rrhh_inscripciones_capacitacion",
    "rrhh_asistencias_capacitacion", "rrhh_asistencias_convocatoria", "rrhh_resultados_capacitacion",
    "rrhh_certificaciones_empleado", "rrhh_planes_desarrollo",
    "rrhh_acciones_desarrollo", "rrhh_perfiles_puesto",
    "rrhh_perfil_puesto_competencias",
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
        if revision not in {"rrhh_cap_sin_sesiones_f2", "rrhh_acreditaciones_fase1", "rrhh_merge_cap_pago_20261211", "rrhh_cap_modal_roles", "rrhh_pago_resultado_indep", "rrhh_capacitacion_fase2", "rrhh_empleados_contratos_fase1", "rrhh_perfil_puesto_sin_versiones"}:
            raise RuntimeError(f"Unexpected Alembic revision: {revision}")
        columns = {item["name"] for item in inspect(connection).get_columns("rrhh_planes_desarrollo")}
        if "perfil_puesto_snapshot" not in columns or "version_perfil_id" in columns:
            raise RuntimeError("PDI schema still contains the version FK or lacks its profile snapshot")
        if "rrhh_versiones_perfil_puesto" in tables:
            raise RuntimeError("Legacy versioned position profile table still exists")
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
