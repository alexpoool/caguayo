"""Repositorio del módulo de mensajería.

No usa `CRUDBase` porque las claves son UUID y las consultas necesitan
`join` con participantes y paginación por cursor de fecha.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import case, or_, update
from sqlmodel import func, select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.dto.mensajeria_dto import ContactoMensajeria, ConversacionResumen
from src.models.mensajeria import Conversacion, ConversacionParticipante, Mensaje
from src.models.usuarios import Usuario


class MensajeriaRepository:
    async def obtener_ids_usuarios(
        self, db: AsyncSession, ids: list[int]
    ) -> set[int]:
        resultado = await db.exec(
            select(Usuario.id_usuario).where(Usuario.id_usuario.in_(ids))
        )
        return set(resultado.all())

    async def buscar_contactos(
        self, db: AsyncSession, *, id_usuario: int, consulta: str
    ) -> list[ContactoMensajeria]:
        nombre = Usuario.nombre + " " + Usuario.primer_apellido
        filtro = consulta.lower()
        resultado = await db.exec(
            select(Usuario.id_usuario, nombre, Usuario.alias)
            .where(
                Usuario.id_usuario != id_usuario,
                or_(
                    func.lower(nombre).contains(filtro, autoescape=True),
                    func.lower(Usuario.alias).contains(filtro, autoescape=True),
                ),
            )
            .order_by(Usuario.nombre, Usuario.primer_apellido, Usuario.id_usuario)
            .limit(20)
        )
        return [
            ContactoMensajeria(id_usuario=uid, nombre=nombre, alias=alias)
            for uid, nombre, alias in resultado.all()
        ]

    # ---------- conversaciones ----------

    async def bloquear_usuarios(self, db: AsyncSession, ids: list[int]) -> set[int]:
        # PostgreSQL READ COMMITTED: las creaciones simultáneas del mismo par
        # se serializan tomando los locks de usuarios en orden determinista.
        resultado = await db.exec(
            select(Usuario.id_usuario).where(Usuario.id_usuario.in_(ids))
            .order_by(Usuario.id_usuario).with_for_update()
        )
        return set(resultado.all())

    async def buscar_conversacion_directa(
        self, db: AsyncSession, participantes: list[int],
    ) -> Optional[Conversacion]:
        miembros = (
            select(ConversacionParticipante.id_conversacion)
            .group_by(ConversacionParticipante.id_conversacion)
            .having(func.count() == 2)
            .having(func.sum(
                case(
                    (ConversacionParticipante.id_usuario.in_(participantes), 1), else_=0
                )
            ) == 2)
        )
        resultado = await db.exec(
            select(Conversacion)
            .where(Conversacion.canal == "person_to_person", Conversacion.id.in_(miembros))
            .order_by(Conversacion.creada_en, Conversacion.id).limit(1)
        )
        return resultado.first()

    async def mostrar_conversacion(
        self, db: AsyncSession, *, id_conversacion: UUID, id_usuario: int | None = None,
    ) -> None:
        sentencia = update(ConversacionParticipante).where(
            ConversacionParticipante.id_conversacion == id_conversacion,
            ConversacionParticipante.oculta.is_(True),
        )
        if id_usuario is not None:
            sentencia = sentencia.where(ConversacionParticipante.id_usuario == id_usuario)
        await db.execute(sentencia.values(oculta=False).execution_options(synchronize_session=False))


    async def crear_conversacion(
        self, db: AsyncSession, *, conversacion: Conversacion
    ) -> Conversacion:
        db.add(conversacion)
        await db.flush()
        return conversacion

    async def obtener_conversacion(
        self, db: AsyncSession, id_conversacion: UUID
    ) -> Optional[Conversacion]:
        return await db.get(Conversacion, id_conversacion)

    async def listar_conversaciones(
        self,
        db: AsyncSession,
        *,
        id_usuario: int,
        skip: int = 0,
        limit: int = 50,
        incluir_archivadas: bool = False,
        canal: str | None = None,
    ) -> Sequence[Conversacion]:
        statement = (
            select(Conversacion)
            .join(
                ConversacionParticipante,
                ConversacionParticipante.id_conversacion == Conversacion.id,
            )
            .where(ConversacionParticipante.id_usuario == id_usuario, ConversacionParticipante.oculta.is_(False))
            .order_by(Conversacion.ultimo_mensaje_en.desc().nullslast(), Conversacion.creada_en.desc())
            .offset(skip)
            .limit(limit)
        )
        if not incluir_archivadas:
            statement = statement.where(Conversacion.archivada == False)  # noqa: E712
        if canal is not None:
            statement = statement.where(Conversacion.canal == canal)
        resultado = await db.exec(statement)
        return resultado.all()

    async def resumir_conversaciones(
        self, db: AsyncSession, *, conversaciones: Sequence[Conversacion], id_usuario: int
    ) -> list[ConversacionResumen]:
        """Enriquece exclusivamente conversaciones de las que el usuario es miembro."""
        if not conversaciones:
            return []
        ids = [c.id for c in conversaciones]
        autorizadas = select(ConversacionParticipante.id_conversacion).where(
            ConversacionParticipante.id_conversacion.in_(ids),
            ConversacionParticipante.id_usuario == id_usuario,
        )
        nombre = Usuario.nombre + " " + Usuario.primer_apellido
        filas = await db.exec(
            select(ConversacionParticipante.id_conversacion, Usuario.id_usuario, nombre, Usuario.alias)
            .join(Usuario, Usuario.id_usuario == ConversacionParticipante.id_usuario)
            .where(ConversacionParticipante.id_conversacion.in_(autorizadas))
            .order_by(Usuario.id_usuario)
        )
        participantes = {}
        for cid, uid, nombre_completo, alias in filas.all():
            participantes.setdefault(cid, []).append(
                ContactoMensajeria(id_usuario=uid, nombre=nombre_completo, alias=alias)
            )
        filas = await db.exec(
            select(Mensaje.id_conversacion, func.count())
            .where(
                Mensaje.id_conversacion.in_(autorizadas),
                Mensaje.leido_en.is_(None),
                (Mensaje.id_remitente != id_usuario) | (Mensaje.id_remitente.is_(None)),
            )
            .group_by(Mensaje.id_conversacion)
        )
        pendientes = dict(filas.all())
        ordenados = select(
            Mensaje.id_conversacion.label("cid"),
            func.substr(Mensaje.contenido, 1, 160).label("texto"),
            Mensaje.id_remitente.label("remitente"),
            func.row_number().over(
                partition_by=Mensaje.id_conversacion,
                order_by=(Mensaje.creado_en.desc(), Mensaje.id.desc()),
            ).label("posicion"),
        ).where(Mensaje.id_conversacion.in_(autorizadas)).subquery()
        filas = await db.exec(
            select(ordenados.c.cid, ordenados.c.texto, ordenados.c.remitente)
            .where(ordenados.c.posicion == 1)
        )
        ultimos = {cid: (texto, remitente) for cid, texto, remitente in filas.all()}
        resumenes = []
        for conv in conversaciones:
            if not any(p.id_usuario == id_usuario for p in participantes.get(conv.id, [])):
                continue
            texto, remitente = ultimos.get(conv.id, (None, None))
            resumenes.append(ConversacionResumen.model_validate(
                conv, from_attributes=True, update={
                    "participantes_info": participantes[conv.id],
                    "no_leidos": pendientes.get(conv.id, 0),
                    "ultimo_texto": texto,
                    "ultimo_remitente_id": remitente,
                },
            ))
        return resumenes

    async def contar_conversaciones(
        self, db: AsyncSession, *, id_usuario: int, incluir_archivadas: bool = False,
        canal: str | None = None,
    ) -> int:
        statement = (
            select(func.count())
            .select_from(Conversacion)
            .join(
                ConversacionParticipante,
                ConversacionParticipante.id_conversacion == Conversacion.id,
            )
            .where(ConversacionParticipante.id_usuario == id_usuario, ConversacionParticipante.oculta.is_(False))
        )
        if not incluir_archivadas:
            statement = statement.where(Conversacion.archivada == False)  # noqa: E712
        if canal is not None:
            statement = statement.where(Conversacion.canal == canal)
        resultado = await db.exec(statement)
        return resultado.one()

    async def guardar_conversacion(
        self, db: AsyncSession, *, conversacion: Conversacion
    ) -> Conversacion:
        db.add(conversacion)
        await db.commit()
        await db.refresh(conversacion)
        return conversacion

    # ---------- participantes ----------

    async def agregar_participante(
        self, db: AsyncSession, *, participante: ConversacionParticipante
    ) -> ConversacionParticipante:
        db.add(participante)
        await db.flush()
        return participante

    async def obtener_participante(
        self, db: AsyncSession, *, id_conversacion: UUID, id_usuario: int
    ) -> Optional[ConversacionParticipante]:
        statement = (
            select(ConversacionParticipante)
            .where(
                ConversacionParticipante.id_conversacion == id_conversacion,
                ConversacionParticipante.id_usuario == id_usuario,
            )
            .execution_options(populate_existing=True)
        )
        resultado = await db.exec(statement)
        return resultado.first()

    async def listar_participantes(
        self, db: AsyncSession, *, id_conversacion: UUID
    ) -> Sequence[ConversacionParticipante]:
        statement = (
            select(ConversacionParticipante)
            .where(ConversacionParticipante.id_conversacion == id_conversacion)
            .order_by(ConversacionParticipante.unido_en)
            .execution_options(populate_existing=True)
        )
        resultado = await db.exec(statement)
        return resultado.all()

    async def guardar_participante(
        self, db: AsyncSession, *, participante: ConversacionParticipante
    ) -> ConversacionParticipante:
        db.add(participante)
        await db.commit()
        await db.refresh(participante)
        return participante

    # ---------- mensajes ----------

    async def crear_mensaje(self, db: AsyncSession, *, mensaje: Mensaje) -> Mensaje:
        db.add(mensaje)
        await db.flush()
        return mensaje

    async def obtener_mensaje(self, db: AsyncSession, id_mensaje: UUID) -> Optional[Mensaje]:
        return await db.get(Mensaje, id_mensaje)

    async def transicionar_mensaje(
        self, db: AsyncSession, *, id_mensaje: UUID,
        momento: datetime, lectura: bool,
    ) -> bool:
        # UPDATE condicional: solo un dispositivo gana la transición.
        campo = Mensaje.leido_en if lectura else Mensaje.entregado_en
        valores = {"leido_en": momento} if lectura else {"entregado_en": momento}
        sentencia = update(Mensaje).where(Mensaje.id == id_mensaje, campo.is_(None))
        if lectura:
            sentencia = sentencia.where(Mensaje.entregado_en.is_not(None))
        resultado = await db.execute(
            sentencia.values(**valores).execution_options(synchronize_session=False)
        )
        return resultado.rowcount == 1

    async def avanzar_ultima_lectura(
        self, db: AsyncSession, *, id_participante: UUID, momento: datetime,
    ) -> None:
        await db.execute(
            update(ConversacionParticipante)
            .where(
                ConversacionParticipante.id == id_participante,
                (ConversacionParticipante.ultima_lectura_en.is_(None))
                | (ConversacionParticipante.ultima_lectura_en < momento),
            )
            .values(ultima_lectura_en=momento)
            .execution_options(synchronize_session=False)
        )

    async def listar_mensajes(
        self,
        db: AsyncSession,
        *,
        id_conversacion: UUID,
        skip: int = 0,
        limit: int = 50,
        antes_de: Optional[datetime] = None,
    ) -> Sequence[Mensaje]:
        statement = select(Mensaje).where(Mensaje.id_conversacion == id_conversacion)
        if antes_de is not None:
            statement = statement.where(Mensaje.creado_en < antes_de)
        statement = statement.order_by(Mensaje.creado_en.desc()).offset(skip).limit(limit)
        resultado = await db.exec(statement)
        return resultado.all()

    async def contar_mensajes(self, db: AsyncSession, *, id_conversacion: UUID) -> int:
        statement = (
            select(func.count())
            .select_from(Mensaje)
            .where(Mensaje.id_conversacion == id_conversacion)
        )
        resultado = await db.exec(statement)
        return resultado.one()

    async def guardar_mensaje(self, db: AsyncSession, *, mensaje: Mensaje) -> Mensaje:
        db.add(mensaje)
        await db.commit()
        await db.refresh(mensaje)
        return mensaje

    async def contar_no_leidos(
        self, db: AsyncSession, *, id_conversacion: UUID, id_usuario: int
    ) -> int:
        statement = (
            select(func.count())
            .select_from(Mensaje)
            .where(
                Mensaje.id_conversacion == id_conversacion,
                Mensaje.leido_en.is_(None),
                (Mensaje.id_remitente != id_usuario) | (Mensaje.id_remitente.is_(None)),
            )
        )
        resultado = await db.exec(statement)
        return resultado.one()


mensajeria_repo = MensajeriaRepository()
