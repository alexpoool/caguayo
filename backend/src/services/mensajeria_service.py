import logging
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlmodel.ext.asyncio.session import AsyncSession

from src.database.connection import get_current_db
from src.dto.mensajeria_dto import (
    ConversationCreate,
    ConversationRead,
    MessageCreate,
    MessageRead,
    MessageReadStatus,
    ParticipantRead,
)
from src.messaging.contracts import (
    MessageChannel,
    MessageEvent,
    MessageEventType,
    MessagePayload,
)
from src.messaging.event_bus import get_event_publisher
from src.models.usuarios import Usuario
from src.repository.mensajeria_repo import mensajeria_repo

logger = logging.getLogger(__name__)


class MensajeriaService:
    @staticmethod
    async def _participant_reads(
        db: AsyncSession,
        conversation_id: int,
    ) -> list[ParticipantRead]:
        participant_ids = await mensajeria_repo.get_participant_ids(
            db, conversation_id
        )
        participants: list[ParticipantRead] = []
        for user_id in participant_ids:
            usuario = await db.get(Usuario, user_id)
            if not usuario:
                continue
            participants.append(
                ParticipantRead(
                    id_usuario=usuario.id_usuario,
                    alias=usuario.alias,
                    nombre=" ".join(
                        part
                        for part in [
                            usuario.nombre,
                            usuario.primer_apellido,
                            usuario.segundo_apellido,
                        ]
                        if part
                    ),
                )
            )
        return participants

    @staticmethod
    async def _conversation_read(
        db: AsyncSession,
        conversation,
    ) -> ConversationRead:
        return ConversationRead(
            id_conversation=conversation.id_conversation,
            tipo=MessageChannel(conversation.tipo),
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
            participants=await MensajeriaService._participant_reads(
                db, conversation.id_conversation
            ),
        )

    @staticmethod
    async def _require_membership(
        db: AsyncSession,
        conversation_id: int,
        user_id: int,
    ):
        conversation = await mensajeria_repo.get_conversation(
            db, conversation_id
        )
        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="Conversación no encontrada",
            )

        is_member = await mensajeria_repo.is_participant(
            db, conversation_id, user_id
        )
        if not is_member:
            raise HTTPException(
                status_code=403,
                detail="No pertenece a esta conversación",
            )
        return conversation

    @staticmethod
    async def create_conversation(
        db: AsyncSession,
        user_id: int,
        data: ConversationCreate,
    ) -> ConversationRead:
        requested = list(dict.fromkeys(data.participant_ids))

        if user_id in requested:
            requested.remove(user_id)

        if data.tipo == MessageChannel.PERSON_TO_PERSON and len(requested) != 1:
            raise HTTPException(
                status_code=422,
                detail=(
                    "Una conversación persona-persona requiere exactamente "
                    "un destinatario"
                ),
            )

        for participant_id in requested:
            if not await db.get(Usuario, participant_id):
                raise HTTPException(
                    status_code=404,
                    detail=f"Usuario {participant_id} no encontrado",
                )

        participant_ids = [user_id, *requested]
        conversation = await mensajeria_repo.create_conversation(
            db,
            tipo=data.tipo.value,
            participant_ids=participant_ids,
        )
        await db.commit()
        await db.refresh(conversation)
        return await MensajeriaService._conversation_read(db, conversation)

    @staticmethod
    async def list_conversations(
        db: AsyncSession,
        user_id: int,
    ) -> list[ConversationRead]:
        conversations = await mensajeria_repo.list_conversations_for_user(
            db, user_id
        )
        return [
            await MensajeriaService._conversation_read(db, conversation)
            for conversation in conversations
        ]

    @staticmethod
    async def list_messages(
        db: AsyncSession,
        user_id: int,
        conversation_id: int,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[MessageRead]:
        await MensajeriaService._require_membership(
            db, conversation_id, user_id
        )
        messages = await mensajeria_repo.list_messages(
            db,
            conversation_id,
            skip=skip,
            limit=min(limit, 200),
        )
        return [MessageRead.model_validate(message) for message in messages]

    @staticmethod
    async def send_message(
        db: AsyncSession,
        user_id: int,
        conversation_id: int,
        data: MessageCreate,
    ) -> MessageRead:
        conversation = await MensajeriaService._require_membership(
            db, conversation_id, user_id
        )
        content = data.content.strip()
        if not content:
            raise HTTPException(
                status_code=422,
                detail="El mensaje no puede estar vacío",
            )

        message = await mensajeria_repo.create_message(
            db,
            conversation=conversation,
            sender_id=user_id,
            content=content,
        )
        await db.commit()
        await db.refresh(message)

        event_type = (
            MessageEventType.AGENT_REQUESTED
            if conversation.tipo == MessageChannel.PERSON_TO_AGENT.value
            else MessageEventType.CREATED
        )
        participant_ids = await mensajeria_repo.get_participant_ids(
            db, conversation.id_conversation
        )
        recipient_id = next(
            (participant_id for participant_id in participant_ids if participant_id != user_id),
            None,
        )

        event = MessageEvent(
            event_type=event_type,
            tenant_id=get_current_db(),
            conversation_id=conversation.id_conversation,
            message_id=message.id_message,
            channel=MessageChannel(conversation.tipo),
            sender_id=user_id,
            recipient_id=recipient_id,
            payload=MessagePayload(text=message.content),
        )
        try:
            await get_event_publisher().publish(event)
        except Exception:
            logger.exception(
                "No se pudo publicar el evento del mensaje %s",
                message.id_message,
            )

        return MessageRead.model_validate(message)

    @staticmethod
    async def mark_message_read(
        db: AsyncSession,
        user_id: int,
        message_id: int,
    ) -> MessageReadStatus:
        message = await mensajeria_repo.get_message(db, message_id)
        if not message:
            raise HTTPException(status_code=404, detail="Mensaje no encontrado")

        await MensajeriaService._require_membership(
            db, message.id_conversation, user_id
        )

        if message.sender_id == user_id:
            raise HTTPException(
                status_code=422,
                detail="El emisor no necesita marcar su propio mensaje como leído",
            )

        read_at = datetime.now(timezone.utc)
        await mensajeria_repo.mark_read(db, message, read_at=read_at)
        await db.commit()
        await db.refresh(message)
        return MessageReadStatus(
            id_message=message.id_message,
            read_at=message.read_at,
        )
