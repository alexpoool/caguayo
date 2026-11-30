"""Unifica las cabezas de Alembic en una sola

Unifica las tres cabezas efectivas del ERP. Las restantes revisiones de la
lista original ya son antecesoras de estas cabezas y no deben figurar
como padres directos. Esta revisión no modifica el esquema.

Revision ID: merge_heads_mensajeria
Revises: renumerar_codigos_etl, rename_comision_gestion, add_liquidacion_referencias
Create Date: 2026-11-28
"""

from typing import Sequence, Union

revision: str = "merge_heads_mensajeria"
down_revision: Union[str, Sequence[str], None] = (
    "renumerar_codigos_etl",
    "rename_comision_gestion",
    "add_liquidacion_referencias",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
