"""Modelos base de Gestión de Competencias (Fase 1)."""
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    CheckConstraint, Column, Date, DateTime, ForeignKey, ForeignKeyConstraint,
    Integer, Numeric, String, Text, UniqueConstraint, text,
)
from sqlmodel import Field, SQLModel


class RrhhCompetencia(SQLModel, table=True):
    __tablename__ = "rrhh_competencias"
    __table_args__ = (
        CheckConstraint("tipo IN ('TECNICA', 'CONDUCTUAL')", name="ck_rrhh_comp_tipo"),
        UniqueConstraint("codigo", name="uq_rrhh_comp_codigo"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    codigo: str = Field(max_length=30, index=True)
    nombre: str = Field(max_length=150, index=True)
    descripcion: Optional[str] = Field(default=None, sa_type=Text)
    tipo: str = Field(default="TECNICA", max_length=20)
    familia: Optional[str] = Field(default=None, max_length=100)
    responsable: Optional[str] = Field(default=None, max_length=150)
    activo: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.now, sa_column=Column(DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False))
    updated_at: datetime = Field(default_factory=datetime.now, sa_column=Column(DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False))


class RrhhEscalaCompetencia(SQLModel, table=True):
    __tablename__ = "rrhh_escalas_competencia"
    __table_args__ = (CheckConstraint("tipo IN ('NUMERICA', 'CUALITATIVA', 'BINARIA')", name="ck_rrhh_escala_tipo"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=100, unique=True)
    descripcion: Optional[str] = Field(default=None, sa_type=Text)
    tipo: str = Field(default="NUMERICA", max_length=20)
    activa: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.now, sa_column=Column(DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False))


class RrhhNivelEscala(SQLModel, table=True):
    __tablename__ = "rrhh_niveles_escala"
    __table_args__ = (
        UniqueConstraint("escala_id", "codigo", name="uq_rrhh_nivel_codigo"),
        UniqueConstraint("escala_id", "id", name="uq_rrhh_nivel_escala_id"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    escala_id: int = Field(foreign_key="rrhh_escalas_competencia.id", index=True)
    codigo: str = Field(max_length=20)
    valor: Optional[Decimal] = Field(default=None, sa_column=Column(Numeric(8, 2), nullable=True))
    etiqueta: str = Field(max_length=80)
    descripcion: Optional[str] = Field(default=None, sa_type=Text)
    orden: int = Field(default=1)
    activo: bool = Field(default=True)


class RrhhVersionPerfilPuesto(SQLModel, table=True):
    __tablename__ = "rrhh_versiones_perfil_puesto"
    __table_args__ = (
        UniqueConstraint("puesto_id", "numero_version", name="uq_rrhh_perfil_puesto_version"),
        CheckConstraint("fecha_fin IS NULL OR fecha_fin >= fecha_inicio", name="ck_rrhh_perfil_vigencia"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    puesto_id: int = Field(foreign_key="puestos.id_puesto", index=True)
    numero_version: int = Field(default=1)
    fecha_inicio: date = Field(default_factory=date.today)
    fecha_fin: Optional[date] = None
    estado: str = Field(default="BORRADOR", max_length=20, index=True)
    observaciones: Optional[str] = Field(default=None, sa_type=Text)
    created_at: datetime = Field(default_factory=datetime.now, sa_column=Column(DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False))


class RrhhPerfilPuestoCompetencia(SQLModel, table=True):
    __tablename__ = "rrhh_perfil_puesto_competencias"
    __table_args__ = (
        UniqueConstraint("version_perfil_id", "competencia_id", name="uq_rrhh_perfil_competencia"),
        ForeignKeyConstraint(["escala_id", "nivel_requerido_id"], ["rrhh_niveles_escala.escala_id", "rrhh_niveles_escala.id"], name="fk_rrhh_perfil_nivel_escala"),
        CheckConstraint("peso IS NULL OR peso BETWEEN 0 AND 100", name="ck_rrhh_perfil_peso"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    version_perfil_id: int = Field(foreign_key="rrhh_versiones_perfil_puesto.id", index=True)
    competencia_id: int = Field(foreign_key="rrhh_competencias.id", index=True)
    escala_id: int = Field(foreign_key="rrhh_escalas_competencia.id")
    nivel_requerido_id: int
    obligatoria: bool = Field(default=True)
    peso: Optional[Numeric] = Field(default=None, sa_column=Column(Numeric(5, 2), nullable=True))
    criticidad: str = Field(default="MEDIA", max_length=20)


class RrhhCompetenciaEmpleado(SQLModel, table=True):
    __tablename__ = "rrhh_competencias_empleado"
    __table_args__ = (
        ForeignKeyConstraint(["escala_id", "nivel_id"], ["rrhh_niveles_escala.escala_id", "rrhh_niveles_escala.id"], name="fk_rrhh_emp_nivel_escala"),
        CheckConstraint("estado_valoracion IN ('VIGENTE', 'NO_EVALUADO', 'SIN_EVIDENCIA', 'PENDIENTE_VALIDACION')", name="ck_rrhh_emp_estado"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    empleado_id: int = Field(foreign_key="empleados.id", index=True)
    competencia_id: int = Field(foreign_key="rrhh_competencias.id", index=True)
    escala_id: int = Field(foreign_key="rrhh_escalas_competencia.id")
    nivel_id: Optional[int] = None
    estado_valoracion: str = Field(default="NO_EVALUADO", max_length=30)
    fecha_valoracion: Optional[date] = None
    fuente: Optional[str] = Field(default=None, max_length=40)
    responsable_empleado_id: Optional[int] = Field(default=None, foreign_key="empleados.id")
    observaciones: Optional[str] = Field(default=None, sa_type=Text)
    created_at: datetime = Field(default_factory=datetime.now, sa_column=Column(DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False))
    updated_at: datetime = Field(default_factory=datetime.now, sa_column=Column(DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False))


class RrhhEvidenciaCompetencia(SQLModel, table=True):
    __tablename__ = "rrhh_evidencias_competencia"
    id: Optional[int] = Field(default=None, primary_key=True)
    competencia_empleado_id: int = Field(foreign_key="rrhh_competencias_empleado.id", index=True)
    tipo: str = Field(max_length=40)
    referencia_documento: Optional[str] = Field(default=None, max_length=500)
    nombre_archivo: Optional[str] = Field(default=None, max_length=255)
    descripcion: Optional[str] = Field(default=None, sa_type=Text)
    fecha_emision: Optional[date] = None
    fecha_vencimiento: Optional[date] = None
    validada: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.now, sa_column=Column(DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False))


class RrhhHistorialCompetencia(SQLModel, table=True):
    __tablename__ = "rrhh_historial_competencias"
    id: Optional[int] = Field(default=None, primary_key=True)
    competencia_empleado_id: int = Field(foreign_key="rrhh_competencias_empleado.id", index=True)
    nivel_anterior_id: Optional[int] = Field(default=None, foreign_key="rrhh_niveles_escala.id")
    nivel_nuevo_id: Optional[int] = Field(default=None, foreign_key="rrhh_niveles_escala.id")
    estado_anterior: Optional[str] = Field(default=None, max_length=30)
    estado_nuevo: str = Field(max_length=30)
    fuente: str = Field(max_length=40)
    fecha_cambio: datetime = Field(default_factory=datetime.now, sa_column=Column(DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False))
    responsable_empleado_id: Optional[int] = Field(default=None, foreign_key="empleados.id")
    observaciones: Optional[str] = Field(default=None, sa_type=Text)
