"""Servicio de mensajería: reglas de negocio y permisos.

Toda operación pasa por aquí: las rutas no hablan con el repositorio y el
repositorio no conoce eventos. Los eventos se guardan en el outbox en la misma transacción que los mensajes.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional, Sequence
from uuid import UUID

from fastapi import HTTPException
from sqlmodel.ext.asyncio.session import AsyncSession

from src.dto.mensajeria_dto import ConversacionCreate, ConversacionUpdate, MensajeCreate
from src.messaging.contracts import (
    MessageChannel,
    MessageEvent,
    MessageEventType,
    MessagePayload,
)
from src.models.mensajeria_outbox import MensajeriaOutbox
from src.models.mensajeria import Conversacion, ConversacionParticipante, Mensaje
from src.repository.mensajeria_repo import mensajeria_repo

logger = logging.getLogger(__name__)

CANAL_PERSONA_A_PERSONA = MessageChannel.PERSON_TO_PERSON.value
CANAL_PERSONA_A_AGENTE = MessageChannel.PERSON_TO_AGENT.value
CANALES_VALIDOS = {CANAL_PERSONA_A_PERSONA, CANAL_PERSONA_A_AGENTE}


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


class MensajeriaService:
    def __init__(self, repo=mensajeria_repo):
        self.repo = repo

    async def buscar_contactos(self, db: AsyncSession, *, id_usuario: int, consulta: str):
        if id_usuario not in await self.repo.obtener_ids_usuarios(db, [id_usuario]):
            raise HTTPException(status_code=401, detail="Usuario no disponible")
        consulta = consulta.strip()
        if len(consulta) < 2:
            return []
        return await self.repo.buscar_contactos(db, id_usuario=id_usuario, consulta=consulta)

    # ---------- conversaciones ----------

    async def crear_conversacion(
        self,
        db: AsyncSession,
        *,
        datos: ConversacionCreate,
        id_usuario: int,
        tenant_id: str,
    ) -> Conversacion:
        canal = datos.canal or CANAL_PERSONA_A_PERSONA
        if canal not in CANALES_VALIDOS:
            raise HTTPException(
                status_code=422,
                detail=f"canal inválido: use {sorted(CANALES_VALIDOS)}",
            )

        participantes = list(dict.fromkeys([id_usuario, *datos.participantes]))
        if canal == CANAL_PERSONA_A_PERSONA and len(participantes) != 2:
            raise HTTPException(
                status_code=422,
                detail="una conversación persona-persona necesita exactamente dos participantes humanos",
            )
        if canal == CANAL_PERSONA_A_AGENTE and len(participantes) != 1:
            raise HTTPException(
                status_code=422,
                detail="una conversación persona-agente necesita un único participante humano",
            )

        existentes = (await self.repo.bloquear_usuarios(db, participantes)
                      if canal == CANAL_PERSONA_A_PERSONA
                      else await self.repo.obtener_ids_usuarios(db, participantes))
        if existentes != set(participantes):
            raise HTTPException(
                status_code=404, detail="Uno o más participantes no existen"
            )

        if canal == CANAL_PERSONA_A_PERSONA:
            existente = await self.repo.buscar_conversacion_directa(db, participantes)
            if existente is not None:
                await self.repo.mostrar_conversacion(db, id_conversacion=existente.id, id_usuario=id_usuario)
                # Reutilizar incluso un chat archivado, sin cambiar su título ni UUID.
                if existente.archivada:
                    existente.archivada = False
                    db.add(existente)
                await db.commit()
                await db.refresh(existente)
                return existente

        conversacion = Conversacion(
            titulo=datos.titulo, canal=canal, creada_por=id_usuario
        )
        conversacion = await self.repo.crear_conversacion(db, conversacion=conversacion)

        for indice, id_participante in enumerate(participantes):
            await self.repo.agregar_participante(
                db,
                participante=ConversacionParticipante(
                    id_conversacion=conversacion.id,
                    id_usuario=id_participante,
                    rol="propietario" if indice == 0 else "miembro",
                    ultima_lectura_en=_ahora() if indice == 0 else None,
                ),
            )

        await db.commit()
        await db.refresh(conversacion)

        logger.info(
            "conversación creada id=%s canal=%s tenant=%s por=%s",
            conversacion.id,
            canal,
            tenant_id,
            id_usuario,
        )
        return conversacion

    async def listar_conversaciones(
        self,
        db: AsyncSession,
        *,
        id_usuario: int,
        skip: int = 0,
        limit: int = 50,
        incluir_archivadas: bool = False,
        canal: str | None = None,
    ) -> tuple[Sequence[Conversacion], int]:
        items = await self.repo.listar_conversaciones(
            db,
            id_usuario=id_usuario,
            skip=skip,
            limit=limit,
            incluir_archivadas=incluir_archivadas, canal=canal,
        )
        total = await self.repo.contar_conversaciones(
            db, id_usuario=id_usuario, incluir_archivadas=incluir_archivadas, canal=canal
        )
        return items, total

    async def listar_resumenes(self, db: AsyncSession, *, id_usuario: int,
                              skip: int = 0, limit: int = 50, incluir_archivadas: bool = False,
                              canal: str | None = None):
        items, total = await self.listar_conversaciones(
            db, id_usuario=id_usuario, skip=skip, limit=limit,
            incluir_archivadas=incluir_archivadas, canal=canal,
        )
        resumenes = await self.repo.resumir_conversaciones(
            db, conversaciones=items, id_usuario=id_usuario,
        )
        return resumenes, total

    async def obtener_conversacion(
        self, db: AsyncSession, *, id_conversacion: UUID, id_usuario: int
    ) -> Conversacion:
        conversacion = await self.repo.obtener_conversacion(db, id_conversacion)
        if conversacion is None:
            raise HTTPException(status_code=404, detail="Conversación no encontrada")
        await self._exigir_participante(db, id_conversacion, id_usuario)
        return conversacion

    async def actualizar_conversacion(
        self,
        db: AsyncSession,
        *,
        id_conversacion: UUID,
        datos: ConversacionUpdate,
        id_usuario: int,
    ) -> Conversacion:
        conversacion = await self.obtener_conversacion(
            db, id_conversacion=id_conversacion, id_usuario=id_usuario
        )
        if datos.titulo is not None:
            conversacion.titulo = datos.titulo
        if datos.archivada is not None:
            conversacion.archivada = datos.archivada
        conversacion.actualizada_en = _ahora()
        return await self.repo.guardar_conversacion(db, conversacion=conversacion)

    async def ocultar_conversacion(
        self, db: AsyncSession, *, id_conversacion: UUID, id_usuario: int,
    ) -> None:
        conv = await self.obtener_conversacion(
            db, id_conversacion=id_conversacion, id_usuario=id_usuario,
        )
        if conv.canal != CANAL_PERSONA_A_PERSONA:
            raise HTTPException(status_code=422, detail="Solo se admite en chats entre personas")
        participante = await self._exigir_participante(db, id_conversacion, id_usuario)
        participante.oculta = True
        db.add(participante)
        await db.commit()

    async def listar_participantes(
        self, db: AsyncSession, *, id_conversacion: UUID, id_usuario: int
    ) -> Sequence[ConversacionParticipante]:
        await self.obtener_conversacion(
            db, id_conversacion=id_conversacion, id_usuario=id_usuario
        )
        return await self.repo.listar_participantes(db, id_conversacion=id_conversacion)

    # ---------- mensajes ----------

    async def enviar_mensaje(
        self,
        db: AsyncSession,
        *,
        id_conversacion: UUID,
        datos: MensajeCreate,
        id_usuario: int,
        tenant_id: str,
    ) -> Mensaje:
        conversacion = await self.obtener_conversacion(
            db, id_conversacion=id_conversacion, id_usuario=id_usuario
        )

        contenido = (datos.contenido or "").strip()
        if not contenido:
            raise HTTPException(status_code=422, detail="el mensaje no puede estar vacío")

        if datos.tipo != "usuario":
            raise HTTPException(
                status_code=422, detail="Solo se admiten mensajes de usuario"
            )
        if len(contenido) > 20_000:
            raise HTTPException(status_code=422, detail="El mensaje excede 20000 caracteres")

        mensaje = Mensaje(
            id_conversacion=conversacion.id,
            id_remitente=id_usuario,
            tipo="usuario",
            contenido=contenido,
            datos_extra=datos.datos_extra or {},
        )
        mensaje = await self.repo.crear_mensaje(db, mensaje=mensaje)
        if conversacion.canal == CANAL_PERSONA_A_PERSONA:
            await self.repo.mostrar_conversacion(db, id_conversacion=conversacion.id)

        conversacion.ultimo_mensaje_en = mensaje.creado_en
        conversacion.actualizada_en = _ahora()
        db.add(conversacion)
        await self._encolar(
            db, tenant_id=tenant_id, conversacion=conversacion, mensaje=mensaje,
            tipo_evento=MessageEventType.CREATED,
        )
        if conversacion.canal == CANAL_PERSONA_A_AGENTE:
            await self._encolar(
                db, tenant_id=tenant_id, conversacion=conversacion, mensaje=mensaje,
                tipo_evento=MessageEventType.AGENT_REQUESTED,
            )
        await db.commit()
        await db.refresh(mensaje)
        return mensaje

    async def listar_mensajes(
        self,
        db: AsyncSession,
        *,
        id_conversacion: UUID,
        id_usuario: int,
        skip: int = 0,
        limit: int = 50,
        antes_de: Optional[datetime] = None,
    ) -> tuple[Sequence[Mensaje], int]:
        await self.obtener_conversacion(
            db, id_conversacion=id_conversacion, id_usuario=id_usuario
        )
        items = await self.repo.listar_mensajes(
            db,
            id_conversacion=id_conversacion,
            skip=skip,
            limit=limit,
            antes_de=antes_de,
        )
        total = await self.repo.contar_mensajes(db, id_conversacion=id_conversacion)
        return items, total

    async def marcar_entregado(
        self, db: AsyncSession, *, id_mensaje: UUID, id_usuario: int, tenant_id: str,
    ) -> tuple[Mensaje, bool]:
        return await self._confirmar_estado(
            db, id_mensaje=id_mensaje, id_usuario=id_usuario,
            tenant_id=tenant_id, lectura=False,
        )

    async def marcar_leido(
        self, db: AsyncSession, *, id_mensaje: UUID, id_usuario: int, tenant_id: str,
    ) -> Mensaje:
        mensaje, _ = await self.confirmar_lectura(
            db, id_mensaje=id_mensaje, id_usuario=id_usuario, tenant_id=tenant_id,
        )
        return mensaje

    async def confirmar_lectura(
        self, db: AsyncSession, *, id_mensaje: UUID, id_usuario: int, tenant_id: str,
    ) -> tuple[Mensaje, bool]:
        return await self._confirmar_estado(
            db, id_mensaje=id_mensaje, id_usuario=id_usuario,
            tenant_id=tenant_id, lectura=True,
        )

    async def _confirmar_estado(
        self, db: AsyncSession, *, id_mensaje: UUID, id_usuario: int,
        tenant_id: str, lectura: bool,
    ) -> tuple[Mensaje, bool]:
        mensaje = await self.repo.obtener_mensaje(db, id_mensaje)
        if mensaje is None:
            raise HTTPException(status_code=404, detail="Mensaje no encontrado")
        participante = await self._exigir_participante(
            db, mensaje.id_conversacion, id_usuario
        )
        if mensaje.id_remitente == id_usuario:
            raise HTTPException(status_code=422, detail="No puede confirmar su propio mensaje")

        momento = _ahora()
        cambio = await self.repo.transicionar_mensaje(
            db, id_mensaje=id_mensaje, momento=momento, lectura=lectura,
        )
        if cambio and lectura:
            await self.repo.avanzar_ultima_lectura(
                db, id_participante=participante.id, momento=momento,
            )
            # El UPDATE condicional no sincroniza el identity map de SQLAlchemy.
            await db.refresh(participante)
        await db.refresh(mensaje)
        if lectura and mensaje.leido_en is None:
            await db.commit()
            raise HTTPException(status_code=409, detail="Confirme la entrega antes de leer")
        if cambio:
            conversacion = await self.repo.obtener_conversacion(db, mensaje.id_conversacion)
            if conversacion is None:
                await db.rollback()
                raise HTTPException(status_code=404, detail="Conversación no encontrada")
            await self._encolar(
                db, tenant_id=tenant_id, conversacion=conversacion, mensaje=mensaje,
                tipo_evento=MessageEventType.READ if lectura else MessageEventType.DELIVERED,
                receptor_id=id_usuario,
            )
        await db.commit()
        await db.refresh(mensaje)
        return mensaje, cambio

    async def contar_no_leidos(
        self, db: AsyncSession, *, id_conversacion: UUID, id_usuario: int
    ) -> int:
        await self.obtener_conversacion(
            db, id_conversacion=id_conversacion, id_usuario=id_usuario
        )
        return await self.repo.contar_no_leidos(
            db, id_conversacion=id_conversacion, id_usuario=id_usuario
        )

    # ---------- apoyo ----------

    async def _exigir_participante(
        self, db: AsyncSession, id_conversacion: UUID, id_usuario: int
    ) -> ConversacionParticipante:
        participante = await self.repo.obtener_participante(
            db, id_conversacion=id_conversacion, id_usuario=id_usuario
        )
        if participante is None:
            raise HTTPException(
                status_code=403, detail="No participa en esta conversación"
            )
        return participante

    async def _encolar(
        self, db: AsyncSession, *, tenant_id: str,
        conversacion: Conversacion, mensaje: Mensaje,
        tipo_evento: MessageEventType, receptor_id: int | None = None,
    ) -> MessageEvent:
        if receptor_id is None and conversacion.canal == CANAL_PERSONA_A_PERSONA:
            participantes = await self.repo.listar_participantes(db, id_conversacion=conversacion.id)
            receptor_id = next(
                (p.id_usuario for p in participantes if p.id_usuario != mensaje.id_remitente), None
            )
        evento = MessageEvent(
            event_type=tipo_evento, tenant_id=tenant_id,
            conversation_id=conversacion.id, message_id=mensaje.id,
            channel=MessageChannel(conversacion.canal),
            sender_id=mensaje.id_remitente or 0, recipient_id=receptor_id,
            payload=MessagePayload(
                text=mensaje.contenido,
                metadata={
                    **mensaje.datos_extra, "tipo": mensaje.tipo,
                    "entregado_en": mensaje.entregado_en.isoformat() if mensaje.entregado_en else None,
                    "leido_en": mensaje.leido_en.isoformat() if mensaje.leido_en else None,
                },
            ),
        )
        db.add(MensajeriaOutbox(
            id=evento.event_id, id_conversacion=conversacion.id,
            id_mensaje=mensaje.id, tipo_evento=tipo_evento.value,
            payload=evento.model_dump(mode="json"),
        ))
        return evento


mensajeria_service = MensajeriaService()
