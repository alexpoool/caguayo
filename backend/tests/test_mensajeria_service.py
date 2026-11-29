"""Tests de la Fase 1 de mensajería sobre SQLite en memoria.

Se crean solo las tres tablas del módulo: las claves foráneas apuntan a
`usuarios`, que aquí no existe, y SQLite no las valida por defecto.
"""

import pytest
import pytest_asyncio
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

from src.dto.mensajeria_dto import ConversacionCreate, MensajeCreate
from src.models.mensajeria import Conversacion, ConversacionParticipante, Mensaje
from src.services.mensajeria_service import MensajeriaService

TABLAS = [
    Conversacion.__table__,
    ConversacionParticipante.__table__,
    Mensaje.__table__,
]


@pytest_asyncio.fixture
async def sesion() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(lambda c: SQLModel.metadata.create_all(c, tables=TABLAS))
    maker = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with maker() as session:
        yield session
    await engine.dispose()


@pytest.fixture
def servicio() -> MensajeriaService:
    return MensajeriaService()


@pytest.mark.asyncio
async def test_crear_conversacion_registra_participantes(sesion, servicio):
    conversacion = await servicio.crear_conversacion(
        sesion,
        datos=ConversacionCreate(titulo="Ventas de octubre", participantes=[2]),
        id_usuario=1,
        tenant_id="caguayo_test",
    )

    assert conversacion.id is not None
    assert conversacion.canal == "person_to_person"

    participantes = await servicio.listar_participantes(
        sesion, id_conversacion=conversacion.id, id_usuario=1
    )
    assert {p.id_usuario for p in participantes} == {1, 2}


@pytest.mark.asyncio
async def test_enviar_mensaje_persiste_y_actualiza_conversacion(sesion, servicio):
    conversacion = await servicio.crear_conversacion(
        sesion,
        datos=ConversacionCreate(participantes=[2]),
        id_usuario=1,
        tenant_id="caguayo_test",
    )

    mensaje = await servicio.enviar_mensaje(
        sesion,
        id_conversacion=conversacion.id,
        datos=MensajeCreate(contenido="  hola  "),
        id_usuario=1,
        tenant_id="caguayo_test",
    )

    assert mensaje.contenido == "hola"
    assert mensaje.id_remitente == 1
    assert mensaje.leido_en is None

    actualizada = await servicio.obtener_conversacion(
        sesion, id_conversacion=conversacion.id, id_usuario=1
    )
    assert actualizada.ultimo_mensaje_en is not None

    mensajes, total = await servicio.listar_mensajes(
        sesion, id_conversacion=conversacion.id, id_usuario=2
    )
    assert total == 1
    assert mensajes[0].id == mensaje.id


@pytest.mark.asyncio
async def test_ajeno_no_puede_escribir_ni_leer(sesion, servicio):
    conversacion = await servicio.crear_conversacion(
        sesion,
        datos=ConversacionCreate(participantes=[2]),
        id_usuario=1,
        tenant_id="caguayo_test",
    )

    with pytest.raises(HTTPException) as error:
        await servicio.enviar_mensaje(
            sesion,
            id_conversacion=conversacion.id,
            datos=MensajeCreate(contenido="no debería entrar"),
            id_usuario=99,
            tenant_id="caguayo_test",
        )
    assert error.value.status_code == 403

    with pytest.raises(HTTPException) as error:
        await servicio.listar_mensajes(
            sesion, id_conversacion=conversacion.id, id_usuario=99
        )
    assert error.value.status_code == 403


@pytest.mark.asyncio
async def test_marcar_leido_sella_entrega_y_lectura(sesion, servicio):
    conversacion = await servicio.crear_conversacion(
        sesion,
        datos=ConversacionCreate(participantes=[2]),
        id_usuario=1,
        tenant_id="caguayo_test",
    )
    mensaje = await servicio.enviar_mensaje(
        sesion,
        id_conversacion=conversacion.id,
        datos=MensajeCreate(contenido="revísalo"),
        id_usuario=1,
        tenant_id="caguayo_test",
    )

    leido = await servicio.marcar_leido(
        sesion, id_mensaje=mensaje.id, id_usuario=2, tenant_id="caguayo_test"
    )
    assert leido.entregado_en is not None
    assert leido.leido_en is not None

    participante = await servicio.repo.obtener_participante(
        sesion, id_conversacion=conversacion.id, id_usuario=2
    )
    assert participante.ultima_lectura_en is not None


@pytest.mark.asyncio
async def test_canal_persona_agente_no_exige_segundo_participante(sesion, servicio):
    conversacion = await servicio.crear_conversacion(
        sesion,
        datos=ConversacionCreate(canal="person_to_agent"),
        id_usuario=7,
        tenant_id="caguayo_test",
    )
    assert conversacion.canal == "person_to_agent"


@pytest.mark.asyncio
async def test_canal_invalido_y_conversacion_sin_pares(sesion, servicio):
    with pytest.raises(HTTPException) as error:
        await servicio.crear_conversacion(
            sesion,
            datos=ConversacionCreate(canal="telepatia"),
            id_usuario=1,
            tenant_id="caguayo_test",
        )
    assert error.value.status_code == 422

    with pytest.raises(HTTPException) as error:
        await servicio.crear_conversacion(
            sesion,
            datos=ConversacionCreate(canal="person_to_person"),
            id_usuario=1,
            tenant_id="caguayo_test",
        )
    assert error.value.status_code == 422
