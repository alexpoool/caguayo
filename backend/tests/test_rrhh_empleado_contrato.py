"""Pruebas unitarias de alta atómica de empleado y primer contrato."""

from datetime import date
from decimal import Decimal

import pytest

from src.dto.rrhh_contrato_dto import RrhhContratoCreate
from src.dto.rrhh_empleado_dto import RrhhEmpleadoCreate
from src.models import RrhhContrato, RrhhEmpleado
from src.services.rrhh_empleado_service import RrhhEmpleadoService


class FakeSession:
    def __init__(self, fail_commit=False):
        self.added = []
        self.fail_commit = fail_commit
        self.committed = False
        self.rolled_back = False

    def add(self, obj):
        self.added.append(obj)

    async def flush(self):
        self.added[0].id = 41

    async def commit(self):
        if self.fail_commit:
            raise RuntimeError("fallo simulado")
        self.committed = True

    async def refresh(self, obj):
        return None

    async def rollback(self):
        self.rolled_back = True


def _desactivar_validaciones(monkeypatch, service):
    async def noop(*args, **kwargs):
        return None
    for name in (
        "_verificar_codigo_unico", "_verificar_carnet_unico",
        "_verificar_correo_unico", "_verificar_puesto",
        "_verificar_departamento", "_verificar_tipo_contrato",
        "_verificar_supervisor", "_verificar_tipo_asistencia",
    ):
        monkeypatch.setattr(service, name, noop)
    monkeypatch.setattr(service, "_validar_horario", lambda *args: None)


def _payload():
    return (
        RrhhEmpleadoCreate(codigo_empleado="EMP-AT-01", nombre="Ana", apellido="Pérez"),
        RrhhContratoCreate(fecha_inicio=date(2026, 12, 1), salario=Decimal("1250.00")),
    )


@pytest.mark.asyncio
async def test_alta_integrada_guarda_empleado_y_contrato_en_una_operacion(monkeypatch):
    service, db = RrhhEmpleadoService(), FakeSession()
    _desactivar_validaciones(monkeypatch, service)
    empleado, contrato = _payload()
    result = await service.create_with_contract(db, empleado, contrato)
    assert db.committed and not db.rolled_back
    assert isinstance(db.added[0], RrhhEmpleado)
    assert isinstance(db.added[1], RrhhContrato)
    assert db.added[1].empleado_id == 41
    assert result["empleado"].id == 41


@pytest.mark.asyncio
async def test_fallo_al_guardar_contrato_revierte_la_transaccion(monkeypatch):
    service, db = RrhhEmpleadoService(), FakeSession(fail_commit=True)
    _desactivar_validaciones(monkeypatch, service)
    empleado, contrato = _payload()
    with pytest.raises(RuntimeError, match="fallo simulado"):
        await service.create_with_contract(db, empleado, contrato)
    assert db.rolled_back and not db.committed
