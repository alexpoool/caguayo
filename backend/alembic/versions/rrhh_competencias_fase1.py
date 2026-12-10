"""Fundamentos de Gestión de Competencias RRHH (Fase 1).

Revision ID: rrhh_competencias_fase1
Revises: 3bbc39942fa3, rrhh_turnos_nocturnos
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "rrhh_competencias_fase1"
down_revision: Union[str, Sequence[str], None] = (
    "3bbc39942fa3",
    "rrhh_turnos_nocturnos",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text("INSERT INTO funcionalidad (nombre) SELECT 'rrhh_competencias' WHERE NOT EXISTS (SELECT 1 FROM funcionalidad WHERE nombre = 'rrhh_competencias')"))
    conn.execute(sa.text("""
        INSERT INTO grupo_funcionalidad (id_grupo, id_funcionalidad)
        SELECT g.id_grupo, f.id_funcionalidad FROM grupo g CROSS JOIN funcionalidad f
        WHERE g.nombre = 'ADMINISTRADOR' AND f.nombre = 'rrhh_competencias'
        AND NOT EXISTS (SELECT 1 FROM grupo_funcionalidad gf WHERE gf.id_grupo = g.id_grupo AND gf.id_funcionalidad = f.id_funcionalidad)
    """))
    op.create_table(
        "rrhh_competencias",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("codigo", sa.String(30), nullable=False),
        sa.Column("nombre", sa.String(150), nullable=False),
        sa.Column("descripcion", sa.Text()),
        sa.Column("tipo", sa.String(20), nullable=False, server_default="TECNICA"),
        sa.Column("familia", sa.String(100)),
        sa.Column("responsable", sa.String(150)),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("codigo", name="uq_rrhh_comp_codigo"),
        sa.CheckConstraint("tipo IN ('TECNICA', 'CONDUCTUAL')", name="ck_rrhh_comp_tipo"),
    )
    op.create_index("ix_rrhh_competencias_codigo", "rrhh_competencias", ["codigo"])
    op.create_index("ix_rrhh_competencias_nombre", "rrhh_competencias", ["nombre"])

    op.create_table(
        "rrhh_escalas_competencia",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.String(100), nullable=False, unique=True),
        sa.Column("descripcion", sa.Text()),
        sa.Column("tipo", sa.String(20), nullable=False, server_default="NUMERICA"),
        sa.Column("activa", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("tipo IN ('NUMERICA', 'CUALITATIVA', 'BINARIA')", name="ck_rrhh_escala_tipo"),
    )

    op.create_table(
        "rrhh_niveles_escala",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("escala_id", sa.Integer(), sa.ForeignKey("rrhh_escalas_competencia.id", ondelete="CASCADE"), nullable=False),
        sa.Column("codigo", sa.String(20), nullable=False),
        sa.Column("valor", sa.Numeric(8, 2)),
        sa.Column("etiqueta", sa.String(80), nullable=False),
        sa.Column("descripcion", sa.Text()),
        sa.Column("orden", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("escala_id", "codigo", name="uq_rrhh_nivel_codigo"),
        sa.UniqueConstraint("escala_id", "id", name="uq_rrhh_nivel_escala_id"),
    )
    op.create_index("ix_rrhh_niveles_escala_escala_id", "rrhh_niveles_escala", ["escala_id"])

    op.create_table(
        "rrhh_versiones_perfil_puesto",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("puesto_id", sa.Integer(), sa.ForeignKey("puestos.id_puesto", ondelete="RESTRICT"), nullable=False),
        sa.Column("numero_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("fecha_inicio", sa.Date(), nullable=False),
        sa.Column("fecha_fin", sa.Date()),
        sa.Column("estado", sa.String(20), nullable=False, server_default="BORRADOR"),
        sa.Column("observaciones", sa.Text()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("puesto_id", "numero_version", name="uq_rrhh_perfil_puesto_version"),
        sa.CheckConstraint("fecha_fin IS NULL OR fecha_fin >= fecha_inicio", name="ck_rrhh_perfil_vigencia"),
    )
    op.create_index("ix_rrhh_versiones_perfil_puesto_puesto_id", "rrhh_versiones_perfil_puesto", ["puesto_id"])
    op.create_index("ix_rrhh_versiones_perfil_puesto_estado", "rrhh_versiones_perfil_puesto", ["estado"])

    op.create_table(
        "rrhh_perfil_puesto_competencias",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("version_perfil_id", sa.Integer(), sa.ForeignKey("rrhh_versiones_perfil_puesto.id", ondelete="CASCADE"), nullable=False),
        sa.Column("competencia_id", sa.Integer(), sa.ForeignKey("rrhh_competencias.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("escala_id", sa.Integer(), sa.ForeignKey("rrhh_escalas_competencia.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("nivel_requerido_id", sa.Integer(), nullable=False),
        sa.Column("obligatoria", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("peso", sa.Numeric(5, 2)),
        sa.Column("criticidad", sa.String(20), nullable=False, server_default="MEDIA"),
        sa.ForeignKeyConstraint(["escala_id", "nivel_requerido_id"], ["rrhh_niveles_escala.escala_id", "rrhh_niveles_escala.id"], name="fk_rrhh_perfil_nivel_escala"),
        sa.UniqueConstraint("version_perfil_id", "competencia_id", name="uq_rrhh_perfil_competencia"),
        sa.CheckConstraint("peso IS NULL OR peso BETWEEN 0 AND 100", name="ck_rrhh_perfil_peso"),
    )
    op.create_index("ix_rrhh_perfil_puesto_competencias_version_perfil_id", "rrhh_perfil_puesto_competencias", ["version_perfil_id"])
    op.create_index("ix_rrhh_perfil_puesto_competencias_competencia_id", "rrhh_perfil_puesto_competencias", ["competencia_id"])

    op.create_table(
        "rrhh_competencias_empleado",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("empleado_id", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="CASCADE"), nullable=False),
        sa.Column("competencia_id", sa.Integer(), sa.ForeignKey("rrhh_competencias.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("escala_id", sa.Integer(), sa.ForeignKey("rrhh_escalas_competencia.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("nivel_id", sa.Integer()),
        sa.Column("estado_valoracion", sa.String(30), nullable=False, server_default="NO_EVALUADO"),
        sa.Column("fecha_valoracion", sa.Date()),
        sa.Column("fuente", sa.String(40)),
        sa.Column("responsable_empleado_id", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="SET NULL")),
        sa.Column("observaciones", sa.Text()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["escala_id", "nivel_id"], ["rrhh_niveles_escala.escala_id", "rrhh_niveles_escala.id"], name="fk_rrhh_emp_nivel_escala"),
        sa.CheckConstraint("estado_valoracion IN ('VIGENTE', 'NO_EVALUADO', 'SIN_EVIDENCIA', 'PENDIENTE_VALIDACION')", name="ck_rrhh_emp_estado"),
    )
    op.create_index("ix_rrhh_competencias_empleado_empleado_id", "rrhh_competencias_empleado", ["empleado_id"])
    op.create_index("ix_rrhh_competencias_empleado_competencia_id", "rrhh_competencias_empleado", ["competencia_id"])

    op.create_table(
        "rrhh_evidencias_competencia",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("competencia_empleado_id", sa.Integer(), sa.ForeignKey("rrhh_competencias_empleado.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tipo", sa.String(40), nullable=False),
        sa.Column("referencia_documento", sa.String(500)),
        sa.Column("nombre_archivo", sa.String(255)),
        sa.Column("descripcion", sa.Text()),
        sa.Column("fecha_emision", sa.Date()),
        sa.Column("fecha_vencimiento", sa.Date()),
        sa.Column("validada", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_rrhh_evidencias_competencia_competencia_empleado_id", "rrhh_evidencias_competencia", ["competencia_empleado_id"])

    op.create_table(
        "rrhh_historial_competencias",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("competencia_empleado_id", sa.Integer(), sa.ForeignKey("rrhh_competencias_empleado.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("nivel_anterior_id", sa.Integer(), sa.ForeignKey("rrhh_niveles_escala.id", ondelete="RESTRICT")),
        sa.Column("nivel_nuevo_id", sa.Integer(), sa.ForeignKey("rrhh_niveles_escala.id", ondelete="RESTRICT")),
        sa.Column("estado_anterior", sa.String(30)),
        sa.Column("estado_nuevo", sa.String(30), nullable=False),
        sa.Column("fuente", sa.String(40), nullable=False),
        sa.Column("fecha_cambio", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("responsable_empleado_id", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="SET NULL")),
        sa.Column("observaciones", sa.Text()),
    )
    op.create_index("ix_rrhh_historial_competencias_competencia_empleado_id", "rrhh_historial_competencias", ["competencia_empleado_id"])


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text("DELETE FROM grupo_funcionalidad WHERE id_funcionalidad IN (SELECT id_funcionalidad FROM funcionalidad WHERE nombre = 'rrhh_competencias')"))
    conn.execute(sa.text("DELETE FROM funcionalidad WHERE nombre = 'rrhh_competencias'"))
    op.drop_table("rrhh_historial_competencias")
    op.drop_table("rrhh_evidencias_competencia")
    op.drop_table("rrhh_competencias_empleado")
    op.drop_table("rrhh_perfil_puesto_competencias")
    op.drop_table("rrhh_versiones_perfil_puesto")
    op.drop_table("rrhh_niveles_escala")
    op.drop_table("rrhh_escalas_competencia")
    op.drop_table("rrhh_competencias")
