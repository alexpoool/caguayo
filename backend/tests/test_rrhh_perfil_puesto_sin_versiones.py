"""Contratos del perfil único de competencias por puesto."""

from src.models import (
    RrhhCompetenciaEmpleado,
    RrhhPerfilPuesto,
    RrhhPerfilPuestoCompetencia,
    RrhhPlanDesarrollo,
)
from src.routes.rrhh_competencias import router


def route_contracts():
    return {
        (route.path, method)
        for route in router.routes
        for method in getattr(route, "methods", set())
    }


def test_position_profile_has_no_version_fields():
    fields = set(RrhhPerfilPuesto.model_fields)
    assert fields == {"id", "puesto_id", "observaciones", "created_at"}
    assert RrhhPerfilPuesto.__tablename__ == "rrhh_perfiles_puesto"


def test_profile_requirements_belong_to_single_profile():
    assert "perfil_puesto_id" in RrhhPerfilPuestoCompetencia.model_fields
    assert "version_perfil_id" not in RrhhPerfilPuestoCompetencia.model_fields


def test_employee_competency_keeps_active_flag_and_history_model():
    assert RrhhCompetenciaEmpleado.model_fields["activo"].default is True


def test_pdi_keeps_profile_snapshot_without_version_foreign_key():
    fields = RrhhPlanDesarrollo.model_fields
    assert "perfil_puesto_snapshot" in fields
    assert "version_perfil_id" not in fields


def test_profile_api_has_no_version_creation_or_publication():
    routes = route_contracts()
    assert ("/rrhh/competencias/perfiles", "POST") in routes
    assert ("/rrhh/competencias/perfiles", "GET") in routes
    assert not any(path.endswith("/publicar") for path, _ in routes)


def test_main_registers_single_position_profile_model():
    """El arranque de la app debe usar el modelo vigente, no el versionado."""
    import main

    assert main.RrhhPerfilPuesto in main.__all_models__
    assert not hasattr(main, "RrhhVersionPerfilPuesto")
