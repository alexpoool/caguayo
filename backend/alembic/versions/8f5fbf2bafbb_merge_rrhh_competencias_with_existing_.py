"""merge rrhh competencias with existing head

Revision ID: 8f5fbf2bafbb
Revises: e0283a0ae310, rrhh_competencias_fase1
Create Date: 2026-12-10 11:05:36.833461

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8f5fbf2bafbb'
down_revision: Union[str, None] = ('e0283a0ae310', 'rrhh_competencias_fase1')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
