"""Contratos de API de Gestión de Capacitación — Fase 2."""

import pytest
from pydantic import ValidationError

from src.routes.rrhh_capacitacion import CursoIn, SesionIn, router


def route_contracts():
    return {(route.path, method) for route in router.routes
            for method in getattr(route, "methods", set())}


def test_catalog_and_competency_mapping_routes_exist():
    routes = route_contracts()
    assert ("/rrhh/capacitacion/cursos", "GET") in routes
    assert ("/rrhh/capacitacion/cursos", "POST") in routes
    assert ("/rrhh/capacitacion/cursos/{curso_id}", "PUT") in routes
    assert ("/rrhh/capacitacion/cursos/{curso_id}/competencias", "GET") in routes
    assert ("/rrhh/capacitacion/cursos/{curso_id}/competencias", "POST") in routes


def test_training_operations_routes_exist():
    routes = route_contracts()
    assert ("/rrhh/capacitacion/convocatorias", "GET") in routes
    assert ("/rrhh/capacitacion/convocatorias", "POST") in routes
    assert ("/rrhh/capacitacion/convocatorias/{convocatoria_id}/instructores", "GET") in routes
    assert ("/rrhh/capacitacion/convocatorias/{convocatoria_id}/sesiones", "GET") in routes
    assert ("/rrhh/capacitacion/convocatorias/{convocatoria_id}/inscripciones", "GET") in routes
    assert ("/rrhh/capacitacion/convocatorias/{convocatoria_id}/inscripciones", "POST") in routes
    assert ("/rrhh/capacitacion/inscripciones/{inscripcion_id}/decision", "POST") in routes
    assert ("/rrhh/capacitacion/sesiones/{sesion_id}/inscripciones/{inscripcion_id}/asistencia", "PUT") in routes
    assert ("/rrhh/capacitacion/inscripciones/{inscripcion_id}/resultado", "PUT") in routes


def test_employee_development_and_certification_routes_exist():
    routes = route_contracts()
    assert ("/rrhh/capacitacion/empleados", "GET") in routes
    assert ("/rrhh/capacitacion/empleados/{empleado_id}/historial", "GET") in routes
    assert ("/rrhh/capacitacion/empleados/{empleado_id}/pdi", "GET") in routes
    assert ("/rrhh/capacitacion/empleados/{empleado_id}/pdi", "POST") in routes
    assert ("/rrhh/capacitacion/pdi/{plan_id}/acciones", "POST") in routes
    assert ("/rrhh/capacitacion/pdi/{plan_id}/estado", "PUT") in routes
    assert ("/rrhh/capacitacion/pdi/acciones/{accion_id}/estado", "PUT") in routes
    assert ("/rrhh/capacitacion/certificaciones/{certificacion_id}/validar", "POST") in routes
    assert ("/rrhh/capacitacion/certificaciones", "POST") in routes
    assert ("/rrhh/capacitacion/empleados/{empleado_id}/certificaciones", "GET") in routes


def test_course_requires_positive_duration():
    with pytest.raises(ValidationError):
        CursoIn(codigo="CUR-01", nombre="Curso", duracion_horas=0)


def test_session_requires_valid_datetime_values():
    with pytest.raises(ValidationError):
        SesionIn(titulo="Sesión", inicio="no-es-fecha", fin="tampoco")
