"""Acreditaciones documentales del expediente del empleado."""
from datetime import date, datetime
from typing import Optional

from sqlalchemy import CheckConstraint, Column, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, text
from sqlmodel import Field, SQLModel


class RrhhTipoAcreditacion(SQLModel, table=True):
    __tablename__ = "rrhh_tipos_acreditacion"
    id: Optional[int] = Field(default=None, primary_key=True)
    codigo: str = Field(max_length=30, unique=True, index=True)
    nombre: str = Field(max_length=120, unique=True)
    descripcion: Optional[str] = Field(default=None, sa_type=Text)
    requiere_vencimiento: bool = Field(default=False)
    activo: bool = Field(default=True)


class RrhhAcreditacionEmpleado(SQLModel, table=True):
    __tablename__ = "rrhh_acreditaciones_empleado"
    __table_args__ = (
        UniqueConstraint("legacy_certificacion_id", name="uq_rrhh_acred_legacy"),
        CheckConstraint("origen IN ('INTERNA','EXTERNA')", name="ck_rrhh_acred_origen"),
        CheckConstraint("estado_validacion IN ('PENDIENTE','VALIDADA','RECHAZADA')", name="ck_rrhh_acred_validacion"),
        CheckConstraint("fecha_vencimiento IS NULL OR fecha_vencimiento >= fecha_emision", name="ck_rrhh_acred_vigencia"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    empleado_id: int = Field(sa_column=Column(Integer, ForeignKey("empleados.id", ondelete="CASCADE"), nullable=False, index=True))
    tipo_id: int = Field(sa_column=Column(Integer, ForeignKey("rrhh_tipos_acreditacion.id", ondelete="RESTRICT"), nullable=False, index=True))
    nombre: str = Field(max_length=180)
    institucion: Optional[str] = Field(default=None, max_length=180)
    numero: Optional[str] = Field(default=None, max_length=100)
    fecha_emision: date = Field(sa_type=Date)
    fecha_vencimiento: Optional[date] = Field(default=None, sa_type=Date)
    origen: str = Field(default="EXTERNA", max_length=10)
    estado_validacion: str = Field(default="PENDIENTE", max_length=12)
    archivo_referencia: Optional[str] = Field(default=None, max_length=500)
    observaciones: Optional[str] = Field(default=None, sa_type=Text)
    curso_id: Optional[int] = Field(default=None, sa_column=Column(Integer, ForeignKey("rrhh_cursos.id", ondelete="SET NULL"), nullable=True))
    legacy_certificacion_id: Optional[int] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.now, sa_column=Column(DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")))
