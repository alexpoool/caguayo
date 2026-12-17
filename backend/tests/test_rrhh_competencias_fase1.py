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


import pytest


@pytest.mark.asyncio
async def test_duplicate_requirement_returns_conflict():
    from types import SimpleNamespace
    import pytest
    from fastapi import HTTPException
    from src.routes.rrhh_competencias import RequisitoIn, agregar_requisito

    class Result:
        def first(self):
            return SimpleNamespace(id=99)

    class FakeSession:
        async def get(self, model, item_id):
            return {
                1: SimpleNamespace(id=1, puesto_id=10),
                2: SimpleNamespace(id=2, activo=True),
                3: SimpleNamespace(id=3),
                4: SimpleNamespace(id=4, escala_id=3),
            }[item_id]

        async def exec(self, statement):
            return Result()

    with pytest.raises(HTTPException) as error:
        await agregar_requisito(
            1, RequisitoIn(competencia_id=2, escala_id=3, nivel_requerido_id=4, peso=100),
            _user={}, db=FakeSession(),
        )
    assert error.value.status_code == 409
    assert "ya está asignada" in error.value.detail


@pytest.mark.asyncio
async def test_inactive_competency_cannot_be_added_to_position_profile():
    from types import SimpleNamespace
    import pytest
    from fastapi import HTTPException
    from src.routes.rrhh_competencias import RequisitoIn, agregar_requisito

    class FakeSession:
        async def get(self, model, item_id):
            if item_id == 1:
                return SimpleNamespace(id=1, puesto_id=10)
            if item_id == 2:
                return SimpleNamespace(id=2, activo=False)
            return None

    with pytest.raises(HTTPException) as error:
        await agregar_requisito(
            1, RequisitoIn(competencia_id=2, escala_id=3, nivel_requerido_id=4, peso=100),
            _user={}, db=FakeSession(),
        )
    assert error.value.status_code == 409
    assert "inactiva" in error.value.detail
