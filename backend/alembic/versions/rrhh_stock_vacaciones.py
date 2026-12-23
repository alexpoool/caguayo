"""Crear el stock histórico de vacaciones acumuladas por nómina.

Revision ID: rrhh_stock_vacaciones
Revises: rrhh_nomina_dias_backfill, 68c2fe94bc8f
"""
from alembic import op
import sqlalchemy as sa


revision = "rrhh_stock_vacaciones"
down_revision = ("rrhh_nomina_dias_backfill", "68c2fe94bc8f")
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "stock_vacaciones",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "id_empleado",
            sa.Integer(),
            sa.ForeignKey("empleados.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "id_nomina",
            sa.Integer(),
            sa.ForeignKey("nomina.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("dias", sa.Integer(), nullable=False),
        sa.Column("valor", sa.Numeric(12, 4), nullable=False, server_default="0"),
        sa.CheckConstraint("dias >= 0", name="chk_stock_vacaciones_dias"),
        sa.CheckConstraint("valor >= 0", name="chk_stock_vacaciones_valor"),
        sa.UniqueConstraint(
            "id_empleado",
            "id_nomina",
            name="uq_stock_vacaciones_empleado_nomina",
        ),
    )


def downgrade() -> None:
    op.drop_table("stock_vacaciones")
