from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING
from decimal import Decimal
from sqlalchemy import Index

if TYPE_CHECKING:
    from .contrato import VentaEfectivo
    from .producto import Productos
    from .moneda import Moneda


class ItemVentaEfectivo(SQLModel, table=True):
    __tablename__ = "item_venta_efectivo"
    __table_args__ = (
        Index("idx_item_venta_efectivo_producto", "id_producto"),
        Index("idx_item_venta_efectivo_venta", "id_venta_efectivo"),
        Index("ix_item_venta_efectivo_item_anexo", "id_item_anexo"),
    )

    id_item_venta_efectivo: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    id_venta_efectivo: int = Field(foreign_key="venta_efectivo.id_venta_efectivo")
    id_producto: int = Field(foreign_key="productos.id_producto")
    cantidad: Decimal = Field(default=Decimal("1.00"), decimal_places=2, max_digits=15)
    precio_compra: Decimal = Field(decimal_places=2, max_digits=15)
    precio_venta: Decimal = Field(decimal_places=2, max_digits=15)
    id_moneda: int = Field(foreign_key="moneda.id_moneda")
    codigo: Optional[str] = Field(default=None, max_length=100)
    id_anexo: Optional[int] = Field(
        default=None, foreign_key="anexo.id_anexo", nullable=True
    )
    id_item_anexo: Optional[int] = Field(default=None, foreign_key="item_anexo.id_item_anexo")

    venta_efectivo: "VentaEfectivo" = Relationship(
        back_populates="items_venta_efectivo"
    )
    producto: "Productos" = Relationship(back_populates="items_venta_efectivo")
    moneda: "Moneda" = Relationship(back_populates="items_venta_efectivo")
