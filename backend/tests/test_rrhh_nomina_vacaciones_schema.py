from decimal import Decimal

import pytest

from src.models import SQLModel
from src.services.rrhh_nomina_vacaciones_service import (
    _dias,
    _dinero,
    rrhh_nomina_vacaciones_service,
)


def test_nomina_vacaciones_tables_are_registered():
    assert "nomina_vacaciones" in SQLModel.metadata.tables
    assert "nomina_vacaciones_empleados" in SQLModel.metadata.tables
    assert "nomina_vacaciones_solicitudes" in SQLModel.metadata.tables


def test_nomina_vacaciones_detail_has_balance_and_consumption_columns():
    columns = SQLModel.metadata.tables["nomina_vacaciones_empleados"].columns
    assert {"dias_disponibles", "salario_disponible", "dias_consumidos", "salario_consumido"} <= set(columns.keys())


def test_nomina_vacaciones_detail_is_unique_per_employee_and_batch():
    table = SQLModel.metadata.tables["nomina_vacaciones_empleados"]
    unique = {
        tuple(column.name for column in constraint.columns)
        for constraint in table.constraints
        if constraint.__class__.__name__ == "UniqueConstraint"
    }
    assert ("id_nomina_vacaciones", "id_empleado") in unique
    checks = {constraint.name for constraint in table.constraints if constraint.__class__.__name__ == "CheckConstraint"}
    assert "chk_nom_vac_dias_consumidos_disponibles" in checks
    assert "chk_nom_vac_salario_consumido_disponible" in checks


def test_vacation_payroll_consumption_rounding():
    assert _dias("1.23456") == Decimal("1.2346")
    assert _dinero("12.345") == Decimal("12.35")


def test_vacation_payroll_detail_restricts_consumption_to_snapshot():
    table = SQLModel.metadata.tables["nomina_vacaciones_empleados"]
    checks = {c.name: str(c.sqltext) for c in table.constraints if c.__class__.__name__ == "CheckConstraint"}
    assert checks["chk_nom_vac_dias_consumidos_disponibles"] == "dias_consumidos <= dias_disponibles"
    assert checks["chk_nom_vac_salario_consumido_disponible"] == "salario_consumido <= salario_disponible"


def test_vacation_payroll_pat_conditions_table_is_registered():
    table = SQLModel.metadata.tables["nomina_vacaciones_condiciones_extra"]
    assert {"id_nomina_vacaciones", "id_empleado", "id_condicion_extra", "cantidad_horas", "tarifa_hora_aplicada", "pago"} <= set(table.columns.keys())
    unique = {
        tuple(column.name for column in constraint.columns)
        for constraint in table.constraints
        if constraint.__class__.__name__ == "UniqueConstraint"
    }
    assert ("id_nomina_vacaciones", "id_empleado", "id_condicion_extra") in unique


@pytest.mark.asyncio
async def test_balances_consulta_consumos_con_id_empleado(db_session):
    saldos = await rrhh_nomina_vacaciones_service._balances(
        db_session, {999999999}
    )
    assert saldos[999999999]["dias"] == Decimal("0")
    assert saldos[999999999]["salario"] == Decimal("0.00")



def test_vacation_payroll_request_link_has_single_active_assignment():
    table = SQLModel.metadata.tables["nomina_vacaciones_solicitudes"]
    assert {"id_nomina_vacaciones_empleado", "solicitud_id", "dias_laborables", "estado"} <= set(table.columns.keys())
    unique = {
        tuple(column.name for column in index.columns)
        for index in table.indexes if index.unique
    }
    assert ("solicitud_id",) in unique
    checks = {constraint.name for constraint in table.constraints if constraint.__class__.__name__ == "CheckConstraint"}
    assert "chk_nom_vac_sol_dias" in checks
    assert "chk_nom_vac_sol_estado" in checks
    assert "reservada" in checks["chk_nom_vac_sol_estado"]
