from sqlmodel import SQLModel, Field, Relationship

from typing import Optional, List, TYPE_CHECKING
from decimal import Decimal
from sqlalchemy import Index

if TYPE_CHECKING:
    from .categoria import Subcategorias
    from .moneda import Moneda
    from .movimiento import Movimiento
    from .detalle_venta import DetalleVenta
    from .detalle_compra import DetalleCompra
    from .item_anexo import ItemAnexo
    from .item_factura import ItemFactura
    from .item_venta_efectivo import ItemVentaEfectivo


class Productos(SQLModel, table=True):
    __tablename__ = "productos"
    __table_args__ = (
        Index("idx_productos_codigo", "codigo"),
        Index("idx_productos_subcategoria", "id_subcategoria"),
    )

    id_producto: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    codigo: Optional[str] = Field(default=None, max_length=50, unique=True)
    id_subcategoria: int = Field(foreign_key="subcategorias.id_subcategoria")
    nombre: str = Field(max_length=150)
    descripcion: Optional[str] = None
    moneda_compra: int = Field(foreign_key="moneda.id_moneda")
    precio_compra: Decimal = Field(decimal_places=2, max_digits=38)
    moneda_venta: int = Field(foreign_key="moneda.id_moneda")
    precio_venta: Decimal = Field(decimal_places=2, max_digits=38)
    precio_minimo: Decimal = Field(decimal_places=2, max_digits=38)

    # Relaciones
    subcategoria: "Subcategorias" = Relationship(back_populates="productos")
    moneda_compra_rel: "Moneda" = Relationship(
        back_populates="productos_compra",
        sa_relationship_kwargs={"foreign_keys": "Productos.moneda_compra"},
    )
    moneda_venta_rel: "Moneda" = Relationship(
        back_populates="productos_venta",
        sa_relationship_kwargs={"foreign_keys": "Productos.moneda_venta"},
    )
    movimientos: List["Movimiento"] = Relationship(back_populates="producto")
    detalles_venta: List["DetalleVenta"] = Relationship(back_populates="producto")
    detalles_compra: List["DetalleCompra"] = Relationship(back_populates="producto")
    items_anexo: List["ItemAnexo"] = Relationship(back_populates="producto")
    items_factura: List["ItemFactura"] = Relationship(back_populates="producto")
    items_venta_efectivo: List["ItemVentaEfectivo"] = Relationship(
        back_populates="producto"
    )
