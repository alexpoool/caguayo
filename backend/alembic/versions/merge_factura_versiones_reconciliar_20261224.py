"""Une el versionado de facturas con la reconciliación de migraciones.

Revision ID: merge_factura_versiones_reconciliar_20261224
Revises: factura_versiones_20261224, reconciliar_heads_dev_pre_2026
Create Date: 2026-12-24
"""
from typing import Sequence, Union

revision: str = "merge_factura_versiones_reconciliar_20261224"
down_revision: Union[str, Sequence[str], None] = (
    "factura_versiones_20261224",
    "reconciliar_heads_dev_pre_2026",
)
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Revisión de unión: ambas ramas ya aplican sus cambios propios."""
    pass


def downgrade() -> None:
    """Al revertir, Alembic vuelve a las dos cabezas anteriores."""
    pass
