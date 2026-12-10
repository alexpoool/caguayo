"""merge tipo cuenta catalog with existing heads

Revision ID: bc6ea6c190fd
Revises: 68c2fe94bc8f, add_tipo_cuenta_catalog
Create Date: 2026-12-04 15:56:15.994439

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'bc6ea6c190fd'
down_revision: Union[str, None] = ('68c2fe94bc8f', 'add_tipo_cuenta_catalog')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
