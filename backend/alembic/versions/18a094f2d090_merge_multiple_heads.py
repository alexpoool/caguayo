"""merge multiple heads

Revision ID: 18a094f2d090
Revises: 204361a85178, rrhh_acreditaciones_fase1
Create Date: 2026-12-15 10:35:45.915266

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '18a094f2d090'
down_revision: Union[str, None] = ('204361a85178', 'rrhh_acreditaciones_fase1')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
