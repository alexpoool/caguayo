"""Add foreign keys for commercial source references on inventory document lines.

Revision ID: inventario_origen_fk_fase2
Revises: inventario_movimiento_stock_aplicado
"""
from typing import Sequence, Union

from alembic import op


revision: str = "inventario_origen_fk_fase2"
down_revision: Union[str, None] = "inventario_movimiento_stock_aplicado"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    for table in (
        "detalle_compras",
        "detalle_ventas",
        "item_factura",
        "item_venta_efectivo",
    ):
        op.create_foreign_key(
            f"fk_{table}_item_anexo",
            table,
            "item_anexo",
            ["id_item_anexo"],
            ["id_item_anexo"],
            ondelete="RESTRICT",
        )


def downgrade() -> None:
    for table in (
        "item_venta_efectivo",
        "item_factura",
        "detalle_ventas",
        "detalle_compras",
    ):
        op.drop_constraint(
            f"fk_{table}_item_anexo",
            table,
            type_="foreignkey",
        )
