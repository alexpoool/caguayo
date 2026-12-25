from datetime import datetime, date, timedelta
from decimal import Decimal
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select, func
from sqlalchemy import or_, text
from sqlalchemy.orm import selectinload
from typing import List, Optional
from src.core.exceptions import BusinessLogicError
from src.utils.codigos_entidad import (
    generar_codigo,
    generar_codigo_correlativo,
    generar_numero_liquidacion_persona,
    siguiente_secuencia_anio,
)
from src.models.pago import (
    DistribucionPago, FacturaCobro, ReversionDistribucionPago,
    DevolucionPago, EntregaDevolucion,
)
from src.models.facturacion_documental import OfertaVersion, ItemOfertaVersion, AuditoriaDocumental, crear_version_factura
from src.models.cliente import Cliente
from src.models.contrato import Contrato, Suplemento
from src.models.cliente_natural import ClienteNatural
from src.models.cliente_tcp import ClienteTCP
from src.models.servicio import (
    ProyectoServicio,
    TareaEtapa,
    PersonaEtapa,
    Etapa,
    Certificacion,
    FacturaServicio,
    Oferta,
    PersonaLiquidacion,
    ItemFacturaServicio,
    ItemOferta,
)
from src.dto.clientes_dto import ClienteRead
from src.dto.servicio_dto import (
    ServicioCreate,
    ServicioRead,
    ServicioUpdate,
    ProyectoServicioCreate,
    ProyectoServicioRead,
    ProyectoServicioUpdate,
    EtapaCreate,
    EtapaRead,
    EtapaUpdate,
    TareaEtapaCreate,
    TareaEtapaRead,
    TareaEtapaUpdate,
    PersonaEtapaCreate,
    PersonaEtapaRead,
    PersonaEtapaUpdate,
    FacturaServicioCreate,
    FacturaServicioRead,
    FacturaServicioUpdate,
    PersonaLiquidacionCreate,
    PersonaLiquidacionCreateInput,
    PersonaLiquidacionRead,
    PersonaLiquidacionUpdate,
    PersonaLiquidacionUpdateInput,
    PersonaLiquidacionConfirmar,
    PersonaLiquidacionValidacion,
    CertificacionCreate,
    CertificacionRead,
    CertificacionUpdate,
    ItemFacturaServicioRead,
    FacturaServicioWithItems,
    OfertaCreate,
    OfertaRead,
    OfertaUpdate,
    ItemOfertaRead,
    OfertaWithItems,
)
from src.repository.servicio_repo import (
    servicio_repo,
    proyecto_servicio_repo,
    etapa_repo,
    tarea_etapa_repo,
    persona_etapa_repo,
    factura_servicio_repo,
    persona_liquidacion_repo,
    item_factura_servicio_repo,
    oferta_repo,
    item_oferta_repo,
)



async def _snapshot_factura_servicio(db, factura):
    items = await item_factura_servicio_repo.get_by_factura(db, factura.id_factura_servicio)
    return _json_documental({
        "cabecera": factura.model_dump(),
        "items": [item.model_dump() for item in items],
    })


async def listar_auditoria_documental(
    db: AsyncSession, entidad_tipo: str, entidad_id: int,
) -> List[AuditoriaDocumental]:
    return (await db.exec(
        select(AuditoriaDocumental)
        .where(
            AuditoriaDocumental.entidad_tipo == entidad_tipo.upper(),
            AuditoriaDocumental.entidad_id == entidad_id,
        )
        .order_by(AuditoriaDocumental.creado_en, AuditoriaDocumental.id_auditoria)
    )).all()


def _json_documental(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): _json_documental(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_documental(v) for v in value]
    return value


def _auditar_documento(db, entidad_tipo, entidad_id, evento, id_usuario=None,
                       motivo=None, anteriores=None, nuevos=None):
    db.add(AuditoriaDocumental(
        entidad_tipo=entidad_tipo,
        entidad_id=entidad_id,
        evento=evento,
        id_usuario=id_usuario,
        motivo=motivo,
        valores_anteriores=_json_documental(anteriores) if anteriores is not None else None,
        valores_nuevos=_json_documental(nuevos) if nuevos is not None else None,
    ))


async def _crear_version_oferta(db, oferta, items, motivo=None, id_usuario=None):
    ultima = (await db.exec(
        select(OfertaVersion)
        .where(OfertaVersion.id_oferta == oferta.id_oferta)
        .order_by(OfertaVersion.numero_version.desc())
        .limit(1)
    )).first()
    numero = (ultima.numero_version if ultima else 0) + 1
    campos = (
        "id_etapa", "id_certificacion", "alcance", "codigo_oferta", "id_moneda",
        "fecha", "descripcion", "importe", "observaciones", "cuenta_factura",
        "id_usuario", "estado",
    )
    snapshot = {campo: getattr(oferta, campo) for campo in campos}
    version = OfertaVersion(
        id_oferta=oferta.id_oferta,
        numero_version=numero,
        snapshot=_json_documental(snapshot),
        motivo=motivo,
        id_usuario=id_usuario or oferta.id_usuario,
    )
    db.add(version)
    await db.flush()
    for indice, item in enumerate(items, start=1):
        db.add(ItemOfertaVersion(
            id_oferta_version=version.id_oferta_version,
            numero_partida=indice,
            id_tarea_etapa_origen=item.id_tarea_etapa_origen or item.id_tarea_etapa,
            codigo_extendido=item.codigo_extendido,
            concepto=item.concepto,
            unidad_medida=item.unidad_medida,
            cantidad=item.cantidad or Decimal("0.00"),
            precio=item.precio or Decimal("0.00"),
            ajuste_porciento=item.ajuste_porciento or Decimal("0.00"),
            ajuste_valor=item.ajuste_valor or Decimal("0.00"),
        ))
    await db.flush()
    return version


class ServicioService:
    @staticmethod
    async def create(
        db: AsyncSession, data: ServicioCreate, denominacion: Optional[str] = None
    ) -> ServicioRead:
        servicio = await servicio_repo.create(db, obj_in=data)
        año = datetime.now().year
        servicio.codigo_servicio = generar_codigo(denominacion or "", año, servicio.id_servicio)
        await db.commit()
        await db.refresh(servicio)
        return ServicioRead(**servicio.model_dump())

    @staticmethod
    async def get_all(
        db: AsyncSession, skip: int = 0, limit: int = 100
    ) -> List[ServicioRead]:
        servicios = await servicio_repo.get_multi(db, skip=skip, limit=limit)
        return [ServicioRead(**s.model_dump()) for s in servicios]

    @staticmethod
    async def get(db: AsyncSession, id: int) -> ServicioRead:
        s = await servicio_repo.get(db, id)
        return ServicioRead(**s.model_dump()) if s else None

    @staticmethod
    async def update(db: AsyncSession, id: int, data: ServicioUpdate) -> ServicioRead:
        s = await servicio_repo.get(db, id)
        if not s:
            return None
        updated = await servicio_repo.update(db, db_obj=s, obj_in=data)
        return ServicioRead(**updated.model_dump())

    @staticmethod
    async def delete(db: AsyncSession, id: int) -> bool:
        obj = await servicio_repo.remove(db, id=id)
        return obj is not None


class ProyectoServicioService:
    @staticmethod
    async def confirmar(db: AsyncSession, id: int) -> ProyectoServicioRead:
        result = await db.exec(
            select(ProyectoServicio)
            .where(ProyectoServicio.id_proyecto_servicio == id)
            .with_for_update()
        )
        proyecto = result.first()
        if not proyecto:
            return None
        if proyecto.estado == "EN NEGOCIACION" and not proyecto.aprobado:
            return ProyectoServicioRead(**proyecto.model_dump())
        if proyecto.estado != "PENDIENTE":
            raise BusinessLogicError(
                f"Solo se puede confirmar un proyecto PENDIENTE; estado actual: {proyecto.estado}"
            )
        proyecto.estado = "EN NEGOCIACION"
        proyecto.aprobado = False
        proyecto.id_contrato = None
        proyecto.id_suplemento = None
        proyecto.codigo_proyecto = None
        await db.commit()
        await db.refresh(proyecto)
        return ProyectoServicioRead(**proyecto.model_dump())

    @staticmethod
    async def asignar_contrato(
        db: AsyncSession,
        id: int,
        id_contrato: int,
        id_suplemento: Optional[int] = None,
        denominacion: Optional[str] = None,
    ) -> ProyectoServicioRead:
        result = await db.exec(
            select(ProyectoServicio)
            .where(ProyectoServicio.id_proyecto_servicio == id)
            .with_for_update()
        )
        proyecto = result.first()
        if not proyecto:
            return None
        if proyecto.estado != "EN NEGOCIACION":
            raise BusinessLogicError(
                "Primero debe confirmar el proyecto para poder asignarle un contrato"
            )

        contrato = await db.get(Contrato, id_contrato)
        if not contrato:
            raise BusinessLogicError("El contrato seleccionado no existe")
        if proyecto.id_cliente is not None and proyecto.id_cliente != contrato.id_cliente:
            raise BusinessLogicError(
                "El contrato debe pertenecer al mismo cliente del proyecto"
            )

        if id_suplemento is not None:
            suplemento = await db.get(Suplemento, id_suplemento)
            if not suplemento:
                raise BusinessLogicError("El suplemento seleccionado no existe")
            if suplemento.id_contrato != contrato.id_contrato:
                raise BusinessLogicError(
                    "El suplemento seleccionado no pertenece al contrato indicado"
                )

        proyecto.id_cliente = contrato.id_cliente
        proyecto.id_contrato = contrato.id_contrato
        proyecto.id_suplemento = id_suplemento
        proyecto.aprobado = True
        proyecto.estado = "EN PROCESO"
        if not proyecto.codigo_proyecto:
            año = (proyecto.fecha_solicitud or date.today()).year
            # Serializa la asignación de códigos de ese año entre proyectos
            # distintos; el lock de fila anterior sólo protege este proyecto.
            await db.exec(
                text("SELECT pg_advisory_xact_lock(hashtext(:lock_key))"),
                params={"lock_key": f"proyectos_servicio.codigo_proyecto.{año}"},
            )
            secuencia = await siguiente_secuencia_anio(
                db, "proyectos_servicio", "codigo_proyecto", año
            )
            proyecto.codigo_proyecto = generar_codigo_correlativo(
                denominacion or "", año, secuencia
            )
        await db.commit()
        await db.refresh(proyecto)
        return ProyectoServicioRead(**proyecto.model_dump())

    @staticmethod
    async def create(
        db: AsyncSession, data: ProyectoServicioCreate, denominacion: Optional[str] = None
    ) -> ProyectoServicioRead:
        s = await proyecto_servicio_repo.create(db, obj_in=data)
        # Un proyecto recién creado siempre queda como solicitud de proyecto:
        # no tiene contrato, aprobación ni código definitivo.
        s.id_contrato = None
        s.id_suplemento = None
        s.aprobado = False
        s.codigo_proyecto = None
        s.estado = "PENDIENTE"
        await db.commit()
        await db.refresh(s)
        return ProyectoServicioRead(**s.model_dump())

    @staticmethod
    async def get_all(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        estado: Optional[str] = None,
        search: Optional[str] = None,
        no_confirmadas: bool = False,
        aprobado: Optional[bool] = None,
    ) -> List[ProyectoServicioRead]:
        items = await proyecto_servicio_repo.get_all_with_details(
            db, skip, limit, estado=estado, search=search, no_confirmadas=no_confirmadas, aprobado=aprobado
        )
        return [ProyectoServicioRead(**i.model_dump()) for i in items]

    @staticmethod
    async def count_all(
        db: AsyncSession, estado: Optional[str] = None, search: Optional[str] = None,
        no_confirmadas: bool = False,
        aprobado: Optional[bool] = None,
    ) -> int:
        return await proyecto_servicio_repo.count_all(db, estado=estado, search=search, no_confirmadas=no_confirmadas, aprobado=aprobado)

    @staticmethod
    async def get(db: AsyncSession, id: int) -> ProyectoServicioRead:
        s = await proyecto_servicio_repo.get(db, id)
        return ProyectoServicioRead(**s.model_dump()) if s else None

    @staticmethod
    async def get_by_cliente(
        db: AsyncSession, id_cliente: int
    ) -> List[ProyectoServicioRead]:
        items = await proyecto_servicio_repo.get_by_cliente(db, id_cliente)
        return [ProyectoServicioRead(**i.model_dump()) for i in items]

    @staticmethod
    async def get_by_contrato(
        db: AsyncSession, id_contrato: int
    ) -> List[ProyectoServicioRead]:
        items = await proyecto_servicio_repo.get_by_contrato(db, id_contrato)
        return [ProyectoServicioRead(**i.model_dump()) for i in items]

    @staticmethod
    async def update(
        db: AsyncSession,
        id: int,
        data: ProyectoServicioUpdate,
        denominacion: Optional[str] = None,
    ) -> ProyectoServicioRead:
        s = await proyecto_servicio_repo.get(db, id)
        if not s:
            return None

        new_estado = data.estado if hasattr(data, "estado") and data.estado else None
        if new_estado and s.estado != new_estado:
            TRANSICIONES_VALIDAS = {
                None: ["PENDIENTE"],
                "PENDIENTE": ["CANCELADA"],
                "EN NEGOCIACION": ["CANCELADA"],
                "EN PROCESO": ["TERMINADA", "CANCELADA"],
                "TERMINADA": [],
                "CANCELADA": [],
            }
            permitidos = TRANSICIONES_VALIDAS.get(s.estado, [])
            if new_estado not in permitidos:
                raise BusinessLogicError(
                    f"No se puede cambiar de '{s.estado}' a '{new_estado}'. "
                    f"Transiciones permitidas desde '{s.estado}': {permitidos or 'ninguna'}"
                )

        updated = await proyecto_servicio_repo.update(db, db_obj=s, obj_in=data)
        return ProyectoServicioRead(**updated.model_dump())

    @staticmethod
    async def delete(db: AsyncSession, id: int) -> bool:
        s = await proyecto_servicio_repo.get(db, id)
        if not s:
            return False

        etapas = await etapa_repo.get_by_proyecto(db, id)
        for etapa in etapas:
            facturas = await factura_servicio_repo.get_by_etapa(db, etapa.id_etapa)
            for factura in facturas:
                if factura.estado not in ("CANCELADA",):
                    raise BusinessLogicError(
                        f"No se puede eliminar: la etapa '{etapa.nombre_etapa or etapa.numero_etapa}' "
                        f"tiene facturas activas. Cancele las facturas primero."
                    )

        obj = await proyecto_servicio_repo.remove(db, id=id)
        return obj is not None


