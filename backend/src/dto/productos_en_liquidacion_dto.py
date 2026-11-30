from sqlmodel import SQLModel, Field
from typing import Optional, TYPE_CHECKING
from datetime import datetime
from decimal import Decimal
from pydantic import field_validator

from src.core.rounding import round_to_two_decimals

TIPOS_COMPRA_VALIDOS = {"FACTURA", "VENTA_EFECTIVO", "ANEXO", "COMPRA VENTA"}

if TYPE_CHECKING:
    from .productos_dto import ProductoSimpleRead
    from .monedas_dto import MonedaRead


class ProductosEnLiquidacionBase(SQLModel):
    @field_validator("cantidad", mode="before")
    @classmethod
    def redondear_cantidad(cls, value):
        return round_to_two_decimals(value) if value is not None else None

    id_producto: int = Field(gt=0)
    cantidad: Decimal = Field(gt=0, decimal_places=2, max_digits=15)
    precio: Decimal = Field(ge=0)
    id_moneda: int = Field(gt=0)
    tipo_compra: str
    id_factura: Optional[int] = None
    id_venta_efectivo: Optional[int] = None
    id_anexo: Optional[int] = None
    liquidada: bool = False

    @field_validator("tipo_compra")
    @classmethod
    def validar_tipo_compra(cls, v: str) -> str:
        if v not in TIPOS_COMPRA_VALIDOS:
            raise ValueError(f"tipo_compra debe ser uno de {TIPOS_COMPRA_VALIDOS}")
        return v


class ProductosEnLiquidacionCreate(ProductosEnLiquidacionBase):
    pass


class AnexoSimpleRead(SQLModel):
    id_anexo: int
    nombre_anexo: str


class FacturaInfo(SQLModel):
    id_factura: int
    codigo_factura: str
    monto: float
    pagado: float
    esta_pagada: bool


class ProductosEnLiquidacionRead(ProductosEnLiquidacionBase):
    id_producto_en_liquidacion: int
    codigo: str
    fecha: datetime
    fecha_liquidacion: Optional[datetime] = None
    producto: Optional["ProductoSimpleRead"] = None
    moneda: Optional["MonedaRead"] = None
    cantidad_original: Optional[Decimal] = Field(
        default=None, decimal_places=2, max_digits=15
    )
    cantidad_liquidada: Optional[Decimal] = Field(
        default=None, decimal_places=2, max_digits=15
    )
    id_cliente: Optional[int] = None
    anexo: Optional["AnexoSimpleRead"] = None
    info_factura: Optional[FacturaInfo] = None


class ProductosEnLiquidacionUpdate(SQLModel):
    @field_validator("cantidad", mode="before")
    @classmethod
    def redondear_cantidad(cls, value):
        return round_to_two_decimals(value) if value is not None else None

    cantidad: Optional[Decimal] = Field(
        default=None, gt=0, decimal_places=2, max_digits=15
    )
    precio: Optional[Decimal] = Field(default=None, ge=0)
    id_moneda: Optional[int] = Field(default=None, gt=0)
    liquidada: Optional[bool] = None
    fecha_liquidacion: Optional[datetime] = None


# Rebuild forward references
from .productos_dto import ProductoSimpleRead  # noqa: E402
from .monedas_dto import MonedaRead  # noqa: E402

AnexoSimpleRead.model_rebuild()
FacturaInfo.model_rebuild()
ProductosEnLiquidacionRead.model_rebuild()
