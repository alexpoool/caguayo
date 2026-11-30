"""Conexiones WebSocket activas por conversación.

El manager vive en memoria del proceso. Para la tesis (un solo worker de
uvicorn) alcanza; con varios workers cada uno tendría su propio mapa y haría
falta Redis o consumir los eventos de Kafka para difundir entre procesos.

No persiste nada: la fuente de verdad sigue siendo PostgreSQL. Si el proceso
se reinicia, los clientes se reconectan y recuperan el historial por REST.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Protocol
from uuid import UUID

logger = logging.getLogger(__name__)


class SocketLike(Protocol):
    async def send_json(self, payload: dict) -> None: ...


class ConnectionManager:
    def __init__(self) -> None:
        # (tenant, conversación) -> usuario -> sockets
        self._rooms: dict[tuple[str, UUID], dict[int, set[SocketLike]]] = defaultdict(
            lambda: defaultdict(set)
        )

    def add(self, tenant_id: str, id_conversacion: UUID, id_usuario: int, websocket: SocketLike) -> None:
        self._rooms[(tenant_id, id_conversacion)][id_usuario].add(websocket)

    def remove(self, tenant_id: str, id_conversacion: UUID, id_usuario: int, websocket: SocketLike) -> None:
        usuarios = self._rooms.get((tenant_id, id_conversacion))
        if not usuarios:
            return
        sockets = usuarios.get(id_usuario)
        if sockets is not None:
            sockets.discard(websocket)
            if not sockets:
                usuarios.pop(id_usuario, None)
        if not usuarios:
            self._rooms.pop((tenant_id, id_conversacion), None)

    def online_users(self, tenant_id: str, id_conversacion: UUID) -> list[int]:
        return sorted(self._rooms.get((tenant_id, id_conversacion), {}).keys())

    async def broadcast(
        self,
        tenant_id: str,
        id_conversacion: UUID,
        payload: dict,
        *,
        exclude: SocketLike | None = None,
    ) -> int:
        """Envía el payload a todos los sockets de la conversación.

        Devuelve cuántos envíos salieron bien. Un socket muerto se descarta y
        no interrumpe al resto.
        """
        enviados = 0
        usuarios = self._rooms.get((tenant_id, id_conversacion), {})
        for id_usuario, sockets in list(usuarios.items()):
            for websocket in list(sockets):
                if websocket is exclude:
                    continue
                try:
                    await websocket.send_json(payload)
                    enviados += 1
                except Exception:  # noqa: BLE001 - el socket ya no está
                    logger.info(
                        "socket muerto; se descarta conversacion=%s usuario=%s",
                        id_conversacion,
                        id_usuario,
                    )
                    self.remove(tenant_id, id_conversacion, id_usuario, websocket)
        return enviados


websocket_manager = ConnectionManager()
