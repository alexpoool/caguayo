from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, JSON, Numeric, String, Text, UniqueConstraint, event, text
from sqlmodel import Field, SQLModel


class OfertaVersion(SQLModel, table=True):
    """Snapshot inmutable de una versión aceptada de una oferta."""
    __tablename__ = "oferta_version"
    __table_args__ = (
        UniqueConstraint("id_oferta", "numero_version", name="uq_oferta_version_numero"),
        Index("idx_oferta_version_oferta", "id_oferta"),
    )

    id_oferta_version: Optional[int] = Field(default=None, primary_key=True)
    id_oferta: int = Field(sa_column=Column(ForeignKey("oferta.id_oferta", ondelete="RESTRICT"), nullable=False))
    numero_version: int = Field(sa_column=Column(Integer, nullable=False))
    snapshot: dict = Field(sa_column=Column(JSON, nullable=False))
    motivo: Optional[str] = Field(default=None, sa_column=Column(Text))
    id_usuario: Optional[int] = Field(default=None, foreign_key="usuarios.id_usuario")
    creado_en: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), sa_column=Column(DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")))


class ItemOfertaVersion(SQLModel, table=True):
    """Partida congelada; no depende de la vida útil de tareas_etapa."""
    __tablename__ = "items_oferta_version"
    __table_args__ = (
        UniqueConstraint("id_oferta_version", "numero_partida", name="uq_item_oferta_version_numero"),
    )

    id_item_oferta_version: Optional[int] = Field(default=None, primary_key=True)
    id_oferta_version: int = Field(sa_column=Column(ForeignKey("oferta_version.id_oferta_version", ondelete="CASCADE"), nullable=False))
    numero_partida: int = Field(sa_column=Column(Integer, nullable=False))
    id_tarea_etapa_origen: Optional[int] = Field(default=None)
    codigo_extendido: Optional[str] = Field(default=None, max_length=100)
    concepto: Optional[str] = None
    unidad_medida: Optional[str] = Field(default=None, max_length=20)
    cantidad: Decimal = Field(default=Decimal("0.00"), sa_column=Column(Numeric(38, 2), nullable=False))
    precio: Decimal = Field(default=Decimal("0.00"), sa_column=Column(Numeric(38, 2), nullable=False))
    ajuste_porciento: Decimal = Field(default=Decimal("0.00"), sa_column=Column(Numeric(38, 2), nullable=False))
    ajuste_valor: Decimal = Field(default=Decimal("0.00"), sa_column=Column(Numeric(38, 2), nullable=False))


class AuditoriaDocumental(SQLModel, table=True):
    """Registro append-only de eventos documentales y cambios relevantes."""
    __tablename__ = "auditoria_documental"
    __table_args__ = (
        Index("idx_auditoria_documental_entidad", "entidad_tipo", "entidad_id", "creado_en"),
    )

    id_auditoria: Optional[int] = Field(default=None, primary_key=True)
    entidad_tipo: str = Field(sa_column=Column(String(40), nullable=False))
    entidad_id: int = Field(sa_column=Column(Integer, nullable=False))
    evento: str = Field(sa_column=Column(String(60), nullable=False))
    id_usuario: Optional[int] = Field(default=None, foreign_key="usuarios.id_usuario")
    motivo: Optional[str] = Field(default=None, sa_column=Column(Text))
    valores_anteriores: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    valores_nuevos: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    creado_en: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), sa_column=Column(DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")))

def _proteger_auditoria_append_only(target, connection, **kwargs):
    if connection.dialect.name != "postgresql":
        return
    connection.execute(text("""
        CREATE OR REPLACE FUNCTION impedir_mutacion_auditoria_documental()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'auditoria_documental es append-only';
        END;
        $$ LANGUAGE plpgsql
    """))
    connection.execute(text("""
        DROP TRIGGER IF EXISTS trg_auditoria_documental_append_only
        ON auditoria_documental
    """))
    connection.execute(text("""
        CREATE TRIGGER trg_auditoria_documental_append_only
        BEFORE UPDATE OR DELETE ON auditoria_documental
        FOR EACH ROW EXECUTE FUNCTION impedir_mutacion_auditoria_documental()
    """))


event.listen(AuditoriaDocumental.__table__, "after_create", _proteger_auditoria_append_only)
