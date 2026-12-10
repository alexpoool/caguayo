"""DTOs para contratos laborales y alta integrada de RRHH."""

from datetime import date, time
from decimal import Decimal
from typing import Literal, Optional

from pydantic import Field as PydanticField, field_validator
from src.core.rounding import round_to_two_decimals
from sqlmodel import SQLModel

from .rrhh_empleado_dto import RrhhEmpleadoCreate, RrhhEmpleadoRead


class RrhhContratoCreate(SQLModel):
    @field_validator('salario', 'horas_a_trabajar', 'dias_a_trabajar', mode='before')
    @classmethod
    def redondear_decimales(cls, value):
        return round_to_two_decimals(value) if value is not None else None

    tipo_contrato_id: Optional[int] = None
    puesto_id: Optional[int] = None
    puesto_descripcion: Optional[str] = None
    departamento_id: Optional[int] = None
    supervisor: Optional[int] = None
    fecha_inicio: date
    fecha_fin: Optional[date] = None
    salario: Optional[Decimal] = PydanticField(default=None, ge=0, decimal_places=2, max_digits=12)
    estado: Literal['activo', 'suspendido', 'finalizado', 'cancelado'] = 'activo'
    tipo_asistencia: Literal['LIBRE', 'NO_LIBRE'] = 'NO_LIBRE'
    horas_a_trabajar: Optional[Decimal] = None
    dias_a_trabajar: Optional[Decimal] = None
    horario_inicio: Optional[time] = None
    horario_final: Optional[time] = None
    observaciones: Optional[str] = None


class RrhhContratoUpdate(SQLModel):
    @field_validator('salario', 'horas_a_trabajar', 'dias_a_trabajar', mode='before')
    @classmethod
    def redondear_decimales(cls, value):
        return round_to_two_decimals(value) if value is not None else None

    tipo_contrato_id: Optional[int] = None
    puesto_id: Optional[int] = None
    puesto_descripcion: Optional[str] = None
    departamento_id: Optional[int] = None
    supervisor: Optional[int] = None
    fecha_inicio: Optional[date] = None
    fecha_fin: Optional[date] = None
    salario: Optional[Decimal] = PydanticField(default=None, ge=0, decimal_places=2, max_digits=12)
    estado: Optional[Literal['activo', 'suspendido', 'finalizado', 'cancelado']] = None
    tipo_asistencia: Optional[Literal['LIBRE', 'NO_LIBRE']] = None
    horas_a_trabajar: Optional[Decimal] = None
    dias_a_trabajar: Optional[Decimal] = None
    horario_inicio: Optional[time] = None
    horario_final: Optional[time] = None
    observaciones: Optional[str] = None


class RrhhContratoRead(RrhhContratoCreate):
    id_contrato: int
    empleado_id: int


class RrhhAltaIntegradaCreate(SQLModel):
    """Crea el expediente personal y su primer contrato en una transacción."""

    empleado: RrhhEmpleadoCreate
    contrato: RrhhContratoCreate


class RrhhAltaIntegradaRead(SQLModel):
    empleado: RrhhEmpleadoRead
    contrato: RrhhContratoRead



class RrhhContratoListado(RrhhContratoRead):
    empleado_codigo: Optional[str] = None
    empleado_nombre: str
    puesto_nombre: Optional[str] = None
    departamento_nombre: Optional[str] = None
    tipo_contrato_nombre: Optional[str] = None
