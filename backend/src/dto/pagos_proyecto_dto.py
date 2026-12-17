from datetime import date
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class PagoProyectoCreate(BaseModel):
    id_cliente: int = Field(gt=0)
    id_moneda: int = Field(gt=0)
    fecha: date
    monto: Decimal = Field(gt=0, max_digits=15, decimal_places=2)
    tipo_pago: str = Field(default="TRANSFERENCIA", min_length=1, max_length=50)
    referencia: str = Field(min_length=1, max_length=100)
    clave_idempotencia: UUID
    observaciones: Optional[str] = Field(default=None, max_length=4000)

    @field_validator("referencia")
    @classmethod
    def validar_referencia(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("La referencia del pago es obligatoria.")
        return value

    @field_validator("tipo_pago")
    @classmethod
    def validar_tipo_pago(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("El método de pago es obligatorio.")
        return value


class DistribucionPagoItem(BaseModel):
    id_factura: int = Field(gt=0)
    monto_aplicado: Decimal = Field(gt=0, max_digits=15, decimal_places=2)


class DistribucionPagoCreate(BaseModel):
    fecha_aplicacion: date
    clave_idempotencia: UUID
    aplicaciones: List[DistribucionPagoItem] = Field(min_length=1, max_length=100)

    @field_validator("aplicaciones")
    @classmethod
    def validar_facturas_unicas(cls, value):
        ids = [item.id_factura for item in value]
        if len(ids) != len(set(ids)):
            raise ValueError("Una factura no puede repetirse en la misma distribución.")
        return value


class ClientePagoRead(BaseModel):
    id_cliente: int
    nombre: str
    nit: str


class MonedaPagoRead(BaseModel):
    id_moneda: int
    nombre: str
    denominacion: str
    simbolo: str


class FacturaPendientePagoRead(BaseModel):
    id_factura: int
    codigo_factura: str
    fecha: date
    monto: Decimal
    pago_actual: Decimal
    saldo_pendiente: Decimal


class PagoProyectoRead(BaseModel):
    id_pago_proyecto: int
    id_cliente: int
    cliente: str
    id_moneda: int
    moneda: str
    fecha: date
    monto: Decimal
    tipo_pago: str
    referencia: str
    estado: str
    total_aplicado: Decimal
    pendiente_aplicar: Decimal
