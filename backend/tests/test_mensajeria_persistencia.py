from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from src.dto.mensajeria_dto import ConversationCreate, MessageCreate
from src.messaging.contracts import (
    MessageChannel,
    MessageEvent,
    MessageEventType,
    MessagePayload,
)
from src.models.mensajeria import (
    Conversation,
    ConversationParticipant,
    Message,
)


def test_messaging_models_use_expected_tables():
    assert Conversation.__tablename__ == "conversation"
    assert ConversationParticipant.__tablename__ == "conversation_participant"
    assert Message.__tablename__ == "message"


def test_person_to_person_conversation_dto():
    data = ConversationCreate(
        tipo=MessageChannel.PERSON_TO_PERSON,
        participant_ids=[2],
    )

    assert data.tipo == MessageChannel.PERSON_TO_PERSON
    assert data.participant_ids == [2]


def test_message_create_rejects_empty_content():
    with pytest.raises(ValidationError):
        MessageCreate(content="")


def test_persisted_ids_are_valid_in_event_envelope():
    event = MessageEvent(
        event_type=MessageEventType.CREATED,
        tenant_id="caguayo_sa",
        conversation_id=12,
        message_id=57,
        channel=MessageChannel.PERSON_TO_PERSON,
        sender_id=1,
        recipient_id=2,
        created_at=datetime.now(timezone.utc),
        payload=MessagePayload(text="Hola"),
    )

    data = event.model_dump(mode="json")
    assert data["conversation_id"] == 12
    assert data["message_id"] == 57
    assert data["recipient_id"] == 2