class EtapaService:
    @staticmethod
    async def get_all(
        db: AsyncSession, skip: int = 0, limit: int = 10000
    ) -> List[EtapaRead]:
        items = await etapa_repo.get_multi(db, skip=skip, limit=limit)
        return [EtapaRead(**i.model_dump()) for i in items]

    @staticmethod
    async def create(db: AsyncSession, data: EtapaCreate) -> EtapaRead:
        if not data.numero_etapa:
            existentes = await etapa_repo.get_by_proyecto(
                db, data.id_proyecto_servicio
            )
            data.numero_etapa = len(existentes) + 1

        e = await etapa_repo.create(db, obj_in=data)
        return EtapaRead(**e.model_dump())

    @staticmethod
    async def get_by_proyecto(db: AsyncSession, id_proyecto: int) -> List[EtapaRead]:
        items = await etapa_repo.get_by_proyecto(db, id_proyecto, skip=0, limit=10000)
        return [EtapaRead(**i.model_dump()) for i in items]

    @staticmethod
    async def get_by_proyecto_paginado(db: AsyncSession, id_proyecto: int, skip: int = 0, limit: int = 100, search: Optional[str] = None) -> List[EtapaRead]:
        items = await etapa_repo.get_by_proyecto(db, id_proyecto, skip=skip, limit=limit, search=search)
        return [EtapaRead(**i.model_dump()) for i in items]

    @staticmethod
    async def count_by_proyecto(db: AsyncSession, id_proyecto: int, search: Optional[str] = None) -> int:
        return await etapa_repo.count_by_proyecto(db, id_proyecto, search=search)

    @staticmethod
    async def get(db: AsyncSession, id: int) -> EtapaRead:
        e = await etapa_repo.get(db, id)
        return EtapaRead(**e.model_dump()) if e else None

    @staticmethod
    async def concluir_trabajo(
        db: AsyncSession, id: int, motivo: str, id_usuario: Optional[int] = None,
    ) -> EtapaRead:
        motivo = (motivo or "").strip()
        if not motivo:
            raise BusinessLogicError("Debe indicar el motivo de la conclusión del trabajo.")
        try:
            etapa = (await db.exec(
                select(Etapa).where(Etapa.id_etapa == id).with_for_update()
            )).first()
            if not etapa:
                return None
            if etapa.trabajo_concluido:
                raise BusinessLogicError("El trabajo de esta etapa ya fue declarado concluido.")
            etapa.trabajo_concluido = True
            _auditar_documento(
                db, "ETAPA", id, "TRABAJO_CONCLUIDO", id_usuario,
                motivo, {"trabajo_concluido": False},
                {"trabajo_concluido": True},
            )
            await db.commit()
            await db.refresh(etapa)
            return EtapaRead(**etapa.model_dump())
        except Exception:
            await db.rollback()
            raise

    @staticmethod
    async def update(db: AsyncSession, id: int, data: EtapaUpdate) -> EtapaRead:
        e = await etapa_repo.get(db, id)
        if not e:
            return None
        updated = await etapa_repo.update(db, db_obj=e, obj_in=data)
        return EtapaRead(**updated.model_dump())

    @staticmethod
    async def delete(db: AsyncSession, id: int) -> bool:
        etapa = await etapa_repo.get(db, id)
        if not etapa:
            return False

        # Facturas u ofertas activas de la etapa: con ellas la etapa no se
        # puede borrar físicamente (arraría la FK y bloquearía el borrado de
        # la proyecto).
        for factura in await factura_servicio_repo.get_by_etapa(db, id):
            if factura.estado != "CANCELADA":
                raise BusinessLogicError(
                    "No se puede eliminar: la etapa tiene facturas activas. "
                    "Cancele las facturas primero."
                )
        ofertas = (
            await db.exec(
                select(func.count()).select_from(Oferta).where(Oferta.id_etapa == id)
            )
        ).one() or 0
        if ofertas:
            raise BusinessLogicError(
                f"No se puede eliminar: la etapa tiene {ofertas} oferta(s) "
                "asociada(s). Elimine primero las ofertas."
            )
        liquidaciones_persona = (
            await db.exec(
                select(func.count())
                .select_from(PersonaLiquidacion)
                .where(PersonaLiquidacion.id_etapa == id)
            )
        ).one() or 0
        if liquidaciones_persona:
            raise BusinessLogicError(
                f"No se puede eliminar: la etapa tiene {liquidaciones_persona} "
                "liquidación(es) de persona asociada(s). Elimínelas primero."
            )

        obj = await etapa_repo.remove(db, id=id)
        return obj is not None


class TareaEtapaService:
    @staticmethod
    async def create(
        db: AsyncSession,
        data: TareaEtapaCreate,
        denominacion: Optional[str] = None,
    ) -> TareaEtapaRead:
        if not data.codigo_extendido and data.id_servicio:
            servicio = await servicio_repo.get(db, data.id_servicio)
            if servicio:
                data.codigo_extendido = servicio.codigo_servicio

        anio = datetime.now().year
        await db.exec(
            text("SELECT pg_advisory_xact_lock(hashtext(:lock_key))"),
            params={"lock_key": f"tareas_etapa.codigo_tarea.{anio}"},
        )
        secuencia = await siguiente_secuencia_anio(
            db, "tareas_etapa", "codigo_tarea", anio
        )
        tarea = TareaEtapa(**data.model_dump())
        tarea.codigo_tarea = generar_codigo_correlativo(
            denominacion or "", anio, secuencia
        )
        db.add(tarea)
        await db.commit()
        await db.refresh(tarea)
        return TareaEtapaRead(**tarea.model_dump())

    @staticmethod
    async def get_by_etapa(db: AsyncSession, id_etapa: int) -> List[TareaEtapaRead]:
        items = await tarea_etapa_repo.get_by_etapa(db, id_etapa)
        return [TareaEtapaRead(**i.model_dump()) for i in items]

    @staticmethod
    async def update(
        db: AsyncSession, id: int, data: TareaEtapaUpdate
    ) -> TareaEtapaRead:
        t = await tarea_etapa_repo.get(db, id)
        if not t:
            return None
        updated = await tarea_etapa_repo.update(db, db_obj=t, obj_in=data)
        return TareaEtapaRead(**updated.model_dump())

    @staticmethod
    async def delete(db: AsyncSession, id: int) -> bool:
        tarea = await tarea_etapa_repo.get(db, id)
        if not tarea:
            return False

        # Si la tarea está en una factura u oferta, borrarla en cascada
        # borraria silenciosamente las líneas del documento emitido.
        en_facturas = (
            await db.exec(
                select(func.count())
                .select_from(ItemFacturaServicio)
                .where(ItemFacturaServicio.id_tarea_etapa == id)
            )
        ).one() or 0
        if tarea.facturada and not en_facturas:
            raise BusinessLogicError(
                "No se puede eliminar: la tarea está marcada como facturada, "
                "pero no se encontró su partida documental de respaldo."
            )
        # Las partidas de factura conservan concepto, cantidades, precios y
        # referencia histórica; la FK se pone a NULL al eliminar la tarea.

        obj = await tarea_etapa_repo.remove(db, id=id)
        return obj is not None


class PersonaEtapaService:
    @staticmethod
    async def get_clientes_by_etapa(db: AsyncSession, id_etapa: int, skip: int = 0, limit: int = 100, search: Optional[str] = None) -> List[ClienteRead]:
        statement = (
            select(Cliente)
            .join(PersonaEtapa, PersonaEtapa.id_persona == Cliente.id_cliente)
            .where(PersonaEtapa.id_etapa == id_etapa)
            .options(
                selectinload(Cliente.provincia), selectinload(Cliente.municipio),
                selectinload(Cliente.cuentas), selectinload(Cliente.cliente_natural),
                selectinload(Cliente.cliente_juridica), selectinload(Cliente.cliente_tcp),
            )
            .distinct()
        )
        if search:
            pattern = f"%{search}%"
            statement = statement.where(or_(
                Cliente.nombre.ilike(pattern), Cliente.codigo.ilike(pattern),
                Cliente.nit.ilike(pattern), Cliente.telefono.ilike(pattern),
                Cliente.email.ilike(pattern),
                Cliente.cliente_natural.has(or_(
                    ClienteNatural.nombre.ilike(pattern),
                    ClienteNatural.primer_apellido.ilike(pattern),
                    ClienteNatural.segundo_apellido.ilike(pattern),
                )),
                Cliente.cliente_tcp.has(or_(
                    ClienteTCP.nombre.ilike(pattern),
                    ClienteTCP.primer_apellido.ilike(pattern),
                    ClienteTCP.segundo_apellido.ilike(pattern),
                )),
            ))
        statement = statement.order_by(Cliente.nombre).offset(skip).limit(limit)
        result = await db.exec(statement)
        return [ClienteRead.model_validate(item) for item in result.all()]

    @staticmethod
    async def count_clientes_by_etapa(db: AsyncSession, id_etapa: int, search: Optional[str] = None) -> int:
        statement = (
            select(func.count(func.distinct(Cliente.id_cliente)))
            .select_from(Cliente)
            .join(PersonaEtapa, PersonaEtapa.id_persona == Cliente.id_cliente)
            .where(PersonaEtapa.id_etapa == id_etapa)
        )
        if search:
            pattern = f"%{search}%"
            statement = statement.where(or_(
                Cliente.nombre.ilike(pattern), Cliente.codigo.ilike(pattern),
                Cliente.nit.ilike(pattern), Cliente.telefono.ilike(pattern),
                Cliente.email.ilike(pattern),
                Cliente.cliente_natural.has(or_(
                    ClienteNatural.nombre.ilike(pattern),
                    ClienteNatural.primer_apellido.ilike(pattern),
                    ClienteNatural.segundo_apellido.ilike(pattern),
                )),
                Cliente.cliente_tcp.has(or_(
                    ClienteTCP.nombre.ilike(pattern),
                    ClienteTCP.primer_apellido.ilike(pattern),
                    ClienteTCP.segundo_apellido.ilike(pattern),
                )),
            ))
        result = await db.exec(statement)
        return result.one()

    @staticmethod
    async def create(db: AsyncSession, data: PersonaEtapaCreate) -> PersonaEtapaRead:
        if data.por_cobrar is None or data.por_cobrar == Decimal("0"):
            data.por_cobrar = data.cobro

        # Verificar si ya existe la combinación (id_etapa, id_persona, id_moneda):
        # un mismo artista puede cobrar la etapa en CUC y en CUP a la vez.
        from sqlmodel import select as sel
        statement = sel(PersonaEtapa).where(
            PersonaEtapa.id_etapa == data.id_etapa,
            PersonaEtapa.id_persona == data.id_persona,
            PersonaEtapa.id_moneda == data.id_moneda,
        )
        result = await db.exec(statement)
        existing = result.first()

        if existing:
            # Actualizar registro existente
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(existing, field, value)
            await db.commit()
            await db.refresh(existing)
            return PersonaEtapaRead(**existing.model_dump())

        pe = await persona_etapa_repo.create(db, obj_in=data)
        return PersonaEtapaRead(**pe.model_dump())

    @staticmethod
    async def get_by_etapa(db: AsyncSession, id_etapa: int) -> List[PersonaEtapaRead]:
        items = await persona_etapa_repo.get_by_etapa(db, id_etapa)
        return [PersonaEtapaRead(**i.model_dump()) for i in items]

    @staticmethod
    async def update(
        db: AsyncSession,
        id_etapa: int,
        id_persona: int,
        id_moneda: int,
        data: PersonaEtapaUpdate,
    ) -> Optional[PersonaEtapaRead]:
        statement = select(PersonaEtapa).where(
            PersonaEtapa.id_etapa == id_etapa,
            PersonaEtapa.id_persona == id_persona,
            PersonaEtapa.id_moneda == id_moneda,
        )
        result = await db.exec(statement)
        obj = result.first()
        if not obj:
            return None

        pagado_result = await db.exec(
            select(func.coalesce(func.sum(PersonaLiquidacion.neto_pagar), 0)).where(
                PersonaLiquidacion.id_etapa == id_etapa,
                PersonaLiquidacion.id_persona == id_persona,
                PersonaLiquidacion.id_moneda == id_moneda,
                PersonaLiquidacion.confirmado == True,
            )
        )
        pagado = Decimal(str(pagado_result.one() or 0))
        nuevos_datos = data.model_dump(exclude_unset=True)
        nuevo_cobro = nuevos_datos.get("cobro", obj.cobro)
        if nuevo_cobro is not None and Decimal(str(nuevo_cobro)) < pagado:
            raise BusinessLogicError(
                "El cobro no puede ser inferior al neto de las liquidaciones confirmadas."
            )

        nuevo_id_persona = nuevos_datos.pop("id_persona", id_persona)
        if nuevo_id_persona != id_persona:
            existente = await db.exec(
                select(PersonaEtapa).where(
                    PersonaEtapa.id_etapa == id_etapa,
                    PersonaEtapa.id_persona == nuevo_id_persona,
                    PersonaEtapa.id_moneda == id_moneda,
                )
            )
            if existente.first():
                raise BusinessLogicError(
                    "El realizador seleccionado ya está asignado a esta etapa con esa moneda."
                )

            # Conservar el historial: las liquidaciones permanecen intactas
            # y pasan a quedar asociadas al nuevo realizador asignado.
            liquidaciones_persona = await db.exec(
                select(PersonaLiquidacion).where(
                    PersonaLiquidacion.id_etapa == id_etapa,
                    PersonaLiquidacion.id_persona == id_persona,
                    PersonaLiquidacion.id_moneda == id_moneda,
                )
            )
            for liquidacion in liquidaciones_persona.all():
                liquidacion.id_persona = nuevo_id_persona
            obj.id_persona = nuevo_id_persona

        for field, value in nuevos_datos.items():
            setattr(obj, field, value)
        await db.commit()
        await db.refresh(obj)
        return PersonaEtapaRead(**obj.model_dump())

    @staticmethod
    async def delete(db: AsyncSession, id_etapa: int, id_persona: int) -> bool:
        registro = await persona_etapa_repo.get(db, id=(id_etapa, id_persona))
        if not registro:
            return False

        liquidaciones = (
            await db.exec(
                select(PersonaLiquidacion).where(
                    PersonaLiquidacion.id_etapa == id_etapa,
                    PersonaLiquidacion.id_persona == id_persona,
                )
            )
        ).all()
        confirmadas = [liq for liq in liquidaciones if liq.confirmado]
        if confirmadas:
            raise BusinessLogicError(
                "No se puede eliminar: la realización tiene "
                f"{len(confirmadas)} liquidación(es) confirmada(s). "
                "Una liquidación confirmada no se puede deshacer."
            )

        # Sin confirmaciones: se borran sus liquidaciones en cascada.
        for liq in liquidaciones:
            await db.delete(liq)
        await db.flush()

        obj = await persona_etapa_repo.remove(db, id=(id_etapa, id_persona))
        return obj is not None


