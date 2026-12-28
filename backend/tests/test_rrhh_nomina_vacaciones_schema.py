from src.models import SQLModel


def test_nomina_vacaciones_tables_are_registered():
    assert "nomina_vacaciones" in SQLModel.metadata.tables
    assert "nomina_vacaciones_empleados" in SQLModel.metadata.tables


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
