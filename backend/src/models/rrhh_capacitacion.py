"""Modelos de Gestión de Capacitación RRHH (Fase 2)."""
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    CheckConstraint, Column, Date, DateTime, ForeignKey, Numeric, String,
    Text, UniqueConstraint, text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel


class RrhhCurso(SQLModel, table=True):
    __tablename__ = "rrhh_cursos"
    __table_args__ = (
        UniqueConstraint("codigo", name="uq_rrhh_curso_codigo"),
        CheckConstraint("modalidad IN ('PRESENCIAL','DISTANCIA','MIXTA')", name="ck_rrhh_curso_modalidad"),
        CheckConstraint("duracion_horas > 0", name="ck_rrhh_curso_duracion"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    codigo: str = Field(max_length=30, index=True)
    nombre: str = Field(max_length=180, index=True)
    descripcion: Optional[str] = Field(default=None, sa_type=Text)
    objetivos: Optional[str] = Field(default=None, sa_type=Text)
    modalidad: str = Field(default="PRESENCIAL", max_length=20)
    duracion_horas: Decimal = Field(sa_type=Numeric(8, 2))
    requisitos: Optional[str] = Field(default=None, sa_type=Text)
    activo: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.now, sa_column=Column(DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False))
    updated_at: datetime = Field(default_factory=datetime.now, sa_column=Column(DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False))


class RrhhCursoCompetencia(SQLModel, table=True):
    __tablename__ = "rrhh_cursos_competencias"
    __table_args__ = (
        UniqueConstraint("curso_id", "competencia_id", name="uq_rrhh_curso_competencia"),
        CheckConstraint("nivel_objetivo_id > 0", name="ck_rrhh_curso_nivel_objetivo"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    curso_id: int = Field(foreign_key="rrhh_cursos.id", index=True)
    competencia_id: int = Field(foreign_key="rrhh_competencias.id", index=True)
    escala_id: int = Field(foreign_key="rrhh_escalas_competencia.id")
    nivel_objetivo_id: int = Field(foreign_key="rrhh_niveles_escala.id")


class RrhhInstructor(SQLModel, table=True):
    __tablename__ = "rrhh_instructores"
    __table_args__ = (
        CheckConstraint("(tipo = 'INTERNO' AND empleado_id IS NOT NULL) OR (tipo = 'EXTERNO' AND empleado_id IS NULL)", name="ck_rrhh_instructor_tipo"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    tipo: str = Field(max_length=10)
    empleado_id: Optional[int] = Field(default=None, foreign_key="empleados.id", index=True)
    proveedor_id: Optional[int] = Field(default=None, foreign_key="clientes.id_cliente", index=True)
    nombre: str = Field(max_length=160)
    email: Optional[str] = Field(default=None, max_length=120)
    telefono: Optional[str] = Field(default=None, max_length=30)
    especialidad: Optional[str] = Field(default=None, max_length=180)
    activo: bool = Field(default=True)


class RrhhConvocatoria(SQLModel, table=True):
    __tablename__ = "rrhh_convocatorias"
    __table_args__ = (
        UniqueConstraint("codigo", name="uq_rrhh_convocatoria_codigo"),
        CheckConstraint("estado IN ('BORRADOR','PENDIENTE_APROBACION','APROBADA','ABIERTA','EN_CURSO','FINALIZADA','CANCELADA')", name="ck_rrhh_convocatoria_estado"),
        CheckConstraint("fecha_fin >= fecha_inicio", name="ck_rrhh_convocatoria_fechas"),
        CheckConstraint("modalidad IN ('PRESENCIAL','DISTANCIA','MIXTA','AUTOSUPERACION')", name="ck_rrhh_convocatoria_modalidad"),
        CheckConstraint("cupo IS NULL OR cupo > 0", name="ck_rrhh_convocatoria_cupo"),
        CheckConstraint("costo_previsto IS NULL OR costo_previsto >= 0", name="ck_rrhh_convocatoria_costo"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    codigo: str = Field(max_length=35, index=True)
    curso_id: int = Field(foreign_key="rrhh_cursos.id", index=True)
    nombre: str = Field(max_length=180)
    modalidad: str = Field(max_length=20)
    fecha_inicio: date
    fecha_fin: date
    cupo: Optional[int] = None
    lugar: Optional[str] = Field(default=None, max_length=240)
    enlace: Optional[str] = Field(default=None, max_length=500)
    estado: str = Field(default="BORRADOR", max_length=30, index=True)
    costo_previsto: Optional[Decimal] = Field(default=None, sa_type=Numeric(14, 2))
    moneda_id: Optional[int] = Field(default=None, foreign_key="moneda.id_moneda")
    responsable_empleado_id: Optional[int] = Field(default=None, foreign_key="empleados.id")
    observaciones: Optional[str] = Field(default=None, sa_type=Text)
    created_at: datetime = Field(default_factory=datetime.now, sa_column=Column(DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False))


class RrhhConvocatoriaInstructor(SQLModel, table=True):
    __tablename__ = "rrhh_convocatorias_instructores"
    __table_args__ = (
        UniqueConstraint("convocatoria_id", "instructor_id", "tipo_instructor", name="uq_rrhh_conv_instructor_tipo"),
        CheckConstraint("tipo_instructor IN ('COORDINADOR','EVALUADOR','INSTRUCTOR')", name="ck_rrhh_conv_instructor_rol"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    convocatoria_id: int = Field(foreign_key="rrhh_convocatorias.id", index=True)
    instructor_id: int = Field(foreign_key="rrhh_instructores.id", index=True)
    tipo_instructor: str = Field(default="INSTRUCTOR", max_length=20)


class RrhhSesionCapacitacion(SQLModel, table=True):
    __tablename__ = "rrhh_sesiones_capacitacion"
    __table_args__ = (CheckConstraint("fin > inicio", name="ck_rrhh_sesion_horario"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    convocatoria_id: int = Field(foreign_key="rrhh_convocatorias.id", index=True)
    titulo: str = Field(max_length=180)
    inicio: datetime
    fin: datetime
    lugar: Optional[str] = Field(default=None, max_length=240)
    enlace: Optional[str] = Field(default=None, max_length=500)
    observaciones: Optional[str] = Field(default=None, sa_type=Text)


class RrhhInscripcionCapacitacion(SQLModel, table=True):
    __tablename__ = "rrhh_inscripciones_capacitacion"
    __table_args__ = (
        UniqueConstraint("convocatoria_id", "empleado_id", name="uq_rrhh_inscripcion_empleado"),
        CheckConstraint("origen IN ('BRECHA','PDI','SOLICITUD','PLAN_ANUAL','ASIGNACION')", name="ck_rrhh_inscripcion_origen"),
        CheckConstraint("estado IN ('PROPUESTA','PENDIENTE_APROBACION','APROBADA','RECHAZADA','CONFIRMADA','RETIRADA','COMPLETADA')", name="ck_rrhh_inscripcion_estado"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    convocatoria_id: int = Field(foreign_key="rrhh_convocatorias.id", index=True)
    empleado_id: int = Field(foreign_key="empleados.id", index=True)
    origen: str = Field(default="SOLICITUD", max_length=20)
    justificacion: Optional[str] = Field(default=None, sa_type=Text)
    estado: str = Field(default="PENDIENTE_APROBACION", max_length=30, index=True)
    solicitante_empleado_id: Optional[int] = Field(default=None, foreign_key="empleados.id")
    aprobador_empleado_id: Optional[int] = Field(default=None, foreign_key="empleados.id")
    fecha_solicitud: date = Field(default_factory=date.today)
    fecha_decision: Optional[date] = None


class RrhhAsistenciaCapacitacion(SQLModel, table=True):
    __tablename__ = "rrhh_asistencias_capacitacion"
    __table_args__ = (
        UniqueConstraint("sesion_id", "inscripcion_id", name="uq_rrhh_asistencia_sesion_inscripcion"),
        CheckConstraint("estado IN ('PRESENTE','AUSENTE','JUSTIFICADO','TARDANZA')", name="ck_rrhh_asistencia_cap_estado"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    sesion_id: int = Field(foreign_key="rrhh_sesiones_capacitacion.id", index=True)
    inscripcion_id: int = Field(foreign_key="rrhh_inscripciones_capacitacion.id", index=True)
    estado: str = Field(default="PRESENTE", max_length=20)
    observaciones: Optional[str] = Field(default=None, sa_type=Text)
    registrado_por: Optional[int] = Field(default=None, foreign_key="empleados.id")
    registrado_at: datetime = Field(default_factory=datetime.now, sa_column=Column(DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False))


class RrhhResultadoCapacitacion(SQLModel, table=True):
    __tablename__ = "rrhh_resultados_capacitacion"
    __table_args__ = (
        UniqueConstraint("inscripcion_id", name="uq_rrhh_resultado_inscripcion"),
        CheckConstraint("resultado IN ('PENDIENTE','APROBADO','DESAPROBADO','NO_EVALUADO')", name="ck_rrhh_resultado_estado"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    inscripcion_id: int = Field(foreign_key="rrhh_inscripciones_capacitacion.id", index=True)
    resultado: str = Field(default="PENDIENTE", max_length=20)
    metodo_evaluacion: Optional[str] = Field(default=None, max_length=100)
    puntuacion: Optional[Decimal] = Field(default=None, sa_type=Numeric(8, 2))
    escala_puntuacion: Optional[str] = Field(default=None, max_length=80)
    observaciones: Optional[str] = Field(default=None, sa_type=Text)
    evaluador_empleado_id: Optional[int] = Field(default=None, foreign_key="empleados.id")
    fecha_evaluacion: Optional[date] = None


class RrhhCertificacionEmpleado(SQLModel, table=True):
    __tablename__ = "rrhh_certificaciones_empleado"
    __table_args__ = (
        UniqueConstraint("codigo_certificado", name="uq_rrhh_certificado_codigo"),
        CheckConstraint("fecha_vencimiento IS NULL OR fecha_vencimiento >= fecha_emision", name="ck_rrhh_certificado_vigencia"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    empleado_id: int = Field(foreign_key="empleados.id", index=True)
    inscripcion_id: Optional[int] = Field(default=None, foreign_key="rrhh_inscripciones_capacitacion.id", index=True)
    codigo_certificado: str = Field(max_length=80)
    emisor: str = Field(max_length=180)
    fecha_emision: date
    fecha_vencimiento: Optional[date] = None
    referencia_documento: Optional[str] = Field(default=None, max_length=500)
    validada: bool = Field(default=False)
    observaciones: Optional[str] = Field(default=None, sa_type=Text)


class RrhhPlanDesarrollo(SQLModel, table=True):
    __tablename__ = "rrhh_planes_desarrollo"
    __table_args__ = (CheckConstraint("estado IN ('BORRADOR','ACTIVO','CERRADO')", name="ck_rrhh_pdi_estado"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    empleado_id: int = Field(foreign_key="empleados.id", index=True)
    perfil_puesto_snapshot: Optional[dict] = Field(default=None, sa_type=JSONB)
    fecha_inicio: date
    fecha_fin: Optional[date] = None
    estado: str = Field(default="BORRADOR", max_length=20)
    objetivo_general: Optional[str] = Field(default=None, sa_type=Text)
    responsable_empleado_id: Optional[int] = Field(default=None, foreign_key="empleados.id")


class RrhhAccionDesarrollo(SQLModel, table=True):
    __tablename__ = "rrhh_acciones_desarrollo"
    __table_args__ = (CheckConstraint("estado IN ('PENDIENTE','EN_CURSO','COMPLETADA','CANCELADA')", name="ck_rrhh_accion_desarrollo_estado"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    plan_id: int = Field(foreign_key="rrhh_planes_desarrollo.id", index=True)
    descripcion: str = Field(max_length=300)
    curso_id: Optional[int] = Field(default=None, foreign_key="rrhh_cursos.id")
    convocatoria_id: Optional[int] = Field(default=None, foreign_key="rrhh_convocatorias.id")
    competencia_id: Optional[int] = Field(default=None, foreign_key="rrhh_competencias.id")
    fecha_objetivo: Optional[date] = None
    estado: str = Field(default="PENDIENTE", max_length=20)
    observaciones: Optional[str] = Field(default=None, sa_type=Text)


class RrhhAsistenciaConvocatoria(SQLModel, table=True):
    """Asistencia consolidada por participante y convocatoria, sin sesiones."""
    __tablename__ = "rrhh_asistencias_convocatoria"
    __table_args__ = (
        UniqueConstraint("convocatoria_id", "inscripcion_id", name="uq_rrhh_asistencia_convocatoria"),
        CheckConstraint(
            "estado IN ('PRESENTE','AUSENTE','JUSTIFICADO','TARDANZA','NO_APLICA')",
            name="ck_rrhh_asistencia_convocatoria_estado",
        ),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    convocatoria_id: int = Field(foreign_key="rrhh_convocatorias.id", index=True)
    inscripcion_id: int = Field(foreign_key="rrhh_inscripciones_capacitacion.id", index=True)
    estado: str = Field(default="PRESENTE", max_length=20)
    observaciones: Optional[str] = Field(default=None, sa_type=Text)
    registrado_por: Optional[int] = Field(default=None, foreign_key="empleados.id")
    registrado_at: datetime = Field(
        default_factory=datetime.now,
        sa_column=Column(DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False),
    )
