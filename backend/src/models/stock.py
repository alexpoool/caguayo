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
    func,
    text,
)
from sqlmodel import Field, SQLModel


class Stock(SQLModel, table=True):
    """Existencia por producto, dependencia física y anexo de origen.

    id_item_anexo solo se informa cuando el origen utiliza un artículo
    comercial de item_anexo. El inventario propio puede usar únicamente
    id_anexo (normalmente el anexo interno ID 1).
    """

    __tablename__ = "stock"
    __table_args__ = (
        ForeignKeyConstraint(
            ["id_item_anexo", "id_producto", "id_anexo"],
            [
                "item_anexo.id_item_anexo",
                "item_anexo.id_producto",
                "item_anexo.id_anexo",
            ],
            name="fk_stock_item_anexo_producto_anexo",
            ondelete="RESTRICT",
        ),
        CheckConstraint("cantidad >= 0", name="ck_stock_cantidad_no_negativa"),
        # Un registro sin item_anexo se identifica por producto+dependencia+anexo.
        Index(
            "uq_stock_producto_dependencia_anexo_sin_item",
            "id_producto",
            "id_dependencia",
            "id_anexo",
            unique=True,
            postgresql_where=text("id_item_anexo IS NULL"),
        ),
        # Un registro comercial se identifica por el item_anexo exacto.
        Index(
            "uq_stock_producto_dependencia_item_anexo",
            "id_producto",
            "id_dependencia",
            "id_item_anexo",
            unique=True,
            postgresql_where=text("id_item_anexo IS NOT NULL"),
        ),
        Index("ix_stock_producto_dependencia", "id_producto", "id_dependencia"),
        Index("ix_stock_anexo", "id_anexo"),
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
    id_anexo: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("anexo.id_anexo", name="fk_stock_anexo"),
            nullable=False,
        )
    )
    id_item_anexo: Optional[int] = Field(default=None)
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
