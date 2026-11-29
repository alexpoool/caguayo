"""Unifica las cabezas de Alembic en una sola

El repositorio tenía 15 cabezas independientes, así que `alembic upgrade head`
no podía ejecutarse: Alembic no sabe en qué orden aplicar ramas paralelas.
Esta revisión no toca el esquema, solo declara el punto de convergencia.

Revision ID: merge_heads_mensajeria
Revises: renumerar_codigos_etl, pago_resultado_impuesto, add_nit_column_to_dependencia, add_tipo_pago_liq, add_cargo_usuario, drop_estado_liquidacion, rename_comision_gestion, add_reeup_to_dependencia, rename_existencia_stock_v2, add_id_cuenta_to_factura, fix_trigger_existencia_to_stock, add_liquidacion_referencias, 924a816ae36e, persona_etapa_pk_moneda, add_log_table
Create Date: 2026-11-28
"""

from typing import Sequence, Union

revision: str = "merge_heads_mensajeria"
down_revision: Union[str, Sequence[str], None] = (
    "renumerar_codigos_etl",
    "pago_resultado_impuesto",
    "add_nit_column_to_dependencia",
    "add_tipo_pago_liq",
    "add_cargo_usuario",
    "drop_estado_liquidacion",
    "rename_comision_gestion",
    "add_reeup_to_dependencia",
    "rename_existencia_stock_v2",
    "add_id_cuenta_to_factura",
    "fix_trigger_existencia_to_stock",
    "add_liquidacion_referencias",
    "924a816ae36e",
    "persona_etapa_pk_moneda",
    "add_log_table",

)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
