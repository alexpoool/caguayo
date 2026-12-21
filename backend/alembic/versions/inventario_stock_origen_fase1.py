"""Create stock balances partitioned by physical dependency and item origin.

Revision ID: inventario_stock_origen_fase1
Revises: rrhh_perfil_puesto_sin_versiones

This migration is intentionally additive. Legacy item_anexo balances do not
contain a reliable physical-dependency assignment, while movement history can
already be reflected in item_anexo. Automatically combining both sources would
duplicate quantities or assign them to the wrong dependency. The new table is
therefore created empty; a reviewed reconciliation/backfill is required before
the application switches reads and writes to it.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "inventario_stock_origen_fase1"
down_revision: Union[str, None] = "rrhh_perfil_puesto_sin_versiones"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Referencia compuesta para garantizar que el origen pertenece al producto.
    op.create_unique_constraint(
        "uq_item_anexo_id_producto",
        "item_anexo",
        ["id_item_anexo", "id_producto"],
    )
    op.create_table(
        "stock",
        sa.Column("id_stock", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_producto", sa.Integer(), nullable=False),
        sa.Column("id_dependencia", sa.Integer(), nullable=False),
        sa.Column("id_item_anexo", sa.Integer(), nullable=False),
        sa.Column(
            "cantidad",
            sa.Numeric(15, 2),
            nullable=False,
            server_default=sa.text("0.00"),
        ),
        sa.Column(
            "actualizado_en",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["id_producto"], ["productos.id_producto"],
            name="fk_stock_producto",
        ),
        sa.ForeignKeyConstraint(
            ["id_dependencia"], ["dependencia.id_dependencia"],
            name="fk_stock_dependencia",
        ),
        sa.ForeignKeyConstraint(
            ["id_item_anexo", "id_producto"],
            ["item_anexo.id_item_anexo", "item_anexo.id_producto"],
            name="fk_stock_item_anexo_producto",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint(
            "id_producto", "id_dependencia", "id_item_anexo",
            name="uq_stock_producto_dependencia_origen",
        ),
        sa.CheckConstraint(
            "cantidad >= 0", name="ck_stock_cantidad_no_negativa"
        ),
    )
    op.create_index(
        "ix_stock_producto_dependencia",
        "stock",
        ["id_producto", "id_dependencia"],
    )
    op.create_index("ix_stock_item_anexo", "stock", ["id_item_anexo"])


def downgrade() -> None:
    op.drop_index("ix_stock_item_anexo", table_name="stock")
    op.drop_index("ix_stock_producto_dependencia", table_name="stock")
    op.drop_table("stock")
    op.drop_constraint(
        "uq_item_anexo_id_producto", "item_anexo", type_="unique"
    )
