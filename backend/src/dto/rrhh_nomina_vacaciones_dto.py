"""DTOs para nóminas de vacaciones independientes."""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlmodel import Field, SQLModel


class RrhhNominaVacacionesCreate(SQLModel):
    descripcion: str = Field(min_length=1, max_length=200)
    fecha: date
    moneda_id: int = Field(ge=1)
    metodo_pago_id: Optional[int] = Field(default=None, ge=1)
    tasa: Decimal = Field(default=Decimal("1.00"), max_digits=12, decimal_places=2, ge=0)
    porcentaje_impuesto: Decimal = Field(
        default=Decimal("0.00"), max_digits=5, decimal_places=2, ge=0, le=100
    )


class RrhhNominaVacacionesUpdate(SQLModel):
    descripcion: Optional[str] = Field(default=None, min_length=1, max_length=200)
    fecha: Optional[date] = None
    moneda_id: Optional[int] = Field(default=None, ge=1)
    metodo_pago_id: Optional[int] = Field(default=None, ge=1)
    tasa: Optional[Decimal] = Field(default=None, max_digits=12, decimal_places=2, ge=0)
    porcentaje_impuesto: Optional[Decimal] = Field(
        default=None, max_digits=5, decimal_places=2, ge=0, le=100
    )


class RrhhNominaVacacionesCondicionExtraItem(SQLModel):
    condicion_extra_id: int = Field(ge=1)
    cantidad_horas: Decimal = Field(ge=0, max_digits=10, decimal_places=2)


class RrhhNominaVacacionesCondicionExtraRead(SQLModel):
    id: int
    condicion_extra_id: int
    nombre: str
    cantidad_horas: Decimal
    tarifa_hora_aplicada: Decimal
    pago: Decimal


class RrhhNominaVacacionesConceptosUpdate(SQLModel):
    dias_consumidos: Decimal = Field(ge=0, max_digits=12, decimal_places=4)
    bonificaciones: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12, decimal_places=2)
    deducciones: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12, decimal_places=2)
    pat: Optional[Decimal] = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    condiciones_extra: Optional[list[RrhhNominaVacacionesCondicionExtraItem]] = None


class RrhhNominaVacacionesSeleccion(SQLModel):
    empleado_ids: list[int] = Field(default_factory=list)


class RrhhNominaVacacionesPagoItem(SQLModel):
    empleado_id: int
    fecha_pago: Optional[date] = None
    monto: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    metodo_id: Optional[int] = None
    referencia: Optional[str] = Field(default=None, max_length=50)


class RrhhNominaVacacionesPagosEntrada(SQLModel):
    pagos: list[RrhhNominaVacacionesPagoItem] = Field(default_factory=list)


class RrhhNominaVacacionesSolicitudRead(SQLModel):
    solicitud_id: int
    fecha_inicio: date
    fecha_fin: date
    motivo: Optional[str] = None
    dias_laborables: int
    estado: str


class RrhhNominaVacacionesEmpleadoRead(SQLModel):
    id: int
    empleado_id: int
    empleado_codigo: Optional[str] = None
    empleado_nombre: Optional[str] = None
    puesto_nombre: Optional[str] = None
    departamento_id: Optional[int] = None
    departamento_nombre: Optional[str] = None
    dias_disponibles: Decimal
    salario_disponible: Decimal
    dias_consumidos: Decimal
    salario_consumido: Decimal
    bonificaciones: Decimal
    deducciones: Decimal
    pat: Decimal
    devengado: Decimal
    impuesto: Decimal
    neto_a_cobrar: Decimal
    fecha_pago: Optional[date] = None
    monto: Optional[Decimal] = None
    metodo_id: Optional[int] = None
    metodo_nombre: Optional[str] = None
    referencia: Optional[str] = None
    solicitudes: list[RrhhNominaVacacionesSolicitudRead] = Field(default_factory=list)


class RrhhNominaVacacionesCandidato(RrhhNominaVacacionesEmpleadoRead):
    id: Optional[int] = None
    seleccionado: bool = False


class RrhhNominaVacacionesListado(SQLModel):
    id: int
    descripcion: str
    fecha: date
    moneda_id: int
    moneda_nombre: Optional[str] = None
    moneda_simbolo: Optional[str] = None
    metodo_pago_id: Optional[int] = None
    metodo_pago_nombre: Optional[str] = None
    tasa: Decimal
    porcentaje_impuesto: Decimal
    estado: str
    cantidad_empleados: int = 0
    total_devengado: Decimal = Decimal("0")
    total_impuesto: Decimal = Decimal("0")
    total_deducciones: Decimal = Decimal("0")
    total_neto: Decimal = Decimal("0")
    total_pagado: Decimal = Decimal("0")
    cantidad_pagos: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class RrhhNominaVacacionesDetalle(RrhhNominaVacacionesListado):
    empleados: list[RrhhNominaVacacionesEmpleadoRead] = Field(default_factory=list)
