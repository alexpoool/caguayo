from sqlmodel import SQLModel, Field
from typing import Optional, List
from datetime import date
from decimal import Decimal
from pydantic import field_validator
from src.dto.productos_dto import ProductoSimpleRead
from src.core.rounding import round_to_two_decimals


class ItemOfertaTiendaBase(SQLModel):
    @field_validator("cantidad", mode="before")
    @classmethod
    def redondear_cantidad(cls, value):
        return round_to_two_decimals(value) if value is not None else None

    id_producto: int = Field(gt=0)
    cantidad: Decimal = Field(gt=0, decimal_places=2, max_digits=15)
    precio_venta: Decimal = Field(ge=0)
    id_moneda: int = Field(gt=0)
    codigo: Optional[str] = None


class ItemOfertaTiendaCreate(ItemOfertaTiendaBase):
    id_anexo: Optional[int] = None
    id_item_anexo: Optional[int] = None


class ItemOfertaTiendaRead(ItemOfertaTiendaBase):
    id_item_oferta_tienda: int
    id_oferta_tienda: int
    precio_compra: Decimal
    id_anexo: Optional[int] = None
    id_item_anexo: Optional[int] = None
    producto: Optional[ProductoSimpleRead] = None


class OfertaTiendaBase(SQLModel):
    id_contrato: int = Field(gt=0)
    codigo_oferta: Optional[str] = Field(default=None, min_length=1)
    descripcion: Optional[str] = None
    observaciones: Optional[str] = None
    fecha: date
    monto: Decimal = Field(default=Decimal("0.00"), ge=0)


class OfertaTiendaCreate(OfertaTiendaBase):
    id_moneda: Optional[int] = None
    items: Optional[List[ItemOfertaTiendaCreate]] = None
    monto: Optional[Decimal] = Field(default=None, ge=0)


class OfertaTiendaRead(OfertaTiendaBase):
    id_oferta_tienda: int
    estado: str = "ACTIVA"
    id_factura: Optional[int] = None
    # Documento generado al convertir la oferta (factura o pre-factura)
    tipo_factura: Optional[str] = None
    codigo_factura: Optional[str] = None


class OfertaTiendaReadWithDetails(OfertaTiendaRead):
    items: Optional[List[ItemOfertaTiendaRead]] = None


class OfertaTiendaUpdate(SQLModel):
    id_contrato: Optional[int] = Field(default=None, gt=0)
    codigo_oferta: Optional[str] = Field(default=None, min_length=1)
    descripcion: Optional[str] = None
    observaciones: Optional[str] = None
    fecha: Optional[date] = None
    monto: Optional[Decimal] = Field(default=None, ge=0)
    items: Optional[List[ItemOfertaTiendaCreate]] = None