class FacturaServicioService:
    @staticmethod
    async def _lectura(db: AsyncSession, factura: FacturaServicio):
        from src.services.pago_service import PagoService
        datos = factura.model_dump()
        datos['importe_vigente'] = await PagoService._importe_servicio(db, factura)
        return FacturaServicioRead(**datos)

    @staticmethod
    async def create(
        db: AsyncSession, data: FacturaServicioCreate,
        denominacion: Optional[str] = None,
        id_usuario: Optional[int] = None,
    ) -> FacturaServicioRead:
        try:
            if data.estado is None:
                data.estado = "APROBADA"
            if data.estado not in {"APROBADA", "EMITIDA", "PENDIENTE"}:
                raise BusinessLogicError("El documento debe emitirse con un estado documental válido.")
            es_prefactura = data.estado == "PENDIENTE" or data.tipo == "PREFACTURA"
            if es_prefactura:
                data.tipo = "PREFACTURA"
                data.estado = "EMITIDA"
            elif data.tipo is None:
                data.tipo = "FACTURA"
            if data.tipo not in {"FACTURA", "PREFACTURA"}:
                raise BusinessLogicError("Tipo documental no válido.")

            certificacion = None
            etapa_id = data.id_etapa
            if data.id_certificacion:
                certificacion = await db.get(Certificacion, data.id_certificacion)
                if not certificacion:
                    raise BusinessLogicError("La certificación seleccionada no existe.")
                if certificacion.facturado:
                    raise BusinessLogicError("La certificación ya está facturada.")
                etapa_id = etapa_id or certificacion.id_etapa
                if certificacion.id_etapa != etapa_id:
                    raise BusinessLogicError("La certificación no pertenece a la etapa indicada.")

            etapa = None
            if etapa_id:
                etapa = (await db.exec(
                    select(Etapa).where(Etapa.id_etapa == etapa_id).with_for_update()
                )).first()
            if not etapa:
                raise BusinessLogicError("El documento debe estar asociado a una etapa existente.")
            if data.tipo == "FACTURA" and not etapa.trabajo_concluido:
                raise BusinessLogicError(
                    "Solo se puede emitir factura definitiva cuando el trabajo de la etapa haya sido declarado concluido."
                )
            if data.tipo == "PREFACTURA" and etapa.trabajo_concluido:
                raise BusinessLogicError(
                    "El trabajo ya está concluido; corresponde emitir factura definitiva, no prefactura."
                )

            tareas_seleccionadas = data.tareas_seleccionadas or []
            modificadores = data.tarea_modifiers or {}
            if certificacion:
                if etapa.tipo_etapa != "CERTIFICACIONES":
                    raise BusinessLogicError("La certificación no corresponde al tipo de etapa.")
                certificaciones = (await db.exec(
                    select(Certificacion).where(Certificacion.id_etapa == etapa.id_etapa)
                )).all()
                if not certificaciones:
                    raise BusinessLogicError("No hay certificaciones registradas para esta etapa.")
                importe = Decimal(str(certificacion.a_cobrar or 0))
            else:
                if etapa.tipo_etapa == "CERTIFICACIONES":
                    raise BusinessLogicError("Debe seleccionar una certificación para esta etapa.")
                if not tareas_seleccionadas:
                    raise BusinessLogicError("Debe seleccionar al menos una tarea para el documento.")
                importe = Decimal("0.00")
                for tarea_id in tareas_seleccionadas:
                    tarea = await tarea_etapa_repo.get(db, tarea_id)
                    if not tarea or tarea.id_etapa != etapa.id_etapa:
                        raise BusinessLogicError(f"La tarea {tarea_id} no pertenece a la etapa.")
                    modifier = modificadores.get(str(tarea_id)) or {}
                    cantidad = Decimal(str(modifier.get("cantidad", tarea.cantidad or 0)))
                    precio = Decimal(str(modifier.get("precio", tarea.precio_ajustado or 0)))
                    importe += cantidad * precio
            if importe > etapa.valor:
                raise BusinessLogicError("El importe del documento supera el valor de la etapa.")
            total_existente = await factura_servicio_repo.get_total_importe_by_etapa(
                db, etapa.id_etapa
            )
            if total_existente + importe > etapa.valor:
                raise BusinessLogicError(
                    "El total de documentos emitidos superaría el valor de la etapa."
                )

            valores = data.model_dump(exclude={
                "tareas_seleccionadas", "tarea_modifiers",
                "ajuste_porciento", "ajuste_valor",
            })
            valores["id_etapa"] = etapa.id_etapa
            valores["importe"] = importe
            valores["codigo_factura"] = None
            proyecto = await db.get(ProyectoServicio, etapa.id_proyecto_servicio)
            cliente = await db.get(Cliente, proyecto.id_cliente) if proyecto and proyecto.id_cliente else None
            plazo_configurado = (
                data.plazo_pago_dias
                if data.plazo_pago_dias is not None
                else cliente.plazo_pago_dias if cliente else None
            )
            valores["plazo_pago_dias"] = plazo_configurado
            fecha_emision = valores.get("fecha") or date.today()
            if valores.get("fecha_vencimiento") is None and plazo_configurado is not None:
                from datetime import timedelta
                valores["fecha_vencimiento"] = fecha_emision + timedelta(days=plazo_configurado)
            if id_usuario is not None:
                valores["id_usuario"] = id_usuario
            factura = FacturaServicio(**valores)
            db.add(factura)
            await db.flush()
            factura.codigo_factura = generar_codigo(
                denominacion or "", datetime.now().year, factura.id_factura_servicio
            )
            for tarea_id in tareas_seleccionadas:
                tarea = await tarea_etapa_repo.get(db, tarea_id)
                modifier = modificadores.get(str(tarea_id)) or {}
                cantidad = Decimal(str(modifier.get("cantidad", tarea.cantidad or 0)))
                precio = Decimal(str(modifier.get("precio", tarea.precio_ajustado or 0)))
                db.add(ItemFacturaServicio(
                    id_factura_servicio=factura.id_factura_servicio,
                    id_tarea_etapa=tarea_id,
                    id_tarea_etapa_origen=tarea_id,
                    codigo_extendido=tarea.codigo_extendido,
                    concepto=tarea.concepto_modificado,
                    unidad_medida=tarea.unidad_medida,
                    cantidad=cantidad,
                    precio=precio,
                    ajuste_porciento=Decimal(str(modifier.get("ajuste_porciento", 0))),
                    ajuste_valor=Decimal(str(modifier.get("ajuste_valor", 0))),
                ))
                if data.tipo == "FACTURA":
                    tarea.facturada = True
            if certificacion:
                if data.ajuste_porciento is not None:
                    certificacion.ajuste_porciento = data.ajuste_porciento
                if data.ajuste_valor is not None:
                    certificacion.ajuste_valor = data.ajuste_valor
                if data.tipo == "FACTURA":
                    certificacion.facturado = True
                db.add(certificacion)
            from src.services.pago_service import PagoService
            await PagoService._ensure_cobro(
                db, "FACTURA_SERVICIO", factura.id_factura_servicio
            )
            items_emitidos = await item_factura_servicio_repo.get_by_factura(
                db, factura.id_factura_servicio
            )
            _auditar_documento(
                db, "FACTURA_SERVICIO", factura.id_factura_servicio,
                "DOCUMENTO_SERVICIO_CREADO", id_usuario or factura.id_usuario,
                "Emisión directa de documento de servicio",
                None,
                {"documento": factura.model_dump(),
                 "items": [item.model_dump() for item in items_emitidos]},
            )
            await crear_version_factura(
                db, "FACTURA_SERVICIO", factura.id_factura_servicio,
                await _snapshot_factura_servicio(db, factura),
                "CREACION_PREFACTURA" if factura.tipo == "PREFACTURA" else "EMISION",
                "Creación inicial del documento", id_usuario or factura.id_usuario,
            )
            await db.commit()
            await db.refresh(factura)
            return FacturaServicioRead(**factura.model_dump())
        except Exception:
            await db.rollback()
            raise

    @staticmethod
    async def get_all(
        db: AsyncSession, skip: int = 0, limit: int = 100
    ) -> List[FacturaServicioRead]:
        items = await factura_servicio_repo.get_all_with_details(db, skip, limit)
        return [await FacturaServicioService._lectura(db, i) for i in items]

    @staticmethod
    async def get(db: AsyncSession, id: int) -> FacturaServicioRead:
        f = await factura_servicio_repo.get(db, id)
        return await FacturaServicioService._lectura(db, f) if f else None

    @staticmethod
    async def get_by_etapa(
        db: AsyncSession, id_etapa: int
    ) -> List[FacturaServicioRead]:
        items = await factura_servicio_repo.get_by_etapa(db, id_etapa)
        return [await FacturaServicioService._lectura(db, i) for i in items]

    @staticmethod
    async def update(
        db: AsyncSession, id: int, data: FacturaServicioUpdate,
        id_usuario: Optional[int] = None,
    ) -> FacturaServicioRead:
        try:
            factura = (await db.exec(
                select(FacturaServicio)
                .where(FacturaServicio.id_factura_servicio == id)
                .with_for_update()
            )).first()
            if not factura:
                return None
            if factura.estado != "EN_PREPARACION":
                raise BusinessLogicError(
                    "Un documento emitido no se puede modificar; debe corregirse mediante un procedimiento documental formal."
                )
            cambios = data.model_dump(exclude_unset=True)
            if cambios.get("estado") is not None or cambios.get("tipo") is not None:
                raise BusinessLogicError("El estado y el tipo documental no se modifican mediante edición.")
            tareas_seleccionadas = cambios.pop("tareas_seleccionadas", None)
            modificadores = cambios.pop("tarea_modifiers", None) or {}
            ajuste_pct = cambios.pop("ajuste_porciento", None)
            ajuste_valor = cambios.pop("ajuste_valor", None)
            cambios.pop("estado", None)
            cambios.pop("tipo", None)
            anteriores = {
                "documento": factura.model_dump(),
                "items": [item.model_dump() for item in await item_factura_servicio_repo.get_by_factura(db, id)],
            }
            if tareas_seleccionadas is not None:
                existentes = await item_factura_servicio_repo.get_by_factura(db, id)
                for item in existentes:
                    await db.delete(item)
                await db.flush()
                etapa_id = cambios.get("id_etapa", factura.id_etapa)
                importe_total = Decimal("0.00")
                for tarea_id in tareas_seleccionadas:
                    tarea = await tarea_etapa_repo.get(db, tarea_id)
                    if not tarea:
                        raise BusinessLogicError(f"La tarea {tarea_id} no existe.")
                    if etapa_id is not None and tarea.id_etapa != etapa_id:
                        raise BusinessLogicError("Todas las partidas deben pertenecer a la etapa del documento.")
                    modifier = modificadores.get(str(tarea_id)) or {}
                    cantidad = Decimal(str(modifier.get("cantidad", tarea.cantidad or 0)))
                    precio = Decimal(str(modifier.get("precio", tarea.precio_ajustado or 0)))
                    partida_ajuste_pct = Decimal(str(modifier.get("ajuste_porciento", 0)))
                    partida_ajuste_valor = Decimal(str(modifier.get("ajuste_valor", 0)))
                    db.add(ItemFacturaServicio(
                        id_factura_servicio=id,
                        id_tarea_etapa=tarea_id,
                        id_tarea_etapa_origen=tarea_id,
                        codigo_extendido=tarea.codigo_extendido,
                        concepto=tarea.concepto_modificado,
                        unidad_medida=tarea.unidad_medida,
                        cantidad=cantidad,
                        precio=precio,
                        ajuste_porciento=partida_ajuste_pct,
                        ajuste_valor=partida_ajuste_valor,
                    ))
                    importe_total += cantidad * precio
                cambios["importe"] = importe_total
            if factura.id_certificacion and (ajuste_pct is not None or ajuste_valor is not None):
                cert = await db.get(Certificacion, factura.id_certificacion)
                if cert:
                    if ajuste_pct is not None:
                        cert.ajuste_porciento = ajuste_pct
                    if ajuste_valor is not None:
                        cert.ajuste_valor = ajuste_valor
                    db.add(cert)
            for key, value in cambios.items():
                setattr(factura, key, value)
            importe_final = Decimal(str(factura.importe or 0))
            if importe_final < Decimal(str(factura.pagado or 0)):
                raise BusinessLogicError("El importe no puede quedar por debajo de lo ya cobrado.")
            if factura.id_etapa:
                etapa = await etapa_repo.get(db, factura.id_etapa)
                if etapa and importe_final > etapa.valor:
                    raise BusinessLogicError("El importe del documento supera el valor de la etapa.")
                if etapa and not factura.id_certificacion:
                    total_existente = await factura_servicio_repo.get_total_importe_by_etapa(
                        db, factura.id_etapa, exclude_id=id
                    )
                    if total_existente + importe_final > etapa.valor:
                        raise BusinessLogicError(
                            f"El total de documentos ({total_existente + importe_final:.2f}) excedería el valor de la etapa ({etapa.valor:.2f})."
                        )
            await db.flush()
            nuevos_items = await item_factura_servicio_repo.get_by_factura(db, id)
            _auditar_documento(
                db, "FACTURA_SERVICIO", id, "DOCUMENTO_EN_PREPARACION_MODIFICADO",
                id_usuario or factura.id_usuario, "Edición de documento no emitido",
                anteriores,
                {"documento": factura.model_dump(),
                 "items": [item.model_dump() for item in nuevos_items]},
            )
            await crear_version_factura(
                db, "FACTURA_SERVICIO", id, await _snapshot_factura_servicio(db, factura),
                "MODIFICACION_PREFACTURA", "Edición de documento no emitido",
                id_usuario or factura.id_usuario,
            )
            await db.commit()
            await db.refresh(factura)
            return FacturaServicioRead(**factura.model_dump())
        except Exception:
            await db.rollback()
            raise

    @staticmethod
    async def delete(
        db: AsyncSession, id: int, id_usuario: Optional[int] = None,
    ) -> bool:
        try:
            factura = (await db.exec(
                select(FacturaServicio)
                .where(FacturaServicio.id_factura_servicio == id)
                .with_for_update()
            )).first()
            if not factura:
                return False
            if factura.estado in {"CANCELADA", "ANULADA"}:
                raise BusinessLogicError("El documento ya está cancelado o anulado.")
            if factura.estado in {"EMITIDA", "APROBADA", "CONVERTIDA", "PENDIENTE"}:
                if factura.tipo == "PREFACTURA":
                    convertida = (await db.exec(
                        select(func.count()).select_from(FacturaServicio)
                        .where(FacturaServicio.id_prefactura_origen == id)
                    )).one()
                    if convertida:
                        raise BusinessLogicError(
                            "La prefactura ya fue convertida; no puede cancelarse por separado de su factura definitiva."
                        )
                cobro_id = factura.id_factura_servicio
                if factura.id_prefactura_origen:
                    cobro_id = factura.id_prefactura_origen
                cobro = (await db.exec(
                    select(FacturaCobro).where(
                        FacturaCobro.id_factura_servicio == cobro_id
                    )
                )).first()
                if cobro:
                    distribuciones = (await db.exec(
                        select(DistribucionPago).where(
                            DistribucionPago.id_factura_cobro == cobro.id_factura_cobro
                        )
                    )).all()
                    pagos_con_distribucion = set()
                    for distribucion in distribuciones:
                        pagos_con_distribucion.add(distribucion.id_pago)
                        revertido = (await db.exec(
                            select(func.coalesce(func.sum(ReversionDistribucionPago.monto_revertido), 0))
                            .where(ReversionDistribucionPago.id_distribucion == distribucion.id_distribucion)
                        )).one()
                        if Decimal(str(distribucion.monto_aplicado or 0)) - Decimal(str(revertido or 0)) > 0:
                            raise BusinessLogicError(
                                "No se puede anular: aún queda importe aplicado a la obligación. Revierta primero la distribución."
                            )
                    if pagos_con_distribucion:
                        devoluciones = (await db.exec(
                            select(DevolucionPago).where(
                                DevolucionPago.id_pago.in_(list(pagos_con_distribucion))
                            )
                        )).all()
                        for devolucion in devoluciones:
                            entregado = (await db.exec(
                                select(func.coalesce(func.sum(EntregaDevolucion.monto), 0))
                                .where(EntregaDevolucion.id_devolucion == devolucion.id_devolucion)
                            )).one()
                            if Decimal(str(entregado or 0)) < Decimal(str(devolucion.monto or 0)):
                                raise BusinessLogicError(
                                    "No se puede anular: existe una devolución pendiente de entrega."
                                )
                estado_anterior = factura.estado
                factura.estado = "CANCELADA" if factura.tipo == "PREFACTURA" else "ANULADA"
                if factura.id_prefactura_origen:
                    prefactura_origen = (await db.exec(
                        select(FacturaServicio)
                        .where(FacturaServicio.id_factura_servicio == factura.id_prefactura_origen)
                        .with_for_update()
                    )).first()
                    if prefactura_origen:
                        estado_prefactura = prefactura_origen.estado
                        prefactura_origen.estado = "CANCELADA"
                        _auditar_documento(
                            db, "PREFACTURA", prefactura_origen.id_factura_servicio,
                            "PREFACTURA_CANCELADA_POR_ANULACION_FACTURA",
                            id_usuario or factura.id_usuario,
                            "Se cancela la obligación documental de origen al anular la factura definitiva",
                            {"estado": estado_prefactura},
                            {"estado": prefactura_origen.estado},
                        )
                if factura.tipo == "FACTURA":
                    items_anulados = await item_factura_servicio_repo.get_by_factura(db, id)
                    for item in items_anulados:
                        if item.id_tarea_etapa is None:
                            continue
                        otros_documentos = (await db.exec(
                            select(func.count())
                            .select_from(ItemFacturaServicio)
                            .join(
                                FacturaServicio,
                                FacturaServicio.id_factura_servicio == ItemFacturaServicio.id_factura_servicio,
                            )
                            .where(
                                ItemFacturaServicio.id_tarea_etapa == item.id_tarea_etapa,
                                FacturaServicio.id_factura_servicio != id,
                                FacturaServicio.estado.notin_(["CANCELADA", "ANULADA"]),
                            )
                        )).one()
                        if not otros_documentos:
                            tarea = await tarea_etapa_repo.get(db, item.id_tarea_etapa)
                            if tarea:
                                tarea.facturada = False
                                db.add(tarea)
                    if factura.id_certificacion:
                        otras_facturas_cert = (await db.exec(
                            select(func.count()).select_from(FacturaServicio).where(
                                FacturaServicio.id_certificacion == factura.id_certificacion,
                                FacturaServicio.id_factura_servicio != id,
                                FacturaServicio.estado.notin_(["CANCELADA", "ANULADA"]),
                            )
                        )).one()
                        if not otras_facturas_cert:
                            certificacion = await db.get(Certificacion, factura.id_certificacion)
                            if certificacion:
                                certificacion.facturado = False
                                db.add(certificacion)
                _auditar_documento(
                    db, "FACTURA_SERVICIO", id, "DOCUMENTO_ANULADO",
                    id_usuario or factura.id_usuario, "Anulación formal sin borrar el documento",
                    {"estado": estado_anterior}, {"estado": factura.estado},
                )
                await crear_version_factura(
                    db, "FACTURA_SERVICIO", id,
                    await _snapshot_factura_servicio(db, factura),
                    "ANULACION" if factura.tipo == "FACTURA" else "CANCELACION_PREFACTURA",
                    "Anulación o cancelación formal del documento",
                    id_usuario or factura.id_usuario,
                )
                await db.commit()
                return True
            estado_anterior = factura.estado
            factura.estado = "CANCELADA"
            _auditar_documento(
                db, "FACTURA_SERVICIO", id, "DOCUMENTO_CANCELADO",
                id_usuario or factura.id_usuario, "Cancelación de documento en preparación",
                {"estado": estado_anterior}, {"estado": factura.estado},
            )
            await crear_version_factura(
                db, "FACTURA_SERVICIO", id,
                await _snapshot_factura_servicio(db, factura),
                "CANCELACION_PREPARACION",
                "Cancelación de documento en preparación",
                id_usuario or factura.id_usuario,
            )
            await db.commit()
            return True
        except Exception:
            await db.rollback()
            raise
    @staticmethod
    async def get_items(
        db: AsyncSession, id_factura: int
    ) -> List[ItemFacturaServicioRead]:
        items = await item_factura_servicio_repo.get_by_factura(db, id_factura)
        return [ItemFacturaServicioRead(**i.model_dump()) for i in items]

    @staticmethod
    async def get_with_items(
        db: AsyncSession, id: int
    ) -> Optional[FacturaServicioWithItems]:
        f = await factura_servicio_repo.get(db, id)
        if not f:
            return None
        items = await item_factura_servicio_repo.get_by_factura(db, id)
        return FacturaServicioWithItems(
            **f.model_dump(),
            items=[ItemFacturaServicioRead(**i.model_dump()) for i in items],
        )


    @staticmethod
    async def aprobar_prefactura(
        db: AsyncSession, id: int, denominacion: Optional[str] = None,
        id_usuario: Optional[int] = None,
    ) -> FacturaServicioRead:
        try:
            resultado_prefactura = await db.execute(
                select(FacturaServicio)
                .where(FacturaServicio.id_factura_servicio == id)
                .with_for_update()
            )
            prefactura = resultado_prefactura.scalars().first()
            if not prefactura:
                return None
            if prefactura.tipo != "PREFACTURA":
                raise BusinessLogicError("El documento indicado no es una prefactura.")
            if prefactura.estado == "CONVERTIDA":
                raise BusinessLogicError("La prefactura ya fue convertida.")
            if prefactura.estado not in {"EMITIDA", "PENDIENTE"}:
                raise BusinessLogicError("Solo se puede convertir una prefactura emitida.")
            if prefactura.id_prefactura_origen is not None:
                raise BusinessLogicError("Una factura definitiva no puede convertirse nuevamente.")
            etapa_id = prefactura.id_etapa
            if not etapa_id and prefactura.id_certificacion:
                certificacion = await db.get(Certificacion, prefactura.id_certificacion)
                etapa_id = certificacion.id_etapa if certificacion else None
            if etapa_id:
                resultado_etapa = await db.execute(
                    select(Etapa).where(Etapa.id_etapa == etapa_id).with_for_update()
                )
                etapa = resultado_etapa.scalars().first()
            else:
                etapa = None
            if not etapa or not etapa.trabajo_concluido:
                raise BusinessLogicError(
                    "La prefactura solo puede convertirse cuando el trabajo de la etapa haya sido declarado concluido."
                )
            items = await item_factura_servicio_repo.get_by_factura(db, id)
            if not items and not prefactura.id_certificacion:
                raise BusinessLogicError("La prefactura no contiene partidas.")
            prefactura_antes = prefactura.model_dump()
            factura = FacturaServicio(
                id_etapa=etapa.id_etapa,
                id_certificacion=prefactura.id_certificacion,
                id_oferta=None,
                id_oferta_version=prefactura.id_oferta_version,
                id_prefactura_origen=prefactura.id_factura_servicio,
                alcance=prefactura.alcance,
                id_moneda=prefactura.id_moneda,
                fecha=date.today(),
                fecha_vencimiento=prefactura.fecha_vencimiento,
                plazo_pago_dias=prefactura.plazo_pago_dias,
                descripcion=prefactura.descripcion,
                # La tabla conserva estas columnas históricas como NOT NULL;
                # la factura definitiva hereda los valores de la prefactura.
                cantidad=prefactura.cantidad,
                precio=prefactura.precio,
                importe=prefactura.importe,
                # Campo de compatibilidad/proyección; la obligación y sus cobros
                # siguen perteneciendo a la prefactura original.
                pagado=prefactura.pagado or Decimal("0.00"),
                observaciones=prefactura.observaciones,
                cuenta_factura=prefactura.cuenta_factura,
                id_usuario=id_usuario or prefactura.id_usuario,
                estado="EMITIDA",
                tipo="FACTURA",
            )
            db.add(factura)
            await db.flush()
            factura.codigo_factura = generar_codigo(
                denominacion or "", datetime.now().year, factura.id_factura_servicio
            )
            for item in items:
                db.add(ItemFacturaServicio(
                    id_factura_servicio=factura.id_factura_servicio,
                    id_tarea_etapa=item.id_tarea_etapa,
                    id_tarea_etapa_origen=item.id_tarea_etapa_origen or item.id_tarea_etapa,
                    codigo_extendido=item.codigo_extendido,
                    concepto=item.concepto,
                    unidad_medida=item.unidad_medida,
                    cantidad=item.cantidad,
                    precio=item.precio,
                    ajuste_porciento=item.ajuste_porciento,
                    ajuste_valor=item.ajuste_valor,
                ))
                tarea = await tarea_etapa_repo.get(db, item.id_tarea_etapa) if item.id_tarea_etapa is not None else None
                if tarea:
                    tarea.facturada = True
            if prefactura.id_certificacion:
                certificacion = await db.get(Certificacion, prefactura.id_certificacion)
                if certificacion:
                    certificacion.facturado = True
                    db.add(certificacion)
            prefactura.estado = "CONVERTIDA"
            items_convertidos = await item_factura_servicio_repo.get_by_factura(
                db, factura.id_factura_servicio
            )
            _auditar_documento(
                db, "PREFACTURA", id, "PREFACTURA_CONVERTIDA", id_usuario or prefactura.id_usuario,
                "Conversión documental completa; la obligación financiera permanece en la prefactura",
                {"documento": prefactura_antes, "pagado": prefactura.pagado},
                {"documento": factura.model_dump(),
                 "items": [item.model_dump() for item in items_convertidos],
                 "id_prefactura_origen": prefactura.id_factura_servicio},
            )
            await crear_version_factura(
                db, "FACTURA_SERVICIO", prefactura.id_factura_servicio,
                await _snapshot_factura_servicio(db, prefactura),
                "CONVERSION_A_FACTURA", "Prefactura convertida; conserva su historial",
                id_usuario or prefactura.id_usuario,
            )
            await crear_version_factura(
                db, "FACTURA_SERVICIO", factura.id_factura_servicio,
                await _snapshot_factura_servicio(db, factura),
                "EMISION_POR_CONVERSION", "Factura definitiva generada desde prefactura",
                id_usuario or prefactura.id_usuario,
            )
            await db.commit()
            await db.refresh(factura)
            return FacturaServicioRead(**factura.model_dump())
        except BusinessLogicError:
            # Las validaciones ocurren antes de modificar datos; conservar
            # la sesión del llamador cuando la conversión se rechaza.
            raise
        except Exception:
            await db.rollback()
            raise

