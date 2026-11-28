from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Column, DateTime, Index, Text, UniqueConstraint
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Conversation(SQLModel, table=True):
    __tablename__ = "conversation"
    __table_args__ = (
        Index("idx_conversation_updated_at", "updated_at"),
    )

    id_conversation: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    tipo: str = Field(max_length=32)
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )


class ConversationParticipant(SQLModel, table=True):
    __tablename__ = "conversation_participant"
    __table_args__ = (
        UniqueConstraint(
            "id_conversation",
            "id_usuario",
            name="uq_conversation_participant_user",
        ),
        Index("idx_conversation_participant_user", "id_usuario"),
    )

    id_participant: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    id_conversation: int = Field(
        foreign_key="conversation.id_conversation",
        index=True,
    )
    id_usuario: int = Field(
        foreign_key="usuarios.id_usuario",
        index=True,
    )
    joined_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )


class Message(SQLModel, table=True):
    __tablename__ = "message"
    __table_args__ = (
        Index(
            "idx_message_conversation_created",
            "id_conversation",
            "created_at",
        ),
    )

    id_message: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    id_conversation: int = Field(
        foreign_key="conversation.id_conversation",
        index=True,
    )
    sender_id: Optional[int] = Field(
        default=None,
        foreign_key="usuarios.id_usuario",
        index=True,
    )
    content: str = Field(sa_column=Column(Text, nullable=False))
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    delivered_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    read_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
