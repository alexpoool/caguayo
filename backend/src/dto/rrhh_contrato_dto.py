"""DTOs para contratos laborales y alta integrada de RRHH."""

from datetime import date, time
from decimal import Decimal
from typing import Optional

from pydantic import Field as PydanticField
from sqlmodel import SQLModel

from .rrhh_empleado_dto import RrhhEmpleadoCreate, RrhhEmpleadoRead


class RrhhContratoCreate(SQLModel):
    tipo_contrato_id: Optional[int] = None
    puesto_id: Optional[int] = None
    puesto_descripcion: Optional[str] = None
    departamento_id: Optional[int] = None
    supervisor: Optional[int] = None
    fecha_inicio: date
    fecha_fin: Optional[date] = None
    salario: Optional[Decimal] = PydanticField(default=None, ge=0, decimal_places=2, max_digits=12)
    estado: str = "activo"
    tipo_asistencia: str = "NO_LIBRE"
    horas_a_trabajar: Optional[Decimal] = None
    dias_a_trabajar: Optional[Decimal] = None
    horario_inicio: Optional[time] = None
    horario_final: Optional[time] = None
    observaciones: Optional[str] = None


class RrhhContratoUpdate(SQLModel):
    tipo_contrato_id: Optional[int] = None
    puesto_id: Optional[int] = None
    puesto_descripcion: Optional[str] = None
    departamento_id: Optional[int] = None
    supervisor: Optional[int] = None
    fecha_inicio: Optional[date] = None
    fecha_fin: Optional[date] = None
    salario: Optional[Decimal] = PydanticField(default=None, ge=0, decimal_places=2, max_digits=12)
    estado: Optional[str] = None
    tipo_asistencia: Optional[str] = None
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
