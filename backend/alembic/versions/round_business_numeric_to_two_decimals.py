"""Normaliza exclusivamente columnas numéricas de negocio a dos decimales.

No convierte enteros indiscriminadamente: solo transforma columnas INTEGER
identificadas como cantidades de negocio. Los demás enteros son códigos,
contadores o datos discretos y permanecen enteros.

Todas las tablas cuyo nombre comienza por ficha_ quedan fuera, incluidas
ficha_costo, ficha_insumo, ficha_mano_obra, ficha_tarifa y futuras tablas del
módulo. Se requiere respaldo verificado antes de ejecutar esta migración.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from src.core.numeric_policy import should_normalize_business_numeric

revision: str = "round_business_numeric_2dp"
down_revision: Union[str, Sequence[str], None] = (
    "renumerar_codigos_etl",
    "rename_comision_gestion",
    "add_liquidacion_referencias",
)
branch_labels = None
depends_on = None


def _business_numeric_columns(bind):
    inspector = sa.inspect(bind)
    preparer = bind.dialect.identifier_preparer
    for table_name in inspector.get_table_names(schema="public"):
        if table_name == "alembic_version":
            continue

        primary_keys = set(
            inspector.get_pk_constraint(table_name, schema="public").get(
                "constrained_columns", []
            )
            or []
        )
        foreign_keys = set()
        for foreign_key in inspector.get_foreign_keys(table_name, schema="public"):
            foreign_keys.update(foreign_key.get("constrained_columns") or [])

        for column in inspector.get_columns(table_name, schema="public"):
            name = column["name"]
            if (
                name in primary_keys
                or name in foreign_keys
                or name == "id"
                or name.startswith("id_")
                or name.endswith("_id")
            ):
                continue
            if not should_normalize_business_numeric(table_name, name, column["type"]):
                continue

            table_sql = (
                f"{preparer.quote_schema('public')}."
                f"{preparer.quote(table_name)}"
            )
            column_sql = preparer.quote(name)
            yield table_name, column, table_sql, column_sql


def upgrade() -> None:
    bind = op.get_bind()
    for _table_name, _column, table_sql, column_sql in _business_numeric_columns(bind):
        op.execute(
            sa.text(
                f"ALTER TABLE {table_sql} ALTER COLUMN {column_sql} "
                "TYPE NUMERIC(38, 2) "
                f"USING ROUND({column_sql}::numeric, 2)"
            )
        )


def downgrade() -> None:
    raise RuntimeError(
        "La conversión puede haber descartado precisión anterior. No existe un "
        "downgrade automático seguro; restaura el respaldo previo a la migración."
    )
