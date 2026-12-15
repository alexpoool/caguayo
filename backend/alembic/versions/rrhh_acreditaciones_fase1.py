"""Expediente general de acreditaciones del empleado.

Revision ID: rrhh_acreditaciones_fase1
Revises: rrhh_merge_cap_pago_20261211
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "rrhh_acreditaciones_fase1"
down_revision: Union[str, Sequence[str], None] = "rrhh_merge_cap_pago_20261211"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rrhh_tipos_acreditacion",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("codigo", sa.String(30), nullable=False, unique=True),
        sa.Column("nombre", sa.String(120), nullable=False, unique=True),
        sa.Column("descripcion", sa.Text()),
        sa.Column("requiere_vencimiento", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_rrhh_tipos_acreditacion_codigo", "rrhh_tipos_acreditacion", ["codigo"])
    op.create_table(
        "rrhh_acreditaciones_empleado",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("empleado_id", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tipo_id", sa.Integer(), sa.ForeignKey("rrhh_tipos_acreditacion.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("nombre", sa.String(180), nullable=False),
        sa.Column("institucion", sa.String(180)),
        sa.Column("numero", sa.String(100)),
        sa.Column("fecha_emision", sa.Date(), nullable=False),
        sa.Column("fecha_vencimiento", sa.Date()),
        sa.Column("origen", sa.String(10), nullable=False, server_default="EXTERNA"),
        sa.Column("estado_validacion", sa.String(12), nullable=False, server_default="PENDIENTE"),
        sa.Column("archivo_referencia", sa.String(500)),
        sa.Column("observaciones", sa.Text()),
        sa.Column("curso_id", sa.Integer(), sa.ForeignKey("rrhh_cursos.id", ondelete="SET NULL")),
        sa.Column("legacy_certificacion_id", sa.Integer()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("legacy_certificacion_id", name="uq_rrhh_acred_legacy"),
        sa.CheckConstraint("origen IN ('INTERNA','EXTERNA')", name="ck_rrhh_acred_origen"),
        sa.CheckConstraint("estado_validacion IN ('PENDIENTE','VALIDADA','RECHAZADA')", name="ck_rrhh_acred_validacion"),
        sa.CheckConstraint("fecha_vencimiento IS NULL OR fecha_vencimiento >= fecha_emision", name="ck_rrhh_acred_vigencia"),
    )
    op.create_index("ix_rrhh_acreditaciones_empleado_empleado_id", "rrhh_acreditaciones_empleado", ["empleado_id"])
    op.create_index("ix_rrhh_acreditaciones_empleado_tipo_id", "rrhh_acreditaciones_empleado", ["tipo_id"])
    op.create_index("ix_rrhh_acreditaciones_empleado_legacy_certificacion_id", "rrhh_acreditaciones_empleado", ["legacy_certificacion_id"])
    conn = op.get_bind()
    conn.execute(sa.text("INSERT INTO rrhh_tipos_acreditacion (codigo,nombre,requiere_vencimiento) VALUES ('TITULO','Título académico',false),('CERTIFICACION','Certificación profesional',false),('DIPLOMA','Diploma',false),('CURSO','Certificado de curso',false),('LICENCIA','Licencia o habilitación',true),('OTRA','Otra acreditación',false)"))
    conn.execute(sa.text("""
        INSERT INTO rrhh_acreditaciones_empleado
        (empleado_id,tipo_id,nombre,institucion,numero,fecha_emision,fecha_vencimiento,
         origen,estado_validacion,archivo_referencia,observaciones,curso_id,legacy_certificacion_id)
        SELECT c.empleado_id,t.id,'Certificado de capacitación',c.emisor,c.codigo_certificado,
               c.fecha_emision,c.fecha_vencimiento,'INTERNA',
               CASE WHEN c.validada THEN 'VALIDADA' ELSE 'PENDIENTE' END,
               c.referencia_documento,c.observaciones,cv.curso_id,c.id
        FROM rrhh_certificaciones_empleado c
        LEFT JOIN rrhh_inscripciones_capacitacion i ON i.id=c.inscripcion_id
        LEFT JOIN rrhh_convocatorias cv ON cv.id=i.convocatoria_id
        CROSS JOIN rrhh_tipos_acreditacion t
        WHERE t.codigo='CURSO'
          AND NOT EXISTS (SELECT 1 FROM rrhh_acreditaciones_empleado a
                          WHERE a.legacy_certificacion_id=c.id)
    """))
    conn.execute(sa.text("""
        INSERT INTO funcionalidad (nombre)
        SELECT 'rrhh_acreditaciones' WHERE NOT EXISTS
        (SELECT 1 FROM funcionalidad WHERE nombre='rrhh_acreditaciones')
    """))
    conn.execute(sa.text("""
        INSERT INTO grupo_funcionalidad (id_grupo,id_funcionalidad)
        SELECT g.id_grupo,f.id_funcionalidad FROM grupo g CROSS JOIN funcionalidad f
        WHERE g.nombre='ADMINISTRADOR' AND f.nombre='rrhh_acreditaciones'
        AND NOT EXISTS (SELECT 1 FROM grupo_funcionalidad gf
          WHERE gf.id_grupo=g.id_grupo AND gf.id_funcionalidad=f.id_funcionalidad)
    """))


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text("""
        DELETE FROM grupo_funcionalidad WHERE id_funcionalidad IN
        (SELECT id_funcionalidad FROM funcionalidad WHERE nombre='rrhh_acreditaciones')
    """))
    conn.execute(sa.text("DELETE FROM funcionalidad WHERE nombre='rrhh_acreditaciones'"))
    op.drop_table("rrhh_acreditaciones_empleado")
    op.drop_index("ix_rrhh_tipos_acreditacion_codigo", table_name="rrhh_tipos_acreditacion")
    op.drop_table("rrhh_tipos_acreditacion")
