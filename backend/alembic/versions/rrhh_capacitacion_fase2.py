"""Gestión de Capacitación RRHH (Fase 2).

Revision ID: rrhh_capacitacion_fase2
Revises: rrhh_competencias_fase1
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "rrhh_capacitacion_fase2"
down_revision: Union[str, Sequence[str], None] = "rrhh_competencias_fase1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("rrhh_cursos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("codigo", sa.String(30), nullable=False),
        sa.Column("nombre", sa.String(180), nullable=False),
        sa.Column("descripcion", sa.Text()),
        sa.Column("objetivos", sa.Text()),
        sa.Column("modalidad", sa.String(20), nullable=False, server_default="PRESENCIAL"),
        sa.Column("duracion_horas", sa.Numeric(8, 2), nullable=False),
        sa.Column("requisitos", sa.Text()),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("codigo", name="uq_rrhh_curso_codigo"),
        sa.CheckConstraint("modalidad IN ('PRESENCIAL','DISTANCIA','MIXTA')", name="ck_rrhh_curso_modalidad"),
        sa.CheckConstraint("duracion_horas > 0", name="ck_rrhh_curso_duracion"))
    op.create_index("ix_rrhh_cursos_codigo", "rrhh_cursos", ["codigo"])
    op.create_index("ix_rrhh_cursos_nombre", "rrhh_cursos", ["nombre"])

    op.create_table("rrhh_cursos_competencias",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("curso_id", sa.Integer(), sa.ForeignKey("rrhh_cursos.id", ondelete="CASCADE"), nullable=False),
        sa.Column("competencia_id", sa.Integer(), sa.ForeignKey("rrhh_competencias.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("escala_id", sa.Integer(), sa.ForeignKey("rrhh_escalas_competencia.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("nivel_objetivo_id", sa.Integer(), sa.ForeignKey("rrhh_niveles_escala.id", ondelete="RESTRICT"), nullable=False),
        sa.UniqueConstraint("curso_id", "competencia_id", name="uq_rrhh_curso_competencia"))

    op.create_table("rrhh_instructores",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tipo", sa.String(10), nullable=False),
        sa.Column("empleado_id", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="RESTRICT")),
        sa.Column("proveedor_id", sa.Integer(), sa.ForeignKey("clientes.id_cliente", ondelete="SET NULL")),
        sa.Column("nombre", sa.String(160), nullable=False),
        sa.Column("email", sa.String(120)),
        sa.Column("telefono", sa.String(30)),
        sa.Column("especialidad", sa.String(180)),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.CheckConstraint("(tipo = 'INTERNO' AND empleado_id IS NOT NULL) OR (tipo = 'EXTERNO' AND empleado_id IS NULL)", name="ck_rrhh_instructor_tipo"))

    op.create_table("rrhh_convocatorias",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("codigo", sa.String(35), nullable=False),
        sa.Column("curso_id", sa.Integer(), sa.ForeignKey("rrhh_cursos.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("nombre", sa.String(180), nullable=False),
        sa.Column("modalidad", sa.String(20), nullable=False),
        sa.Column("fecha_inicio", sa.Date(), nullable=False),
        sa.Column("fecha_fin", sa.Date(), nullable=False),
        sa.Column("cupo", sa.Integer()),
        sa.Column("lugar", sa.String(240)),
        sa.Column("enlace", sa.String(500)),
        sa.Column("estado", sa.String(30), nullable=False, server_default="BORRADOR"),
        sa.Column("costo_previsto", sa.Numeric(14, 2)),
        sa.Column("moneda_id", sa.Integer(), sa.ForeignKey("moneda.id_moneda", ondelete="RESTRICT")),
        sa.Column("responsable_empleado_id", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="SET NULL")),
        sa.Column("observaciones", sa.Text()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("codigo", name="uq_rrhh_convocatoria_codigo"),
        sa.CheckConstraint("estado IN ('BORRADOR','PENDIENTE_APROBACION','APROBADA','ABIERTA','EN_CURSO','FINALIZADA','CANCELADA')", name="ck_rrhh_convocatoria_estado"),
        sa.CheckConstraint("fecha_fin >= fecha_inicio", name="ck_rrhh_convocatoria_fechas"),
        sa.CheckConstraint("cupo IS NULL OR cupo > 0", name="ck_rrhh_convocatoria_cupo"),
        sa.CheckConstraint("costo_previsto IS NULL OR costo_previsto >= 0", name="ck_rrhh_convocatoria_costo"))
    op.create_index("ix_rrhh_convocatorias_codigo", "rrhh_convocatorias", ["codigo"])
    op.create_index("ix_rrhh_convocatorias_curso_id", "rrhh_convocatorias", ["curso_id"])
    op.create_index("ix_rrhh_convocatorias_estado", "rrhh_convocatorias", ["estado"])

    op.create_table("rrhh_convocatorias_instructores",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("convocatoria_id", sa.Integer(), sa.ForeignKey("rrhh_convocatorias.id", ondelete="CASCADE"), nullable=False),
        sa.Column("instructor_id", sa.Integer(), sa.ForeignKey("rrhh_instructores.id", ondelete="RESTRICT"), nullable=False),
        sa.UniqueConstraint("convocatoria_id", "instructor_id", name="uq_rrhh_conv_instructor"))

    op.create_table("rrhh_sesiones_capacitacion",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("convocatoria_id", sa.Integer(), sa.ForeignKey("rrhh_convocatorias.id", ondelete="CASCADE"), nullable=False),
        sa.Column("titulo", sa.String(180), nullable=False),
        sa.Column("inicio", sa.DateTime(), nullable=False),
        sa.Column("fin", sa.DateTime(), nullable=False),
        sa.Column("lugar", sa.String(240)),
        sa.Column("enlace", sa.String(500)),
        sa.Column("observaciones", sa.Text()),
        sa.CheckConstraint("fin > inicio", name="ck_rrhh_sesion_horario"))

    op.create_table("rrhh_inscripciones_capacitacion",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("convocatoria_id", sa.Integer(), sa.ForeignKey("rrhh_convocatorias.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("empleado_id", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("origen", sa.String(20), nullable=False, server_default="SOLICITUD"),
        sa.Column("justificacion", sa.Text()),
        sa.Column("estado", sa.String(30), nullable=False, server_default="PENDIENTE_APROBACION"),
        sa.Column("solicitante_empleado_id", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="SET NULL")),
        sa.Column("aprobador_empleado_id", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="SET NULL")),
        sa.Column("fecha_solicitud", sa.Date(), nullable=False, server_default=sa.func.current_date()),
        sa.Column("fecha_decision", sa.Date()),
        sa.UniqueConstraint("convocatoria_id", "empleado_id", name="uq_rrhh_inscripcion_empleado"),
        sa.CheckConstraint("origen IN ('BRECHA','PDI','SOLICITUD','PLAN_ANUAL','ASIGNACION')", name="ck_rrhh_inscripcion_origen"),
        sa.CheckConstraint("estado IN ('PROPUESTA','PENDIENTE_APROBACION','APROBADA','RECHAZADA','CONFIRMADA','RETIRADA','COMPLETADA')", name="ck_rrhh_inscripcion_estado"))
    op.create_index("ix_rrhh_inscripciones_capacitacion_convocatoria_id", "rrhh_inscripciones_capacitacion", ["convocatoria_id"])
    op.create_index("ix_rrhh_inscripciones_capacitacion_empleado_id", "rrhh_inscripciones_capacitacion", ["empleado_id"])
    op.create_index("ix_rrhh_inscripciones_capacitacion_estado", "rrhh_inscripciones_capacitacion", ["estado"])

    op.create_table("rrhh_asistencias_capacitacion",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("sesion_id", sa.Integer(), sa.ForeignKey("rrhh_sesiones_capacitacion.id", ondelete="CASCADE"), nullable=False),
        sa.Column("inscripcion_id", sa.Integer(), sa.ForeignKey("rrhh_inscripciones_capacitacion.id", ondelete="CASCADE"), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False, server_default="PRESENTE"),
        sa.Column("observaciones", sa.Text()),
        sa.Column("registrado_por", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="SET NULL")),
        sa.Column("registrado_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("sesion_id", "inscripcion_id", name="uq_rrhh_asistencia_sesion_inscripcion"),
        sa.CheckConstraint("estado IN ('PRESENTE','AUSENTE','JUSTIFICADO','TARDANZA')", name="ck_rrhh_asistencia_cap_estado"))

    op.create_table("rrhh_resultados_capacitacion",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("inscripcion_id", sa.Integer(), sa.ForeignKey("rrhh_inscripciones_capacitacion.id", ondelete="CASCADE"), nullable=False),
        sa.Column("resultado", sa.String(20), nullable=False, server_default="PENDIENTE"),
        sa.Column("metodo_evaluacion", sa.String(100)),
        sa.Column("puntuacion", sa.Numeric(8, 2)),
        sa.Column("escala_puntuacion", sa.String(80)),
        sa.Column("observaciones", sa.Text()),
        sa.Column("evaluador_empleado_id", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="SET NULL")),
        sa.Column("fecha_evaluacion", sa.Date()),
        sa.UniqueConstraint("inscripcion_id", name="uq_rrhh_resultado_inscripcion"),
        sa.CheckConstraint("resultado IN ('PENDIENTE','APROBADO','DESAPROBADO','NO_EVALUADO')", name="ck_rrhh_resultado_estado"))

    op.create_table("rrhh_certificaciones_empleado",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("empleado_id", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("inscripcion_id", sa.Integer(), sa.ForeignKey("rrhh_inscripciones_capacitacion.id", ondelete="SET NULL")),
        sa.Column("codigo_certificado", sa.String(80), nullable=False),
        sa.Column("emisor", sa.String(180), nullable=False),
        sa.Column("fecha_emision", sa.Date(), nullable=False),
        sa.Column("fecha_vencimiento", sa.Date()),
        sa.Column("referencia_documento", sa.String(500)),
        sa.Column("validada", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("observaciones", sa.Text()),
        sa.UniqueConstraint("codigo_certificado", name="uq_rrhh_certificado_codigo"),
        sa.CheckConstraint("fecha_vencimiento IS NULL OR fecha_vencimiento >= fecha_emision", name="ck_rrhh_certificado_vigencia"))

    op.create_table("rrhh_planes_desarrollo",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("empleado_id", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("version_perfil_id", sa.Integer(), sa.ForeignKey("rrhh_versiones_perfil_puesto.id", ondelete="SET NULL")),
        sa.Column("fecha_inicio", sa.Date(), nullable=False),
        sa.Column("fecha_fin", sa.Date()),
        sa.Column("estado", sa.String(20), nullable=False, server_default="BORRADOR"),
        sa.Column("objetivo_general", sa.Text()),
        sa.Column("responsable_empleado_id", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="SET NULL")),
        sa.CheckConstraint("estado IN ('BORRADOR','ACTIVO','CERRADO')", name="ck_rrhh_pdi_estado"))

    op.create_table("rrhh_acciones_desarrollo",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("plan_id", sa.Integer(), sa.ForeignKey("rrhh_planes_desarrollo.id", ondelete="CASCADE"), nullable=False),
        sa.Column("descripcion", sa.String(300), nullable=False),
        sa.Column("curso_id", sa.Integer(), sa.ForeignKey("rrhh_cursos.id", ondelete="SET NULL")),
        sa.Column("convocatoria_id", sa.Integer(), sa.ForeignKey("rrhh_convocatorias.id", ondelete="SET NULL")),
        sa.Column("competencia_id", sa.Integer(), sa.ForeignKey("rrhh_competencias.id", ondelete="SET NULL")),
        sa.Column("fecha_objetivo", sa.Date()),
        sa.Column("estado", sa.String(20), nullable=False, server_default="PENDIENTE"),
        sa.Column("observaciones", sa.Text()),
        sa.CheckConstraint("estado IN ('PENDIENTE','EN_CURSO','COMPLETADA','CANCELADA')", name="ck_rrhh_accion_desarrollo_estado"))

    conn = op.get_bind()
    for permiso in ("rrhh_cursos", "rrhh_cursos_admin", "rrhh_capacitacion", "rrhh_capacitacion_admin",
                    "rrhh_capacitacion_aprobar", "rrhh_capacitacion_impartir", "rrhh_pdi", "rrhh_pdi_admin",
                    "rrhh_certificaciones", "rrhh_certificaciones_admin"):
        conn.execute(sa.text("INSERT INTO funcionalidad (nombre) SELECT CAST(:nombre AS VARCHAR(100)) WHERE NOT EXISTS (SELECT 1 FROM funcionalidad WHERE nombre=CAST(:nombre AS VARCHAR(100)))"), {"nombre": permiso})
    conn.execute(sa.text("""
        INSERT INTO grupo_funcionalidad (id_grupo, id_funcionalidad)
        SELECT g.id_grupo, f.id_funcionalidad FROM grupo g CROSS JOIN funcionalidad f
        WHERE g.nombre='ADMINISTRADOR'
          AND f.nombre IN ('rrhh_cursos','rrhh_cursos_admin','rrhh_capacitacion','rrhh_capacitacion_admin',
                           'rrhh_capacitacion_aprobar','rrhh_capacitacion_impartir','rrhh_pdi','rrhh_pdi_admin',
                           'rrhh_certificaciones','rrhh_certificaciones_admin')
          AND NOT EXISTS (SELECT 1 FROM grupo_funcionalidad gf WHERE gf.id_grupo=g.id_grupo AND gf.id_funcionalidad=f.id_funcionalidad)
    """))


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text("DELETE FROM grupo_funcionalidad WHERE id_funcionalidad IN (SELECT id_funcionalidad FROM funcionalidad WHERE nombre LIKE 'rrhh_%capacitacion%' OR nombre LIKE 'rrhh_%cursos%' OR nombre LIKE 'rrhh_%pdi%' OR nombre LIKE 'rrhh_%certificaciones%')"))
    conn.execute(sa.text("DELETE FROM funcionalidad WHERE nombre IN ('rrhh_cursos','rrhh_cursos_admin','rrhh_capacitacion','rrhh_capacitacion_admin','rrhh_capacitacion_aprobar','rrhh_capacitacion_impartir','rrhh_pdi','rrhh_pdi_admin','rrhh_certificaciones','rrhh_certificaciones_admin')"))
    for table in ("rrhh_acciones_desarrollo","rrhh_planes_desarrollo","rrhh_certificaciones_empleado",
                  "rrhh_resultados_capacitacion","rrhh_asistencias_capacitacion","rrhh_inscripciones_capacitacion",
                  "rrhh_sesiones_capacitacion","rrhh_convocatorias_instructores","rrhh_convocatorias",
                  "rrhh_instructores","rrhh_cursos_competencias","rrhh_cursos"):
        op.drop_table(table)
