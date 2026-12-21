from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    UniqueConstraint,
    func,
    text,
)
from sqlmodel import Field, SQLModel


class Stock(SQLModel, table=True):
    """Existencia actual por producto, dependencia física y origen comercial."""

    __tablename__ = "stock"
    __table_args__ = (
        UniqueConstraint(
            "id_producto",
            "id_dependencia",
            "id_item_anexo",
            name="uq_stock_producto_dependencia_origen",
        ),
        ForeignKeyConstraint(
            ["id_item_anexo", "id_producto"],
            ["item_anexo.id_item_anexo", "item_anexo.id_producto"],
            name="fk_stock_item_anexo_producto",
            ondelete="RESTRICT",
        ),
        CheckConstraint("cantidad >= 0", name="ck_stock_cantidad_no_negativa"),
        Index("ix_stock_producto_dependencia", "id_producto", "id_dependencia"),
        Index("ix_stock_item_anexo", "id_item_anexo"),
    )

    id_stock: Optional[int] = Field(default=None, primary_key=True)
    id_producto: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("productos.id_producto", name="fk_stock_producto"),
            nullable=False,
        )
    )
    id_dependencia: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("dependencia.id_dependencia", name="fk_stock_dependencia"),
            nullable=False,
        )
    )
    id_item_anexo: int = Field(nullable=False)
    cantidad: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(
            Numeric(15, 2),
            nullable=False,
            default=Decimal("0.00"),
            server_default=text("0.00"),
        ),
    )
    actualizado_en: datetime = Field(
        default_factory=datetime.utcnow,
        sa_column=Column(
            DateTime(timezone=False),
            nullable=False,
            default=datetime.utcnow,
            server_default=func.now(),
        ),
    )
