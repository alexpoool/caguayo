"""merge multiple heads

Revision ID: a0903f7c546a
Revises: 18a094f2d090, rrhh_cap_sin_sesiones_f2
Create Date: 2026-12-15 10:50:52.548431

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a0903f7c546a'
down_revision: Union[str, None] = ('18a094f2d090', 'rrhh_cap_sin_sesiones_f2')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
