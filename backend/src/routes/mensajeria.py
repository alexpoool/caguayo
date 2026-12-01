"""Rutas del módulo de mensajería.

Dos grupos:

- Conversaciones y mensajes persistidos en PostgreSQL (fuente de verdad).
- `/messages` legado: crea una conversación persistida y devuelve su evento
  encolado para conservar el contrato de respuesta.

La autenticación se resuelve aquí con el mismo esquema del resto de la API:
JWT HS256 firmado con `SECRET_KEY`, con `sub` (id de usuario) y `base_datos`
(tenant) en el payload.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Annotated, Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from fastapi.routing import APIRoute
from sqlalchemy.exc import ProgrammingError
from jose import jwt
from pydantic import BaseModel, Field
from sqlmodel.ext.asyncio.session import AsyncSession

from src.core.config import settings
from src.database.connection import get_current_db, get_session
from src.dto.mensajeria_dto import (
    ContactoMensajeria,
    ConversacionCreate,
    ConversacionRead,
    ConversacionResumen,
    ConversacionUpdate,
    MensajeCreate,
    MensajeRead,
    ParticipanteRead,
)
from src.messaging.contracts import (
    MessageChannel,
    MessageEvent,
    MessageEventType,
    MessagePayload,
)
from src.models.mensajeria_outbox import MensajeriaOutbox
from sqlmodel import select
from src.messaging.websocket_manager import websocket_manager
from src.services.mensajeria_service import mensajeria_service

class MensajeriaRoute(APIRoute):
    """Devuelve un error accionable si el tenant aún no tiene el esquema.

    No ejecuta DDL ni oculta otros fallos de programación o conexión.
    """
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def con_error_de_esquema(request):
            try:
                return await handler(request)
            except ProgrammingError as exc:
                sqlstate = getattr(exc.orig, "sqlstate", None) or getattr(exc.orig, "pgcode", None)
                if sqlstate in {"42P01", "42703"}:
                    raise HTTPException(
                        status_code=503,
                        detail="Mensajería no disponible: faltan tablas o columnas en la base seleccionada. "
                               "Un administrador debe aplicar las migraciones de Alembic.",
                    ) from None
                raise

        return con_error_de_esquema


router = APIRouter(
    prefix="/mensajeria", tags=["mensajeria"], redirect_slashes=False,
    route_class=MensajeriaRoute,
)

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY environment variable is required")

SesionDB = Annotated[AsyncSession, Depends(get_session)]


# ---------- autenticación ----------

class ContextoUsuario(BaseModel):
    id_usuario: int
    tenant_id: str


def _decodificar_token(authorization: Optional[str]) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="No autorizado")

    token = authorization.removeprefix("Bearer ").strip()
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=401, detail="Token inválido o expirado") from exc


def contexto_desde_payload(payload: dict) -> ContextoUsuario:
    """Valida el payload del JWT y construye el contexto de usuario."""
    sub = payload.get("sub")
    tenant_id = payload.get("base_datos")

    if sub is None:
        raise HTTPException(
            status_code=422, detail="El token no contiene el identificador del usuario"
        )
    if not tenant_id:
        raise HTTPException(
            status_code=422, detail="El token no contiene la base de datos del tenant"
        )
    try:
        id_usuario = int(sub)
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=422, detail="Identificador de usuario inválido"
        ) from exc

    return ContextoUsuario(id_usuario=id_usuario, tenant_id=str(tenant_id))


def contexto_usuario(
    authorization: Annotated[Optional[str], Header()] = None,
) -> ContextoUsuario:
    payload = _decodificar_token(authorization)
    return contexto_desde_payload(payload)


Contexto = Annotated[ContextoUsuario, Depends(contexto_usuario)]


def serializar_mensaje(mensaje) -> dict:
    """Convierte un Mensaje ORM al JSON que consumen REST y WebSocket."""
    return MensajeRead.model_validate(mensaje, from_attributes=True).model_dump(mode="json")


# ---------- estado del módulo ----------

@router.get("/capabilities")
async def messaging_capabilities():
    return {
        "channels": [channel.value for channel in MessageChannel],
        "event_bus": "kafka" if settings.KAFKA_ENABLED else "logging",
        "kafka_topic": settings.KAFKA_MESSAGE_TOPIC,
        "llm_provider": settings.LLM_PROVIDER,
        "llm_base_url": settings.LLM_BASE_URL,
        "persistencia": True,
    }


@router.get("/contacts", response_model=list[ContactoMensajeria])
async def buscar_contactos(ctx: Contexto, db: SesionDB, q: str = Query("", max_length=100)):
    if get_current_db() != ctx.tenant_id:
        raise HTTPException(status_code=403, detail="Contexto de tenant inválido")
    return await mensajeria_service.buscar_contactos(db, id_usuario=ctx.id_usuario, consulta=q)


# ---------- conversaciones ----------

@router.post("/conversations", response_model=ConversacionRead, status_code=201)
async def crear_conversacion(
    datos: ConversacionCreate,
    ctx: Contexto,
    db: SesionDB,
):
    if get_current_db() != ctx.tenant_id:
        raise HTTPException(status_code=403, detail="Contexto de tenant inválido")
    return await mensajeria_service.crear_conversacion(
        db, datos=datos, id_usuario=ctx.id_usuario, tenant_id=ctx.tenant_id
    )


@router.get("/conversations", response_model=list[ConversacionResumen])
async def listar_conversaciones(
    ctx: Contexto,
    db: SesionDB,
    response: Response,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    incluir_archivadas: bool = Query(False),
    canal: Literal['person_to_person', 'person_to_agent'] | None = Query(None),
):
    if get_current_db() != ctx.tenant_id:
        raise HTTPException(status_code=403, detail="Contexto de tenant inválido")
    items, total = await mensajeria_service.listar_resumenes(
        db,
        id_usuario=ctx.id_usuario,
        skip=skip,
        limit=limit,
        incluir_archivadas=incluir_archivadas, canal=canal,
    )
    response.headers["X-Total-Count"] = str(total)
    return items


@router.get("/conversations/{id_conversacion}", response_model=ConversacionRead)
async def obtener_conversacion(
    id_conversacion: UUID,
    ctx: Contexto,
    db: SesionDB,
):
    return await mensajeria_service.obtener_conversacion(
        db, id_conversacion=id_conversacion, id_usuario=ctx.id_usuario
    )


@router.patch("/conversations/{id_conversacion}", response_model=ConversacionRead)
async def actualizar_conversacion(
    id_conversacion: UUID,
    datos: ConversacionUpdate,
    ctx: Contexto,
    db: SesionDB,
):
    return await mensajeria_service.actualizar_conversacion(
        db,
        id_conversacion=id_conversacion,
        datos=datos,
        id_usuario=ctx.id_usuario,
    )


@router.delete("/conversations/{id_conversacion}", status_code=204, response_class=Response)
async def ocultar_conversacion(id_conversacion: UUID, ctx: Contexto, db: SesionDB):
    if get_current_db() != ctx.tenant_id:
        raise HTTPException(status_code=403, detail="Contexto de tenant inválido")
    await mensajeria_service.ocultar_conversacion(
        db, id_conversacion=id_conversacion, id_usuario=ctx.id_usuario,
    )
    return Response(status_code=204)


@router.get(
    "/conversations/{id_conversacion}/participants",
    response_model=list[ParticipanteRead],
)
async def listar_participantes(
    id_conversacion: UUID,
    ctx: Contexto,
    db: SesionDB,
):
    return await mensajeria_service.listar_participantes(
        db, id_conversacion=id_conversacion, id_usuario=ctx.id_usuario
    )


@router.get("/conversations/{id_conversacion}/unread")
async def contar_no_leidos(
    id_conversacion: UUID,
    ctx: Contexto,
    db: SesionDB,
):
    no_leidos = await mensajeria_service.contar_no_leidos(
        db, id_conversacion=id_conversacion, id_usuario=ctx.id_usuario
    )
    return {"id_conversacion": str(id_conversacion), "no_leidos": no_leidos}


# ---------- mensajes ----------

@router.post(
    "/conversations/{id_conversacion}/messages",
    response_model=MensajeRead,
    status_code=201,
)
async def enviar_mensaje(
    id_conversacion: UUID,
    datos: MensajeCreate,
    ctx: Contexto,
    db: SesionDB,
):
    mensaje = await mensajeria_service.enviar_mensaje(
        db,
        id_conversacion=id_conversacion,
        datos=datos,
        id_usuario=ctx.id_usuario,
        tenant_id=ctx.tenant_id,
    )
    await websocket_manager.broadcast(
        ctx.tenant_id,
        id_conversacion,
        {"type": "message.created", "message": serializar_mensaje(mensaje)},
    )
    return mensaje


@router.get(
    "/conversations/{id_conversacion}/messages",
    response_model=list[MensajeRead],
)
async def listar_mensajes(
    id_conversacion: UUID,
    ctx: Contexto,
    db: SesionDB,
    response: Response,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    antes_de: Optional[datetime] = Query(None),
):
    items, total = await mensajeria_service.listar_mensajes(
        db,
        id_conversacion=id_conversacion,
        id_usuario=ctx.id_usuario,
        skip=skip,
        limit=limit,
        antes_de=antes_de,
    )
    response.headers["X-Total-Count"] = str(total)
    return items


@router.patch("/messages/{id_mensaje}/delivered", response_model=MensajeRead)
async def marcar_mensaje_entregado(
    id_mensaje: UUID, ctx: Contexto, db: SesionDB,
):
    mensaje, cambio = await mensajeria_service.marcar_entregado(
        db, id_mensaje=id_mensaje, id_usuario=ctx.id_usuario, tenant_id=ctx.tenant_id,
    )
    if cambio:
        await websocket_manager.broadcast(
            ctx.tenant_id, mensaje.id_conversacion,
            {"type": "message.delivered", "message": serializar_mensaje(mensaje)},
        )
    return mensaje


@router.patch("/messages/{id_mensaje}/read", response_model=MensajeRead)
async def marcar_mensaje_leido(
    id_mensaje: UUID,
    ctx: Contexto,
    db: SesionDB,
):
    mensaje, cambio = await mensajeria_service.confirmar_lectura(
        db, id_mensaje=id_mensaje, id_usuario=ctx.id_usuario, tenant_id=ctx.tenant_id,
    )
    if cambio:
        await websocket_manager.broadcast(
            ctx.tenant_id, mensaje.id_conversacion,
            {"type": "message.read", "message": serializar_mensaje(mensaje)},
        )
    return mensaje


# ---------- compatibilidad: evento sin persistencia ----------

class MessageCreateRequest(BaseModel):
    channel: MessageChannel
    recipient_id: int | None = None
    text: str = Field(min_length=1, max_length=20_000)


@router.post("/messages", response_model=MessageEvent, status_code=202)
async def publicar_evento_legado(
    data: MessageCreateRequest, ctx: Contexto, db: SesionDB,
):
    """Adaptador legado: cada solicitud abre una conversación persistida."""
    if not data.text.strip():
        raise HTTPException(status_code=422, detail="El mensaje no puede estar vacío")
    if data.channel == MessageChannel.PERSON_TO_PERSON and (
        data.recipient_id is None or data.recipient_id == ctx.id_usuario
    ):
        raise HTTPException(status_code=422, detail="Se requiere otro usuario como destinatario")
    if data.channel == MessageChannel.PERSON_TO_AGENT and data.recipient_id is not None:
        raise HTTPException(status_code=422, detail="El agente es un participante implícito")
    conversacion = await mensajeria_service.crear_conversacion(
        db, datos=ConversacionCreate(
            canal=data.channel.value,
            participantes=[data.recipient_id] if data.recipient_id is not None else [],
        ), id_usuario=ctx.id_usuario, tenant_id=ctx.tenant_id,
    )
    mensaje = await mensajeria_service.enviar_mensaje(
        db, id_conversacion=conversacion.id,
        datos=MensajeCreate(contenido=data.text), id_usuario=ctx.id_usuario,
        tenant_id=ctx.tenant_id,
    )
    tipo = MessageEventType.AGENT_REQUESTED if data.channel == MessageChannel.PERSON_TO_AGENT else MessageEventType.CREATED
    resultado = await db.exec(select(MensajeriaOutbox).where(
        MensajeriaOutbox.id_mensaje == mensaje.id,
        MensajeriaOutbox.tipo_evento == tipo.value,
    ))
    return MessageEvent.model_validate(resultado.one().payload)
