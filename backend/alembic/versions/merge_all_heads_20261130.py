"""Unifica las tres cabezas activas de Alembic.

Reúne la rama de mensajería, la normalización numérica y el renombre
de proyectos_servicio. No modifica el esquema ni ejecuta operaciones DDL.

Revision ID: merge_all_heads_20261130
Revises: add_mensajeria_outbox, round_business_numeric_2dp, rename_proyectos_servicio
Create Date: 2026-11-30
"""

from typing import Sequence, Union

revision: str = "merge_all_heads_20261130"
down_revision: Union[str, Sequence[str], None] = (
    "add_mensajeria_outbox",
    "round_business_numeric_2dp",
    "rename_proyectos_servicio",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
