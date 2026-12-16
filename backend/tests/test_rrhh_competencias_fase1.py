"""Contratos de rutas de Gestión de Competencias — Fase 1."""

from src.routes.rrhh_competencias import router


def route_contracts():
    return {(route.path, method) for route in router.routes
            for method in getattr(route, "methods", set())}


def test_competency_catalog_and_scales_are_available():
    routes = route_contracts()
    assert ("/rrhh/competencias/catalogo", "GET") in routes
    assert ("/rrhh/competencias/catalogo", "POST") in routes
    assert ("/rrhh/competencias/escalas", "GET") in routes
    assert ("/rrhh/competencias/escalas", "POST") in routes
    assert ("/rrhh/competencias/escalas/{escala_id}/niveles", "GET") in routes
    assert ("/rrhh/competencias/escalas/{escala_id}/niveles", "POST") in routes


def test_single_editable_position_profile_is_available():
    routes = route_contracts()
    assert ("/rrhh/competencias/perfiles", "GET") in routes
    assert ("/rrhh/competencias/perfiles", "POST") in routes
    assert ("/rrhh/competencias/perfiles/{perfil_id}", "GET") in routes
    assert ("/rrhh/competencias/perfiles/{perfil_id}", "PUT") in routes
    assert ("/rrhh/competencias/perfiles/{perfil_id}/requisitos", "POST") in routes
    assert ("/rrhh/competencias/perfiles/{perfil_id}/requisitos/{requisito_id}", "DELETE") in routes
    assert not any(path.endswith("/publicar") for path, _ in routes)


def test_employee_ratings_evidence_history_and_gap_are_available():
    routes = route_contracts()
    assert ("/rrhh/competencias/empleados/{empleado_id}", "GET") in routes
    assert ("/rrhh/competencias/empleados/{empleado_id}", "POST") in routes
    assert ("/rrhh/competencias/valoraciones/{valoracion_id}", "PUT") in routes
    assert ("/rrhh/competencias/empleados/{empleado_id}/historial", "GET") in routes
    assert ("/rrhh/competencias/empleados/{empleado_id}/brecha", "GET") in routes
    assert ("/rrhh/competencias/valoraciones/{valoracion_id}/evidencias", "GET") in routes
    assert ("/rrhh/competencias/valoraciones/{valoracion_id}/evidencias", "POST") in routes
    assert ("/rrhh/competencias/evidencias/{evidencia_id}/validar", "POST") in routes
    assert ("/rrhh/competencias/evidencias/{evidencia_id}", "DELETE") in routes
    assert ("/rrhh/competencias/empleados/{empleado_id}/sincronizar-puesto", "POST") in routes
