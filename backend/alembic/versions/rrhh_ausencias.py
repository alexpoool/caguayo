"""Catálogos y registro de ausencias de RRHH.

Revision ID: rrhh_ausencias
Revises: rrhh_stock_salarios
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "rrhh_ausencias"
down_revision: Union[str, None] = "rrhh_stock_salarios"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "rrhh_tipo_ausencia",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("nombre", sa.String(100), nullable=False, unique=True),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_index("ix_rrhh_tipo_ausencia_nombre", "rrhh_tipo_ausencia", ["nombre"])

    op.create_table(
        "rrhh_ausencias",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_tipo_ausencia", sa.Integer(), sa.ForeignKey("rrhh_tipo_ausencia.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("nombre", sa.String(120), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("porciento_a_descontar_default", sa.Numeric(5, 2), nullable=False, server_default="100.00"),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.CheckConstraint("porciento_a_descontar_default BETWEEN 0 AND 100", name="chk_rrhh_ausencias_porcentaje"),
        sa.UniqueConstraint("id_tipo_ausencia", "nombre", name="uq_rrhh_ausencia_tipo_nombre"),
    )
    op.create_index("ix_rrhh_ausencias_nombre", "rrhh_ausencias", ["nombre"])
    op.create_index("ix_rrhh_ausencias_id_tipo_ausencia", "rrhh_ausencias", ["id_tipo_ausencia"])

    op.create_table(
        "rrhh_ausencia_empleados",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_empleado", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("id_ausencia", sa.Integer(), sa.ForeignKey("rrhh_ausencias.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("fecha_inicio", sa.Date(), nullable=False),
        sa.Column("fecha_fin", sa.Date(), nullable=False),
        sa.Column("porciento_a_descontar", sa.Numeric(5, 2), nullable=False),
        sa.Column("justificacion", sa.Text(), nullable=True),
        sa.Column("observaciones", sa.Text(), nullable=True),
        sa.Column("estado", sa.String(20), nullable=False, server_default="pendiente"),
        sa.Column("fecha_registro", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("registrado_por", sa.Integer(), nullable=True),
        sa.Column("aprobado_por", sa.Integer(), nullable=True),
        sa.Column("fecha_aprobacion", sa.DateTime(), nullable=True),
        sa.CheckConstraint("fecha_fin >= fecha_inicio", name="chk_rrhh_ausencia_fechas"),
        sa.CheckConstraint("porciento_a_descontar BETWEEN 0 AND 100", name="chk_rrhh_ausencia_empleado_porcentaje"),
        sa.CheckConstraint("estado IN ('pendiente','aprobada','rechazada','anulada')", name="chk_rrhh_ausencia_estado"),
    )
    op.create_index("ix_rrhh_ausencia_empleados_id_empleado", "rrhh_ausencia_empleados", ["id_empleado"])
    op.create_index("ix_rrhh_ausencia_empleados_id_ausencia", "rrhh_ausencia_empleados", ["id_ausencia"])
    op.create_index("ix_rrhh_ausencia_empleados_estado", "rrhh_ausencia_empleados", ["estado"])

    op.create_table(
        "rrhh_ausencia_nomina_empleado",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_ausencia_empleado", sa.Integer(), sa.ForeignKey("rrhh_ausencia_empleados.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("id_nomina", sa.Integer(), sa.ForeignKey("nomina.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("id_empleado", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("dias_afectados", sa.Numeric(8, 2), nullable=False, server_default="0"),
        sa.Column("horas_afectadas", sa.Numeric(8, 2), nullable=False, server_default="0"),
        sa.Column("porciento_a_descontar", sa.Numeric(5, 2), nullable=False),
        sa.Column("importe_descontado", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("estado", sa.String(20), nullable=False, server_default="pendiente"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.CheckConstraint("dias_afectados >= 0", name="chk_rrhh_ausencia_dias"),
        sa.CheckConstraint("horas_afectadas >= 0", name="chk_rrhh_ausencia_horas"),
        sa.CheckConstraint("porciento_a_descontar BETWEEN 0 AND 100", name="chk_rrhh_ausencia_nomina_porcentaje"),
        sa.CheckConstraint("importe_descontado >= 0", name="chk_rrhh_ausencia_importe"),
        sa.CheckConstraint("estado IN ('pendiente','aplicado','revertido')", name="chk_rrhh_ausencia_nomina_estado"),
        sa.UniqueConstraint("id_ausencia_empleado", "id_nomina", name="uq_rrhh_ausencia_nomina"),
    )


def downgrade() -> None:
    op.drop_table("rrhh_ausencia_nomina_empleado")
    op.drop_index("ix_rrhh_ausencia_empleados_estado", table_name="rrhh_ausencia_empleados")
    op.drop_index("ix_rrhh_ausencia_empleados_id_ausencia", table_name="rrhh_ausencia_empleados")
    op.drop_index("ix_rrhh_ausencia_empleados_id_empleado", table_name="rrhh_ausencia_empleados")
    op.drop_table("rrhh_ausencia_empleados")
    op.drop_index("ix_rrhh_ausencias_id_tipo_ausencia", table_name="rrhh_ausencias")
    op.drop_index("ix_rrhh_ausencias_nombre", table_name="rrhh_ausencias")
    op.drop_table("rrhh_ausencias")
    op.drop_index("ix_rrhh_tipo_ausencia_nombre", table_name="rrhh_tipo_ausencia")
    op.drop_table("rrhh_tipo_ausencia")
