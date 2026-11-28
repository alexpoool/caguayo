from datetime import datetime

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.models.mensajeria import (
    Conversation,
    ConversationParticipant,
    Message,
)


class MensajeriaRepository:
    async def create_conversation(
        self,
        db: AsyncSession,
        *,
        tipo: str,
        participant_ids: list[int],
    ) -> Conversation:
        conversation = Conversation(tipo=tipo)
        db.add(conversation)
        await db.flush()

        for user_id in participant_ids:
            db.add(
                ConversationParticipant(
                    id_conversation=conversation.id_conversation,
                    id_usuario=user_id,
                )
            )

        await db.flush()
        return conversation

    async def list_conversations_for_user(
        self,
        db: AsyncSession,
        user_id: int,
    ) -> list[Conversation]:
        statement = (
            select(Conversation)
            .join(
                ConversationParticipant,
                ConversationParticipant.id_conversation
                == Conversation.id_conversation,
            )
            .where(ConversationParticipant.id_usuario == user_id)
            .order_by(Conversation.updated_at.desc())
        )
        result = await db.exec(statement)
        return list(result.all())

    async def get_conversation(
        self,
        db: AsyncSession,
        conversation_id: int,
    ) -> Conversation | None:
        return await db.get(Conversation, conversation_id)

    async def is_participant(
        self,
        db: AsyncSession,
        conversation_id: int,
        user_id: int,
    ) -> bool:
        statement = select(ConversationParticipant.id_participant).where(
            ConversationParticipant.id_conversation == conversation_id,
            ConversationParticipant.id_usuario == user_id,
        )
        result = await db.exec(statement)
        return result.first() is not None

    async def get_participant_ids(
        self,
        db: AsyncSession,
        conversation_id: int,
    ) -> list[int]:
        statement = (
            select(ConversationParticipant.id_usuario)
            .where(
                ConversationParticipant.id_conversation == conversation_id
            )
            .order_by(ConversationParticipant.id_participant)
        )
        result = await db.exec(statement)
        return list(result.all())

    async def create_message(
        self,
        db: AsyncSession,
        *,
        conversation: Conversation,
        sender_id: int,
        content: str,
    ) -> Message:
        message = Message(
            id_conversation=conversation.id_conversation,
            sender_id=sender_id,
            content=content,
        )
        db.add(message)
        conversation.updated_at = message.created_at
        db.add(conversation)
        await db.flush()
        return message

    async def list_messages(
        self,
        db: AsyncSession,
        conversation_id: int,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Message]:
        statement = (
            select(Message)
            .where(Message.id_conversation == conversation_id)
            .order_by(Message.created_at.asc(), Message.id_message.asc())
            .offset(skip)
            .limit(limit)
        )
        result = await db.exec(statement)
        return list(result.all())

    async def get_message(
        self,
        db: AsyncSession,
        message_id: int,
    ) -> Message | None:
        return await db.get(Message, message_id)

    async def mark_read(
        self,
        db: AsyncSession,
        message: Message,
        *,
        read_at: datetime,
    ) -> Message:
        if message.delivered_at is None:
            message.delivered_at = read_at
        message.read_at = read_at
        db.add(message)
        await db.flush()
        return message


mensajeria_repo = MensajeriaRepository()
