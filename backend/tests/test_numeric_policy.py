import sqlalchemy as sa

from src.core.numeric_policy import (
    is_excluded_table,
    should_normalize_business_numeric,
)


def test_excluye_todo_el_modulo_ficha_y_tarifas():
    for table in (
        "ficha_costo",
        "ficha_insumo",
        "ficha_mano_obra",
        "ficha_tarifa",
        "ficha_materiales_extra",
    ):
        assert is_excluded_table(table)
        assert not should_normalize_business_numeric(
            table, "precio", sa.Numeric(20, 6)
        )


def test_normaliza_numeric_y_float_de_negocio():
    assert should_normalize_business_numeric("productos", "precio_compra", sa.Numeric())
    assert should_normalize_business_numeric("ventas", "total", sa.Float())


def test_solo_convierte_enteros_de_cantidad_en_lista_explicita():
    assert should_normalize_business_numeric(
        "detalle_compras", "cantidad", sa.Integer()
    )
    assert should_normalize_business_numeric(
        "item_anexo", "entrada", sa.Integer()
    )
    assert should_normalize_business_numeric(
        "empleados", "horas_a_trabajar", sa.Integer()
    )
    assert should_normalize_business_numeric(
        "nomina_empleados", "horas_extras", sa.Integer()
    )
    assert not should_normalize_business_numeric(
        "tipo_movimiento", "factor", sa.Integer()
    )
    assert not should_normalize_business_numeric(
        "empleados", "peso", sa.Integer()
    )
    assert not should_normalize_business_numeric(
        "productos", "id_producto", sa.Integer()
    )


def test_no_convierte_escalas_discretas():
    assert not should_normalize_business_numeric(
        "calificaciones", "valor", sa.Numeric(5, 2)
    )
