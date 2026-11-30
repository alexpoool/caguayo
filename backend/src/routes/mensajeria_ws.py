"""Canal WebSocket de mensajería.

Ruta: ``/api/v1/mensajeria/ws/conversations/{id}?token=<JWT>``

El navegador no permite mandar ``Authorization`` en el handshake de WebSocket,
por eso el token viaja en el query string. Es una concesión consciente: el
token queda en logs de acceso; para producción conviene un ticket efímero o
un subprotocolo. Aquí se documenta como limitación de la tesis.

El mensaje que llega por el socket pasa por el mismo servicio que el REST, así
que permisos, persistencia y eventos no se duplican. La difusión es en memoria
del proceso; con varios workers habría que usar Redis o consumir Kafka.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from sqlmodel.ext.asyncio.session import AsyncSession

from src.database.connection import get_session, set_current_db
from src.dto.mensajeria_dto import MensajeCreate
from src.messaging.websocket_manager import websocket_manager
from src.routes.mensajeria import (
    ContextoUsuario,
    _decodificar_token,
    contexto_desde_payload,
    serializar_mensaje,
)
from src.services.mensajeria_service import mensajeria_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/mensajeria", tags=["mensajeria"])


@asynccontextmanager
async def _sesion_tenant(tenant_id: str) -> AsyncIterator[AsyncSession]:
    """Abre una sesión para el tenant del JWT durante toda la conexión."""
    set_current_db(tenant_id)
    agenes = get_session()
    sesion = await anext(agenes)
    try:
        yield sesion
    finally:
        await agenes.aclose()


def _token_de_websocket(websocket: WebSocket) -> str | None:
    token = websocket.query_params.get("token")
    if token and token.strip():
        return token.strip()

    authorization = websocket.headers.get("authorization", "")
    if authorization.startswith("Bearer "):
        return authorization.removeprefix("Bearer ").strip()
    return None


async def _error_y_cerrar(
    websocket: WebSocket,
    *,
    status_code: int,
    detail: str,
    close_code: int,
) -> None:
    try:
        await websocket.send_json(
            {"type": "error", "code": status_code, "detail": detail}
        )
    except Exception:  # noqa: BLE001 - el cliente ya se fue
        pass
    try:
        await websocket.close(code=close_code)
    except Exception:  # noqa: BLE001 - cierre idempotente
        pass


@router.websocket("/ws/conversations/{id_conversacion}")
async def conversacion_websocket(websocket: WebSocket, id_conversacion: UUID):
    await websocket.accept()
    id_usuario: int | None = None

    token = _token_de_websocket(websocket)
    if not token:
        await _error_y_cerrar(
            websocket,
            status_code=401,
            detail="Falta el token de autenticación",
            close_code=4401,
        )
        return

    try:
        payload = _decodificar_token(f"Bearer {token}")
        contexto: ContextoUsuario = contexto_desde_payload(payload)
        id_usuario = contexto.id_usuario
    except HTTPException as exc:
        await _error_y_cerrar(
            websocket,
            status_code=exc.status_code,
            detail=str(exc.detail),
            close_code=4401,
        )
        return

    try:
        async with _sesion_tenant(contexto.tenant_id) as db:
            try:
                await mensajeria_service.obtener_conversacion(
                    db,
                    id_conversacion=id_conversacion,
                    id_usuario=contexto.id_usuario,
                )
            except HTTPException as exc:
                await _error_y_cerrar(
                    websocket,
                    status_code=exc.status_code,
                    detail=str(exc.detail),
                    close_code=4403 if exc.status_code == 403 else 4404,
                )
                return

            websocket_manager.add(contexto.tenant_id, id_conversacion, contexto.id_usuario, websocket)
            await websocket.send_json(
                {
                    "type": "connected",
                    "conversation_id": str(id_conversacion),
                    "user_id": contexto.id_usuario,
                    "online_users": websocket_manager.online_users(contexto.tenant_id, id_conversacion),
                }
            )

            while True:
                try:
                    data = await websocket.receive_json()
                except ValueError:
                    await websocket.send_json(
                        {
                            "type": "error",
                            "code": 400,
                            "detail": "El frame debe ser JSON válido",
                        }
                    )
                    continue

                if not isinstance(data, dict):
                    await websocket.send_json(
                        {
                            "type": "error",
                            "code": 400,
                            "detail": "El frame debe ser un objeto JSON",
                        }
                    )
                    continue

                if data.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
                    continue

                contenido = data.get("contenido")
                if not isinstance(contenido, str) or not contenido.strip():
                    await websocket.send_json(
                        {
                            "type": "error",
                            "code": 422,
                            "detail": "El mensaje no puede estar vacío",
                        }
                    )
                    continue

                datos_extra = data.get("datos_extra")
                if not isinstance(datos_extra, dict):
                    datos_extra = {}

                try:
                    mensaje = await mensajeria_service.enviar_mensaje(
                        db,
                        id_conversacion=id_conversacion,
                        datos=MensajeCreate(
                            contenido=contenido,
                            tipo="usuario",
                            datos_extra=datos_extra,
                        ),
                        id_usuario=contexto.id_usuario,
                        tenant_id=contexto.tenant_id,
                    )
                except HTTPException as exc:
                    await websocket.send_json(
                        {
                            "type": "error",
                            "code": exc.status_code,
                            "detail": str(exc.detail),
                        }
                    )
                    continue

                await websocket_manager.broadcast(
                    contexto.tenant_id,
                    id_conversacion,
                    {"type": "message.created", "message": serializar_mensaje(mensaje)},
                )

    except WebSocketDisconnect:
        pass
    except Exception:  # noqa: BLE001 - no tumbar el servidor por un socket
        logger.exception("error inesperado en websocket conversacion=%s", id_conversacion)
        try:
            await websocket.close(code=1011)
        except Exception:  # noqa: BLE001
            pass
    finally:
        if id_usuario is not None:
            websocket_manager.remove(contexto.tenant_id, id_conversacion, id_usuario, websocket)
