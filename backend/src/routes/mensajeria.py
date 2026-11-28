from fastapi import APIRouter, Depends, Query
from sqlmodel.ext.asyncio.session import AsyncSession

from src.core.config import settings
from src.database.connection import get_session
from src.dto.mensajeria_dto import (
    ConversationCreate,
    ConversationRead,
    MessageCreate,
    MessageRead,
    MessageReadStatus,
)
from src.messaging.contracts import MessageChannel
from src.services.mensajeria_service import MensajeriaService
from src.utils.auth import verify_auth

router = APIRouter(prefix="/mensajeria", tags=["mensajeria"])


@router.get("/capabilities")
async def messaging_capabilities():
    return {
        "channels": [channel.value for channel in MessageChannel],
        "event_bus": "kafka" if settings.KAFKA_ENABLED else "logging",
        "kafka_topic": settings.KAFKA_MESSAGE_TOPIC,
        "llm_provider": settings.LLM_PROVIDER,
        "llm_base_url": settings.LLM_BASE_URL,
        "persistence": "postgresql",
    }


@router.post(
    "/conversations",
    response_model=ConversationRead,
    status_code=201,
)
async def create_conversation(
    data: ConversationCreate,
    usuario: dict = Depends(verify_auth),
    db: AsyncSession = Depends(get_session),
):
    return await MensajeriaService.create_conversation(
        db,
        int(usuario["id_usuario"]),
        data,
    )


@router.get("/conversations", response_model=list[ConversationRead])
async def list_conversations(
    usuario: dict = Depends(verify_auth),
    db: AsyncSession = Depends(get_session),
):
    return await MensajeriaService.list_conversations(
        db,
        int(usuario["id_usuario"]),
    )


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[MessageRead],
)
async def list_messages(
    conversation_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    usuario: dict = Depends(verify_auth),
    db: AsyncSession = Depends(get_session),
):
    return await MensajeriaService.list_messages(
        db,
        int(usuario["id_usuario"]),
        conversation_id,
        skip=skip,
        limit=limit,
    )


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=MessageRead,
    status_code=201,
)
async def send_message(
    conversation_id: int,
    data: MessageCreate,
    usuario: dict = Depends(verify_auth),
    db: AsyncSession = Depends(get_session),
):
    return await MensajeriaService.send_message(
        db,
        int(usuario["id_usuario"]),
        conversation_id,
        data,
    )


@router.patch(
    "/messages/{message_id}/read",
    response_model=MessageReadStatus,
)
async def mark_message_read(
    message_id: int,
    usuario: dict = Depends(verify_auth),
    db: AsyncSession = Depends(get_session),
):
    return await MensajeriaService.mark_message_read(
        db,
        int(usuario["id_usuario"]),
        message_id,
    )
