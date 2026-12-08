"""merge_codigo_tarea_etapa

Revision ID: 3bbc39942fa3
Revises: add_codigo_tarea_etapa_20261207, bc6ea6c190fd
Create Date: 2026-12-08 10:00:46.591886

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3bbc39942fa3'
down_revision: Union[str, None] = ('add_codigo_tarea_etapa_20261207', 'bc6ea6c190fd')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
