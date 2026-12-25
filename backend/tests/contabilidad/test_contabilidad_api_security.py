"""Pruebas unitarias de autenticación y autorización del router de pagos."""
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from src.routes.pagos import (
    _exigir_funcionalidad,
    _usuario_actual,
    router as pagos_router,
)


def _usuario(id_grupo=7):
    grupo = SimpleNamespace(id_grupo=id_grupo) if id_grupo is not None else None
    return SimpleNamespace(id_usuario=41, grupo=grupo)


@pytest.mark.asyncio
async def test_pagos_rechaza_solicitud_sin_bearer():
    with pytest.raises(HTTPException) as error:
        await _usuario_actual(None, MagicMock())
    assert error.value.status_code == 401


@pytest.mark.asyncio
async def test_pagos_rechaza_esquema_de_autorizacion_incorrecto():
    with pytest.raises(HTTPException) as error:
        await _usuario_actual("Basic token", MagicMock())
    assert error.value.status_code == 401


@pytest.mark.asyncio
async def test_pagos_rechaza_token_invalido():
    db = MagicMock()
    with patch("src.routes.pagos.get_current_user", new_callable=AsyncMock, return_value=None):
        with pytest.raises(HTTPException) as error:
            await _usuario_actual("Bearer token-invalido", db)
    assert error.value.status_code == 401


@pytest.mark.asyncio
async def test_pagos_acepta_usuario_con_token_valido():
    db = MagicMock()
    esperado = _usuario()
    with patch("src.routes.pagos.get_current_user", new_callable=AsyncMock, return_value=esperado):
        actual = await _usuario_actual("Bearer token-valido", db)
    assert actual is esperado


@pytest.mark.asyncio
async def test_pagos_rechaza_usuario_sin_grupo():
    db = MagicMock()
    with pytest.raises(HTTPException) as error:
        await _exigir_funcionalidad(db, _usuario(None), "pagos_consultar")
    assert error.value.status_code == 403
    db.execute.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "permiso",
    ["pagos_consultar", "pagos_registrar", "pagos_anular", "pagos_devolver"],
)
async def test_pagos_rechaza_funcionalidad_no_asignada(permiso):
    db = MagicMock()
    resultado = MagicMock()
    resultado.scalar_one_or_none.return_value = None
    db.execute = AsyncMock(return_value=resultado)
    with pytest.raises(HTTPException) as error:
        await _exigir_funcionalidad(db, _usuario(), permiso)
    assert error.value.status_code == 403
    assert permiso in error.value.detail


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "permiso",
    ["pagos_consultar", "pagos_registrar", "pagos_anular", "pagos_devolver"],
)
async def test_pagos_acepta_funcionalidad_asignada(permiso):
    db = MagicMock()
    resultado = MagicMock()
    resultado.scalar_one_or_none.return_value = 1
    db.execute = AsyncMock(return_value=resultado)
    await _exigir_funcionalidad(db, _usuario(), permiso)
    db.execute.assert_awaited_once()


def test_router_pagos_expone_solo_operaciones_declaradas():
    rutas = {
        (ruta.path, metodo)
        for ruta in pagos_router.routes
        for metodo in (ruta.methods or set())
    }
    assert ("/pagos", "POST") in rutas
    assert ("/pagos", "GET") in rutas
    assert ("/pagos/{id_pago}/devoluciones", "POST") in rutas
    assert ("/pagos/devoluciones/{id_devolucion}/entregas", "POST") in rutas
    assert not any(
        metodo in {"PUT", "PATCH", "DELETE"}
        and path.startswith("/pagos")
        for path, metodo in rutas
    )


def test_router_movimientos_cliente_solo_expone_consulta_hoy():
    # Diagnóstico explícito: el router actual de pagos solo registra GET para
    # movimientos-cliente. No se simulan operaciones de ciclo de vida ausentes.
    from src.routes.pagos import router

    rutas = [
        (ruta.path, metodo)
        for ruta in router.routes
        for metodo in (ruta.methods or set())
        if "movimientos-cliente" in ruta.path
    ]
    assert rutas == [("/pagos/movimientos-cliente", "GET")]

def test_rutas_documentales_de_facturas_generales_y_servicios_estan_registradas():
    from src.routes.servicios import facturas_servicio_router
    from src.routes.ventas_operaciones import facturas_router

    servicio = {
        (ruta.path, metodo)
        for ruta in facturas_servicio_router.routes
        for metodo in (ruta.methods or set())
    }
    general = {
        (ruta.path, metodo)
        for ruta in facturas_router.routes
        for metodo in (ruta.methods or set())
    }

    assert ("/facturas-servicio/{id}/rectificaciones", "POST") in servicio
    assert ("/facturas-servicio/{id}/versiones", "GET") in servicio
    assert ("/facturas-servicio/{id}/versiones/comparar", "GET") in servicio
    assert ("/facturas-servicio/{id}/historial", "GET") in servicio
    assert ("/facturas-servicio/{id}/aprobar", "POST") in servicio

    assert ("/facturas/{factura_id}/rectificaciones", "POST") in general
    assert ("/facturas/{factura_id}/versiones", "GET") in general
    assert ("/facturas/{factura_id}/versiones/comparar", "GET") in general
    assert ("/facturas/{factura_id}/historial", "GET") in general
    assert ("/facturas/{factura_id}/aprobar", "POST") in general
