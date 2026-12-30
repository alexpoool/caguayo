"""Trazabilidad de solicitudes aprobadas en nóminas de vacaciones.

Revision ID: rrhh_nom_vac_sol
Revises: rrhh_nomina_vacaciones
"""
from alembic import op
import sqlalchemy as sa

revision = "rrhh_nom_vac_sol"
down_revision = "rrhh_nomina_vacaciones"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "nomina_vacaciones_solicitudes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "id_nomina_vacaciones_empleado",
            sa.Integer(),
            sa.ForeignKey("nomina_vacaciones_empleados.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "solicitud_id",
            sa.Integer(),
            sa.ForeignKey("solicitudes.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("dias_laborables", sa.Integer(), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False, server_default="asignada"),
        sa.Column(
            "created_at", sa.DateTime(), nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.UniqueConstraint(
            "id_nomina_vacaciones_empleado", "solicitud_id",
            name="uq_nom_vac_detalle_solicitud",
        ),
        sa.CheckConstraint("dias_laborables > 0", name="chk_nom_vac_sol_dias"),
        sa.CheckConstraint(
            "estado IN ('asignada','reservada','consumida','liberada')",
            name="chk_nom_vac_sol_estado",
        ),
    )
    op.create_index(
        "uq_nom_vac_solicitud_activa",
        "nomina_vacaciones_solicitudes",
        ["solicitud_id"],
        unique=True,
        postgresql_where=sa.text("estado <> 'liberada'"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_nom_vac_solicitud_activa",
        table_name="nomina_vacaciones_solicitudes",
    )
    op.drop_table("nomina_vacaciones_solicitudes")
