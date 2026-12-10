"""merge multiple heads

Revision ID: 68c2fe94bc8f
Revises: add_caguayo_monto, dup_moneda_simbolo_20261202
Create Date: 2026-12-03 11:25:23.622787

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '68c2fe94bc8f'
down_revision: Union[str, None] = ('add_caguayo_monto', 'dup_moneda_simbolo_20261202')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
