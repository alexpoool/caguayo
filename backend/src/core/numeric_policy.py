"""Política central de columnas numéricas persistidas en dos decimales."""
import sqlalchemy as sa

# Únicos enteros que representan cantidades de negocio en el esquema legado.
# El resto de INTEGER/SMALLINT/BIGINT se conserva como dato discreto/técnico.
BUSINESS_INTEGER_COLUMNS = frozenset({
    ("detalle_ventas", "cantidad"),
    ("detalle_compras", "cantidad"),
    ("item_anexo", "entrada"),
    ("item_anexo", "vendido"),
    ("item_factura", "cantidad"),
    ("item_venta_efectivo", "cantidad"),
    ("anexo_producto", "cantidad"),
    ("movimiento", "cantidad"),
    ("productos_en_liquidacion", "cantidad"),
    ("empleados", "horas_a_trabajar"),
    ("empleados", "dias_a_trabajar"),
    ("nomina_empleados", "horas_extras"),
})

# Columnas numéricas que representan escalas discretas/códigos, no magnitudes.
DISCRETE_NUMERIC_COLUMNS = frozenset({
    ("calificaciones", "valor"),  # Escala de evaluación 5/10/100.
    ("tipo_movimiento", "factor"),  # Signo discreto de entrada/salida: -1 o 1.
})


def is_excluded_table(table_name: str) -> bool:
    """Excluye el módulo de Ficha de Costo completo y sus tablas auxiliares."""
    return table_name == "alembic_version" or table_name.startswith("ficha_")


def should_normalize_business_numeric(
    table_name: str, column_name: str, column_type
) -> bool:
    """Decide por tabla, columna y tipo; nunca convierte INTEGER por defecto."""
    if is_excluded_table(table_name):
        return False
    if (table_name, column_name) in DISCRETE_NUMERIC_COLUMNS:
        return False

    if isinstance(column_type, (sa.Integer, sa.SmallInteger, sa.BigInteger)):
        return (table_name, column_name) in BUSINESS_INTEGER_COLUMNS

    return isinstance(column_type, (sa.Numeric, sa.Float))
