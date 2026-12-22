from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import Index

if TYPE_CHECKING:
    from .dependencia import Dependencia
    from .producto import Productos
    from .cliente import Cliente
    from .moneda import Moneda


class TipoMovimiento(SQLModel, table=True):
    __tablename__ = "tipo_movimiento"

    id_tipo_movimiento: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    tipo: str = Field(max_length=20, unique=True)
    factor: int = Field(default=1)

    movimientos: List["Movimiento"] = Relationship(back_populates="tipo_movimiento")


class Movimiento(SQLModel, table=True):
    __tablename__ = "movimiento"
    __table_args__ = (
        Index("idx_movimiento_cliente", "id_cliente"),
        Index("idx_movimiento_codigo", "codigo"),
        Index("idx_movimiento_convenio", "id_convenio"),
        Index("idx_movimiento_dependencia", "id_dependencia"),
        Index("idx_movimiento_estado", "estado"),
        Index("idx_movimiento_fecha", "fecha"),
        Index("idx_movimiento_producto", "id_producto"),
        Index("idx_movimiento_tipo", "id_tipo_movimiento"),
        Index("idx_movimiento_dependencia_estado_fecha", "id_dependencia", "estado", "fecha"),
        Index("idx_movimiento_producto_estado", "id_producto", "estado"),
    )

    id_movimiento: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    id_tipo_movimiento: int = Field(foreign_key="tipo_movimiento.id_tipo_movimiento")
    id_dependencia: int = Field(foreign_key="dependencia.id_dependencia")
    id_anexo: Optional[int] = Field(default=None, foreign_key="anexo.id_anexo")
    # Cuando esta presente, la devolucion ya desconto `entrada` de ese item al
    # crearse: confirmar no debe volver a aplicarlo y cancelar/eliminar deben
    # restaurarla. Sin FK a proposito (ver migracion add_id_item_anexo_to_movimiento).
    id_item_anexo: Optional[int] = Field(default=None)
    id_producto: int = Field(foreign_key="productos.id_producto")
    cantidad: Decimal = Field(decimal_places=2, max_digits=15)
    fecha: datetime = Field(default_factory=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    observacion: Optional[str] = None
    id_liquidacion: Optional[int] = Field(
        default=None, foreign_key="liquidacion.id_liquidacion"
    )
    estado: str = Field(default="pendiente", max_length=20)
    stock_aplicado: bool = Field(default=False)
    codigo: Optional[str] = Field(default=None, max_length=100)
    id_convenio: Optional[int] = Field(default=None, foreign_key="convenio.id_convenio")
    id_cliente: Optional[int] = Field(default=None, foreign_key="clientes.id_cliente")
    precio_compra: Optional[Decimal] = Field(
        default=None, decimal_places=2, max_digits=15
    )
    moneda_compra: Optional[int] = Field(default=None, foreign_key="moneda.id_moneda")
    precio_venta: Optional[Decimal] = Field(
        default=None, decimal_places=2, max_digits=15
    )
    moneda_venta: Optional[int] = Field(default=None, foreign_key="moneda.id_moneda")
    id_factura: Optional[int] = Field(default=None, foreign_key="factura.id_factura")
    id_venta_efectivo: Optional[int] = Field(
        default=None, foreign_key="venta_efectivo.id_venta_efectivo"
    )
    id_contrato: Optional[int] = Field(default=None, foreign_key="contrato.id_contrato")

    tipo_movimiento: TipoMovimiento = Relationship(back_populates="movimientos")
    dependencia: "Dependencia" = Relationship(back_populates="movimientos")
    producto: "Productos" = Relationship(back_populates="movimientos")
    cliente: Optional["Cliente"] = Relationship(back_populates="movimientos")
    moneda_compra_rel: Optional["Moneda"] = Relationship(
        back_populates="movimientos_compra",
        sa_relationship_kwargs={"foreign_keys": "Movimiento.moneda_compra"},
    )
    moneda_venta_rel: Optional["Moneda"] = Relationship(
        back_populates="movimientos_venta",
        sa_relationship_kwargs={"foreign_keys": "Movimiento.moneda_venta"},
    )
