"""Contratos API para catálogos y registros de ausencias."""
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import Field, model_validator
from sqlmodel import SQLModel


class RrhhTipoAusenciaBase(SQLModel):
    nombre: str = Field(min_length=1, max_length=100)
    descripcion: Optional[str] = None
    activo: bool = True


class RrhhTipoAusenciaCreate(RrhhTipoAusenciaBase):
    pass


class RrhhTipoAusenciaUpdate(SQLModel):
    nombre: Optional[str] = Field(default=None, min_length=1, max_length=100)
    descripcion: Optional[str] = None
    activo: Optional[bool] = None


class RrhhTipoAusenciaRead(RrhhTipoAusenciaBase):
    id: int


class RrhhAusenciaBase(SQLModel):
    id_tipo_ausencia: int
    nombre: str = Field(min_length=1, max_length=120)
    descripcion: Optional[str] = None
    porciento_a_descontar_default: Decimal = Field(ge=0, le=100, max_digits=5, decimal_places=2)
    activo: bool = True


class RrhhAusenciaCreate(RrhhAusenciaBase):
    pass


class RrhhAusenciaUpdate(SQLModel):
    id_tipo_ausencia: Optional[int] = None
    nombre: Optional[str] = Field(default=None, min_length=1, max_length=120)
    descripcion: Optional[str] = None
    porciento_a_descontar_default: Optional[Decimal] = Field(default=None, ge=0, le=100, max_digits=5, decimal_places=2)
    activo: Optional[bool] = None


class RrhhAusenciaRead(RrhhAusenciaBase):
    id: int
    tipo_ausencia_nombre: Optional[str] = None


class RrhhAusenciaEmpleadoCreate(SQLModel):
    id_empleado: int
    id_ausencia: int
    fecha_inicio: date
    fecha_fin: date
    porciento_a_descontar: Optional[Decimal] = Field(default=None, ge=0, le=100, max_digits=5, decimal_places=2)
    justificacion: Optional[str] = None
    observaciones: Optional[str] = None

    @model_validator(mode="after")
    def validar_fechas(self):
        if self.fecha_fin < self.fecha_inicio:
            raise ValueError("La fecha final no puede ser anterior a la fecha inicial")
        return self


class RrhhAusenciaEmpleadoUpdate(SQLModel):
    id_ausencia: Optional[int] = None
    fecha_inicio: Optional[date] = None
    fecha_fin: Optional[date] = None
    porciento_a_descontar: Optional[Decimal] = Field(default=None, ge=0, le=100, max_digits=5, decimal_places=2)
    justificacion: Optional[str] = None
    observaciones: Optional[str] = None


class RrhhAusenciaEmpleadoRead(SQLModel):
    id: int
    id_empleado: int
    empleado_nombre: str
    departamento_nombre: Optional[str] = None
    id_ausencia: int
    ausencia_nombre: str
    tipo_ausencia_nombre: str
    fecha_inicio: date
    fecha_fin: date
    porciento_a_descontar: Decimal
    justificacion: Optional[str] = None
    observaciones: Optional[str] = None
    estado: str
    fecha_registro: datetime
    aprobado_por: Optional[int] = None
    fecha_aprobacion: Optional[datetime] = None


class RrhhAusenciaNominaEmpleadoRead(SQLModel):
    id: int
    id_ausencia_empleado: int
    id_nomina: int
    id_empleado: int
    dias_afectados: Decimal
    horas_afectadas: Decimal
    porciento_a_descontar: Decimal
    importe_descontado: Decimal
    estado: str
