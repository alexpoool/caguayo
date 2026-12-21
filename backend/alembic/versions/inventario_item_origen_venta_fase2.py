"""Persist the selected commercial annex item on invoice and cash-sale lines.

Revision ID: inventario_item_origen_venta_fase2
Revises: inventario_origen_lineas_fase2
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "inventario_item_origen_venta_fase2"
down_revision: Union[str, None] = "inventario_origen_lineas_fase2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "item_factura",
        sa.Column("id_item_anexo", sa.Integer(), nullable=True),
    )
    op.add_column(
        "item_venta_efectivo",
        sa.Column("id_item_anexo", sa.Integer(), nullable=True),
    )
    op.create_index(
        "ix_item_factura_item_anexo", "item_factura", ["id_item_anexo"]
    )
    op.create_index(
        "ix_item_venta_efectivo_item_anexo",
        "item_venta_efectivo",
        ["id_item_anexo"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_item_venta_efectivo_item_anexo", table_name="item_venta_efectivo"
    )
    op.drop_index("ix_item_factura_item_anexo", table_name="item_factura")
    op.drop_column("item_venta_efectivo", "id_item_anexo")
    op.drop_column("item_factura", "id_item_anexo")
