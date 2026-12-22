from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import CheckConstraint, Column, Date, DateTime, ForeignKey, Index, Numeric, String, Text, UniqueConstraint, event, text
from sqlmodel import Field, SQLModel


def _registrar_funcionalidades_pagos(target, connection, **kwargs):
    if connection.dialect.has_table(connection, "funcionalidad"):
        connection.execute(text("""
            INSERT INTO funcionalidad (nombre)
            VALUES ('pagos_consultar'), ('pagos_registrar')
            ON CONFLICT (nombre) DO NOTHING
        """))


event.listen(SQLModel.metadata, "after_create", _registrar_funcionalidades_pagos)


class Pago(SQLModel, table=True):
    """Dinero efectivamente recibido de un cliente; no pertenece a una factura concreta."""
    __tablename__ = "pago"
    __table_args__ = (
        CheckConstraint("monto > 0", name="ck_pago_monto_positivo"),
        Index("idx_pago_cliente_moneda_fecha", "id_cliente", "id_moneda", "fecha"),
    )

    id_pago: Optional[int] = Field(default=None, primary_key=True)
    id_cliente: int = Field(sa_column=Column(ForeignKey("clientes.id_cliente", ondelete="RESTRICT"), nullable=False))
    id_moneda: int = Field(sa_column=Column(ForeignKey("moneda.id_moneda", ondelete="RESTRICT"), nullable=False))
    fecha: date = Field(default_factory=date.today, sa_column=Column(Date, nullable=False))
    monto: Decimal = Field(sa_column=Column(Numeric(15, 2), nullable=False))
    tipo_pago: str = Field(default="TRANSFERENCIA", max_length=50)
    referencia: str = Field(sa_column=Column(String(100), nullable=False))
    referencia_normalizada: str = Field(sa_column=Column(String(100), nullable=False, unique=True))
    clave_idempotencia: str = Field(sa_column=Column(String(100), nullable=False, unique=True))
    observaciones: Optional[str] = Field(default=None, sa_column=Column(Text))
    estado: str = Field(default="APLICADO", max_length=20)
    id_usuario: int = Field(sa_column=Column(ForeignKey("usuarios.id_usuario", ondelete="RESTRICT"), nullable=False))
    creado_en: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), sa_column=Column(DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")))


class FacturaCobro(SQLModel, table=True):
    """Obligación cobrable que envuelve una factura de proyecto o de servicio."""
    __tablename__ = "factura_cobro"
    __table_args__ = (
        CheckConstraint(
            "(tipo_origen = 'FACTURA' AND id_factura IS NOT NULL AND id_factura_servicio IS NULL) OR "
            "(tipo_origen = 'FACTURA_SERVICIO' AND id_factura IS NULL AND id_factura_servicio IS NOT NULL)",
            name="ck_factura_cobro_origen_exclusivo",
        ),
        UniqueConstraint("id_factura", name="uq_factura_cobro_factura"),
        UniqueConstraint("id_factura_servicio", name="uq_factura_cobro_factura_servicio"),
    )

    id_factura_cobro: Optional[int] = Field(default=None, primary_key=True)
    tipo_origen: str = Field(max_length=30)
    id_factura: Optional[int] = Field(default=None, foreign_key="factura.id_factura")
    id_factura_servicio: Optional[int] = Field(default=None, foreign_key="factura_servicio.id_factura_servicio")


class DistribucionPago(SQLModel, table=True):
    """Aplicación inmutable de una parte de un pago a una obligación cobrable."""
    __tablename__ = "distribucion_pago"
    __table_args__ = (
        CheckConstraint("monto_aplicado > 0", name="ck_distribucion_pago_monto_positivo"),
        UniqueConstraint("id_pago", "id_factura_cobro", name="uq_distribucion_pago_pago_factura"),
        UniqueConstraint("clave_idempotencia", name="uq_distribucion_pago_idempotencia"),
        Index("idx_distribucion_pago_factura_cobro", "id_factura_cobro"),
    )

    id_distribucion: Optional[int] = Field(default=None, primary_key=True)
    id_pago: int = Field(foreign_key="pago.id_pago")
    id_factura_cobro: int = Field(foreign_key="factura_cobro.id_factura_cobro")
    monto_aplicado: Decimal = Field(sa_column=Column(Numeric(15, 2), nullable=False))
    fecha_aplicacion: date = Field(default_factory=date.today)
    clave_idempotencia: str = Field(max_length=150)
    id_usuario: int = Field(foreign_key="usuarios.id_usuario")
    creado_en: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), sa_column=Column(DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")))


class DevolucionPago(SQLModel, table=True):
    """Obligación de devolver dinero de un pago; su estado deriva de las entregas."""
    __tablename__ = "devolucion_pago"
    __table_args__ = (
        CheckConstraint("monto > 0", name="ck_devolucion_pago_monto_positivo"),
        Index("idx_devolucion_pago_pago", "id_pago"),
    )
    id_devolucion: Optional[int] = Field(default=None, primary_key=True)
    id_pago: int = Field(foreign_key="pago.id_pago")
    tipo: str = Field(default="PARCIAL", max_length=20)
    fecha: date = Field(sa_column=Column(Date, nullable=False))
    monto: Decimal = Field(sa_column=Column(Numeric(15, 2), nullable=False))
    razon: str = Field(sa_column=Column(Text, nullable=False))
    id_usuario: int = Field(foreign_key="usuarios.id_usuario")
    creado_en: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), sa_column=Column(DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")))


class ReversionDistribucionPago(SQLModel, table=True):
    """Importe de una aplicación original que queda revertido por una devolución."""
    __tablename__ = "reversion_distribucion_pago"
    __table_args__ = (
        CheckConstraint("monto_revertido > 0", name="ck_reversion_pago_monto_positivo"),
        UniqueConstraint("id_devolucion", "id_distribucion", name="uq_reversion_devolucion_distribucion"),
        Index("idx_reversion_distribucion", "id_distribucion"),
    )
    id_reversion: Optional[int] = Field(default=None, primary_key=True)
    id_devolucion: int = Field(foreign_key="devolucion_pago.id_devolucion")
    id_distribucion: int = Field(foreign_key="distribucion_pago.id_distribucion")
    monto_revertido: Decimal = Field(sa_column=Column(Numeric(15, 2), nullable=False))


class EntregaDevolucion(SQLModel, table=True):
    """Entrega material de dinero ya ejecutada; no existe estado de intento."""
    __tablename__ = "entrega_devolucion"
    __table_args__ = (
        CheckConstraint("monto > 0", name="ck_entrega_devolucion_monto_positivo"),
        Index("idx_entrega_devolucion_devolucion", "id_devolucion"),
    )
    id_entrega: Optional[int] = Field(default=None, primary_key=True)
    id_devolucion: int = Field(foreign_key="devolucion_pago.id_devolucion")
    fecha: date = Field(sa_column=Column(Date, nullable=False))
    monto: Decimal = Field(sa_column=Column(Numeric(15, 2), nullable=False))
    tipo_pago: str = Field(default="TRANSFERENCIA", max_length=50)
    referencia: Optional[str] = Field(default=None, sa_column=Column(String(100)))
    observaciones: Optional[str] = Field(default=None, sa_column=Column(Text))
    id_usuario: int = Field(foreign_key="usuarios.id_usuario")
    creado_en: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), sa_column=Column(DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")))
