"""Tests del manager de conexiones WebSocket."""

import pytest

from src.messaging.websocket_manager import ConnectionManager


class FakeSocket:
    def __init__(self, *, fail: bool = False):
        self.fail = fail
        self.sent: list[dict] = []

    async def send_json(self, payload: dict) -> None:
        if self.fail:
            raise RuntimeError("socket muerto")
        self.sent.append(payload)


@pytest.mark.asyncio
async def test_broadcast_llega_a_todos_los_sockets():
    manager = ConnectionManager()
    from uuid import UUID

    conv = UUID("00000000-0000-0000-0000-000000000001")
    uno = FakeSocket()
    dos = FakeSocket()
    manager.add("tenant_a", conv, 1, uno)
    manager.add("tenant_a", conv, 2, dos)

    enviados = await manager.broadcast("tenant_a", conv, {"type": "message", "texto": "hola"})

    assert enviados == 2
    assert uno.sent == [{"type": "message", "texto": "hola"}]
    assert dos.sent == [{"type": "message", "texto": "hola"}]
    assert manager.online_users("tenant_a", conv) == [1, 2]


@pytest.mark.asyncio
async def test_socket_muerto_se_descarta_sin_cortar_el_resto():
    from uuid import UUID

    manager = ConnectionManager()
    conv = UUID("00000000-0000-0000-0000-000000000002")
    muerto = FakeSocket(fail=True)
    vivo = FakeSocket()
    manager.add("tenant_a", conv, 1, muerto)
    manager.add("tenant_a", conv, 2, vivo)

    enviados = await manager.broadcast("tenant_a", conv, {"type": "message"})

    assert enviados == 1
    assert manager.online_users("tenant_a", conv) == [2]
    assert vivo.sent == [{"type": "message"}]


@pytest.mark.asyncio
async def test_remove_limpia_la_sala():
    from uuid import UUID

    manager = ConnectionManager()
    conv = UUID("00000000-0000-0000-0000-000000000003")
    socket = FakeSocket()
    manager.add("tenant_a", conv, 1, socket)
    manager.remove("tenant_a", conv, 1, socket)

    assert manager.online_users("tenant_a", conv) == []


@pytest.mark.asyncio
async def test_mismo_uuid_no_comparte_sala_entre_tenants():
    from uuid import UUID

    manager = ConnectionManager()
    conv = UUID("00000000-0000-0000-0000-000000000004")
    a = FakeSocket()
    b = FakeSocket()
    manager.add("tenant_a", conv, 1, a)
    manager.add("tenant_b", conv, 2, b)

    assert await manager.broadcast("tenant_a", conv, {"type": "message"}) == 1
    assert a.sent == [{"type": "message"}]
    assert b.sent == []
    assert manager.online_users("tenant_a", conv) == [1]
    assert manager.online_users("tenant_b", conv) == [2]

    manager.remove("tenant_a", conv, 1, a)
    assert manager.online_users("tenant_a", conv) == []
    assert manager.online_users("tenant_b", conv) == [2]
