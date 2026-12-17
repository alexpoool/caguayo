"""Contratos API de evaluación, brechas y generación de PDI — Fase 3."""

from src.routes.rrhh_competencias import router


def route_contracts():
    return {
        (route.path, method)
        for route in router.routes
        for method in getattr(route, "methods", set())
    }


def test_gap_analysis_contract_is_available():
    routes = route_contracts()
    assert ("/rrhh/competencias/empleados/{empleado_id}/brecha", "GET") in routes


def test_pdi_can_be_generated_from_employee_gaps():
    routes = route_contracts()
    assert (
        "/rrhh/competencias/empleados/{empleado_id}/pdi/generar-desde-brechas",
        "POST",
    ) in routes


def test_pdi_action_model_requires_plan_link():
    from src.models import RrhhAccionDesarrollo

    assert RrhhAccionDesarrollo.model_fields["plan_id"].is_required()


def test_pdi_draft_requires_objective_and_at_least_one_activity():
    import pytest
    from pydantic import ValidationError
    from src.routes.rrhh_competencias import PdiDesdeBrechasIn

    with pytest.raises(ValidationError):
        PdiDesdeBrechasIn(
            objetivo_general="Cerrar brechas",
            fecha_inicio="2026-12-17",
            competencias=[{"competencia_id": 1, "actividades": []}],
        )


def test_pdi_draft_accepts_selected_competencies_and_multiple_activities():
    from src.routes.rrhh_competencias import PdiDesdeBrechasIn

    payload = PdiDesdeBrechasIn(
        objetivo_general="Fortalecer competencias del puesto",
        fecha_inicio="2026-12-17",
        fecha_fin="2027-03-30",
        competencias=[{
            "competencia_id": 7,
            "actividades": [
                {"descripcion": "Completar curso relacionado"},
                {"descripcion": "Aplicar lo aprendido en un proyecto"},
            ],
        }],
    )
    assert len(payload.competencias[0].actividades) == 2
