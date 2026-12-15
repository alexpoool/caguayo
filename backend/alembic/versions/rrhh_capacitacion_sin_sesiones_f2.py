"""Asistencia de capacitación directa por convocatoria, sin sesiones.

Revision ID: rrhh_cap_sin_sesiones_f2
Revises: rrhh_acreditaciones_fase1
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "rrhh_cap_sin_sesiones_f2"
down_revision: Union[str, Sequence[str], None] = "rrhh_acreditaciones_fase1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rrhh_asistencias_convocatoria",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("convocatoria_id", sa.Integer(), sa.ForeignKey("rrhh_convocatorias.id", ondelete="CASCADE"), nullable=False),
        sa.Column("inscripcion_id", sa.Integer(), sa.ForeignKey("rrhh_inscripciones_capacitacion.id", ondelete="CASCADE"), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False, server_default="PRESENTE"),
        sa.Column("observaciones", sa.Text()),
        sa.Column("registrado_por", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="SET NULL")),
        sa.Column("registrado_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("convocatoria_id", "inscripcion_id", name="uq_rrhh_asistencia_convocatoria"),
        sa.CheckConstraint(
            "estado IN ('PRESENTE','AUSENTE','JUSTIFICADO','TARDANZA','NO_APLICA')",
            name="ck_rrhh_asistencia_convocatoria_estado",
        ),
    )
    op.create_index(
        "ix_rrhh_asistencias_convocatoria_convocatoria_id",
        "rrhh_asistencias_convocatoria", ["convocatoria_id"],
    )
    op.create_index(
        "ix_rrhh_asistencias_convocatoria_inscripcion_id",
        "rrhh_asistencias_convocatoria", ["inscripcion_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_rrhh_asistencias_convocatoria_inscripcion_id",
        table_name="rrhh_asistencias_convocatoria",
    )
    op.drop_index(
        "ix_rrhh_asistencias_convocatoria_convocatoria_id",
        table_name="rrhh_asistencias_convocatoria",
    )
    op.drop_table("rrhh_asistencias_convocatoria")
