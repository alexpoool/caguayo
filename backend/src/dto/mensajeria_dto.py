"""DTOs del módulo de mensajería."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from sqlmodel import Field, SQLModel


class ContactoMensajeria(SQLModel):
    id_usuario: int
    nombre: str
    alias: str


# ---------- Conversaciones ----------

class ConversacionBase(SQLModel):
    titulo: Optional[str] = None
    canal: str = "person_to_person"


class ConversacionCreate(ConversacionBase):
    participantes: list[int] = []


class ConversacionRead(ConversacionBase):
    id: UUID
    creada_por: Optional[int] = None
    creada_en: datetime
    actualizada_en: datetime
    ultimo_mensaje_en: Optional[datetime] = None
    archivada: bool = False


class ConversacionResumen(ConversacionRead):
    participantes_info: list[ContactoMensajeria] = Field(default_factory=list)
    no_leidos: int = 0
    ultimo_texto: Optional[str] = None
    ultimo_remitente_id: Optional[int] = None


class ConversacionUpdate(SQLModel):
    titulo: Optional[str] = None
    archivada: Optional[bool] = None


class ParticipanteRead(SQLModel):
    id: UUID
    id_conversacion: UUID
    id_usuario: int
    rol: str
    unido_en: datetime
    ultima_lectura_en: Optional[datetime] = None


# ---------- Mensajes ----------

class MensajeCreate(SQLModel):
    contenido: str
    tipo: str = "usuario"
    datos_extra: dict[str, Any] = {}


class MensajeRead(SQLModel):
    id: UUID
    id_conversacion: UUID
    id_remitente: Optional[int] = None
    tipo: str
    contenido: str
    datos_extra: dict[str, Any] = {}
    creado_en: datetime
    entregado_en: Optional[datetime] = None
    leido_en: Optional[datetime] = None
