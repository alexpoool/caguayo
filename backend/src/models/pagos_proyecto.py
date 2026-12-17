from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    CheckConstraint, Column, DateTime, ForeignKey, Index, Integer,
    Numeric, String, Text, event, text,
)
from sqlalchemy.schema import DDL
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel

from src.models.cliente import Cliente  # noqa: F401
from src.models.contrato import Factura
from src.models.usuarios import Usuario  # noqa: F401


# La factura hereda el cliente de su contrato. Se amplía la tabla existente
# sin redefinir el modelo compartido de contratos/facturas.
if "id_cliente" not in Factura.__table__.c:
    Factura.__table__.append_column(
        Column(
            "id_cliente", Integer,
            ForeignKey("clientes.id_cliente", ondelete="RESTRICT"),
            nullable=False,
        )
    )
if "id_cliente" not in Factura.__mapper__.attrs:
    Factura.__mapper__.add_property("id_cliente", Factura.__table__.c.id_cliente)


def _sincronizar_cliente_factura(mapper, connection, target):
    cliente_id = connection.execute(
        text("SELECT id_cliente FROM contrato WHERE id_contrato = :id"),
        {"id": target.id_contrato},
    ).scalar_one_or_none()
    if cliente_id is None:
        raise ValueError("No se pudo obtener el cliente del contrato de la factura.")
    target.id_cliente = cliente_id


event.listen(Factura, "before_insert", _sincronizar_cliente_factura)
event.listen(Factura, "before_update", _sincronizar_cliente_factura)

event.listen(
    Factura.__table__,
    "after_create",
    DDL(
        """
        CREATE OR REPLACE FUNCTION sincronizar_cliente_factura_proyecto()
        RETURNS trigger AS $$
        BEGIN
            SELECT id_cliente INTO NEW.id_cliente
            FROM contrato WHERE id_contrato = NEW.id_contrato;
            IF NEW.id_cliente IS NULL THEN
                RAISE EXCEPTION 'No se pudo obtener el cliente del contrato';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    ).execute_if(dialect="postgresql"),
)
event.listen(
    Factura.__table__,
    "after_create",
    DDL(
        """
        CREATE TRIGGER trg_factura_cliente_proyecto
        BEFORE INSERT OR UPDATE OF id_contrato, id_cliente ON factura
        FOR EACH ROW EXECUTE FUNCTION sincronizar_cliente_factura_proyecto()
        """
    ).execute_if(dialect="postgresql"),
)
def _registrar_funcionalidades_pagos(target, connection, **kwargs):
    if connection.dialect.has_table(connection, "funcionalidad"):
        connection.execute(
            text(
                """
                INSERT INTO funcionalidad (nombre)
                VALUES ('pagos_consultar'), ('pagos_registrar')
                ON CONFLICT (nombre) DO NOTHING
                """
            )
        )


event.listen(SQLModel.metadata, "after_create", _registrar_funcionalidades_pagos)


class PagoProyecto(SQLModel, table=True):
    __tablename__ = "pago_proyecto"
    __table_args__ = (
        CheckConstraint("monto > 0", name="ck_pago_proyecto_monto_positivo"),
        CheckConstraint(
            "estado IN ('PENDIENTE_DISTRIBUCION', 'APLICADO', 'ANULADO')",
            name="ck_pago_proyecto_estado",
        ),
        Index("idx_pago_proyecto_cliente_moneda", "id_cliente", "id_moneda"),
    )

    id_pago_proyecto: Optional[int] = Field(default=None, primary_key=True)
    id_cliente: int = Field(
        sa_column=Column(
            Integer, ForeignKey("clientes.id_cliente", ondelete="RESTRICT"),
            nullable=False,
        )
    )
    id_moneda: int = Field(
        sa_column=Column(Integer, ForeignKey("moneda.id_moneda"), nullable=False)
    )
    fecha: date = Field(default_factory=date.today)
    monto: Decimal = Field(sa_column=Column(Numeric(15, 2), nullable=False))
    tipo_pago: str = Field(default="TRANSFERENCIA", max_length=50)
    referencia: str = Field(max_length=100)
    referencia_normalizada: str = Field(max_length=100, unique=True, index=True)
    clave_idempotencia: str = Field(max_length=100, unique=True)
    observaciones: Optional[str] = Field(default=None, sa_column=Column(Text))
    estado: str = Field(default="PENDIENTE_DISTRIBUCION", max_length=30)
    id_usuario: int = Field(
        sa_column=Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    )
    creado_en: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            DateTime(timezone=True), nullable=False,
            server_default=text("CURRENT_TIMESTAMP"),
        ),
    )


class DistribucionPago(SQLModel, table=True):
    __tablename__ = "distribucion_pago"
    __table_args__ = (
        CheckConstraint(
            "monto_aplicado > 0", name="ck_distribucion_pago_monto_positivo"
        ),
        Index("idx_distribucion_pago_factura", "id_factura"),
        Index("idx_distribucion_pago_pago", "id_pago_proyecto"),
        Index("uq_distribucion_pago_idempotencia", "clave_idempotencia", unique=True),
    )

    id_distribucion: Optional[int] = Field(default=None, primary_key=True)
    id_pago_proyecto: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("pago_proyecto.id_pago_proyecto", ondelete="RESTRICT"),
            nullable=False,
        )
    )
    id_factura: int = Field(
        sa_column=Column(
            Integer, ForeignKey("factura.id_factura", ondelete="RESTRICT"),
            nullable=False,
        )
    )
    monto_aplicado: Decimal = Field(
        sa_column=Column(Numeric(15, 2), nullable=False)
    )
    fecha_aplicacion: date = Field(default_factory=date.today)
    clave_idempotencia: str = Field(max_length=150)
    id_usuario: int = Field(
        sa_column=Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    )
    creado_en: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            DateTime(timezone=True), nullable=False,
            server_default=text("CURRENT_TIMESTAMP"),
        ),
    )


class AuditoriaPagoProyecto(SQLModel, table=True):
    __tablename__ = "auditoria_pago_proyecto"
    __table_args__ = (
        Index("idx_auditoria_pago_proyecto_pago", "id_pago_proyecto"),
        Index("idx_auditoria_pago_proyecto_fecha", "creado_en"),
    )

    id_auditoria: Optional[int] = Field(default=None, primary_key=True)
    id_pago_proyecto: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("pago_proyecto.id_pago_proyecto", ondelete="RESTRICT"),
            nullable=False,
        )
    )
    accion: str = Field(max_length=40)
    detalle: dict = Field(sa_column=Column(JSONB, nullable=False))
    id_usuario: int = Field(
        sa_column=Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    )
    creado_en: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            DateTime(timezone=True), nullable=False,
            server_default=text("CURRENT_TIMESTAMP"),
        ),
    )


event.listen(
    AuditoriaPagoProyecto.__table__,
    "after_create",
    DDL(
        """
        CREATE OR REPLACE FUNCTION impedir_cambio_auditoria_pago_proyecto()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'La auditoría de pagos es inmutable';
        END;
        $$ LANGUAGE plpgsql
        """
    ).execute_if(dialect="postgresql"),
)
event.listen(
    AuditoriaPagoProyecto.__table__,
    "after_create",
    DDL(
        """
        CREATE TRIGGER trg_auditoria_pago_proyecto_inmutable
        BEFORE UPDATE OR DELETE ON auditoria_pago_proyecto
        FOR EACH ROW EXECUTE FUNCTION impedir_cambio_auditoria_pago_proyecto()
        """
    ).execute_if(dialect="postgresql"),
)
