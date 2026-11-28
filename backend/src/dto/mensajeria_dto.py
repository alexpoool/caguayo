from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from src.messaging.contracts import MessageChannel


class ParticipantRead(BaseModel):
    id_usuario: int
    alias: str
    nombre: str

    model_config = ConfigDict(from_attributes=True)


class ConversationCreate(BaseModel):
    tipo: MessageChannel = MessageChannel.PERSON_TO_PERSON
    participant_ids: list[int] = Field(default_factory=list)


class ConversationRead(BaseModel):
    id_conversation: int
    tipo: MessageChannel
    created_at: datetime
    updated_at: datetime
    participants: list[ParticipantRead] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=20_000)


class MessageRead(BaseModel):
    id_message: int
    id_conversation: int
    sender_id: int | None
    content: str
    created_at: datetime
    delivered_at: datetime | None = None
    read_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class MessageReadStatus(BaseModel):
    id_message: int
    read_at: datetime
