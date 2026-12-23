"""Persistir días trabajados editables en el detalle de nómina.

Revision ID: rrhh_nomina_dias_trabajados
Revises: 20261223_pat
"""
from alembic import op
import sqlalchemy as sa

revision = "rrhh_nomina_dias_trabajados"
down_revision = "20261223_pat"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "nomina_empleados",
        sa.Column("dias_trabajados", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade():
    op.drop_column("nomina_empleados", "dias_trabajados")
