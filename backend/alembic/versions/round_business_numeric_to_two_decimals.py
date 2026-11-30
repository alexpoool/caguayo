"""Normaliza los campos numéricos de negocio a dos decimales.

La migración inspecciona el esquema real para cubrir las tablas existentes
sin depender de nombres históricos. Excluye PK, FK y campos técnicos
explícitos. El redondeo de datos usa ROUND_HALF_UP de PostgreSQL.
La operación es irreversible respecto a la precisión anterior: conservar
un respaldo de la base de datos antes de ejecutarla.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "round_business_numeric_2dp"
down_revision: Union[str, Sequence[str], None] = (
    "renumerar_codigos_etl",
    "rename_comision_gestion",
    "add_liquidacion_referencias",
)
branch_labels = None
depends_on = None

_TECHNICAL_INTEGER_COLUMNS = {
    "puerto",
    "status_code",
    "ano_fiscal",
    "orden",
    "numero_etapa",
    "sucursal",
}
_TECHNICAL_TABLE_COLUMNS = {
    ("calificaciones", "valor"),  # Catálogo discreto: 5, 10 o 100.
}
_TARGET_TYPE = sa.Numeric(38, 2)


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
        for foreign_key in inspector.get_foreign_keys(
            table_name, schema="public"
        ):
            foreign_keys.update(foreign_key.get("constrained_columns") or [])

        for column in inspector.get_columns(table_name, schema="public"):
            name = column["name"]
            if (
                name in primary_keys
                or name in foreign_keys
                or name in _TECHNICAL_INTEGER_COLUMNS
                or (table_name, name) in _TECHNICAL_TABLE_COLUMNS
                or name == "id"
                or name.startswith("id_")
                or name.endswith("_id")
            ):
                continue
            if isinstance(
                column["type"], (sa.Integer, sa.Numeric, sa.Float)
            ):
                table_sql = (
                    f"{preparer.quote_schema('public')}."
                    f"{preparer.quote(table_name)}"
                )
                column_sql = preparer.quote(name)
                yield table_name, column, table_sql, column_sql


def upgrade() -> None:
    bind = op.get_bind()
    for table_name, column, table_sql, column_sql in _business_numeric_columns(bind):
        op.execute(
            sa.text(
                f"ALTER TABLE {table_sql} ALTER COLUMN {column_sql} "
                f"TYPE NUMERIC(38, 2) "
                f"USING ROUND({column_sql}::numeric, 2)"
            )
        )


def downgrade() -> None:
    raise RuntimeError(
        "La conversión a dos decimales puede haber descartado precisión y "
        "haber convertido cantidades enteras en fraccionarias. No existe un "
        "downgrade seguro automático; restaura el respaldo previo a la migración."
    )
