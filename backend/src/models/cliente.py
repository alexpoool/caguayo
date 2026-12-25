from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import CheckConstraint, Column, String, Index
from datetime import date

if TYPE_CHECKING:
    from .venta import Ventas
    from .compra import Compra
    from .convenio import Convenio
    from .movimiento import Movimiento
    from .cuenta import Cuenta
    from .cliente_natural import ClienteNatural
    from .cliente_juridica import ClienteJuridica
    from .cliente_tcp import ClienteTCP
    from .dependencia import Provincia, Municipio
    from .contrato import Contrato


class Cliente(SQLModel, table=True):
    __tablename__ = "clientes"
    __table_args__ = (
        CheckConstraint(
            "plazo_pago_dias IS NULL OR plazo_pago_dias > 0",
            name="ck_clientes_plazo_pago_positivo",
        ),
        Index("idx_clientes_codigo", "codigo"),
        Index("idx_clientes_nit", "nit"),
        Index("idx_convenio_cliente", "id_cliente"),
        Index("idx_clientes_relacion_persona", "tipo_relacion", "tipo_persona"),
    )

    id_cliente: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    nombre: str = Field(max_length=200)
    tipo_persona: str = Field(sa_column=Column(String(20)))  # NATURAL, JURIDICA, TCP
    nit: str = Field(max_length=20, unique=True)
    telefono: Optional[str] = Field(default=None, max_length=20)
    email: Optional[str] = Field(default=None, max_length=100)
    fax: Optional[str] = Field(default=None, max_length=20)
    web: Optional[str] = Field(default=None, max_length=100)
    id_provincia: Optional[int] = Field(
        default=None, foreign_key="provincia.id_provincia"
    )
    id_municipio: Optional[int] = Field(
        default=None, foreign_key="municipio.id_municipio"
    )
    codigo: str = Field(max_length=50, unique=True)
    codigo_postal: Optional[str] = Field(default=None, max_length=10)
    direccion: str = Field(sa_column=Column(String))
    tipo_relacion: str = Field(max_length=20)  # CLIENTE, PROVEEDOR, AMBAS
    estado: str = Field(max_length=20)  # ACTIVO, INACTIVO
    fecha_registro: date = Field(default=date.today())
    # Plazo predeterminado para nuevas facturas de servicios. NULL = sin plazo.
    plazo_pago_dias: Optional[int] = Field(default=None, ge=1)

    # Marcaje de datos que necesitaron un arreglo para migrarse: `valido` es
    # False cuando el registro entró con algún campo corregido, y `campo`/`razon`
    # indican cuál y por qué, para que se corrija a mano.
    #
    # El `server_default` no sobra: `default=True` sólo lo aplica Python cuando
    # el INSERT pasa por SQLModel. Un INSERT en crudo —el ETL lo hace así— se
    # lleva un NOT NULL sin valor. Además `alembic/env.py` crea las tablas de una
    # base nueva desde esta metadata y luego salta las migraciones, así que el
    # `ALTER COLUMN ... SET DEFAULT` de add_validacion_migracion.py nunca llega a
    # correr y la columna salía sin default en toda instalación nueva.
    valido: bool = Field(
        default=True, sa_column_kwargs={"server_default": "TRUE"}
    )
    campo: Optional[str] = Field(default=None, max_length=50)
    razon: Optional[str] = Field(default=None)

    provincia: Optional["Provincia"] = Relationship(
        back_populates="clientes",
        sa_relationship_kwargs={
            "foreign_keys": "Cliente.id_provincia",
        },
    )
    municipio: Optional["Municipio"] = Relationship(
        back_populates="clientes",
        sa_relationship_kwargs={
            "foreign_keys": "Cliente.id_municipio",
        },
    )
    ventas: List["Ventas"] = Relationship(
        back_populates="cliente",
        sa_relationship_kwargs={"passive_deletes": True},
    )
    compras: List["Compra"] = Relationship(
        back_populates="cliente",
        sa_relationship_kwargs={"passive_deletes": True},
    )
    convenios: List["Convenio"] = Relationship(
        back_populates="cliente",
        sa_relationship_kwargs={"passive_deletes": True},
    )
    movimientos: List["Movimiento"] = Relationship(back_populates="cliente")
    cuentas: List["Cuenta"] = Relationship(
        back_populates="cliente",
        sa_relationship_kwargs={"passive_deletes": True},
    )
    cliente_natural: Optional["ClienteNatural"] = Relationship(back_populates="cliente")
    cliente_juridica: Optional["ClienteJuridica"] = Relationship(
        back_populates="cliente"
    )
    cliente_tcp: Optional["ClienteTCP"] = Relationship(back_populates="cliente")
    contratos: List["Contrato"] = Relationship(
        back_populates="cliente",
        sa_relationship_kwargs={"passive_deletes": True},
    )
