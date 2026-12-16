"""merge multiple heads

Revision ID: 6e43ca01658b
Revises: 8f5fbf2bafbb, rrhh_capacitacion_fase2
Create Date: 2026-12-10 13:07:07.001441

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6e43ca01658b'
down_revision: Union[str, None] = ('8f5fbf2bafbb', 'rrhh_capacitacion_fase2')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
