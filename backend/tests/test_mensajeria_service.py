"""Tests de la Fase 1 de mensajería sobre SQLite en memoria.

Se crean las tablas del módulo y usuarios con datos de prueba.
SQLite no sustituye la validación de migraciones y claves foráneas en PostgreSQL.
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
from src.models.usuarios import Usuario
from src.models.mensajeria_outbox import MensajeriaOutbox
from sqlmodel import select

TABLAS = [
    Usuario.__table__,
    Conversacion.__table__,
    ConversacionParticipante.__table__,
    Mensaje.__table__,
    MensajeriaOutbox.__table__,
]


@pytest_asyncio.fixture
async def sesion() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(lambda c: SQLModel.metadata.create_all(c, tables=TABLAS))
        await conn.execute(
            Usuario.__table__.insert(),
            [
                dict(id_usuario=i, ci=str(i), nombre="Prueba", primer_apellido="Usuario",
                     cargo="Prueba", alias=f"usuario{i}", contrasenia="no-real", id_grupo=1)
                for i in (1, 2, 3, 7)
            ],
        )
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
async def test_entrega_y_lectura_son_transiciones_distintas(sesion, servicio):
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

    with pytest.raises(HTTPException) as error:
        await servicio.marcar_leido(
            sesion, id_mensaje=mensaje.id, id_usuario=2, tenant_id="caguayo_test"
        )
    assert error.value.status_code == 409
    entregado, cambio = await servicio.marcar_entregado(
        sesion, id_mensaje=mensaje.id, id_usuario=2, tenant_id="caguayo_test"
    )
    assert cambio and entregado.entregado_en is not None
    assert entregado.leido_en is None
    fecha_entrega = entregado.entregado_en
    participante_previo = await servicio.repo.obtener_participante(
        sesion, id_conversacion=conversacion.id, id_usuario=2
    )
    assert participante_previo.ultima_lectura_en is None
    _, repetido = await servicio.marcar_entregado(
        sesion, id_mensaje=mensaje.id, id_usuario=2, tenant_id="caguayo_test"
    )
    assert not repetido
    leido = await servicio.marcar_leido(
        sesion, id_mensaje=mensaje.id, id_usuario=2, tenant_id="caguayo_test"
    )
    assert leido.entregado_en == fecha_entrega
    fecha_lectura = leido.leido_en
    _, repetido = await servicio.confirmar_lectura(
        sesion, id_mensaje=mensaje.id, id_usuario=2, tenant_id="caguayo_test"
    )
    assert not repetido and leido.leido_en == fecha_lectura
    assert leido.entregado_en is not None
    assert leido.leido_en is not None

    participante = await servicio.repo.obtener_participante(
        sesion, id_conversacion=conversacion.id, id_usuario=2
    )
    assert participante.ultima_lectura_en == fecha_lectura
    assert participante_previo.ultima_lectura_en == fecha_lectura
    # Comprobar el valor persistido, no solamente el objeto en memoria.
    fecha_persistida = (await sesion.exec(
        select(ConversacionParticipante.ultima_lectura_en).where(
            ConversacionParticipante.id == participante.id
        )
    )).one()
    assert fecha_persistida == fecha_lectura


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


@pytest.mark.asyncio
@pytest.mark.parametrize("canal,participantes", [
    ("person_to_person", [2, 3]),
    ("person_to_agent", [2]),
])
async def test_rechaza_cardinalidad_invalida(sesion, servicio, canal, participantes):
    with pytest.raises(HTTPException) as error:
        await servicio.crear_conversacion(
            sesion, datos=ConversacionCreate(canal=canal, participantes=participantes),
            id_usuario=1, tenant_id="caguayo_test",
        )
    assert error.value.status_code == 422
    assert await servicio.repo.contar_conversaciones(sesion, id_usuario=1) == 0


@pytest.mark.asyncio
async def test_rechaza_participante_inexistente_sin_persistir(sesion, servicio):
    with pytest.raises(HTTPException) as error:
        await servicio.crear_conversacion(
            sesion, datos=ConversacionCreate(participantes=[999]),
            id_usuario=1, tenant_id="caguayo_test",
        )
    assert error.value.status_code == 404
    assert await servicio.repo.contar_conversaciones(sesion, id_usuario=1) == 0


@pytest.mark.asyncio
async def test_agente_es_implicito_y_no_un_usuario_ficticio(sesion, servicio):
    conversacion = await servicio.crear_conversacion(
        sesion, datos=ConversacionCreate(canal="person_to_agent", participantes=[1, 1]),
        id_usuario=1, tenant_id="caguayo_test",
    )
    participantes = await servicio.listar_participantes(
        sesion, id_conversacion=conversacion.id, id_usuario=1,
    )
    assert [p.id_usuario for p in participantes] == [1]


@pytest.mark.asyncio
@pytest.mark.parametrize("contenido,tipo", [
    ("   ", "usuario"),
    ("hola", "agente"),
    ("hola", "sistema"),
    ("x" * 20001, "usuario"),
])
async def test_rechaza_mensaje_invalido(sesion, servicio, contenido, tipo):
    conversacion = await servicio.crear_conversacion(
        sesion, datos=ConversacionCreate(participantes=[2]),
        id_usuario=1, tenant_id="caguayo_test",
    )
    with pytest.raises(HTTPException) as error:
        await servicio.enviar_mensaje(
            sesion, id_conversacion=conversacion.id,
            datos=MensajeCreate(contenido=contenido, tipo=tipo),
            id_usuario=1, tenant_id="caguayo_test",
        )
    assert error.value.status_code == 422
    assert await servicio.repo.contar_mensajes(sesion, id_conversacion=conversacion.id) == 0


@pytest.mark.asyncio
async def test_confirmaciones_rechazan_emisor_y_ajenos(sesion, servicio):
    conversacion = await servicio.crear_conversacion(
        sesion, datos=ConversacionCreate(participantes=[2]),
        id_usuario=1, tenant_id="caguayo_test",
    )
    mensaje = await servicio.enviar_mensaje(
        sesion, id_conversacion=conversacion.id, datos=MensajeCreate(contenido="hola"),
        id_usuario=1, tenant_id="caguayo_test",
    )
    for confirmar in (servicio.marcar_entregado, servicio.marcar_leido):
        for usuario, codigo in ((1, 422), (3, 403)):
            with pytest.raises(HTTPException) as error:
                await confirmar(
                    sesion, id_mensaje=mensaje.id, id_usuario=usuario,
                    tenant_id="caguayo_test",
                )
            assert error.value.status_code == codigo


@pytest.mark.asyncio
async def test_outbox_transiciones_y_reintentos(sesion, servicio):
    conv = await servicio.crear_conversacion(
        sesion, datos=ConversacionCreate(participantes=[2]),
        id_usuario=1, tenant_id="caguayo_test",
    )
    msg = await servicio.enviar_mensaje(
        sesion, id_conversacion=conv.id, datos=MensajeCreate(contenido="hola"),
        id_usuario=1, tenant_id="caguayo_test",
    )
    for _ in range(2):
        await servicio.marcar_entregado(sesion, id_mensaje=msg.id, id_usuario=2, tenant_id="caguayo_test")
        await servicio.marcar_leido(sesion, id_mensaje=msg.id, id_usuario=2, tenant_id="caguayo_test")
    filas = (await sesion.exec(select(MensajeriaOutbox))).all()
    assert len(filas) == 3
    assert {f.tipo_evento for f in filas} == {
        "caguayo.message.created", "caguayo.message.delivered", "caguayo.message.read"
    }
    assert all(f.payload["tenant_id"] == "caguayo_test" for f in filas)
    assert all(f.payload["recipient_id"] == 2 for f in filas)
    assert len({f.id for f in filas}) == 3


@pytest.mark.asyncio
async def test_outbox_falla_revierte_mensaje(sesion, servicio, monkeypatch):
    conv = await servicio.crear_conversacion(
        sesion, datos=ConversacionCreate(participantes=[2]),
        id_usuario=1, tenant_id="caguayo_test",
    )
    id_conv = conv.id
    async def fallo(*args, **kwargs):
        raise RuntimeError("fallo simulado antes del commit")
    monkeypatch.setattr(servicio, "_encolar", fallo)
    with pytest.raises(RuntimeError):
        await servicio.enviar_mensaje(
            sesion, id_conversacion=id_conv, datos=MensajeCreate(contenido="hola"),
            id_usuario=1, tenant_id="caguayo_test",
        )
    await sesion.rollback()
    assert await servicio.repo.contar_mensajes(sesion, id_conversacion=id_conv) == 0
    assert not (await sesion.exec(select(MensajeriaOutbox))).all()


@pytest.mark.asyncio
async def test_buscar_contactos_no_expone_datos_privados(sesion, servicio):
    contactos = await servicio.buscar_contactos(sesion, id_usuario=1, consulta="Prueba Usuario")
    assert {c.id_usuario for c in contactos} == {2, 3, 7}
    assert set(contactos[0].model_dump()) == {"id_usuario", "nombre", "alias"}
    resultado = await servicio.buscar_contactos(sesion, id_usuario=1, consulta="USUARIO2")
    assert [c.id_usuario for c in resultado] == [2]
    assert await servicio.buscar_contactos(sesion, id_usuario=1, consulta="%_") == []
    assert await servicio.buscar_contactos(sesion, id_usuario=1, consulta="p") == []
    with pytest.raises(HTTPException) as exc:
        await servicio.buscar_contactos(sesion, id_usuario=99, consulta="Prueba")
    assert exc.value.status_code == 401



@pytest.mark.asyncio
async def test_resumenes_con_nombres_vista_previa_y_no_leidos(sesion, servicio):
    conv = await servicio.crear_conversacion(
        sesion, datos=ConversacionCreate(participantes=[2]),
        id_usuario=1, tenant_id="caguayo_test",
    )
    otra = await servicio.crear_conversacion(
        sesion, datos=ConversacionCreate(participantes=[7]),
        id_usuario=3, tenant_id="caguayo_test",
    )
    msg = await servicio.enviar_mensaje(
        sesion, id_conversacion=conv.id, datos=MensajeCreate(contenido="hola"),
        id_usuario=1, tenant_id="caguayo_test",
    )
    await servicio.enviar_mensaje(
        sesion, id_conversacion=otra.id, datos=MensajeCreate(contenido="privado"),
        id_usuario=3, tenant_id="caguayo_test",
    )
    items, total = await servicio.listar_resumenes(sesion, id_usuario=2)
    assert total == 1 and len(items) == 1
    r = items[0]
    assert r.id == conv.id
    assert {p.id_usuario for p in r.participantes_info} == {1, 2}
    assert all(p.nombre == "Prueba Usuario" for p in r.participantes_info)
    assert r.ultimo_texto == "hola" and r.ultimo_remitente_id == 1
    assert r.no_leidos == 1
    propios, _ = await servicio.listar_resumenes(sesion, id_usuario=1)
    assert propios[0].no_leidos == 0
    assert await servicio.repo.resumir_conversaciones(
        sesion, conversaciones=[otra], id_usuario=2
    ) == []
    await servicio.marcar_entregado(sesion, id_mensaje=msg.id, id_usuario=2, tenant_id="caguayo_test")
    entregados, _ = await servicio.listar_resumenes(sesion, id_usuario=2)
    assert entregados[0].no_leidos == 1
    await servicio.marcar_leido(sesion, id_mensaje=msg.id, id_usuario=2, tenant_id="caguayo_test")
    leidos, _ = await servicio.listar_resumenes(sesion, id_usuario=2)
    assert leidos[0].no_leidos == 0


@pytest.mark.asyncio
async def test_reutiliza_chat_directo_en_ambos_sentidos(sesion, servicio):
    primero = await servicio.crear_conversacion(
        sesion, datos=ConversacionCreate(titulo="Original", participantes=[2]),
        id_usuario=1, tenant_id="caguayo_test",
    )
    segundo = await servicio.crear_conversacion(
        sesion, datos=ConversacionCreate(titulo="Nuevo", participantes=[1]),
        id_usuario=2, tenant_id="caguayo_test",
    )
    assert primero.id == segundo.id
    assert segundo.titulo == "Original"
    assert await servicio.repo.contar_conversaciones(sesion, id_usuario=1) == 1


@pytest.mark.asyncio
async def test_ocultar_solo_para_mi_y_reaparece(sesion, servicio):
    conv = await servicio.crear_conversacion(
        sesion, datos=ConversacionCreate(participantes=[2]),
        id_usuario=1, tenant_id="caguayo_test",
    )
    await servicio.enviar_mensaje(sesion, id_conversacion=conv.id,
        datos=MensajeCreate(contenido="historial"), id_usuario=2, tenant_id="caguayo_test")
    with pytest.raises(HTTPException) as exc:
        await servicio.ocultar_conversacion(sesion, id_conversacion=conv.id, id_usuario=3)
    assert exc.value.status_code == 403
    for _ in range(2):
        await servicio.ocultar_conversacion(sesion, id_conversacion=conv.id, id_usuario=1)
    assert (await servicio.listar_resumenes(sesion, id_usuario=1))[1] == 0
    assert (await servicio.listar_resumenes(sesion, id_usuario=2))[1] == 1
    assert await servicio.repo.contar_mensajes(sesion, id_conversacion=conv.id) == 1
    mismo = await servicio.crear_conversacion(
        sesion, datos=ConversacionCreate(participantes=[2]),
        id_usuario=1, tenant_id="caguayo_test")
    assert mismo.id == conv.id
    assert (await servicio.listar_resumenes(sesion, id_usuario=1))[1] == 1
    await servicio.ocultar_conversacion(sesion, id_conversacion=conv.id, id_usuario=1)
    await servicio.enviar_mensaje(sesion, id_conversacion=conv.id,
        datos=MensajeCreate(contenido="nuevo"), id_usuario=2, tenant_id="caguayo_test")
    assert (await servicio.listar_resumenes(sesion, id_usuario=1))[1] == 1
    assert await servicio.repo.contar_mensajes(sesion, id_conversacion=conv.id) == 2


@pytest.mark.asyncio
async def test_bandeja_humana_no_incluye_agente(sesion, servicio):
    await servicio.crear_conversacion(sesion, datos=ConversacionCreate(canal="person_to_agent"),
        id_usuario=1, tenant_id="caguayo_test")
    chat = await servicio.crear_conversacion(sesion, datos=ConversacionCreate(participantes=[2]),
        id_usuario=1, tenant_id="caguayo_test")
    items, total = await servicio.listar_resumenes(sesion, id_usuario=1, canal="person_to_person")
    assert total == 1 and [item.id for item in items] == [chat.id]
