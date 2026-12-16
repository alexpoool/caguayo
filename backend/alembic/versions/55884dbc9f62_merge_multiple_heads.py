"""merge multiple heads

Revision ID: 55884dbc9f62
Revises: 6e43ca01658b, rrhh_empleados_contratos_fase1
Create Date: 2026-12-11 10:29:18.666985

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '55884dbc9f62'
down_revision: Union[str, None] = ('6e43ca01658b', 'rrhh_empleados_contratos_fase1')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
