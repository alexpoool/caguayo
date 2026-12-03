"""Add Caguayo commission amount to person liquidations.

Revision ID: add_caguayo_monto
Revises: ensure_liq_fact_cols
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "add_caguayo_monto"
down_revision: Union[str, Sequence[str], None] = "ensure_liq_fact_cols"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    columns = {
        column["name"]
        for column in sa.inspect(op.get_bind()).get_columns("persona_liquidacion")
    }
    if "caguayo_monto" not in columns:
        op.add_column(
            "persona_liquidacion",
            sa.Column(
                "caguayo_monto",
                sa.Numeric(precision=38, scale=2),
                nullable=False,
                server_default=sa.text("0.00"),
            ),
        )


def downgrade() -> None:
    columns = {
        column["name"]
        for column in sa.inspect(op.get_bind()).get_columns("persona_liquidacion")
    }
    if "caguayo_monto" in columns:
        op.drop_column("persona_liquidacion", "caguayo_monto")
