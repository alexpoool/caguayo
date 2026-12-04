from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, TYPE_CHECKING

if TYPE_CHECKING:
    from .cuenta import Cuenta
    from .cuenta_dependencia import CuentaDependencia


class TipoCuenta(SQLModel, table=True):
    __tablename__ = "tipo_cuenta"

    id_tipo_cuenta: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=100, unique=True, index=True)
    descripcion: Optional[str] = None

    cuentas: List["Cuenta"] = Relationship(back_populates="tipo_cuenta")
    cuentas_dependencias: List["CuentaDependencia"] = Relationship(back_populates="tipo_cuenta")
