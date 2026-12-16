"""merge rrhh turnos nocturnos with existing head

Revision ID: e0283a0ae310
Revises: 3bbc39942fa3, rrhh_turnos_nocturnos
Create Date: 2026-12-10 09:27:42.382447

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e0283a0ae310'
down_revision: Union[str, None] = ('3bbc39942fa3', 'rrhh_turnos_nocturnos')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
