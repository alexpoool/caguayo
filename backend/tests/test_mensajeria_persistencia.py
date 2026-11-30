"""Contratos de persistencia de solji adaptados al esquema UUID de la tesis."""
from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.dto.mensajeria_dto import ConversacionCreate, MensajeCreate
from src.messaging.contracts import MessageChannel, MessageEvent, MessagePayload
from src.models.mensajeria import Conversacion, ConversacionParticipante, Mensaje


def test_messaging_models_use_expected_tables():
    assert Conversacion.__tablename__ == "conversaciones"
    assert ConversacionParticipante.__tablename__ == "conversacion_participantes"
    assert Mensaje.__tablename__ == "mensajes"


def test_person_to_person_conversation_dto():
    data = ConversacionCreate(titulo="Prueba", participantes=[2])
    assert data.canal == MessageChannel.PERSON_TO_PERSON
    assert data.participantes == [2]
    assert data.titulo == "Prueba"


def test_message_create_preserves_content_and_metadata():
    # El servicio valida contenido vacío, tipo y longitud antes de persistir.
    data = MensajeCreate(contenido="Hola", datos_extra={"prueba": True})
    assert data.contenido == "Hola"
    assert data.tipo == "usuario"
    assert data.datos_extra == {"prueba": True}


def test_persisted_ids_are_valid_in_event_envelope():
    cid, mid = uuid4(), uuid4()
    event = MessageEvent(
        tenant_id="caguayo_sa",
        conversation_id=cid,
        message_id=mid,
        channel=MessageChannel.PERSON_TO_PERSON,
        sender_id=1,
        recipient_id=2,
        payload=MessagePayload(text="Hola"),
    )
    data = event.model_dump(mode="json")
    assert data["conversation_id"] == str(cid)
    assert data["message_id"] == str(mid)
    assert data["recipient_id"] == 2
    assert MessageEvent.model_validate(data) == event
    with pytest.raises(ValidationError):
        MessageEvent.model_validate({**data, "conversation_id": 12, "message_id": 57})
