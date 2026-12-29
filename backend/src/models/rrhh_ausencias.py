"""Catálogos y registros de ausencias de RRHH."""
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import CheckConstraint, Column, ForeignKey, Integer, Numeric, UniqueConstraint, text
from sqlmodel import Field, SQLModel


def _now() -> datetime:
    return datetime.now()


class RrhhTipoAusencia(SQLModel, table=True):
    __tablename__ = "rrhh_tipo_ausencia"
    id: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=100, unique=True, index=True)
    descripcion: Optional[str] = None
    activo: bool = Field(default=True)
    created_at: datetime = Field(default_factory=_now, sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")})
    updated_at: datetime = Field(default_factory=_now, sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")})


class RrhhAusencia(SQLModel, table=True):
    """Catálogo de motivos de ausencia y porcentaje de descuento predeterminado."""
    __tablename__ = "rrhh_ausencias"
    __table_args__ = (
        CheckConstraint(
            "porciento_a_descontar_default BETWEEN 0 AND 100",
            name="chk_rrhh_ausencias_porcentaje",
        ),
        UniqueConstraint(
            "id_tipo_ausencia", "nombre", name="uq_rrhh_ausencia_tipo_nombre"
        ),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    id_tipo_ausencia: int = Field(sa_column=Column(Integer, ForeignKey("rrhh_tipo_ausencia.id", ondelete="RESTRICT"), nullable=False, index=True))
    nombre: str = Field(max_length=120, index=True)
    descripcion: Optional[str] = None
    porciento_a_descontar_default: Decimal = Field(default=Decimal("100.00"), sa_type=Numeric(5, 2))
    activo: bool = Field(default=True)
    created_at: datetime = Field(default_factory=_now, sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")})
    updated_at: datetime = Field(default_factory=_now, sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")})


class RrhhAusenciaEmpleado(SQLModel, table=True):
    """Hecho de ausencia del empleado; independiente de cualquier nómina."""
    __tablename__ = "rrhh_ausencia_empleados"
    __table_args__ = (
        CheckConstraint("fecha_fin >= fecha_inicio", name="chk_rrhh_ausencia_fechas"),
        CheckConstraint("porciento_a_descontar BETWEEN 0 AND 100", name="chk_rrhh_ausencia_empleado_porcentaje"),
        CheckConstraint("estado IN ('pendiente','aprobada','rechazada','anulada')", name="chk_rrhh_ausencia_estado"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    id_empleado: int = Field(sa_column=Column(Integer, ForeignKey("empleados.id", ondelete="RESTRICT"), nullable=False, index=True))
    id_ausencia: int = Field(sa_column=Column(Integer, ForeignKey("rrhh_ausencias.id", ondelete="RESTRICT"), nullable=False, index=True))
    fecha_inicio: date
    fecha_fin: date
    porciento_a_descontar: Decimal = Field(sa_type=Numeric(5, 2))
    justificacion: Optional[str] = None
    observaciones: Optional[str] = None
    estado: str = Field(default="pendiente", max_length=20, index=True)
    fecha_registro: datetime = Field(default_factory=_now, sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")})
    registrado_por: Optional[int] = None
    aprobado_por: Optional[int] = None
    fecha_aprobacion: Optional[datetime] = None


class RrhhAusenciaNominaEmpleado(SQLModel, table=True):
    """Aplicación histórica de una ausencia a un período de nómina."""
    __tablename__ = "rrhh_ausencia_nomina_empleado"
    __table_args__ = (
        UniqueConstraint("id_ausencia_empleado", "id_nomina", name="uq_rrhh_ausencia_nomina"),
        CheckConstraint("dias_afectados >= 0", name="chk_rrhh_ausencia_dias"),
        CheckConstraint("horas_afectadas >= 0", name="chk_rrhh_ausencia_horas"),
        CheckConstraint("porciento_a_descontar BETWEEN 0 AND 100", name="chk_rrhh_ausencia_nomina_porcentaje"),
        CheckConstraint("importe_descontado >= 0", name="chk_rrhh_ausencia_importe"),
        CheckConstraint("estado IN ('pendiente','aplicado','revertido')", name="chk_rrhh_ausencia_nomina_estado"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    id_ausencia_empleado: int = Field(sa_column=Column(Integer, ForeignKey("rrhh_ausencia_empleados.id", ondelete="RESTRICT"), nullable=False))
    id_nomina: int = Field(sa_column=Column(Integer, ForeignKey("nomina.id", ondelete="RESTRICT"), nullable=False))
    id_empleado: int = Field(sa_column=Column(Integer, ForeignKey("empleados.id", ondelete="RESTRICT"), nullable=False))
    dias_afectados: Decimal = Field(default=Decimal("0.00"), sa_type=Numeric(8, 2))
    horas_afectadas: Decimal = Field(default=Decimal("0.00"), sa_type=Numeric(8, 2))
    porciento_a_descontar: Decimal = Field(sa_type=Numeric(5, 2))
    importe_descontado: Decimal = Field(default=Decimal("0.00"), sa_type=Numeric(12, 2))
    estado: str = Field(default="pendiente", max_length=20)
    created_at: datetime = Field(default_factory=_now, sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")})