class PersonaLiquidacionService:
    @staticmethod
    async def _total_cobrado_etapa(db: AsyncSession, id_etapa: int, id_moneda: int) -> Decimal:
        statement = (
            select(func.coalesce(func.sum(DistribucionPago.monto_aplicado), 0))
            .select_from(DistribucionPago)
            .join(FacturaCobro, FacturaCobro.id_factura_cobro == DistribucionPago.id_factura_cobro)
            .join(FacturaServicio, FacturaServicio.id_factura_servicio == FacturaCobro.id_factura_servicio)
            .outerjoin(Certificacion, Certificacion.id_certificacion == FacturaServicio.id_certificacion)
            .where(
                FacturaCobro.tipo_origen == "FACTURA_SERVICIO",
                func.coalesce(FacturaServicio.id_etapa, Certificacion.id_etapa) == id_etapa,
                FacturaServicio.id_moneda == id_moneda,
                FacturaServicio.tipo.in_(["FACTURA", "PREFACTURA"]),
                FacturaServicio.estado.in_(["APROBADA", "EMITIDA", "CONVERTIDA"]),
                FacturaServicio.id_prefactura_origen.is_(None),
            )
        )
        result = await db.execute(statement)
        return Decimal(str(result.scalar_one() or 0))

    @staticmethod
    async def _total_liquidado_etapa(db: AsyncSession, id_etapa: int, id_moneda: int) -> Decimal:
        statement = select(func.coalesce(func.sum(PersonaLiquidacion.importe), 0)).where(
            PersonaLiquidacion.id_etapa == id_etapa,
            PersonaLiquidacion.id_moneda == id_moneda,
            PersonaLiquidacion.confirmado.is_(True),
        )
        result = await db.execute(statement)
        return Decimal(str(result.scalar_one() or 0))

    @staticmethod
    async def create(
        db: AsyncSession, data: PersonaLiquidacionCreateInput, denominacion: Optional[str] = None
    ) -> PersonaLiquidacionRead:
        validacion = await PersonaLiquidacionService.validar_liquidar(
            db, data.id_etapa, data.id_persona, data.id_moneda
        )
        if not validacion.puede_liquidar:
            raise ValueError(validacion.mensaje or "No hay importe disponible para liquidar.")
        importe_disponible = await PersonaLiquidacionService.get_disponible_liquidar(
            db, data.id_etapa, data.id_persona, data.id_moneda
        )
        importe = Decimal(str(data.importe)) if data.importe is not None else importe_disponible
        if importe <= 0 or importe > importe_disponible:
            raise ValueError(
                f"El importe solicitado ({importe:.2f}) supera el disponible "
                f"según cobros recibidos y derecho pendiente ({importe_disponible:.2f})."
            )

        porcentaje_agencia = Decimal(str(data.porcentaje_agencia or 10))
        importe_agencia = importe * (porcentaje_agencia / 100)
        devengado = importe - importe_agencia

        tributario = Decimal(str(data.tributario or 5))
        tributario_monto = devengado * (tributario / 100)
        subtotal = devengado - tributario_monto

        gasto_empresa = Decimal(str(data.gasto_empresa or 0))
        comision = Decimal(str(data.comision_bancaria or 0))
        neto_pagar = subtotal - gasto_empresa - comision

        fecha_emision = data.fecha_emision or date.today()

        liquidacion_data = PersonaLiquidacionCreate(
            numero=data.numero,
            id_etapa=data.id_etapa,
            id_persona=data.id_persona,
            fecha_emision=fecha_emision,
            fecha_liquidacion=data.fecha_liquidacion,
            descripcion=data.descripcion,
            id_moneda=data.id_moneda,
            tipo_pago=data.tipo_pago,
            importe=importe,
            porcentaje_agencia=porcentaje_agencia,
            importe_agencia=importe_agencia,
            devengado=devengado,
            tributario=tributario,
            tributario_monto=tributario_monto,
            comision_bancaria=Decimal(str(data.comision_bancaria or 0)),
            gasto_empresa=Decimal(str(data.gasto_empresa or 0)),
            neto_pagar=neto_pagar,
            doc_pago_liquidacion=data.doc_pago_liquidacion,
            referencia_bancaria=data.referencia_bancaria,
            factura=data.factura,
            observacion=data.observacion,
        )

        anio = fecha_emision.year
        secuencia = await persona_liquidacion_repo.siguiente_secuencia(db, anio)
        liquidacion_data.numero = generar_numero_liquidacion_persona(
            denominacion, anio, secuencia
        )

        liquidacion = await persona_liquidacion_repo.create(db, obj_in=liquidacion_data)

        await db.commit()

        return PersonaLiquidacionRead(**liquidacion.model_dump())

    @staticmethod
    async def get_all(
        db: AsyncSession, skip: int = 0, limit: int = 100
    ) -> List[PersonaLiquidacionRead]:
        items = await persona_liquidacion_repo.get_all_with_details(db, skip, limit)
        return [PersonaLiquidacionRead(**i.model_dump()) for i in items]

    @staticmethod
    async def get(db: AsyncSession, id: int) -> PersonaLiquidacionRead:
        liq = await persona_liquidacion_repo.get(db, id)
        return PersonaLiquidacionRead(**liq.model_dump()) if liq else None

    @staticmethod
    async def update(
        db: AsyncSession, id: int, data: PersonaLiquidacionUpdateInput
    ) -> PersonaLiquidacionRead:
        from decimal import Decimal

        liq = await persona_liquidacion_repo.get(db, id)
        if not liq:
            return None

        old_importe = liq.importe or Decimal("0")

        importe = (
            Decimal(str(data.importe))
            if data.importe is not None
            else (liq.importe or Decimal("0"))
        )

        delta_solicitado = importe - old_importe
        if liq.confirmado:
            if data.id_etapa is not None and data.id_etapa != liq.id_etapa:
                raise ValueError("No se puede cambiar la etapa de una liquidación confirmada.")
            if data.id_persona is not None and data.id_persona != liq.id_persona:
                raise ValueError("No se puede cambiar el realizador de una liquidación confirmada.")
            if data.id_moneda is not None and data.id_moneda != liq.id_moneda:
                raise ValueError("No se puede cambiar la moneda de una liquidación confirmada.")
            if delta_solicitado > 0:
                await db.execute(
                    select(Etapa).where(Etapa.id_etapa == liq.id_etapa).with_for_update()
                )
                disponible_incremento = await PersonaLiquidacionService.get_disponible_liquidar(
                    db, liq.id_etapa, liq.id_persona, liq.id_moneda
                )
                if delta_solicitado > disponible_incremento:
                    raise BusinessLogicError(
                        f"El incremento ({delta_solicitado:.2f}) supera el saldo "
                        f"cobrado disponible ({disponible_incremento:.2f})."
                    )

        porcentaje_agencia = (
            Decimal(str(data.porcentaje_agencia))
            if data.porcentaje_agencia is not None
            else (liq.porcentaje_agencia or Decimal("10"))
        )
        importe_agencia = importe * (porcentaje_agencia / 100)
        devengado = importe - importe_agencia

        tributario = (
            Decimal(str(data.tributario))
            if data.tributario is not None
            else (liq.tributario or Decimal("5"))
        )
        tributario_monto = devengado * (tributario / 100)
        subtotal = devengado - tributario_monto

        gasto_empresa = (
            Decimal(str(data.gasto_empresa))
            if data.gasto_empresa is not None
            else (liq.gasto_empresa or Decimal("0"))
        )
        comision = (
            Decimal(str(data.comision_bancaria))
            if data.comision_bancaria is not None
            else (liq.comision_bancaria or Decimal("0"))
        )
        neto_pagar = subtotal - gasto_empresa - comision

        factura_valor = data.factura if "factura" in data.model_fields_set else liq.factura
        referencia_bancaria_valor = (
            data.referencia_bancaria
            if "referencia_bancaria" in data.model_fields_set
            else liq.referencia_bancaria
        )

        update_data = PersonaLiquidacionUpdate(
            id_etapa=data.id_etapa,
            id_persona=data.id_persona,
            importe=importe,
            fecha_emision=data.fecha_emision,
            fecha_liquidacion=data.fecha_liquidacion,
            descripcion=data.descripcion,
            id_moneda=data.id_moneda,
            tipo_pago=data.tipo_pago,
            porcentaje_agencia=porcentaje_agencia,
            importe_agencia=importe_agencia,
            devengado=devengado,
            tributario=tributario,
            tributario_monto=tributario_monto,
            comision_bancaria=data.comision_bancaria,
            gasto_empresa=data.gasto_empresa,
            neto_pagar=neto_pagar,
            doc_pago_liquidacion=data.doc_pago_liquidacion,
            referencia_bancaria=referencia_bancaria_valor,
            factura=factura_valor,
            observacion=data.observacion,
        )

        updated = await persona_liquidacion_repo.update(
            db, db_obj=liq, obj_in=update_data, commit=False
        )

        delta = importe - old_importe
        if delta != 0 and updated.confirmado:
            statement = select(PersonaEtapa).where(
                PersonaEtapa.id_etapa == updated.id_etapa,
                PersonaEtapa.id_persona == updated.id_persona,
                PersonaEtapa.id_moneda == updated.id_moneda,
            )
            result = await db.exec(statement)
            persona_etapa = result.first()
            if persona_etapa:
                total_liquidado = await persona_liquidacion_repo.get_total_liquidado_by_persona_etapa(
                    db, updated.id_etapa, updated.id_persona, updated.id_moneda
                )
                persona_etapa.por_cobrar = max(
                    Decimal("0"),
                    (persona_etapa.cobro or Decimal("0")) - total_liquidado,
                )
                db.add(persona_etapa)

        await db.commit()
        return PersonaLiquidacionRead(**updated.model_dump())

    @staticmethod
    async def confirmar(
        db: AsyncSession, liquidacion_id: int, data: "PersonaLiquidacionConfirmar"
    ) -> Optional[PersonaLiquidacionRead]:
        from decimal import Decimal

        liquidacion_obj = await persona_liquidacion_repo.get(db, liquidacion_id)
        if not liquidacion_obj:
            return None

        if liquidacion_obj.confirmado:
            raise ValueError("La liquidación ya está confirmada")

        etapa_result = await db.execute(
            select(Etapa).where(Etapa.id_etapa == liquidacion_obj.id_etapa).with_for_update()
        )
        if etapa_result.scalar_one_or_none() is None:
            raise ValueError("La etapa asociada a la liquidación no existe.")

        validacion = await PersonaLiquidacionService.validar_liquidar(
            db, liquidacion_obj.id_etapa, liquidacion_obj.id_persona,
            liquidacion_obj.id_moneda,
        )

        if not validacion.puede_liquidar:
            raise ValueError(
                validacion.mensaje or "No se puede confirmar esta liquidación"
            )

        importe = liquidacion_obj.importe or Decimal("0")
        disponible_actual = await PersonaLiquidacionService.get_disponible_liquidar(
            db, liquidacion_obj.id_etapa, liquidacion_obj.id_persona, liquidacion_obj.id_moneda
        )
        if importe <= 0 or importe > disponible_actual:
            raise BusinessLogicError(
                f"La liquidación ({importe:.2f}) supera el disponible actual "
                f"según cobros recibidos y derecho pendiente ({disponible_actual:.2f})."
            )
        total_liquidado = (
            await persona_liquidacion_repo.get_total_liquidado_by_persona_etapa(
                db, liquidacion_obj.id_etapa, liquidacion_obj.id_persona,
                liquidacion_obj.id_moneda,
            )
        )

        statement = select(PersonaEtapa).where(
            PersonaEtapa.id_etapa == liquidacion_obj.id_etapa,
            PersonaEtapa.id_persona == liquidacion_obj.id_persona,
            PersonaEtapa.id_moneda == liquidacion_obj.id_moneda,
        )
        result = await db.exec(statement)
        persona_etapa = result.first()

        if persona_etapa and persona_etapa.cobro:
            cobro = Decimal(str(persona_etapa.cobro))
            disponible = cobro - total_liquidado
            if disponible <= 0:
                raise BusinessLogicError(
                    f"No hay saldo disponible para liquidar. "
                    f"Cobro: {cobro:.2f}, ya liquidado: {total_liquidado:.2f}"
                )
            if importe > disponible:
                raise BusinessLogicError(
                    f"El importe de la liquidación ({importe:.2f}) excede el saldo disponible ({disponible:.2f})"
                )

        if data.porcentaje_agencia is not None:
            liquidacion_obj.porcentaje_agencia = Decimal(str(data.porcentaje_agencia))
        if data.tributario is not None:
            liquidacion_obj.tributario = Decimal(str(data.tributario))
        if data.gasto_empresa is not None:
            liquidacion_obj.gasto_empresa = Decimal(str(data.gasto_empresa))
        if data.comision_bancaria is not None:
            liquidacion_obj.comision_bancaria = Decimal(str(data.comision_bancaria))

        porcentaje_agencia = liquidacion_obj.porcentaje_agencia or Decimal("10")
        liquidacion_obj.importe_agencia = importe * (porcentaje_agencia / 100)
        liquidacion_obj.devengado = importe - liquidacion_obj.importe_agencia

        tributario = liquidacion_obj.tributario or Decimal("5")
        liquidacion_obj.tributario_monto = liquidacion_obj.devengado * (
            tributario / 100
        )
        subtotal = liquidacion_obj.devengado - liquidacion_obj.tributario_monto

        gasto_empresa = liquidacion_obj.gasto_empresa or Decimal("0")
        comision = liquidacion_obj.comision_bancaria or Decimal("0")
        liquidacion_obj.neto_pagar = subtotal - gasto_empresa - comision

        liquidacion_obj.fecha_liquidacion = date.today()
        liquidacion_obj.confirmado = True

        if data.observaciones:
            liquidacion_obj.observacion = data.observaciones

        if data.doc_pago_liquidacion:
            liquidacion_obj.doc_pago_liquidacion = data.doc_pago_liquidacion

        db.add(liquidacion_obj)

        if liquidacion_obj.id_etapa:
            if persona_etapa:
                persona_etapa.liquidada = True
                nuevo_total = total_liquidado + importe
                persona_etapa.por_cobrar = max(
                    Decimal("0"), (persona_etapa.cobro or Decimal("0")) - nuevo_total
                )
                db.add(persona_etapa)

        await db.commit()
        await db.refresh(liquidacion_obj)
        return PersonaLiquidacionRead(**liquidacion_obj.model_dump())

    @staticmethod
    async def validar_liquidar(
        db: AsyncSession,
        id_etapa: int,
        id_persona: int,
        id_moneda: Optional[int] = None,
    ) -> PersonaLiquidacionValidacion:

        disponible = await PersonaLiquidacionService.get_disponible_liquidar(
            db, id_etapa, id_persona, id_moneda
        )
        puede_liquidar = disponible > 0
        mensaje = None if puede_liquidar else (
            "No hay saldo disponible: el derecho pendiente del realizador "
            "o los cobros efectivamente recibidos de las facturas de la etapa "
            "ya están agotados."
        )
        return PersonaLiquidacionValidacion(
            puede_liquidar=puede_liquidar,
            id_etapa=id_etapa,
            id_persona=id_persona,
            mensaje=mensaje,
        )

    @staticmethod
    async def delete(db: AsyncSession, id: int) -> bool:
        from decimal import Decimal

        liquidacion = await persona_liquidacion_repo.get(db, id)
        if not liquidacion:
            return False

        if liquidacion.confirmado:
            raise BusinessLogicError(
                "No se puede eliminar: la liquidación está confirmada "
                "y un pago confirmado no se puede deshacer."
            )

        id_etapa = liquidacion.id_etapa
        id_persona = liquidacion.id_persona

        obj = await persona_liquidacion_repo.remove(db, id=id)

        if id_etapa and id_persona:
            total_liquidado = (
                await persona_liquidacion_repo.get_total_liquidado_by_persona_etapa(
                    db, id_etapa, id_persona, liquidacion.id_moneda
                )
            )

            statement = select(PersonaEtapa).where(
                PersonaEtapa.id_etapa == id_etapa,
                PersonaEtapa.id_persona == id_persona,
                PersonaEtapa.id_moneda == liquidacion.id_moneda,
            )
            result = await db.exec(statement)
            persona_etapa = result.first()

            if persona_etapa:
                if total_liquidado > 0:
                    persona_etapa.liquidada = True
                else:
                    persona_etapa.liquidada = False
                persona_etapa.por_cobrar = max(
                    Decimal("0"),
                    (persona_etapa.cobro or Decimal("0")) - total_liquidado,
                )
                db.add(persona_etapa)
                await db.commit()

        return obj is not None

    @staticmethod
    async def get_by_etapa_persona(
        db: AsyncSession, id_etapa: int, id_persona: int
    ) -> List[PersonaLiquidacionRead]:
        items = await persona_liquidacion_repo.get_by_etapa_persona(
            db, id_etapa, id_persona
        )
        return [PersonaLiquidacionRead(**i.model_dump()) for i in items]

    @staticmethod
    async def get_by_persona(
        db: AsyncSession, id_persona: int
    ) -> List[PersonaLiquidacionRead]:
        items = await persona_liquidacion_repo.get_by_persona(db, id_persona)
        return [PersonaLiquidacionRead(**i.model_dump()) for i in items]

    @staticmethod
    async def get_disponible_liquidar(
        db: AsyncSession,
        id_etapa: int,
        id_persona: int,
        id_moneda: Optional[int] = None,
    ) -> Decimal:
        statement = select(PersonaEtapa).where(
            PersonaEtapa.id_etapa == id_etapa,
            PersonaEtapa.id_persona == id_persona,
        )
        if id_moneda is not None:
            statement = statement.where(PersonaEtapa.id_moneda == id_moneda)
        result = await db.exec(statement)
        persona_etapa = result.first()
        if not persona_etapa:
            return Decimal("0")
        moneda_id = id_moneda or persona_etapa.id_moneda
        if not moneda_id:
            return Decimal("0")
        derecho = Decimal(str(persona_etapa.cobro or 0))
        liquidado_persona = await persona_liquidacion_repo.get_total_liquidado_by_persona_etapa(
            db, id_etapa, id_persona, moneda_id
        )
        disponible_persona = max(Decimal("0"), derecho - liquidado_persona)
        cobrado_etapa = await PersonaLiquidacionService._total_cobrado_etapa(db, id_etapa, moneda_id)
        liquidado_etapa = await PersonaLiquidacionService._total_liquidado_etapa(db, id_etapa, moneda_id)
        disponible_etapa = max(Decimal("0"), cobrado_etapa - liquidado_etapa)
        return min(disponible_persona, disponible_etapa)


