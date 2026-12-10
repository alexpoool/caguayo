from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING
from sqlalchemy import Index

if TYPE_CHECKING:
    from .dependencia import Dependencia
    from .cliente import Cliente
    from .moneda import Moneda
    from .tipo_cuenta import TipoCuenta


class Cuenta(SQLModel, table=True):
    __tablename__ = "cuenta"
    __table_args__ = (
        Index("idx_cuenta_cliente", "id_cliente"),
        Index("idx_cuenta_dependencia", "id_dependencia"),
    )

    id_cuenta: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    id_cliente: Optional[int] = Field(default=None, foreign_key="clientes.id_cliente")
    id_dependencia: Optional[int] = Field(
        default=None, foreign_key="dependencia.id_dependencia"
    )
    id_moneda: Optional[int] = Field(default=None, foreign_key="moneda.id_moneda")
    id_tipo_cuenta: Optional[int] = Field(default=None, foreign_key="tipo_cuenta.id_tipo_cuenta", ondelete="RESTRICT")
    titular: str = Field(max_length=150)
    banco: str = Field(max_length=100)
    sucursal: Optional[int] = None
    numero_cuenta: str = Field(max_length=50)
    direccion: str = Field(max_length=255)

    dependencia: Optional["Dependencia"] = Relationship(back_populates="cuentas")
    cliente: Optional["Cliente"] = Relationship(back_populates="cuentas")
    moneda: Optional["Moneda"] = Relationship(back_populates="cuentas")
    tipo_cuenta: Optional["TipoCuenta"] = Relationship(back_populates="cuentas")
