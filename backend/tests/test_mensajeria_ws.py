"""Tests de integración del WebSocket de mensajería.

No tocan PostgreSQL: sustituyen la sesión por un objeto vacío y el servicio por
funciones falsas. Así se prueba el contrato del socket (auth, permisos,
difusión y REST -> WS) sin depender de la base real.
"""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from jose import jwt
from starlette.websockets import WebSocketDisconnect

from main import app
from src.database.connection import get_session
from src.messaging.websocket_manager import websocket_manager
from src.models.mensajeria import Mensaje
from src.routes.mensajeria import SECRET_KEY
from src.services.mensajeria_service import mensajeria_service

CONV = UUID("00000000-0000-0000-0000-0000000000aa")
_SECRET = SECRET_KEY or "test-secret"


def _token(id_usuario: int) -> str:
    return jwt.encode(
        {
            "sub": str(id_usuario),
            "base_datos": "caguayo_test",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        _SECRET,
        algorithm="HS256",
    )


@pytest.fixture
def ws_client(monkeypatch):
    async def fake_session():
        yield object()

    monkeypatch.setattr("src.routes.mensajeria_ws.get_session", fake_session)
    app.dependency_overrides[get_session] = fake_session
    websocket_manager._rooms.clear()

    with TestClient(app) as cliente:
        yield cliente

    app.dependency_overrides.clear()
    websocket_manager._rooms.clear()


@pytest.fixture
def fake_service(monkeypatch):
    async def obtener_conversacion(db, *, id_conversacion, id_usuario):
        if id_usuario not in (1, 2):
            raise HTTPException(status_code=403, detail="No participa en esta conversación")
        return SimpleNamespace(id=id_conversacion, canal="person_to_person")

    async def enviar_mensaje(db, *, id_conversacion, datos, id_usuario, tenant_id):
        return Mensaje(
            id=uuid4(),
            id_conversacion=id_conversacion,
            id_remitente=id_usuario,
            tipo="usuario",
            contenido=datos.contenido,
            datos_extra={},
            creado_en=datetime.now(timezone.utc),
        )

    monkeypatch.setattr(mensajeria_service, "obtener_conversacion", obtener_conversacion)
    monkeypatch.setattr(mensajeria_service, "enviar_mensaje", enviar_mensaje)


def test_dos_clientes_reciben_el_mensaje(ws_client, fake_service):
    with ws_client.websocket_connect(
        f"/api/v1/mensajeria/ws/conversations/{CONV}?token={_token(1)}"
    ) as ws1:
        assert ws1.receive_json()["type"] == "connected"

        with ws_client.websocket_connect(
            f"/api/v1/mensajeria/ws/conversations/{CONV}?token={_token(2)}"
        ) as ws2:
            assert ws2.receive_json()["type"] == "connected"

            ws1.send_json({"contenido": "hola desde el socket"})

            recibido_1 = ws1.receive_json()
            recibido_2 = ws2.receive_json()

    assert recibido_1["type"] == "message.created"
    assert recibido_2["type"] == "message.created"
    assert recibido_1["message"]["contenido"] == "hola desde el socket"
    assert recibido_2["message"]["contenido"] == "hola desde el socket"


def test_rest_publica_a_los_sockets(ws_client, fake_service):
    with ws_client.websocket_connect(
        f"/api/v1/mensajeria/ws/conversations/{CONV}?token={_token(1)}"
    ) as ws:
        assert ws.receive_json()["type"] == "connected"

        respuesta = ws_client.post(
            f"/api/v1/mensajeria/conversations/{CONV}/messages",
            json={"contenido": "hola desde REST"},
            headers={"Authorization": f"Bearer {_token(1)}"},
        )
        assert respuesta.status_code == 201
        assert ws.receive_json()["message"]["contenido"] == "hola desde REST"


def test_token_invalido_cierra_con_4401(ws_client):
    with pytest.raises(WebSocketDisconnect) as cierre:
        with ws_client.websocket_connect(
            f"/api/v1/mensajeria/ws/conversations/{CONV}?token=no-es-un-jwt"
        ) as ws:
            error = ws.receive_json()
            ws.receive_json()

    assert error["type"] == "error"
    assert error["code"] == 401
    assert cierre.value.code == 4401


def test_ajeno_cierra_con_4403(ws_client, fake_service):
    with pytest.raises(WebSocketDisconnect) as cierre:
        with ws_client.websocket_connect(
            f"/api/v1/mensajeria/ws/conversations/{CONV}?token={_token(99)}"
        ) as ws:
            error = ws.receive_json()
            ws.receive_json()

    assert error["type"] == "error"
    assert error["code"] == 403
    assert cierre.value.code == 4403


def test_autenticacion_en_primer_frame_sin_token_en_url(ws_client, fake_service):
    with ws_client.websocket_connect(
        f"/api/v1/mensajeria/ws/conversations/{CONV}"
    ) as ws:
        ws.send_json({"type": "auth", "token": _token(1)})
        assert ws.receive_json()["type"] == "connected"
        ws.send_json({"type": "ping"})
        assert ws.receive_json()["type"] == "pong"
