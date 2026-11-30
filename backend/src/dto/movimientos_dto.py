from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal
from pydantic import field_validator
from .dependencias_dto import DependenciaRead
from .productos_dto import ProductosRead
from .convenios_dto import ClienteRead
from .monedas_dto import MonedaRead

from src.core.rounding import round_to_two_decimals


class TipoMovimientoBase(SQLModel):
    tipo: str
    factor: Decimal = Field(decimal_places=2, max_digits=8)

    @field_validator("factor", mode="before")
    @classmethod
    def redondear_factor(cls, value):
        return round_to_two_decimals(value) if value is not None else None


class TipoMovimientoCreate(TipoMovimientoBase):
    pass


class TipoMovimientoRead(TipoMovimientoBase):
    id_tipo_movimiento: int


class TipoMovimientoUpdate(SQLModel):
    tipo: Optional[str] = None
    factor: Optional[Decimal] = Field(default=None, decimal_places=2, max_digits=8)

    @field_validator("factor", mode="before")
    @classmethod
    def redondear_factor(cls, value):
        return round_to_two_decimals(value) if value is not None else None


class MovimientoBase(SQLModel):
    @field_validator("cantidad", mode="before")
    @classmethod
    def redondear_cantidad(cls, value):
        return round_to_two_decimals(value) if value is not None else None

    id_tipo_movimiento: int
    id_dependencia: int
    id_producto: int
    cantidad: Decimal = Field(gt=0, decimal_places=2, max_digits=15)
    codigo: Optional[str] = None
    observacion: Optional[str] = None
    id_cliente: Optional[int] = None
    precio_compra: Optional[Decimal] = Field(default=None, ge=0)
    moneda_compra: Optional[int] = None
    precio_venta: Optional[Decimal] = Field(default=None, ge=0)
    moneda_venta: Optional[int] = None
    id_anexo: Optional[int] = None
    id_item_anexo: Optional[int] = None
    id_convenio: Optional[int] = None
    id_factura: Optional[int] = None


class MovimientoCreate(MovimientoBase):
    pass


class MovimientoRead(MovimientoBase):
    model_config = {"from_attributes": True}

    id_movimiento: int
    fecha: datetime
    estado: str = "pendiente"
    codigo: Optional[str] = None
    tipo_movimiento: Optional[TipoMovimientoRead] = None
    dependencia: Optional[DependenciaRead] = None
    producto: Optional[ProductosRead] = None
    cliente: Optional[ClienteRead] = None
    moneda_compra_rel: Optional[MonedaRead] = None
    moneda_venta_rel: Optional[MonedaRead] = None

    @field_validator("precio_compra", "precio_venta", mode="before")
    @classmethod
    def parse_decimal(cls, v):
        if v is None:
            return None
        return Decimal(str(v))


class MovimientoUpdate(SQLModel):
    @field_validator("cantidad", mode="before")
    @classmethod
    def redondear_cantidad(cls, value):
        return round_to_two_decimals(value) if value is not None else None

    id_tipo_movimiento: Optional[int] = None
    id_dependencia: Optional[int] = None
    id_producto: Optional[int] = None
    cantidad: Optional[Decimal] = Field(
        default=None, decimal_places=2, max_digits=15
    )
    observacion: Optional[str] = None
    estado: Optional[str] = None
    codigo: Optional[str] = None
    id_cliente: Optional[int] = None
    precio_compra: Optional[Decimal] = None
    moneda_compra: Optional[int] = None
    precio_venta: Optional[Decimal] = None
    moneda_venta: Optional[int] = None


class DestinoAjuste(SQLModel):
    id_dependencia: int
    cantidad: Decimal = Field(gt=0, decimal_places=2, max_digits=15)
    nombre_database: Optional[str] = None

    @field_validator("cantidad", mode="before")
    @classmethod
    def redondear_cantidad(cls, value):
        return round_to_two_decimals(value) if value is not None else None


class AjusteCreate(SQLModel):
    id_movimiento_origen: Optional[int] = None
    id_producto: Optional[int] = None
    id_dependencia_origen: Optional[int] = None
    destinos: list[DestinoAjuste]
    fecha: Optional[str] = None
    observacion: Optional[str] = None
    codigo: Optional[str] = None


class MovimientoAjusteRead(SQLModel):
    id_movimiento: int
    tipo: str
    cantidad: Decimal = Field(decimal_places=2, max_digits=15)
    id_dependencia: int
    dependencia_nombre: Optional[str] = None
