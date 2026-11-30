"""Eventos de mensajería pendientes de publicación, por base de datos."""
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import JSON, Column, DateTime, Index, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel


def ahora() -> datetime:
    return datetime.now(timezone.utc)


class MensajeriaOutbox(SQLModel, table=True):
    __tablename__ = "mensajeria_outbox"
    __table_args__ = (
        Index("ix_mensajeria_outbox_pendiente", "publicado_en", "creado_en", "id"),
    )

    id: UUID = Field(primary_key=True)
    id_conversacion: UUID
    id_mensaje: UUID
    tipo_evento: str = Field(max_length=64)
    payload: dict[str, Any] = Field(sa_column=Column(JSON().with_variant(JSONB(), "postgresql"), nullable=False))
    creado_en: datetime = Field(default_factory=ahora, sa_column=Column(DateTime(timezone=True), nullable=False))
    siguiente_intento_en: datetime = Field(default_factory=ahora, sa_column=Column(DateTime(timezone=True), nullable=False))
    publicado_en: datetime | None = Field(default=None, sa_column=Column(DateTime(timezone=True), nullable=True))
    intentos: int = Field(default=0)
    ultimo_error: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
