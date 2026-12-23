"""Reconcilia las cabezas de dev y pre-contabilidad en una sola línea.

Revision ID: reconciliar_heads_dev_pre_2026
Revises: estado_cuenta_movimientos_cliente_v1, inventario_stock_origen_fase1
Create Date: 2026-12-22
"""

from typing import Sequence, Union


revision: str = "reconciliar_heads_dev_pre_2026"
down_revision: Union[str, Sequence[str], None] = (
    "estado_cuenta_movimientos_cliente_v1",
    "inventario_stock_origen_fase1",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Ambas ramas son aditivas y compatibles; la revisión solo une el grafo."""
    pass


def downgrade() -> None:
    """Al revertir la reconciliación se vuelve a las dos cabezas previas."""
    pass
