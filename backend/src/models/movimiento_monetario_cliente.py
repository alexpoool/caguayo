"""Operaciones monetarias pendientes de clientes para el circuito de facturación de servicios.

Los pagos confirmados y las devoluciones ejecutadas permanecen en sus entidades
económicas originales. Esta entidad conserva únicamente el ciclo de vida de
operaciones pendientes/manuales y enlaza la confirmación con su registro fuente.
"""
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    CheckConstraint, Column, Date, DateTime, ForeignKey, Index,
    Numeric, String, Text, UniqueConstraint, text,
)
from sqlmodel import Field, SQLModel


class MovimientoMonetarioCliente(SQLModel, table=True):
    __tablename__ = "movimiento_monetario_cliente"
    __table_args__ = (
        CheckConstraint("monto > 0", name="ck_mov_monetario_cliente_monto"),
        CheckConstraint(
            "tipo IN ('ENTRADA', 'SALIDA')",
            name="ck_mov_monetario_cliente_tipo",
        ),
        CheckConstraint(
            "estado IN ('PENDIENTE', 'CONFIRMADO', 'RECHAZADO', 'ANULADO')",
            name="ck_mov_monetario_cliente_estado",
        ),
        CheckConstraint(
            "tipo <> 'ENTRADA' OR id_factura_servicio IS NOT NULL",
            name="ck_mov_monetario_entrada_factura_servicio",
        ),
        UniqueConstraint("clave_idempotencia", name="uq_mov_monetario_cliente_idempotencia"),
        Index(
            "idx_mov_monetario_cliente_fecha",
            "id_cliente", "fecha_efectiva", "creado_en",
        ),
        Index(
            "idx_mov_monetario_cliente_estado",
            "id_cliente", "estado", "tipo",
        ),
    )

    id_movimiento: Optional[int] = Field(default=None, primary_key=True)
    id_cliente: int = Field(
        sa_column=Column(
            ForeignKey("clientes.id_cliente", ondelete="RESTRICT"),
            nullable=False,
        )
    )
    id_moneda: int = Field(
        sa_column=Column(
            ForeignKey("moneda.id_moneda", ondelete="RESTRICT"),
            nullable=False,
        )
    )
    id_factura_servicio: Optional[int] = Field(
        default=None,
        sa_column=Column(
            ForeignKey("factura_servicio.id_factura_servicio", ondelete="RESTRICT"),
            nullable=True,
        ),
    )
    # ENTRADA: pago generado. SALIDA: pago original cuya devolución se registra.
    id_pago: Optional[int] = Field(
        default=None,
        sa_column=Column(
            ForeignKey("pago.id_pago", ondelete="RESTRICT"),
            nullable=True,
        ),
    )
    id_devolucion: Optional[int] = Field(
        default=None,
        sa_column=Column(ForeignKey("devolucion_pago.id_devolucion", ondelete="RESTRICT"), nullable=True),
    )
    id_pago_compensatorio: Optional[int] = Field(
        default=None,
        sa_column=Column(ForeignKey("pago.id_pago", ondelete="RESTRICT"), nullable=True),
    )
    id_usuario_anulador: Optional[int] = Field(default=None, foreign_key="usuarios.id_usuario")
    anulado_en: Optional[datetime] = Field(default=None, sa_column=Column(DateTime(timezone=True), nullable=True))
    motivo_anulacion: Optional[str] = Field(default=None, sa_column=Column(Text))
    tipo: str = Field(sa_column=Column(String(10), nullable=False))
    estado: str = Field(default="PENDIENTE", sa_column=Column(String(20), nullable=False))
    concepto: str = Field(sa_column=Column(Text, nullable=False))
    monto: Decimal = Field(sa_column=Column(Numeric(15, 2), nullable=False))
    fecha_efectiva: date = Field(sa_column=Column(Date, nullable=False))
    fecha_prevista: Optional[date] = Field(default=None, sa_column=Column(Date, nullable=True))
    medio_pago: str = Field(default="TRANSFERENCIA", max_length=50)
    referencia: Optional[str] = Field(default=None, sa_column=Column(String(150)))
    justificante: str = Field(sa_column=Column(Text, nullable=False))
    origen: Optional[str] = Field(default=None, sa_column=Column(Text))
    destino: Optional[str] = Field(default=None, sa_column=Column(Text))
    clave_idempotencia: str = Field(sa_column=Column(String(120), nullable=False))
    id_usuario_creador: int = Field(foreign_key="usuarios.id_usuario")
    id_usuario_confirmador: Optional[int] = Field(default=None, foreign_key="usuarios.id_usuario")
    confirmado_en: Optional[datetime] = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    id_usuario_rechazo: Optional[int] = Field(default=None, foreign_key="usuarios.id_usuario")
    rechazado_en: Optional[datetime] = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    motivo_rechazo: Optional[str] = Field(default=None, sa_column=Column(Text))
    creado_en: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            DateTime(timezone=True), nullable=False,
            server_default=text("CURRENT_TIMESTAMP"),
        ),
    )


class MovimientoMonetarioClienteEvento(SQLModel, table=True):
    """Historial append-only de transiciones del movimiento monetario."""
    __tablename__ = "movimiento_monetario_cliente_evento"
    __table_args__ = (
        Index("idx_mov_cliente_evento_movimiento", "id_movimiento", "creado_en"),
    )

    id_evento: Optional[int] = Field(default=None, primary_key=True)
    id_movimiento: int = Field(foreign_key="movimiento_monetario_cliente.id_movimiento")
    evento: str = Field(sa_column=Column(String(20), nullable=False))
    estado_anterior: str = Field(sa_column=Column(String(20), nullable=False))
    estado_nuevo: str = Field(sa_column=Column(String(20), nullable=False))
    motivo: Optional[str] = Field(default=None, sa_column=Column(Text))
    id_pago_generado: Optional[int] = Field(default=None, foreign_key="pago.id_pago")
    id_devolucion_generada: Optional[int] = Field(default=None, foreign_key="devolucion_pago.id_devolucion")
    id_pago_compensatorio: Optional[int] = Field(default=None, foreign_key="pago.id_pago")
    id_usuario: int = Field(foreign_key="usuarios.id_usuario")
    creado_en: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")),
    )
