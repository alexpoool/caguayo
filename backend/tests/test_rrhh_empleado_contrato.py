"""Pruebas unitarias de alta atómica de empleado y primer contrato."""

from datetime import date
from decimal import Decimal

import pytest
from fastapi import HTTPException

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
        if isinstance(self.added[0], RrhhContrato):
            self.added[0].id_contrato = 41
        else:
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


class Result:
    def __init__(self, rows):
        self.rows = rows
    def all(self):
        return self.rows


class RenewalSession(FakeSession):
    def __init__(self, empleado, previo):
        super().__init__()
        self.empleado = empleado
        self.previo = previo
    async def get(self, model, item_id):
        return self.empleado if model is RrhhEmpleado else None
    async def exec(self, statement):
        return Result([self.previo])


@pytest.mark.asyncio
async def test_renovacion_cierra_contrato_anterior_y_reutiliza_empleado():
    from src.services.rrhh_contrato_service import RrhhContratoService

    empleado = RrhhEmpleado(id=41, codigo_empleado="EMP-AT-01", nombre="Ana", apellido="Pérez")
    previo = RrhhContrato(
        id_contrato=9, empleado_id=41, fecha_inicio=date(2026, 1, 1),
        salario=Decimal("1000.00"), estado="activo",
    )
    db = RenewalSession(empleado, previo)
    data = RrhhContratoCreate(fecha_inicio=date(2027, 1, 1), salario=Decimal("1350.00"))
    nuevo = await RrhhContratoService().crear(db, 41, data)
    assert previo.estado == "finalizado"
    assert previo.fecha_fin == date(2026, 12, 31)
    assert nuevo.empleado_id == empleado.id == 41
    assert empleado.estado == "activo"



def test_contrato_finalizado_sin_fecha_fin_proyecta_empleado_terminado():
    empleado = RrhhEmpleado(
        id=41, codigo_empleado="EMP-AT-01", nombre="Ana", apellido="Pérez",
        fecha_contratacion=date(2026, 1, 1),
    )
    contrato = RrhhContrato(
        id_contrato=9, empleado_id=41, fecha_inicio=date(2026, 1, 1),
        fecha_fin=None, estado="finalizado",
    )
    datos = RrhhEmpleadoService._datos_laborales(empleado, contrato)
    assert datos["estado"] == "terminado"


@pytest.mark.asyncio
async def test_no_permite_contratos_con_periodos_solapados():
    from src.services.rrhh_contrato_service import RrhhContratoService

    empleado = RrhhEmpleado(id=41, codigo_empleado="EMP-AT-01", nombre="Ana", apellido="Pérez")
    previo = RrhhContrato(
        id_contrato=9, empleado_id=41, fecha_inicio=date(2026, 1, 1),
        fecha_fin=date(2026, 12, 31), salario=Decimal("1000.00"), estado="finalizado",
    )
    db = RenewalSession(empleado, previo)
    data = RrhhContratoCreate(fecha_inicio=date(2026, 6, 1), salario=Decimal("1350.00"))
    with pytest.raises(HTTPException) as error:
        await RrhhContratoService().crear(db, 41, data)
    assert error.value.status_code == 409
    assert db.rolled_back
