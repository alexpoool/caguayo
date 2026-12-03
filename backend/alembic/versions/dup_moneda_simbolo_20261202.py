"""Permite que varias monedas compartan el mismo símbolo.

Revision ID: dup_moneda_simbolo_20261202
Revises: merge_all_heads_20261130
Create Date: 2026-12-02
"""

from typing import Sequence, Union

from alembic import op

revision: str = "dup_moneda_simbolo_20261202"
down_revision: Union[str, Sequence[str], None] = "merge_all_heads_20261130"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("moneda_simbolo_key", "moneda", type_="unique")


def downgrade() -> None:
    op.create_unique_constraint("moneda_simbolo_key", "moneda", ["simbolo"])
