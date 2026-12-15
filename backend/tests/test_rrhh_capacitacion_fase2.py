"""Contratos de API de Gestión de Capacitación — Fase 2."""

import pytest
from types import SimpleNamespace
from fastapi import HTTPException
from pydantic import ValidationError

from src.models import (
    RrhhEmpleado, Usuario, RrhhConvocatoria, RrhhConvocatoriaInstructor, RrhhAsistenciaConvocatoria,
)
from src.routes.rrhh_capacitacion import (
    CursoIn, _assert_employee_scope, router,
)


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
    assert ("/rrhh/capacitacion/instructores/{instructor_id}/desactivar", "POST") in routes
    assert ("/rrhh/capacitacion/convocatorias", "GET") in routes
    assert ("/rrhh/capacitacion/convocatorias", "POST") in routes
    assert ("/rrhh/capacitacion/convocatorias/{convocatoria_id}/instructores", "GET") in routes
    assert ("/rrhh/capacitacion/convocatorias/{convocatoria_id}/inscripciones", "GET") in routes
    assert ("/rrhh/capacitacion/convocatorias/{convocatoria_id}/inscripciones", "POST") in routes
    assert ("/rrhh/capacitacion/inscripciones/{inscripcion_id}/decision", "POST") in routes
    assert ("/rrhh/capacitacion/convocatorias/{convocatoria_id}/inscripciones/{inscripcion_id}/asistencia", "PUT") in routes
    assert ("/rrhh/capacitacion/convocatorias/{convocatoria_id}/asistencias", "GET") in routes
    assert not any("/sesiones" in path for path, _ in routes)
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


class _Result:
    def __init__(self, values=None, first=None):
        self.values = values or []
        self.value = first

    def all(self):
        return self.values

    def first(self):
        return self.value


class _ScopeDb:
    def __init__(self, actor_department, target_department, permissions=None):
        self.actor_department = actor_department
        self.target_department = target_department
        self.permissions = permissions or []
        self.calls = 0

    async def get(self, model, item_id):
        if model is Usuario:
            return SimpleNamespace(ci="12345678901", id_grupo=2)
        if model is RrhhEmpleado:
            return SimpleNamespace(id=item_id, departamento_id=self.target_department)
        return None

    async def exec(self, statement):
        self.calls += 1
        if self.calls == 1:
            return _Result(values=self.permissions)
        return _Result(first=SimpleNamespace(departamento_id=self.actor_department))


@pytest.mark.asyncio
async def test_employee_scope_allows_same_department():
    db = _ScopeDb(actor_department=4, target_department=4)
    await _assert_employee_scope(db, {"id_usuario": 7}, 22, "rrhh_capacitacion_admin")


@pytest.mark.asyncio
async def test_employee_scope_blocks_other_department():
    db = _ScopeDb(actor_department=4, target_department=9)
    with pytest.raises(HTTPException) as error:
        await _assert_employee_scope(
            db, {"id_usuario": 7}, 22, "rrhh_capacitacion_admin"
        )
    assert error.value.status_code == 403


@pytest.mark.asyncio
async def test_admin_permission_can_access_other_departments():
    db = _ScopeDb(
        actor_department=4,
        target_department=9,
        permissions=["rrhh_capacitacion_admin"],
    )
    await _assert_employee_scope(db, {"id_usuario": 7}, 22, "rrhh_capacitacion_admin")



def test_convocatoria_autosuperacion_and_instructor_roles_constraints():
    constraints = {
        item.name: str(item.sqltext)
        for item in RrhhConvocatoria.__table__.constraints
        if getattr(item, "name", None) == "ck_rrhh_convocatoria_modalidad"
    }
    roles = {
        item.name: str(item.sqltext)
        for item in RrhhConvocatoriaInstructor.__table__.constraints
        if getattr(item, "name", None) == "ck_rrhh_conv_instructor_rol"
    }
    assert "AUTOSUPERACION" in constraints["ck_rrhh_convocatoria_modalidad"]
    assert all(value in roles["ck_rrhh_conv_instructor_rol"] for value in (
        "COORDINADOR", "EVALUADOR", "INSTRUCTOR",
    ))
    assert not RrhhConvocatoriaInstructor.__table__.c.tipo_instructor.nullable
    unique_columns = {
        tuple(column.name for column in constraint.columns)
        for constraint in RrhhConvocatoriaInstructor.__table__.constraints
        if getattr(constraint, "name", None) == "uq_rrhh_conv_instructor_tipo"
    }
    assert ("convocatoria_id", "instructor_id", "tipo_instructor") in unique_columns

 
def test_attendance_is_unique_per_participant_and_convocation():
    unique = {
        tuple(column.name for column in constraint.columns)
        for constraint in RrhhAsistenciaConvocatoria.__table__.constraints
        if getattr(constraint, "name", None) == "uq_rrhh_asistencia_convocatoria"
    }
    assert ("convocatoria_id", "inscripcion_id") in unique
    checks = [
        str(item.sqltext) for item in RrhhAsistenciaConvocatoria.__table__.constraints
        if getattr(item, "name", None) == "ck_rrhh_asistencia_convocatoria_estado"
    ]
    assert checks and all(value in checks[0] for value in (
        "PRESENTE", "AUSENTE", "JUSTIFICADO", "TARDANZA", "NO_APLICA",
    ))
