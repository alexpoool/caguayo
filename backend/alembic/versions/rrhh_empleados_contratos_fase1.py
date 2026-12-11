"""Separa el expediente de empleado del historial de contratos.

Revision ID: rrhh_empleados_contratos_fase1
Revises: rrhh_capacitacion_fase2
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "rrhh_empleados_contratos_fase1"
down_revision: Union[str, Sequence[str], None] = "rrhh_capacitacion_fase2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rrhh_contratos",
        sa.Column("id_contrato", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("empleado_id", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("tipo_contrato_id", sa.Integer(), sa.ForeignKey("tipos_contrato.id_tipo_contrato", ondelete="SET NULL")),
        sa.Column("puesto_id", sa.Integer(), sa.ForeignKey("puestos.id_puesto", ondelete="SET NULL")),
        sa.Column("puesto_descripcion", sa.String(), nullable=True),
        sa.Column("departamento_id", sa.Integer(), sa.ForeignKey("departamentos.id_departamento", ondelete="SET NULL")),
        sa.Column("supervisor", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="SET NULL")),
        sa.Column("fecha_inicio", sa.Date(), nullable=False),
        sa.Column("fecha_fin", sa.Date(), nullable=True),
        sa.Column("salario", sa.Numeric(12, 2), nullable=True),
        sa.Column("estado", sa.String(20), nullable=False, server_default="activo"),
        sa.Column("tipo_asistencia", sa.String(20), nullable=False, server_default="NO_LIBRE"),
        sa.Column("horas_a_trabajar", sa.Numeric(10, 2), nullable=True),
        sa.Column("dias_a_trabajar", sa.Numeric(10, 2), nullable=True),
        sa.Column("horario_inicio", sa.Time(), nullable=True),
        sa.Column("horario_final", sa.Time(), nullable=True),
        sa.Column("observaciones", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("salario IS NULL OR salario >= 0", name="chk_rrhh_contratos_salario"),
        sa.CheckConstraint("fecha_fin IS NULL OR fecha_fin >= fecha_inicio", name="chk_rrhh_contratos_fechas"),
        sa.CheckConstraint("estado IN ('activo','suspendido','finalizado','cancelado')", name="chk_rrhh_contratos_estado"),
        sa.CheckConstraint("tipo_asistencia IN ('LIBRE','NO_LIBRE')", name="chk_rrhh_contratos_asistencia"),
    )
    op.create_index("ix_rrhh_contratos_empleado_id", "rrhh_contratos", ["empleado_id"])
    op.create_index("ix_rrhh_contratos_fecha_inicio", "rrhh_contratos", ["fecha_inicio"])
    op.create_index("ix_rrhh_contratos_estado", "rrhh_contratos", ["estado"])
    op.create_index(
        "uq_rrhh_contratos_unico_vigente", "rrhh_contratos", ["empleado_id"],
        unique=True, postgresql_where=sa.text("estado IN ('activo','suspendido')"),
        sqlite_where=sa.text("estado IN ('activo','suspendido')"),
    )

    # Backfill conservador: los campos laborales actuales se trasladan tal cual.
    # Vacaciones es una solicitud, no un estado de contrato.
    op.execute("""
        INSERT INTO rrhh_contratos (
            empleado_id, tipo_contrato_id, puesto_id, puesto_descripcion,
            departamento_id, supervisor, fecha_inicio, salario, estado,
            tipo_asistencia, horas_a_trabajar, dias_a_trabajar,
            horario_inicio, horario_final
        )
        SELECT
            e.id, e.tipo_contrato_id, e.puesto_id, e.puesto_descripcion,
            e.departamento_id, e.supervisor, e.fecha_contratacion, e.salario,
            CASE e.estado
                WHEN 'suspendido' THEN 'suspendido'
                WHEN 'terminado' THEN 'finalizado'
                ELSE 'activo'
            END,
            e.tipo_asistencia, e.horas_a_trabajar, e.dias_a_trabajar,
            e.horario_inicio, e.horario_final
        FROM empleados e
        WHERE NOT EXISTS (
            SELECT 1 FROM rrhh_contratos c WHERE c.empleado_id = e.id
        )
    """)


def downgrade() -> None:
    # La estructura anterior solo admite una asignación laboral por empleado.
    # Restauramos la más reciente antes de eliminar el historial nuevo.
    op.execute(sa.text("""
        WITH contratos_recientes AS (
            SELECT *, ROW_NUMBER() OVER (
                PARTITION BY empleado_id
                ORDER BY fecha_inicio DESC, id_contrato DESC
            ) AS orden
            FROM rrhh_contratos
        )
        UPDATE empleados AS e SET
            puesto_id = c.puesto_id,
            puesto_descripcion = c.puesto_descripcion,
            departamento_id = c.departamento_id,
            tipo_contrato_id = c.tipo_contrato_id,
            supervisor = c.supervisor,
            fecha_contratacion = c.fecha_inicio,
            salario = c.salario,
            tipo_asistencia = c.tipo_asistencia,
            horas_a_trabajar = c.horas_a_trabajar,
            dias_a_trabajar = c.dias_a_trabajar,
            horario_inicio = c.horario_inicio,
            horario_final = c.horario_final,
            estado = CASE c.estado
                WHEN 'activo' THEN 'activo'
                WHEN 'suspendido' THEN 'suspendido'
                ELSE 'terminado'
            END
        FROM contratos_recientes AS c
        WHERE c.orden = 1 AND c.empleado_id = e.id
    """))
    op.drop_index("uq_rrhh_contratos_unico_vigente", table_name="rrhh_contratos")
    op.drop_index("ix_rrhh_contratos_estado", table_name="rrhh_contratos")
    op.drop_index("ix_rrhh_contratos_fecha_inicio", table_name="rrhh_contratos")
    op.drop_index("ix_rrhh_contratos_empleado_id", table_name="rrhh_contratos")
    op.drop_table("rrhh_contratos")
