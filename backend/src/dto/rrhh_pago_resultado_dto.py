"""DTOs del submódulo RRHH — Pago por resultado.

Los importes, puntuaciones y coeficientes de negocio se cuantizan a dos
decimales antes de validar y persistir.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import Field, field_validator
from sqlmodel import SQLModel

from src.core.rounding import round_to_two_decimals


class RrhhPagoResultadoCreate(SQLModel):
    @field_validator("monto", "porcentaje_impuesto", mode="before")
    @classmethod
    def redondear_importes(cls, value):
        return round_to_two_decimals(value) if value is not None else None

    nomina_id: int = Field(ge=1)
    periodo_evaluacion_id: int
    descripcion: Optional[str] = None
    inicio_periodo: date
    fin_periodo: date
    monto: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    porcentaje_impuesto: Decimal = Field(
        default=Decimal("5.00"),
        decimal_places=2,
        max_digits=5,
        ge=0,
        le=100,
    )
    empleado_ids: List[int]


class RrhhPagoResultadoEmpleadoRead(SQLModel):
    id_pago_x_resultado_empleado: int
    empleado_id: int
    evaluacion_id: int
    empleado_codigo: Optional[str] = None
    empleado_nombre: Optional[str] = None
    departamento_nombre: Optional[str] = None
    puntuacion: Decimal = Field(decimal_places=2, max_digits=8)
    coeficiente: Decimal = Field(decimal_places=2, max_digits=12)
    devengado: Decimal = Field(decimal_places=2, max_digits=12)
    impuesto: Decimal = Field(decimal_places=2, max_digits=12)
    neto_a_cobrar: Decimal = Field(decimal_places=2, max_digits=12)


class RrhhPagoResultadoRead(SQLModel):
    id_pago_x_resultado: int
    nomina_id: Optional[int] = None
    nomina_descripcion: Optional[str] = None
    periodo_evaluacion_id: int
    periodo_nombre: Optional[str] = None
    descripcion: Optional[str] = None
    inicio_periodo: date
    fin_periodo: date
    monto: Decimal = Field(decimal_places=2, max_digits=12)
    porcentaje_impuesto: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=5)
    promedio_general: Decimal = Field(decimal_places=2, max_digits=12)
    suma_coeficientes_empleados: Decimal = Field(decimal_places=2, max_digits=14)
    empleados: List[RrhhPagoResultadoEmpleadoRead]
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class RrhhPagoResultadoListado(SQLModel):
    id_pago_x_resultado: int
    nomina_id: Optional[int] = None
    nomina_descripcion: Optional[str] = None
    periodo_evaluacion_id: int
    periodo_nombre: Optional[str] = None
    descripcion: Optional[str] = None
    inicio_periodo: date
    fin_periodo: date
    monto: Decimal = Field(decimal_places=2, max_digits=12)
    porcentaje_impuesto: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=5)
    promedio_general: Decimal = Field(decimal_places=2, max_digits=12)
    suma_coeficientes_empleados: Decimal = Field(decimal_places=2, max_digits=14)
    empleados_count: int = 0
    total_pagado: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=12)
    total_impuesto: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=12)
    total_neto: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=12)
    created_at: Optional[datetime] = None


class RrhhPagoResultadoCandidato(SQLModel):
    empleado_id: int
    evaluacion_id: int
    empleado_codigo: Optional[str] = None
    empleado_nombre: Optional[str] = None
    departamento_nombre: Optional[str] = None
    puntuacion: Decimal = Field(decimal_places=2, max_digits=8)
    puntuada: bool = True


class RrhhPagoResultadoPreview(SQLModel):
    periodo_evaluacion_id: int
    periodo_nombre: Optional[str] = None
    inicio_periodo: Optional[date] = None
    fin_periodo: Optional[date] = None
    pagado_x_resultado: bool = False
    empleados: List[RrhhPagoResultadoCandidato]
