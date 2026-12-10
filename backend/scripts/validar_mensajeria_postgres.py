"""Validación funcional PostgreSQL local; conserva datos ficticios para Kafka.

Ejecutar desde backend: uv run python -m scripts.validar_mensajeria_postgres
No usa conftest.py ni cambia .env. Solo permite caguayo_tesis_test local.
"""
import asyncio
import os
from uuid import uuid4

from dotenv import load_dotenv
from sqlalchemy.engine import make_url

TENANT = "caguayo_tesis_test"
load_dotenv()
url = make_url(os.environ["DATABASE_URL"])
if url.host not in ("localhost", "127.0.0.1", "::1") or url.query:
    raise SystemExit("Se requiere PostgreSQL local sin parámetros de conexión adicionales")
url = url.set(drivername="postgresql+asyncpg", database=TENANT)
os.environ["DATABASE_URL"] = url.render_as_string(hide_password=False)
os.environ["AUTH_DATABASE"] = TENANT
os.environ["SECRET_KEY"] = "tesis-test-only"
os.environ["SQL_ECHO"] = "false"

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from src.database.connection import engine
from src.dto.mensajeria_dto import ConversacionCreate, MensajeCreate
from src.models.mensajeria import Conversacion, ConversacionParticipante, Mensaje
from src.models.mensajeria_outbox import MensajeriaOutbox
from src.services.mensajeria_service import MensajeriaService

Session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
service = MensajeriaService()


async def rechaza(coro, codigo):
    try:
        await coro
    except HTTPException as exc:
        assert exc.status_code == codigo, exc.status_code
    else:
        raise AssertionError(f"Se esperaba HTTP {codigo}")


class FalloSimulado(RuntimeError):
    pass


class ServicioConFallo(MensajeriaService):
    async def _encolar(self, db, **kwargs):
        await super()._encolar(db, **kwargs)
        await db.flush()
        raise FalloSimulado("Fallo despues de insertar mensaje y evento, antes de commit")


async def validar():
    run_id = uuid4().hex
    async with engine.begin() as conn:
        actual = (await conn.execute(text("SELECT current_database()"))).scalar_one()
        if actual != TENANT:
            raise RuntimeError("Base de datos incorrecta; abortando antes de escribir")
        revision = (await conn.execute(text("SELECT version_num FROM alembic_version"))).scalar_one()
        assert revision == "hide_personal_chats_20261201", revision
        ids = []
        for i in range(3):
            token = f"{run_id[:16]}{i}"
            res = await conn.execute(text(
                "INSERT INTO usuarios (ci,nombre,primer_apellido,cargo,alias,"
                "contrasenia,contrasenia_plana,id_grupo) "
                "VALUES (:ci,'Prueba','Tesis','Prueba',:alias,'!','!',2) "
                "RETURNING id_usuario"
            ), {"ci": token, "alias": f"tesis_{token}"})
            ids.append(res.scalar_one())
    a, b, ajeno = ids
    async with Session() as db:
        inexistente = -1
        while await db.scalar(text("SELECT 1 FROM usuarios WHERE id_usuario=:id"), {"id": inexistente}):
            inexistente -= 1
        await rechaza(service.crear_conversacion(
            db, datos=ConversacionCreate(participantes=[inexistente]),
            id_usuario=a, tenant_id=TENANT), 404)
        conv = await service.crear_conversacion(
            db, datos=ConversacionCreate(titulo=f"Validacion tesis {run_id}", participantes=[b]),
            id_usuario=a, tenant_id=TENANT)
        cid = conv.id
        participantes = await service.listar_participantes(db, id_conversacion=cid, id_usuario=a)
        assert {p.id_usuario for p in participantes} == {a, b}
        await rechaza(service.listar_mensajes(db, id_conversacion=cid, id_usuario=ajeno), 403)
        msg = await service.enviar_mensaje(
            db, id_conversacion=cid, datos=MensajeCreate(contenido="Mensaje ficticio PostgreSQL", datos_extra={"validacion": run_id}),
            id_usuario=a, tenant_id=TENANT)
        mid = msg.id
        await rechaza(service.confirmar_lectura(db, id_mensaje=mid, id_usuario=b, tenant_id=TENANT), 409)
        await rechaza(service.marcar_entregado(db, id_mensaje=mid, id_usuario=a, tenant_id=TENANT), 422)
    print("PASS: participantes, permisos y orden de ACK", flush=True)

    async def confirmar(lectura):
        async with Session() as db:
            metodo = service.confirmar_lectura if lectura else service.marcar_entregado
            m, cambio = await metodo(db, id_mensaje=mid, id_usuario=b, tenant_id=TENANT)
            return cambio, m.entregado_en, m.leido_en

    for lectura in (False, True):
        resultados = await asyncio.wait_for(asyncio.gather(*(confirmar(lectura) for _ in range(4))), timeout=30)
        assert sum(r[0] for r in resultados) == 1, resultados
        assert len({r[1:] for r in resultados}) == 1, resultados
        assert resultados[0][1] is not None
        assert (resultados[0][2] is not None) == lectura
        print(f"PASS: {'lectura' if lectura else 'entrega'} concurrente (4 sesiones, 1 transicion)", flush=True)

    async with Session() as db:
        m = await db.get(Mensaje, mid)
        p = await service.repo.obtener_participante(db, id_conversacion=cid, id_usuario=b)
        assert m.datos_extra == {"validacion": run_id}
        assert m.creado_en <= m.entregado_en <= m.leido_en
        assert p.ultima_lectura_en == m.leido_en
        eventos = (await db.exec(select(MensajeriaOutbox).where(MensajeriaOutbox.id_mensaje == mid))).all()
        assert len(eventos) == 3
        assert {e.tipo_evento for e in eventos} == {
            "caguayo.message.created", "caguayo.message.delivered", "caguayo.message.read"}
        assert all(e.payload["tenant_id"] == TENANT and e.payload["recipient_id"] == b for e in eventos)
        assert all(e.publicado_en is None for e in eventos)
        print("PASS: persistencia JSONB, fechas, lectura y 3 eventos unicos", flush=True)
        ultima = (await db.get(Conversacion, cid)).ultimo_mensaje_en
        try:
            await ServicioConFallo().enviar_mensaje(
                db, id_conversacion=cid, datos=MensajeCreate(contenido="Fallo ficticio"),
                id_usuario=a, tenant_id=TENANT)
        except FalloSimulado:
            await db.rollback()
        else:
            raise AssertionError("Se esperaba fallo simulado")

    async with Session() as db:
        mensajes = (await db.exec(select(Mensaje).where(Mensaje.id_conversacion == cid))).all()
        eventos = (await db.exec(select(MensajeriaOutbox).where(MensajeriaOutbox.id_conversacion == cid))).all()
        assert [m.id for m in mensajes] == [mid]
        assert len(eventos) == 3
        assert (await db.get(Conversacion, cid)).ultimo_mensaje_en == ultima
    print("PASS: rollback real de mensaje, evento y conversacion", flush=True)
    print(f"POSTGRES OK | conversacion={cid} | mensaje={mid} | eventos pendientes=3")


async def main():
    try:
        await validar()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
