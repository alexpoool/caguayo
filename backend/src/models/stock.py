from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import CheckConstraint, Index, UniqueConstraint
from sqlmodel import Field, SQLModel


class Stock(SQLModel, table=True):
    """Existencia actual por producto, dependencia física y origen comercial."""

    __tablename__ = "stock"
    __table_args__ = (
        UniqueConstraint(
            "id_dependencia", "id_item_anexo",
            name="uq_stock_dependencia_item_anexo",
        ),
        CheckConstraint("cantidad >= 0", name="ck_stock_cantidad_no_negativa"),
        Index("ix_stock_producto_dependencia", "id_producto", "id_dependencia"),
        Index("ix_stock_item_anexo", "id_item_anexo"),
    )

    id_stock: Optional[int] = Field(default=None, primary_key=True)
    id_producto: int = Field(foreign_key="productos.id_producto")
    id_dependencia: int = Field(foreign_key="dependencia.id_dependencia")
    id_item_anexo: int = Field(foreign_key="item_anexo.id_item_anexo")
    cantidad: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=15)
    actualizado_en: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )
