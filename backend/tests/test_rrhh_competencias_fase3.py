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
