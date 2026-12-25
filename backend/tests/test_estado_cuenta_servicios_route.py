"""Pruebas del endpoint de estado de cuenta de servicios sin tocar PostgreSQL."""
from datetime import date
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from src.routes import estado_cuenta_servicios as route


@pytest.mark.asyncio
async def test_estado_cuenta_requiere_token():
    with pytest.raises(HTTPException) as error:
        await route._usuario_actual(None, object())
    assert error.value.status_code == 401


@pytest.mark.asyncio
async def test_estado_cuenta_rechaza_token_invalido(monkeypatch):
    async def usuario_invalido(*args):
        return None

    monkeypatch.setattr(route, "get_current_user", usuario_invalido)
    with pytest.raises(HTTPException) as error:
        await route._usuario_actual("Bearer token-invalido", object())
    assert error.value.status_code == 401


@pytest.mark.asyncio
async def test_estado_cuenta_exige_permiso_antes_de_consultar(monkeypatch):
    usuario = SimpleNamespace(id_usuario=7, grupo=SimpleNamespace(id_grupo=3))
    servicio_llamado = False

    async def usuario_actual(*args):
        return usuario

    async def sin_permiso(*args):
        raise HTTPException(status_code=403, detail="Sin autorización")

    async def consultar(*args, **kwargs):
        nonlocal servicio_llamado
        servicio_llamado = True

    monkeypatch.setattr(route, "_usuario_actual", usuario_actual)
    monkeypatch.setattr(route, "_exigir_funcionalidad", sin_permiso)
    monkeypatch.setattr(route.EstadoCuentaServiciosService, "consultar", consultar)

    with pytest.raises(HTTPException) as error:
        await route.estado_cuenta_servicios(12, authorization="Bearer token", db=object())

    assert error.value.status_code == 403
    assert servicio_llamado is False


@pytest.mark.asyncio
async def test_estado_cuenta_consulta_con_permiso_y_transmite_filtros(monkeypatch):
    usuario = SimpleNamespace(id_usuario=7, grupo=SimpleNamespace(id_grupo=3))
    permiso = {}
    consulta = {}

    async def usuario_actual(*args):
        return usuario

    async def exigir(db, user, nombre):
        permiso.update(db=db, user=user, nombre=nombre)

    async def consultar(db, **kwargs):
        consulta.update(db=db, **kwargs)
        return {"cliente": {"id_cliente": 12}, "documentos": []}

    monkeypatch.setattr(route, "_usuario_actual", usuario_actual)
    monkeypatch.setattr(route, "_exigir_funcionalidad", exigir)
    monkeypatch.setattr(route.EstadoCuentaServiciosService, "consultar", consultar)

    db = object()
    resultado = await route.estado_cuenta_servicios(
        12,
        fecha_desde=date(2026, 1, 1),
        fecha_hasta=date(2026, 12, 31),
        id_moneda=2,
        situacion="PARCIAL",
        tramo_antiguedad="TRAMO_2",
        fecha_corte=date(2026, 12, 25),
        dias_tramo_1=15,
        dias_tramo_2=45,
        dias_tramo_3=90,
        tipo_movimiento="SALIDA",
        authorization="Bearer valido",
        db=db,
    )

    assert permiso == {"db": db, "user": usuario, "nombre": "clientes.movimientos.ver"}
    assert consulta == {
        "db": db, "id_cliente": 12,
        "fecha_desde": date(2026, 1, 1), "fecha_hasta": date(2026, 12, 31),
        "id_moneda": 2, "situacion": "PARCIAL", "tramo_antiguedad": "TRAMO_2",
        "fecha_corte": date(2026, 12, 25),
        "dias_tramo_1": 15, "dias_tramo_2": 45, "dias_tramo_3": 90,
        "tipo_movimiento": "SALIDA",
    }
    assert resultado == {"cliente": {"id_cliente": 12}, "documentos": []}


@pytest.mark.asyncio
async def test_estado_cuenta_traduce_cliente_inexistente_a_404(monkeypatch):
    usuario = SimpleNamespace(id_usuario=7, grupo=SimpleNamespace(id_grupo=3))

    async def usuario_actual(*args):
        return usuario

    async def exigir(*args):
        return None

    async def no_encontrado(*args, **kwargs):
        raise LookupError("Cliente no encontrado.")

    monkeypatch.setattr(route, "_usuario_actual", usuario_actual)
    monkeypatch.setattr(route, "_exigir_funcionalidad", exigir)
    monkeypatch.setattr(route.EstadoCuentaServiciosService, "consultar", no_encontrado)

    with pytest.raises(HTTPException) as error:
        await route.estado_cuenta_servicios(999, authorization="Bearer valido", db=object())
    assert error.value.status_code == 404
    assert error.value.detail == "Cliente no encontrado."


@pytest.mark.asyncio
async def test_estado_cuenta_traduce_filtros_invalidos_a_400(monkeypatch):
    usuario = SimpleNamespace(id_usuario=7, grupo=SimpleNamespace(id_grupo=3))

    async def usuario_actual(*args):
        return usuario

    async def exigir(*args):
        return None

    async def filtro_invalido(*args, **kwargs):
        raise ValueError("Límites de antigüedad inválidos.")

    monkeypatch.setattr(route, "_usuario_actual", usuario_actual)
    monkeypatch.setattr(route, "_exigir_funcionalidad", exigir)
    monkeypatch.setattr(route.EstadoCuentaServiciosService, "consultar", filtro_invalido)

    with pytest.raises(HTTPException) as error:
        await route.estado_cuenta_servicios(12, authorization="Bearer valido", db=object())
    assert error.value.status_code == 400
    assert error.value.detail == "Límites de antigüedad inválidos."
