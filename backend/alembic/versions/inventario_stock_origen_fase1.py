""""Create stock balances partitioned by dependency and annex origin.

Revision ID: inventario_stock_origen_fase1
Revises: rrhh_perfil_puesto_sin_versiones

The annex is the stock origin. item_anexo is optional and is only used for
commercial annex items; the company's internal annex does not need item rows.
This migration is additive and intentionally does not backfill legacy balances.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "inventario_stock_origen_fase1"
down_revision: Union[str, None] = "rrhh_perfil_puesto_sin_versiones"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Fresh-schema bootstrap creates tables from SQLModel.metadata and may
    # already have this key. Existing databases upgraded through Alembic do not.
    # Reuse it when present; otherwise add the candidate key required by the
    # composite FK from stock.
    bind = op.get_bind()
    existing_constraints = {
        constraint["name"]
        for constraint in sa.inspect(bind).get_unique_constraints("item_anexo")
    }
    if "uq_item_anexo_id_producto_anexo" not in existing_constraints:
        op.create_unique_constraint(
            "uq_item_anexo_id_producto_anexo",
            "item_anexo",
            ["id_item_anexo", "id_producto", "id_anexo"],
        )

    op.create_table(
        "stock",
        sa.Column("id_stock", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_producto", sa.Integer(), nullable=False),
        sa.Column("id_dependencia", sa.Integer(), nullable=False),
        sa.Column("id_anexo", sa.Integer(), nullable=False),
        sa.Column("id_item_anexo", sa.Integer(), nullable=True),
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
            ["id_anexo"], ["anexo.id_anexo"],
            name="fk_stock_anexo",
        ),
        sa.ForeignKeyConstraint(
            ["id_item_anexo", "id_producto", "id_anexo"],
            [
                "item_anexo.id_item_anexo",
                "item_anexo.id_producto",
                "item_anexo.id_anexo",
            ],
            name="fk_stock_item_anexo_producto_anexo",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "cantidad >= 0", name="ck_stock_cantidad_no_negativa"
        ),
    )
    op.create_index(
        "uq_stock_producto_dependencia_anexo_sin_item",
        "stock",
        ["id_producto", "id_dependencia", "id_anexo"],
        unique=True,
        postgresql_where=sa.text("id_item_anexo IS NULL"),
    )
    op.create_index(
        "uq_stock_producto_dependencia_item_anexo",
        "stock",
        ["id_producto", "id_dependencia", "id_item_anexo"],
        unique=True,
        postgresql_where=sa.text("id_item_anexo IS NOT NULL"),
    )
    op.create_index(
        "ix_stock_producto_dependencia",
        "stock",
        ["id_producto", "id_dependencia"],
    )
    op.create_index("ix_stock_anexo", "stock", ["id_anexo"])
    op.create_index("ix_stock_item_anexo", "stock", ["id_item_anexo"])


def downgrade() -> None:
    op.drop_index("ix_stock_item_anexo", table_name="stock")
    op.drop_index("ix_stock_anexo", table_name="stock")
    op.drop_index("ix_stock_producto_dependencia", table_name="stock")
    op.drop_index(
        "uq_stock_producto_dependencia_item_anexo", table_name="stock"
    )
    op.drop_index(
        "uq_stock_producto_dependencia_anexo_sin_item", table_name="stock"
    )
    op.drop_table("stock")
    op.drop_constraint(
        "uq_item_anexo_id_producto_anexo", "item_anexo", type_="unique"
    )
