"""Contratos de rutas para la API de competencias Fase 1.1."""

from src.routes.rrhh_competencias import router


def test_api_exposes_profile_version_lifecycle():
    routes = {(route.path, method) for route in router.routes for method in getattr(route, "methods", set())}
    assert ("/rrhh/competencias/perfiles/{perfil_id}", "GET") in routes
    assert ("/rrhh/competencias/perfiles/{perfil_id}", "PUT") in routes
    assert ("/rrhh/competencias/perfiles/{perfil_id}/publicar", "POST") in routes
    assert ("/rrhh/competencias/perfiles/{perfil_id}/requisitos/{requisito_id}", "DELETE") in routes


def test_api_exposes_historic_rating_update():
    routes = {(route.path, method) for route in router.routes for method in getattr(route, "methods", set())}
    assert ("/rrhh/competencias/valoraciones/{valoracion_id}", "PUT") in routes
    assert ("/rrhh/competencias/empleados/{empleado_id}/historial", "GET") in routes