# ==========================================
# CERTIFICACIONES SERVICE
# ==========================================
class CertificacionService:
    async def create(
        self, db: AsyncSession, data: CertificacionCreate
    ) -> CertificacionRead:
        certificacion = Certificacion(**data.model_dump())
        db.add(certificacion)
        await db.commit()
        await db.refresh(certificacion)
        return CertificacionRead.model_validate(certificacion)

    async def get_by_id(
        self, db: AsyncSession, id_certificacion: int
    ) -> Optional[CertificacionRead]:
        statement = select(Certificacion).where(
            Certificacion.id_certificacion == id_certificacion
        )
        result = await db.exec(statement)
        certificacion = result.first()
        if certificacion:
            return CertificacionRead.model_validate(certificacion)
        return None

    async def get_all(self, db: AsyncSession) -> List[CertificacionRead]:
        statement = select(Certificacion).order_by(
            Certificacion.id_certificacion.desc()
        )
        result = await db.exec(statement)
        return [CertificacionRead.model_validate(c) for c in result.all()]

    async def count_all(self, db: AsyncSession) -> int:
        """Total de certificaciones para el header X-Total-Count."""
        result = await db.exec(select(func.count()).select_from(Certificacion))
        return result.one()

    async def get_by_etapa(
        self, db: AsyncSession, id_etapa: int
    ) -> List[CertificacionRead]:
        statement = (
            select(Certificacion)
            .where(Certificacion.id_etapa == id_etapa)
            .order_by(Certificacion.id_certificacion.desc())
        )
        result = await db.exec(statement)
        return [CertificacionRead.model_validate(c) for c in result.all()]

    async def update(
        self, db: AsyncSession, id_certificacion: int, data: CertificacionUpdate
    ) -> Optional[CertificacionRead]:
        statement = select(Certificacion).where(
            Certificacion.id_certificacion == id_certificacion
        )
        result = await db.exec(statement)
        certificacion = result.first()

        if not certificacion:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(certificacion, key, value)

        await db.commit()
        await db.refresh(certificacion)
        return CertificacionRead.model_validate(certificacion)

    async def delete(self, db: AsyncSession, id_certificacion: int) -> bool:
        statement = select(Certificacion).where(
            Certificacion.id_certificacion == id_certificacion
        )
        result = await db.exec(statement)
        certificacion = result.first()

        if not certificacion:
            return False

        if certificacion.facturado:
            raise BusinessLogicError(
                "No se puede eliminar: la certificación está facturada. "
                "Cancele la factura de servicio primero."
            )
        facturas = (
            await db.exec(
                select(func.count())
                .select_from(FacturaServicio)
                .where(FacturaServicio.id_certificacion == id_certificacion)
            )
        ).one() or 0
        ofertas = (
            await db.exec(
                select(func.count())
                .select_from(Oferta)
                .where(Oferta.id_certificacion == id_certificacion)
            )
        ).one() or 0
        if facturas or ofertas:
            raise BusinessLogicError(
                "No se puede eliminar: la certificación está en "
                f"{facturas} factura(s) u {ofertas} oferta(s) del proyecto."
            )

        await db.delete(certificacion)
        await db.commit()
        return True


