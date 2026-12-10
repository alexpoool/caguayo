"""Modelos de mensajería: conversaciones, participantes y mensajes.

Decisión de diseño: los identificadores de conversación y mensaje son UUID,
porque viajan en los eventos de Kafka y necesitan no colisionar entre tenants.
El `tenant_id` NO se guarda en la tabla: cada tenant es una base de datos
distinta y el middleware de sesión ya selecciona la base del token.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import JSON, Column, DateTime, Index, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


class Conversacion(SQLModel, table=True):
    __tablename__ = "conversaciones"
    __table_args__ = (
        Index("ix_conversaciones_canal", "canal"),
        Index("ix_conversaciones_ultimo_mensaje", "ultimo_mensaje_en"),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    titulo: Optional[str] = Field(default=None, max_length=200)
    canal: str = Field(default="person_to_person", max_length=32)
    creada_por: Optional[int] = Field(
        default=None, foreign_key="usuarios.id_usuario", ondelete="SET NULL"
    )
    creada_en: datetime = Field(
        default_factory=_ahora,
        sa_column=Column(DateTime(timezone=True), nullable=False, server_default=text("now()")),
    )
    actualizada_en: datetime = Field(
        default_factory=_ahora,
        sa_column=Column(DateTime(timezone=True), nullable=False, server_default=text("now()")),
    )
    ultimo_mensaje_en: Optional[datetime] = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    archivada: bool = Field(default=False)


class ConversacionParticipante(SQLModel, table=True):
    __tablename__ = "conversacion_participantes"
    __table_args__ = (
        UniqueConstraint("id_conversacion", "id_usuario", name="uq_conversacion_participante"),
        Index("ix_participantes_usuario", "id_usuario"),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    id_conversacion: UUID = Field(
        foreign_key="conversaciones.id", ondelete="CASCADE", index=True
    )
    id_usuario: int = Field(foreign_key="usuarios.id_usuario", ondelete="CASCADE")
    rol: str = Field(default="miembro", max_length=20)
    # Ocultar en la bandeja propia, sin eliminar mensajes ni membresía.
    oculta: bool = Field(default=False, nullable=False, sa_column_kwargs={"server_default": text("false")})
    unido_en: datetime = Field(
        default_factory=_ahora,
        sa_column=Column(DateTime(timezone=True), nullable=False, server_default=text("now()")),
    )
    ultima_lectura_en: Optional[datetime] = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )


class Mensaje(SQLModel, table=True):
    __tablename__ = "mensajes"
    __table_args__ = (
        Index("ix_mensajes_conversacion_fecha", "id_conversacion", "creado_en"),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    id_conversacion: UUID = Field(foreign_key="conversaciones.id", ondelete="CASCADE")
    id_remitente: Optional[int] = Field(
        default=None, foreign_key="usuarios.id_usuario", ondelete="SET NULL"
    )
    tipo: str = Field(default="usuario", max_length=20)
    contenido: str = Field(sa_column=Column(Text, nullable=False))
    datos_extra: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(
            JSON().with_variant(JSONB(), "postgresql"), nullable=False
        ),
    )
    creado_en: datetime = Field(
        default_factory=_ahora,
        sa_column=Column(DateTime(timezone=True), nullable=False, server_default=text("now()")),
    )
    entregado_en: Optional[datetime] = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    leido_en: Optional[datetime] = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
