from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, TYPE_CHECKING
from decimal import Decimal
from sqlalchemy import Index, UniqueConstraint

if TYPE_CHECKING:
    from .anexo import Anexo
    from .producto import Productos
    from .moneda import Moneda
    from .precio_item_anexo import PrecioItemAnexo


class ItemAnexo(SQLModel, table=True):
    __tablename__ = "item_anexo"
    __table_args__ = (
        Index("idx_item_anexo_anexo", "id_anexo"),
        Index("idx_item_anexo_producto", "id_producto"),
        UniqueConstraint(
            "id_item_anexo", "id_producto",
            name="uq_item_anexo_id_producto",
        ),
        UniqueConstraint(
            "id_item_anexo", "id_producto", "id_anexo",
            name="uq_item_anexo_id_producto_anexo",
        ),
    )

    id_item_anexo: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    id_anexo: int = Field(foreign_key="anexo.id_anexo")
    id_producto: int = Field(foreign_key="productos.id_producto")
    entrada: Decimal = Field(default=Decimal("1.00"), decimal_places=2, max_digits=15)
    vendido: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=15, sa_column_kwargs={"server_default": "0.00"})
    precio_compra: Decimal = Field(decimal_places=2, max_digits=15)
    precio_venta: Decimal = Field(decimal_places=2, max_digits=15)
    id_moneda: int = Field(foreign_key="moneda.id_moneda")
    codigo: Optional[str] = Field(default=None, max_length=50)
    a_vender: bool = Field(default=False)

    anexo: "Anexo" = Relationship(back_populates="items_anexo")
    producto: "Productos" = Relationship(back_populates="items_anexo")
    moneda: "Moneda" = Relationship(back_populates="items_anexo")
    precios: List["PrecioItemAnexo"] = Relationship(back_populates="item_anexo")