certificacion_service = CertificacionService()


async def _oferta_read_con_documento(db: AsyncSession, oferta: Oferta) -> OfertaRead:
    documento = (await db.exec(
        select(FacturaServicio.id_factura_servicio)
        .where(FacturaServicio.id_oferta == oferta.id_oferta)
    )).first()
    datos = oferta.model_dump()
    datos["documento_emitido"] = documento is not None
    datos["id_factura_servicio_emitida"] = documento
    return OfertaRead(**datos)


class OfertaServicioService:
    @staticmethod
    async def create(
        db: AsyncSession, data: OfertaCreate, denominacion: Optional[str] = None,
        id_usuario: Optional[int] = None,
    ) -> OfertaRead:
        try:
            etapa = None
            if data.id_etapa:
                etapa = await etapa_repo.get(db, data.id_etapa)
                if not etapa:
                    raise BusinessLogicError("La etapa seleccionada no existe.")
                if etapa.tipo_etapa == "CERTIFICACIONES":
                    certificaciones = (await db.exec(
                        select(Certificacion).where(Certificacion.id_etapa == etapa.id_etapa)
                    )).all()
                    if not certificaciones:
                        raise BusinessLogicError("No hay certificaciones registradas para esta etapa.")
                    if not data.id_certificacion:
                        raise BusinessLogicError("Debe seleccionar una certificación para esta etapa.")
                else:
                    tareas = await tarea_etapa_repo.get_by_etapa(db, etapa.id_etapa)
                    if not tareas:
                        raise BusinessLogicError("No hay tareas registradas para esta etapa.")
            certificacion = None
            if data.id_certificacion:
                certificacion = await db.get(Certificacion, data.id_certificacion)
                if not certificacion:
                    raise BusinessLogicError("La certificación seleccionada no existe.")
                if certificacion.facturado:
                    raise BusinessLogicError("La certificación ya está facturada.")
                if data.id_etapa and certificacion.id_etapa != data.id_etapa:
                    raise BusinessLogicError("La certificación no pertenece a la etapa indicada.")
                if etapa is None:
                    etapa = await etapa_repo.get(db, certificacion.id_etapa)
            if not etapa:
                raise BusinessLogicError("La oferta debe estar asociada a una etapa.")
            tareas_seleccionadas = data.tareas_seleccionadas or []
            modificadores = data.tarea_modifiers or {}
            if not data.id_certificacion and not tareas_seleccionadas:
                raise BusinessLogicError("Debe seleccionar partidas para crear la oferta.")
            if data.id_certificacion:
                importe = Decimal(str(certificacion.a_cobrar or 0))
            else:
                importe = Decimal("0.00")
                for tarea_id in tareas_seleccionadas:
                    tarea = await tarea_etapa_repo.get(db, tarea_id)
                    if not tarea:
                        raise BusinessLogicError(f"La tarea {tarea_id} no existe.")
                    if data.id_etapa and tarea.id_etapa != data.id_etapa:
                        raise BusinessLogicError("Todas las partidas deben pertenecer a la etapa de la oferta.")
                    modifier = modificadores.get(str(tarea_id)) or {}
                    cantidad = Decimal(str(modifier.get("cantidad", tarea.cantidad or 0)))
                    precio = Decimal(str(modifier.get("precio", tarea.precio_ajustado or 0)))
                    importe += cantidad * precio
            if etapa and importe > etapa.valor:
                raise BusinessLogicError("El importe de la oferta supera el valor de la etapa.")
            if etapa and not data.id_certificacion:
                total_ofertas = await oferta_repo.get_total_importe_by_etapa(db, etapa.id_etapa)
                if total_ofertas + importe > etapa.valor:
                    raise BusinessLogicError(
                        f"El total de ofertas ({total_ofertas + importe:.2f}) excedería el valor de la etapa ({etapa.valor:.2f})."
                    )
            valores = data.model_dump(exclude={
                "tareas_seleccionadas", "tarea_modifiers",
                "ajuste_porciento", "ajuste_valor",
            })
            valores["codigo_oferta"] = None
            valores["id_etapa"] = etapa.id_etapa
            valores["importe"] = importe
            valores["estado"] = valores.get("estado") or "PENDIENTE"
            if valores["estado"] not in {"PENDIENTE", "BORRADOR"}:
                raise BusinessLogicError("Una oferta nueva debe comenzar en borrador o pendiente.")
            if id_usuario is not None:
                valores["id_usuario"] = id_usuario
            oferta = Oferta(**valores)
            db.add(oferta)
            await db.flush()
            oferta.codigo_oferta = generar_codigo(
                denominacion or "", datetime.now().year, oferta.id_oferta
            )
            for tarea_id in tareas_seleccionadas:
                tarea = await tarea_etapa_repo.get(db, tarea_id)
                modifier = modificadores.get(str(tarea_id)) or {}
                cantidad = Decimal(str(modifier.get("cantidad", tarea.cantidad or 0)))
                precio = Decimal(str(modifier.get("precio", tarea.precio_ajustado or 0)))
                db.add(ItemOferta(
                    id_oferta=oferta.id_oferta,
                    id_tarea_etapa=tarea_id,
                        id_tarea_etapa_origen=tarea_id,
                    codigo_extendido=tarea.codigo_extendido,
                    concepto=tarea.concepto_modificado,
                    unidad_medida=tarea.unidad_medida,
                    cantidad=cantidad,
                    precio=precio,
                    ajuste_porciento=Decimal(str(modifier.get("ajuste_porciento", 0))),
                    ajuste_valor=Decimal(str(modifier.get("ajuste_valor", 0))),
                ))
            if certificacion and (
                data.ajuste_porciento is not None or data.ajuste_valor is not None
            ):
                if data.ajuste_porciento is not None:
                    certificacion.ajuste_porciento = data.ajuste_porciento
                if data.ajuste_valor is not None:
                    certificacion.ajuste_valor = data.ajuste_valor
                db.add(certificacion)
            await db.flush()
            items = await item_oferta_repo.get_by_oferta(db, oferta.id_oferta)
            _auditar_documento(
                db, "OFERTA", oferta.id_oferta, "OFERTA_CREADA",
                id_usuario or oferta.id_usuario, "Creación de oferta",
                None,
                {"documento": oferta.model_dump(),
                 "items": [item.model_dump() for item in items]},
            )
            await db.commit()
            await db.refresh(oferta)
            return OfertaRead(**oferta.model_dump())
        except Exception:
            await db.rollback()
            raise

    @staticmethod
    async def get_all(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        estado: Optional[str] = None,
    ) -> List[OfertaRead]:
        items = await oferta_repo.get_all_with_details(db, skip, limit, estado=estado)
        return [await _oferta_read_con_documento(db, i) for i in items]

    @staticmethod
    async def count_all(db: AsyncSession, estado: Optional[str] = None) -> int:
        return await oferta_repo.count_all(db, estado=estado)

    @staticmethod
    async def get(db: AsyncSession, id: int) -> OfertaRead:
        oferta = await oferta_repo.get(db, id)
        return await _oferta_read_con_documento(db, oferta) if oferta else None

    @staticmethod
    async def get_by_etapa(db: AsyncSession, id_etapa: int) -> List[OfertaRead]:
        items = await oferta_repo.get_by_etapa(db, id_etapa)
        return [await _oferta_read_con_documento(db, i) for i in items]

    @staticmethod
    async def get_items(db: AsyncSession, id_oferta: int) -> List[ItemOfertaRead]:
        items = await item_oferta_repo.get_by_oferta(db, id_oferta)
        return [ItemOfertaRead(**i.model_dump()) for i in items]

    @staticmethod
    async def get_with_items(db: AsyncSession, id: int) -> Optional[OfertaWithItems]:
        oferta = await oferta_repo.get(db, id)
        if not oferta:
            return None
        items = await item_oferta_repo.get_by_oferta(db, id)
        return OfertaWithItems(
            **oferta.model_dump(),
            items=[ItemOfertaRead(**i.model_dump()) for i in items],
        )


    @staticmethod
    async def update(
        db: AsyncSession, id: int, data: OfertaUpdate,
        id_usuario: Optional[int] = None,
    ) -> OfertaRead:
        oferta = (await db.exec(
            select(Oferta).where(Oferta.id_oferta == id).with_for_update()
        )).first()
        if not oferta:
            return None
        if oferta.estado in {"ACEPTADA", "CONFIRMADA", "FACTURADA", "CANCELADA", "RECHAZADA"}:
            raise BusinessLogicError(
                "La oferta ya no admite edición directa. Para modificar una oferta aceptada debe crearse una nueva versión y someterla a aprobación."
            )
        update_data = data.model_dump(exclude_unset=True)
        motivo_cambio = (update_data.pop("motivo", None) or "").strip()
        if not motivo_cambio:
            raise BusinessLogicError("Debe indicar el motivo de la modificación de la oferta.")
        tareas_seleccionadas = update_data.pop("tareas_seleccionadas", None)
        tarea_modifiers = update_data.pop("tarea_modifiers", None) or {}
        update_data.pop("ajuste_porciento", None)
        update_data.pop("ajuste_valor", None)
        if update_data.get("id_certificacion"):
            certificacion = await db.get(Certificacion, update_data["id_certificacion"])
            etapa_destino = update_data.get("id_etapa", oferta.id_etapa)
            if not certificacion or certificacion.facturado:
                raise BusinessLogicError("La certificación seleccionada no está disponible.")
            if etapa_destino and certificacion.id_etapa != etapa_destino:
                raise BusinessLogicError("La certificación no pertenece a la etapa indicada.")
        if "estado" in update_data:
            raise BusinessLogicError("Los cambios de estado deben realizarse mediante las operaciones documentales formales.")
        anteriores = {
            "campos": {k: getattr(oferta, k) for k in update_data.keys()},
            "items": [x.model_dump() for x in await item_oferta_repo.get_by_oferta(db, id)],
        }
        if tareas_seleccionadas is not None:
            existentes = await item_oferta_repo.get_by_oferta(db, id)
            for item in existentes:
                await db.delete(item)
            await db.flush()
            importe_total = Decimal("0.00")
            for tarea_id in tareas_seleccionadas:
                tarea = await tarea_etapa_repo.get(db, tarea_id)
                if not tarea:
                    raise BusinessLogicError(f"La tarea {tarea_id} no existe.")
                modifier = tarea_modifiers.get(str(tarea_id)) or {}
                cantidad = Decimal(str(modifier.get("cantidad", tarea.cantidad or 0)))
                precio = Decimal(str(modifier.get("precio", tarea.precio_ajustado or 0)))
                ajuste_pct = Decimal(str(modifier.get("ajuste_porciento", 0)))
                ajuste_val = Decimal(str(modifier.get("ajuste_valor", 0)))
                db.add(ItemOferta(
                    id_oferta=id, id_tarea_etapa=tarea_id,
                        id_tarea_etapa_origen=tarea_id,
                    codigo_extendido=tarea.codigo_extendido,
                    concepto=tarea.concepto_modificado,
                    unidad_medida=tarea.unidad_medida,
                    cantidad=cantidad, precio=precio,
                    ajuste_porciento=ajuste_pct, ajuste_valor=ajuste_val,
                ))
                importe_total += cantidad * precio
            update_data["importe"] = importe_total
        for key, value in update_data.items():
            setattr(oferta, key, value)
        await db.flush()
        nuevos_items = await item_oferta_repo.get_by_oferta(db, id)
        _auditar_documento(
            db, "OFERTA", id, "OFERTA_MODIFICADA", id_usuario or oferta.id_usuario,
            motivo_cambio or "Edición de oferta no aceptada", anteriores,
            {"campos": {k: getattr(oferta, k) for k in update_data.keys()},
             "items": [x.model_dump() for x in nuevos_items]},
        )
        await db.commit()
        await db.refresh(oferta)
        return OfertaRead(**oferta.model_dump())


    @staticmethod
    async def delete(
        db: AsyncSession, id: int, id_usuario: Optional[int] = None,
    ) -> bool:
        oferta = (await db.exec(
            select(Oferta).where(Oferta.id_oferta == id).with_for_update()
        )).first()
        if not oferta:
            return False
        if oferta.estado in {"CONFIRMADA", "FACTURADA", "RECHAZADA"}:
            raise BusinessLogicError(
                "Una oferta confirmada, facturada o rechazada no se puede cancelar desde esta operación."
            )
        documentos = (await db.exec(
            select(func.count()).select_from(FacturaServicio)
            .where(FacturaServicio.id_oferta == id)
        )).one()
        if documentos:
            raise BusinessLogicError("La oferta tiene documentos de facturación vinculados.")
        anterior = {"estado": oferta.estado}
        oferta.estado = "CANCELADA"
        _auditar_documento(
            db, "OFERTA", id, "OFERTA_CANCELADA", id_usuario or oferta.id_usuario,
            "Cancelación de oferta", anterior, {"estado": oferta.estado},
        )
        await db.commit()
        return True



    @staticmethod
    async def rechazar(
        db: AsyncSession, id: int, motivo: str, id_usuario: Optional[int] = None,
    ) -> OfertaRead:
        motivo = (motivo or "").strip()
        if not motivo:
            raise BusinessLogicError("Debe indicar el motivo del rechazo.")
        oferta = (await db.exec(
            select(Oferta).where(Oferta.id_oferta == id).with_for_update()
        )).first()
        if not oferta:
            return None
        if oferta.estado not in {"BORRADOR", "PENDIENTE"}:
            raise BusinessLogicError("Solo se puede rechazar una oferta en borrador o pendiente.")
        anterior = {"estado": oferta.estado}
        oferta.estado = "RECHAZADA"
        _auditar_documento(
            db, "OFERTA", id, "OFERTA_RECHAZADA", id_usuario or oferta.id_usuario,
            motivo, anterior, {"estado": oferta.estado},
        )
        await db.commit()
        await db.refresh(oferta)
        return OfertaRead(**oferta.model_dump())

    @staticmethod
    async def crear_nueva_version(
        db: AsyncSession, id: int, data: OfertaUpdate,
        id_usuario: Optional[int] = None,
    ) -> OfertaRead:
        motivo = (data.motivo or "").strip()
        if not motivo:
            raise BusinessLogicError("Debe indicar el motivo de la nueva versión.")
        try:
            oferta = (await db.exec(
                select(Oferta).where(Oferta.id_oferta == id).with_for_update()
            )).first()
            if not oferta:
                return None
            if oferta.estado != "ACEPTADA":
                raise BusinessLogicError("Solo se puede versionar una oferta aceptada.")
            emitidos = (await db.exec(
                select(func.count()).select_from(FacturaServicio)
                .where(FacturaServicio.id_oferta == id)
            )).one()
            if emitidos:
                raise BusinessLogicError(
                    "La oferta ya generó su documento de facturación; no admite nuevas versiones."
                )
            version_actual = (await db.exec(
                select(OfertaVersion).where(OfertaVersion.id_oferta == id)
                .order_by(OfertaVersion.numero_version.desc()).limit(1)
            )).first()
            if not version_actual:
                items_actuales = await item_oferta_repo.get_by_oferta(db, id)
                version_actual = await _crear_version_oferta(
                    db, oferta, items_actuales, motivo="Snapshot previo a nueva versión",
                    id_usuario=id_usuario,
                )
            anteriores = {
                "estado": oferta.estado,
                "version_aceptada": version_actual.numero_version,
                "snapshot": version_actual.snapshot,
            }
            cambios = data.model_dump(exclude_unset=True)
            cambios.pop("motivo", None)
            tareas_seleccionadas = cambios.pop("tareas_seleccionadas", None)
            modificadores = cambios.pop("tarea_modifiers", None) or {}
            cambios.pop("ajuste_porciento", None)
            cambios.pop("ajuste_valor", None)
            if cambios.get("id_certificacion"):
                certificacion = await db.get(Certificacion, cambios["id_certificacion"])
                etapa_destino = cambios.get("id_etapa", oferta.id_etapa)
                if not certificacion or certificacion.facturado:
                    raise BusinessLogicError("La certificación seleccionada no está disponible.")
                if etapa_destino and certificacion.id_etapa != etapa_destino:
                    raise BusinessLogicError("La certificación no pertenece a la etapa indicada.")
            if "estado" in cambios:
                raise BusinessLogicError("El estado de la nueva versión se controla mediante aprobación.")
            if tareas_seleccionadas is not None:
                existentes = await item_oferta_repo.get_by_oferta(db, id)
                for item in existentes:
                    await db.delete(item)
                await db.flush()
                importe_total = Decimal("0.00")
                for tarea_id in tareas_seleccionadas:
                    tarea = await tarea_etapa_repo.get(db, tarea_id)
                    if not tarea:
                        raise BusinessLogicError(f"La tarea {tarea_id} no existe.")
                    modifier = modificadores.get(str(tarea_id)) or {}
                    cantidad = Decimal(str(modifier.get("cantidad", tarea.cantidad or 0)))
                    precio = Decimal(str(modifier.get("precio", tarea.precio_ajustado or 0)))
                    ajuste_pct = Decimal(str(modifier.get("ajuste_porciento", 0)))
                    ajuste_val = Decimal(str(modifier.get("ajuste_valor", 0)))
                    db.add(ItemOferta(
                        id_oferta=id, id_tarea_etapa=tarea_id,
                        id_tarea_etapa_origen=tarea_id,
                        codigo_extendido=tarea.codigo_extendido,
                        concepto=tarea.concepto_modificado,
                        unidad_medida=tarea.unidad_medida,
                        cantidad=cantidad, precio=precio,
                        ajuste_porciento=ajuste_pct, ajuste_valor=ajuste_val,
                    ))
                    importe_total += cantidad * precio
                cambios["importe"] = importe_total
            for key, value in cambios.items():
                setattr(oferta, key, value)
            oferta.estado = "PENDIENTE"
            await db.flush()
            nuevos_items = await item_oferta_repo.get_by_oferta(db, id)
            _auditar_documento(
                db, "OFERTA", id, "NUEVA_VERSION_PROPUESTA",
                id_usuario or oferta.id_usuario, motivo, anteriores,
                {"estado": oferta.estado,
                 "campos": {k: getattr(oferta, k) for k in cambios.keys()},
                 "items": [item.model_dump() for item in nuevos_items]},
            )
            await db.commit()
            await db.refresh(oferta)
            return OfertaRead(**oferta.model_dump())
        except Exception:
            await db.rollback()
            raise

    @staticmethod
    async def aceptar(db: AsyncSession, id: int, id_usuario: Optional[int] = None,
                      motivo: Optional[str] = None) -> OfertaRead:
        oferta = (await db.exec(
            select(Oferta).where(Oferta.id_oferta == id).with_for_update()
        )).first()
        if not oferta:
            return None
        if oferta.estado not in {"BORRADOR", "PENDIENTE"}:
            raise BusinessLogicError(
                f"Solo se puede aceptar una oferta en borrador o pendiente; estado actual: {oferta.estado}"
            )
        items = await item_oferta_repo.get_by_oferta(db, id)
        anteriores = {"estado": oferta.estado}
        oferta.estado = "ACEPTADA"
        version = await _crear_version_oferta(
            db, oferta, items, motivo=motivo or "Aceptación de la oferta",
            id_usuario=id_usuario,
        )
        _auditar_documento(
            db, "OFERTA", id, "OFERTA_ACEPTADA", id_usuario or oferta.id_usuario,
            motivo or "Aceptación de la oferta", anteriores,
            {"estado": oferta.estado, "id_oferta_version": version.id_oferta_version,
             "numero_version": version.numero_version},
        )
        await db.commit()
        await db.refresh(oferta)
        return OfertaRead(**oferta.model_dump())

    @staticmethod
    async def confirmar(
        db: AsyncSession,
        id: int,
        denominacion: Optional[str] = None,
        tipo: str = "FACTURA",
        id_usuario: Optional[int] = None,
    ) -> FacturaServicioRead:
        tipo = (tipo or "FACTURA").upper()
        if tipo not in {"FACTURA", "PREFACTURA"}:
            raise BusinessLogicError("El tipo debe ser FACTURA o PREFACTURA.")
        try:
            oferta = (await db.exec(
                select(Oferta).where(Oferta.id_oferta == id).with_for_update()
            )).first()
            if not oferta:
                return None
            if oferta.estado != "ACEPTADA":
                raise BusinessLogicError("Solo se puede emitir desde una oferta aceptada.")
            existente = (await db.exec(
                select(FacturaServicio).where(FacturaServicio.id_oferta == id)
            )).first()
            if existente:
                raise BusinessLogicError(
                    f"La oferta ya generó el documento {existente.codigo_factura or existente.id_factura_servicio}; no se permiten emisiones parciales ni duplicadas."
                )
            version = (await db.exec(
                select(OfertaVersion).where(OfertaVersion.id_oferta == id)
                .order_by(OfertaVersion.numero_version.desc()).limit(1)
            )).first()
            if not version:
                items_actuales = await item_oferta_repo.get_by_oferta(db, id)
                version = await _crear_version_oferta(
                    db, oferta, items_actuales,
                    motivo="Snapshot de compatibilidad al emitir oferta aceptada",
                    id_usuario=oferta.id_usuario,
                )
            items_version = (await db.exec(
                select(ItemOfertaVersion)
                .where(ItemOfertaVersion.id_oferta_version == version.id_oferta_version)
                .order_by(ItemOfertaVersion.numero_partida)
            )).all()
            if not items_version and not oferta.id_certificacion:
                raise BusinessLogicError("La oferta aceptada no tiene partidas congeladas.")
            etapa_id = oferta.id_etapa
            if not etapa_id and oferta.id_certificacion:
                certificacion_origen = await db.get(Certificacion, oferta.id_certificacion)
                etapa_id = certificacion_origen.id_etapa if certificacion_origen else None
            if not etapa_id:
                raise BusinessLogicError("La oferta debe estar asociada a una etapa para emitir su documento.")
            etapa = (await db.exec(
                select(Etapa).where(Etapa.id_etapa == etapa_id).with_for_update()
            )).first()
            if not etapa:
                raise BusinessLogicError("No existe la etapa asociada a la oferta.")
            if tipo == "FACTURA" and not etapa.trabajo_concluido:
                raise BusinessLogicError(
                    "Solo se puede emitir factura definitiva cuando el trabajo de la etapa haya sido declarado concluido."
                )
            if tipo == "PREFACTURA" and etapa.trabajo_concluido:
                raise BusinessLogicError(
                    "El trabajo ya está concluido; corresponde emitir factura definitiva, no prefactura."
                )
            if oferta.importe > etapa.valor:
                raise BusinessLogicError("El importe de la oferta supera el valor de la etapa.")
            total_documentado = await factura_servicio_repo.get_total_importe_by_etapa(
                db, etapa.id_etapa
            )
            if total_documentado + oferta.importe > etapa.valor:
                raise BusinessLogicError(
                    "La emisión superaría el valor disponible de la etapa considerando los documentos ya emitidos."
                )
            proyecto = await db.get(ProyectoServicio, etapa.id_proyecto_servicio)
            cliente = await db.get(Cliente, proyecto.id_cliente) if proyecto and proyecto.id_cliente else None
            plazo_pago_dias = cliente.plazo_pago_dias if cliente else None
            fecha_emision = oferta.fecha or date.today()
            fecha_vencimiento = (
                fecha_emision + timedelta(days=plazo_pago_dias)
                if plazo_pago_dias is not None else None
            )
            factura = FacturaServicio(
                id_etapa=etapa_id,
                id_certificacion=oferta.id_certificacion,
                id_oferta=oferta.id_oferta,
                id_oferta_version=version.id_oferta_version,
                alcance=oferta.alcance,
                id_moneda=oferta.id_moneda,
                fecha=fecha_emision,
                fecha_vencimiento=fecha_vencimiento,
                plazo_pago_dias=plazo_pago_dias,
                descripcion=oferta.descripcion,
                importe=oferta.importe,
                pagado=Decimal("0.00"),
                observaciones=oferta.observaciones,
                cuenta_factura=oferta.cuenta_factura,
                id_usuario=id_usuario or oferta.id_usuario,
                estado="EMITIDA",
                tipo=tipo,
            )
            db.add(factura)
            await db.flush()
            factura.codigo_factura = generar_codigo(
                denominacion or "", datetime.now().year, factura.id_factura_servicio
            )
            for item in items_version:
                tarea_origen = (
                    await tarea_etapa_repo.get(db, item.id_tarea_etapa_origen)
                    if item.id_tarea_etapa_origen is not None else None
                )
                db.add(ItemFacturaServicio(
                    id_factura_servicio=factura.id_factura_servicio,
                    id_tarea_etapa=item.id_tarea_etapa_origen if tarea_origen else None,
                    id_tarea_etapa_origen=item.id_tarea_etapa_origen,
                    codigo_extendido=item.codigo_extendido,
                    concepto=item.concepto,
                    unidad_medida=item.unidad_medida,
                    cantidad=item.cantidad,
                    precio=item.precio,
                    ajuste_porciento=item.ajuste_porciento,
                    ajuste_valor=item.ajuste_valor,
                ))
            from src.services.pago_service import PagoService
            await PagoService._ensure_cobro(
                db, "FACTURA_SERVICIO", factura.id_factura_servicio
            )
            if tipo == "FACTURA":
                for item in items_version:
                    tarea = (
                        await tarea_etapa_repo.get(db, item.id_tarea_etapa_origen)
                        if item.id_tarea_etapa_origen is not None else None
                    )
                    if tarea:
                        tarea.facturada = True
                if oferta.id_certificacion:
                    cert = await db.get(Certificacion, oferta.id_certificacion)
                    if cert:
                        cert.facturado = True
            items_emitidos = await item_factura_servicio_repo.get_by_factura(
                db, factura.id_factura_servicio
            )
            _auditar_documento(
                db, "OFERTA", id, "DOCUMENTO_EMITIDO", id_usuario or oferta.id_usuario,
                "Emisión completa desde oferta aceptada", {"estado": oferta.estado},
                {"documento": factura.model_dump(),
                 "items": [item.model_dump() for item in items_emitidos],
                 "id_oferta_version": version.id_oferta_version},
            )
            await crear_version_factura(
                db, "FACTURA_SERVICIO", factura.id_factura_servicio,
                await _snapshot_factura_servicio(db, factura),
                "EMISION_DESDE_OFERTA",
                "Emisión completa desde oferta aceptada",
                id_usuario or oferta.id_usuario,
            )
            await db.commit()
            await db.refresh(factura)
            return FacturaServicioRead(**factura.model_dump())
        except Exception:
            await db.rollback()
            raise

