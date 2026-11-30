import pytest
from datetime import timedelta
from sqlalchemy.ext.asyncio import create_async_engine
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import SQLModel
from src.messaging.contracts import MessageChannel, MessageEvent, MessagePayload
from src.messaging.outbox_worker import publicar_uno
from src.models.mensajeria_outbox import MensajeriaOutbox, ahora


class Publisher:
    def __init__(self):
        self.falla = True
        self.ids = []

    async def publish(self, event):
        self.ids.append(event.event_id)
        if self.falla:
            raise ConnectionError("broker caído")


@pytest.mark.asyncio
async def test_broker_caido_y_recuperacion_mismo_evento():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(lambda c: SQLModel.metadata.create_all(c, tables=[MensajeriaOutbox.__table__]))
        evento = MessageEvent(tenant_id="test", channel=MessageChannel.PERSON_TO_PERSON,
                              sender_id=1, recipient_id=2, payload=MessagePayload(text="hola"))
        async with AsyncSession(engine, expire_on_commit=False) as db:
            db.add(MensajeriaOutbox(id=evento.event_id, id_conversacion=evento.conversation_id,
                   id_mensaje=evento.message_id, tipo_evento=evento.event_type.value,
                   payload=evento.model_dump(mode="json")))
            await db.commit()
            pub = Publisher()
            assert await publicar_uno(db, pub, "test")
            fila = await db.get(MensajeriaOutbox, evento.event_id)
            assert fila.publicado_en is None and fila.intentos == 1
            fila.siguiente_intento_en = ahora() - timedelta(seconds=1)
            await db.commit()
            pub.falla = False
            assert await publicar_uno(db, pub, "test")
            await db.refresh(fila)
            assert fila.publicado_en is not None
            assert pub.ids == [evento.event_id, evento.event_id]
            await db.rollback()
            assert not await publicar_uno(db, pub, "test")
    finally:
        await engine.dispose()
