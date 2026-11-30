"""Publicador de outbox por tenant. Ejecutar como proceso independiente.

Entrega al menos una vez; el consumidor debe deduplicar por event_id.
Se mantiene el orden de creación de cada tenant: un evento pendiente bloquea
los posteriores mientras se reintenta. Un único worker por tenant recomendado.
"""
import argparse
import asyncio
import logging
from datetime import timedelta

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.messaging.contracts import MessageEvent
from src.messaging.event_bus import EventPublisher, KafkaEventPublisher
from src.models.mensajeria_outbox import MensajeriaOutbox, ahora

logger = logging.getLogger(__name__)


async def publicar_uno(db: AsyncSession, publisher: EventPublisher, tenant_id: str) -> bool:
    async with db.begin():
        resultado = await db.exec(
            select(MensajeriaOutbox)
            .where(MensajeriaOutbox.publicado_en.is_(None))
            .order_by(MensajeriaOutbox.creado_en, MensajeriaOutbox.id)
            .limit(1)
            .with_for_update()
        )
        fila = resultado.first()
        if fila is None:
            return False
        momento = ahora()
        siguiente = fila.siguiente_intento_en
        if siguiente.tzinfo is None:  # SQLite en pruebas
            siguiente = siguiente.replace(tzinfo=momento.tzinfo)
        if siguiente > momento:
            return False
        try:
            evento = MessageEvent.model_validate(fila.payload)
            if evento.tenant_id != tenant_id or evento.event_id != fila.id:
                raise ValueError("Envelope fuera del tenant o ID inconsistente")
            await asyncio.wait_for(publisher.publish(evento), timeout=15)
        except Exception as exc:
            fila.intentos += 1
            fila.ultimo_error = type(exc).__name__
            fila.siguiente_intento_en = ahora() + timedelta(seconds=min(300, 2 ** min(fila.intentos, 8)))
            logger.warning("outbox pendiente id=%s intento=%d", fila.id, fila.intentos)
        else:
            fila.publicado_en = ahora()
            fila.ultimo_error = None
        db.add(fila)
        return True


async def ejecutar(tenant_id: str) -> None:
    from src.core.config import settings
    from src.database.connection import get_auth_session

    if not settings.KAFKA_ENABLED:
        raise SystemExit("KAFKA_ENABLED=false: los eventos permanecen pendientes")
    publisher = KafkaEventPublisher()
    try:
        while True:
            try:
                async for db in get_auth_session(tenant_id):
                    trabajo = await publicar_uno(db, publisher, tenant_id)
                if not trabajo:
                    await asyncio.sleep(1)
            except Exception:
                logger.warning("outbox: error de sesión; reintento")
                await asyncio.sleep(5)
    finally:
        await publisher.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Publicador Kafka de un tenant")
    parser.add_argument("--tenant", required=True, help="Nombre de la base de datos del tenant")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    asyncio.run(ejecutar(args.tenant))
