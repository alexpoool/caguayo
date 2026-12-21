"""Track whether a confirmed movement has been applied to unified stock.

Revision ID: inventario_movimiento_stock_aplicado
Revises: inventario_item_origen_venta_fase2
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "inventario_movimiento_stock_aplicado"
down_revision: Union[str, None] = "inventario_item_origen_venta_fase2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "movimiento",
        sa.Column(
            "stock_aplicado",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    op.drop_column("movimiento", "stock_aplicado")
