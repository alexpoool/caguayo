from __future__ import annotations

import json
import logging
from typing import Protocol

from src.core.config import settings
from src.messaging.contracts import MessageEvent

logger = logging.getLogger(__name__)


class EventPublisher(Protocol):
    async def publish(self, event: MessageEvent) -> None:
        """Publica un evento de mensajería."""


class LoggingEventPublisher:
    async def publish(self, event: MessageEvent) -> None:
        logger.info(
            "messaging_event type=%s event_id=%s",
            event.event_type.value,
            event.event_id,
        )


class KafkaEventPublisher:
    def __init__(self) -> None:
        self._producer = None

    async def close(self) -> None:
        producer, self._producer = self._producer, None
        if producer is not None:
            await producer.stop()

    async def publish(self, event: MessageEvent) -> None:
        try:
            from aiokafka import AIOKafkaProducer
        except ImportError as exc:
            raise RuntimeError("KAFKA_ENABLED=true requiere instalar aiokafka") from exc

        try:
            if self._producer is None:
                self._producer = AIOKafkaProducer(
                    bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                    acks="all", enable_idempotence=True, request_timeout_ms=10000,
                )
                await self._producer.start()
            payload = json.dumps(event.model_dump(mode="json"), ensure_ascii=False).encode("utf-8")
            await self._producer.send_and_wait(
                settings.KAFKA_MESSAGE_TOPIC, payload,
                key=f"{event.tenant_id}:{event.conversation_id}".encode(),
            )
        except BaseException:
            await self.close()
            raise


def get_event_publisher() -> EventPublisher:
    if settings.KAFKA_ENABLED:
        return KafkaEventPublisher()
    return LoggingEventPublisher()
