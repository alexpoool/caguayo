from datetime import datetime, date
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
from src.models.cliente import Cliente
from src.models.contrato import Contrato, Suplemento
from src.models.cliente_natural import ClienteNatural
from src.models.cliente_tcp import ClienteTCP
from src.models.servicio import (
    ProyectoServicio,
    TareaEtapa,
    PersonaEtapa,
    Certificacion,
    FacturaServicio,
    Oferta,
    PersonaLiquidacion,
    ItemFacturaServicio,
    ItemOferta,
    PagoFacturaServicio,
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
    PagoFacturaServicioCreate,
    PagoFacturaServicioRead,
    PersonaLiquidacionCreate,
    PersonaLiquidacionCreateInput,
    PersonaLiquidacionRead,
    PersonaLiquidacionUpdate,
    PersonaLiquidacionUpdateInput,
    PersonaLiquidacionConfirmar,
    FacturaPagoValidacion,
    PersonaLiquidacionValidacion,
    PagoDetalleRead,
    CertificacionCreate,
    CertificacionRead,
    CertificacionUpdate,
    ItemFacturaServicioCreate,
    ItemFacturaServicioRead,
    FacturaServicioWithItems,
    OfertaCreate,
    OfertaRead,
    OfertaUpdate,
    ItemOfertaCreate,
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
    pago_factura_servicio_repo,
    persona_liquidacion_repo,
    item_factura_servicio_repo,
    oferta_repo,
    item_oferta_repo,
)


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
        en_ofertas = (
            await db.exec(
                select(func.count())
                .select_from(ItemOferta)
                .where(ItemOferta.id_tarea_etapa == id)
            )
        ).one() or 0
        if en_facturas or en_ofertas:
            raise BusinessLogicError(
                "No se puede eliminar: la tarea está incluida en "
                f"{en_facturas} factura(s) y {en_ofertas} oferta(s) del proyecto."
            )
        if tarea.facturada:
            raise BusinessLogicError(
                "No se puede eliminar: la tarea está marcada como facturada. "
                "Cancele la factura de servicio que la incluye."
            )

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
    async def create(
        db: AsyncSession, data: FacturaServicioCreate, denominacion: Optional[str] = None
    ) -> FacturaServicioRead:
        etapa = None
        if data.id_etapa:
            etapa = await etapa_repo.get(db, data.id_etapa)
            if etapa and etapa.tipo_etapa == "CERTIFICACIONES":
                stmt = select(Certificacion).where(
                    Certificacion.id_etapa == etapa.id_etapa
                )
                result = await db.exec(stmt)
                existing_certs = result.all()
                if not existing_certs:
                    raise Exception(
                        "No hay certificaciones registradas para esta etapa"
                    )
                if not data.id_certificacion:
                    raise Exception(
                        "Para facturas de etapas de certificaciones debe seleccionar una certificación"
                    )
            elif etapa:
                tareas = await tarea_etapa_repo.get_by_etapa(db, etapa.id_etapa)
                if not tareas:
                    raise Exception("No hay tareas registradas para esta etapa")

        if data.id_certificacion:
            stmt = select(Certificacion).where(
                Certificacion.id_certificacion == data.id_certificacion
            )
            result = await db.exec(stmt)
            certificacion = result.first()

            if not certificacion:
                raise Exception("La certificación seleccionada no existe")

            if certificacion.facturado:
                raise Exception("La certificación ya está facturada")

        # Verificar si ya existe una factura para esta etapa que esté completamente pagada
        if data.id_etapa:
            existing = await factura_servicio_repo.get_by_etapa_with_pagos(db, data.id_etapa)
            if existing:
                pagado = sum((p.monto or Decimal("0")) for p in existing.pagos)
                importe = existing.importe or Decimal("0")
                if importe > 0 and pagado >= importe:
                    raise Exception(
                        f"La factura {existing.codigo_factura} de esta etapa ya está completamente pagada "
                        f"(pagado: {pagado}, importe: {importe}). No se puede crear otra factura."
                    )

        data.codigo_factura = None
        if data.estado is None:
            data.estado = "APROBADA"
        es_prefactura = data.estado == "PENDIENTE"
        if data.tipo is None:
            data.tipo = "PREFACTURA" if es_prefactura else "FACTURA"
        tareas_seleccionadas = data.tareas_seleccionadas or []
        data.tareas_seleccionadas = None
        tarea_modifiers = data.tarea_modifiers or {}
        data.tarea_modifiers = None
        certificacion_ajuste_porciento = data.ajuste_porciento
        data.ajuste_porciento = None
        certificacion_ajuste_valor = data.ajuste_valor
        data.ajuste_valor = None

        if data.id_certificacion:
            data.importe = certificacion.a_cobrar
        else:
            importe_total = Decimal("0")
            if tareas_seleccionadas:
                for tarea_id in tareas_seleccionadas:
                    tarea = await tarea_etapa_repo.get(db, tarea_id)
                    if tarea:
                        modifier = tarea_modifiers.get(str(tarea_id))
                        if modifier:
                            cant = Decimal(str(modifier.get("cantidad", 0)))
                            prec = Decimal(str(modifier.get("precio", 0)))
                        else:
                            cant = tarea.cantidad or Decimal("0")
                            prec = tarea.precio_ajustado or Decimal("0")
                        importe_total += cant * prec
            data.importe = importe_total

        if etapa and data.importe > etapa.valor:
            raise BusinessLogicError(
                f"El importe de la factura ({data.importe:.2f}) no puede ser mayor al valor de la etapa ({etapa.valor:.2f})"
            )

        if etapa and not data.id_certificacion:
            total_existente = await factura_servicio_repo.get_total_importe_by_etapa(
                db, etapa.id_etapa
            )
            if total_existente + data.importe > etapa.valor:
                raise BusinessLogicError(
                    f"El total facturado en la etapa ({total_existente + data.importe:.2f}) "
                    f"excedería el valor de la etapa ({etapa.valor:.2f}). "
                    f"Ya existen facturas por {total_existente:.2f}."
                )

        data.pagado = Decimal("0")

        f = await factura_servicio_repo.create(db, obj_in=data)
        await db.flush()
        f.codigo_factura = generar_codigo(denominacion or "", datetime.now().year, f.id_factura_servicio)
        db.add(f)
        await db.commit()

        f = await factura_servicio_repo.get(db, f.id_factura_servicio)

        if data.id_certificacion and (
            certificacion_ajuste_porciento is not None
            or certificacion_ajuste_valor is not None
        ):
            stmt = select(Certificacion).where(
                Certificacion.id_certificacion == data.id_certificacion
            )
            result = await db.exec(stmt)
            cert = result.first()
            if cert:
                if certificacion_ajuste_porciento is not None:
                    cert.ajuste_porciento = certificacion_ajuste_porciento
                if certificacion_ajuste_valor is not None:
                    cert.ajuste_valor = certificacion_ajuste_valor
                await db.commit()
                await db.refresh(cert)

        if tareas_seleccionadas:
            for tarea_id in tareas_seleccionadas:
                tarea = await tarea_etapa_repo.get(db, tarea_id)
                if tarea:
                    modifier = tarea_modifiers.get(str(tarea_id))
                    if modifier:
                        cant = Decimal(str(modifier.get("cantidad", 0)))
                        prec = Decimal(str(modifier.get("precio", 0)))
                        ajuste_pct = Decimal(str(modifier.get("ajuste_porciento", 0)))
                        ajuste_val = Decimal(str(modifier.get("ajuste_valor", 0)))
                    else:
                        cant = tarea.cantidad or Decimal("0")
                        prec = tarea.precio_ajustado or Decimal("0")
                        ajuste_pct = Decimal("0.00")
                        ajuste_val = Decimal("0.00")
                    item_data = ItemFacturaServicioCreate(
                        id_factura_servicio=f.id_factura_servicio,
                        id_tarea_etapa=tarea_id,
                        codigo_extendido=tarea.codigo_extendido,
                        concepto=tarea.concepto_modificado,
                        unidad_medida=tarea.unidad_medida,
                        cantidad=cant,
                        precio=prec,
                        ajuste_porciento=ajuste_pct,
                        ajuste_valor=ajuste_val,
                    )
                    await item_factura_servicio_repo.create(db, obj_in=item_data)

                    if not es_prefactura:
                        tarea.facturada = True

            await db.commit()

        return FacturaServicioRead(**f.model_dump())

    @staticmethod
    async def get_all(
        db: AsyncSession, skip: int = 0, limit: int = 100
    ) -> List[FacturaServicioRead]:
        items = await factura_servicio_repo.get_all_with_details(db, skip, limit)
        return [FacturaServicioRead(**i.model_dump()) for i in items]

    @staticmethod
    async def get(db: AsyncSession, id: int) -> FacturaServicioRead:
        f = await factura_servicio_repo.get(db, id)
        return FacturaServicioRead(**f.model_dump()) if f else None

    @staticmethod
    async def get_by_etapa(
        db: AsyncSession, id_etapa: int
    ) -> List[FacturaServicioRead]:
        items = await factura_servicio_repo.get_by_etapa(db, id_etapa)
        return [FacturaServicioRead(**i.model_dump()) for i in items]

    @staticmethod
    async def update(
        db: AsyncSession, id: int, data: FacturaServicioUpdate
    ) -> FacturaServicioRead:
        f = await factura_servicio_repo.get(db, id)
        if not f:
            return None

        tareas_seleccionadas = data.tareas_seleccionadas
        delattr(data, "tareas_seleccionadas")
        tarea_modifiers = data.tarea_modifiers or {}
        delattr(data, "tarea_modifiers")
        update_ajuste_porciento = data.ajuste_porciento
        delattr(data, "ajuste_porciento")
        update_ajuste_valor = data.ajuste_valor
        delattr(data, "ajuste_valor")

        if tareas_seleccionadas is not None:
            existing_items = await item_factura_servicio_repo.get_by_factura(db, id)
            for item in existing_items:
                tarea = await tarea_etapa_repo.get(db, item.id_tarea_etapa)
                if tarea:
                    tarea.facturada = False
                    await db.commit()
                    await db.refresh(tarea)
                await db.delete(item)
            await db.commit()

            importe_total = Decimal("0")
            for tarea_id in tareas_seleccionadas:
                tarea = await tarea_etapa_repo.get(db, tarea_id)
                if tarea:
                    modifier = tarea_modifiers.get(str(tarea_id))
                    if modifier:
                        cant = Decimal(str(modifier.get("cantidad", 0)))
                        prec = Decimal(str(modifier.get("precio", 0)))
                        ajuste_pct = Decimal(str(modifier.get("ajuste_porciento", 0)))
                        ajuste_val = Decimal(str(modifier.get("ajuste_valor", 0)))
                    else:
                        cant = tarea.cantidad or Decimal("0")
                        prec = tarea.precio_ajustado or Decimal("0")
                        ajuste_pct = Decimal("0.00")
                        ajuste_val = Decimal("0.00")
                    item_data = ItemFacturaServicioCreate(
                        id_factura_servicio=id,
                        id_tarea_etapa=tarea_id,
                        codigo_extendido=tarea.codigo_extendido,
                        concepto=tarea.concepto_modificado,
                        unidad_medida=tarea.unidad_medida,
                        cantidad=cant,
                        precio=prec,
                        ajuste_porciento=ajuste_pct,
                        ajuste_valor=ajuste_val,
                    )
                    await item_factura_servicio_repo.create(db, obj_in=item_data)

                    estado_efectivo = getattr(data, "estado", None) or f.estado or "APROBADA"
                    if estado_efectivo != "PENDIENTE":
                        tarea.facturada = True
                    await db.commit()
                    await db.refresh(tarea)

                    importe_total += cant * prec

            data.importe = importe_total

            if f.id_etapa:
                etapa = await etapa_repo.get(db, f.id_etapa)
                if etapa and data.importe > etapa.valor:
                    raise BusinessLogicError(
                        f"El importe de la factura ({data.importe:.2f}) no puede ser mayor al valor de la etapa ({etapa.valor:.2f})"
                    )
                if etapa and not f.id_certificacion:
                    total_existente = await factura_servicio_repo.get_total_importe_by_etapa(
                        db, f.id_etapa, exclude_id=id
                    )
                    if total_existente + data.importe > etapa.valor:
                        raise BusinessLogicError(
                            f"El total facturado en la etapa ({total_existente + data.importe:.2f}) "
                            f"excedería el valor de la etapa ({etapa.valor:.2f}). "
                            f"Ya existen facturas por {total_existente:.2f}."
                        )

        if f.id_certificacion and (
            update_ajuste_porciento is not None or update_ajuste_valor is not None
        ):
            stmt = select(Certificacion).where(
                Certificacion.id_certificacion == f.id_certificacion
            )
            result = await db.exec(stmt)
            cert = result.first()
            if cert:
                if update_ajuste_porciento is not None:
                    cert.ajuste_porciento = update_ajuste_porciento
                if update_ajuste_valor is not None:
                    cert.ajuste_valor = update_ajuste_valor
                await db.commit()
                await db.refresh(cert)

        await db.refresh(f)
        updated = await factura_servicio_repo.update(db, db_obj=f, obj_in=data)
        return FacturaServicioRead(**updated.model_dump())

    @staticmethod
    async def delete(db: AsyncSession, id: int) -> bool:
        """Anular una factura de servicio (borrado lógico).

        La factura queda en estado CANCELADA conservando items y pagos.
        Las tareas dejan de estar marcadas como facturadas para poder volver
        a facturarse. Prefacturas sin pagos sí se borran físicamente.
        """
        factura = await factura_servicio_repo.get(db, id)
        if not factura:
            return False

        pagos = (
            await db.exec(
                select(func.count())
                .select_from(PagoFacturaServicio)
                .where(PagoFacturaServicio.id_factura_servicio == id)
            )
        ).one() or 0

        async def _desmarcar_tareas():
            items = await item_factura_servicio_repo.get_by_factura(db, id)
            for item in items:
                other_refs = await item_factura_servicio_repo.count_other_references_by_tarea(
                    db, item.id_tarea_etapa, exclude_factura_id=id
                )
                if other_refs == 0:
                    tarea = await tarea_etapa_repo.get(db, item.id_tarea_etapa)
                    if tarea:
                        tarea.facturada = False
                        await db.commit()
                        await db.refresh(tarea)

        if pagos or factura.estado == "CANCELADA":
            # Con pagos no se borra físicamente: se anula y queda el historial.
            factura.estado = "CANCELADA"
            await _desmarcar_tareas()
            await db.commit()
            return True

        existing_items = await item_factura_servicio_repo.get_by_factura(db, id)
        for item in existing_items:
            other_refs = await item_factura_servicio_repo.count_other_references_by_tarea(
                db, item.id_tarea_etapa, exclude_factura_id=id
            )
            if other_refs == 0:
                tarea = await tarea_etapa_repo.get(db, item.id_tarea_etapa)
                if tarea:
                    tarea.facturada = False
                    await db.commit()
                    await db.refresh(tarea)
            await db.delete(item)
        await db.commit()

        obj = await factura_servicio_repo.remove(db, id=id)
        return obj is not None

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
    async def aprobar_prefactura(db: AsyncSession, id: int) -> FacturaServicioRead:
        f = await factura_servicio_repo.get(db, id)
        if not f:
            return None
        if f.estado == "APROBADA":
            raise Exception("La factura ya está aprobada")

        if f.id_certificacion:
            stmt = select(Certificacion).where(
                Certificacion.id_certificacion == f.id_certificacion
            )
            result = await db.exec(stmt)
            cert = result.first()
            if cert and cert.facturado:
                raise Exception("La certificación ya está facturada")

        if f.id_etapa:
            etapa = await etapa_repo.get(db, f.id_etapa)
            if etapa and f.importe > etapa.valor:
                raise Exception(
                    f"El importe de la factura ({f.importe:.2f}) no puede ser mayor al valor de la etapa ({etapa.valor:.2f})"
                )

        f.estado = "APROBADA"
        f.tipo = "FACTURA"
        await db.commit()
        await db.refresh(f)

        items = await item_factura_servicio_repo.get_by_factura(db, id)
        for item in items:
            tarea = await tarea_etapa_repo.get(db, item.id_tarea_etapa)
            if tarea:
                tarea.facturada = True
                await db.commit()
                await db.refresh(tarea)

        return FacturaServicioRead(**f.model_dump())

    @staticmethod
    async def validar_pago_etapa(
        db: AsyncSession, id_etapa: int
    ) -> FacturaPagoValidacion:
        factura = await factura_servicio_repo.get_by_etapa_with_pagos(db, id_etapa)

        if not factura:
            return FacturaPagoValidacion(
                id_factura_servicio=None,
                codigo_factura=None,
                importe=Decimal("0.00"),
                pagado=Decimal("0.00"),
                saldo=Decimal("0.00"),
                esta_pagada=False,
                pagos=[],
            )

        pagado = sum((pago.monto or Decimal("0")) for pago in factura.pagos)
        importe = factura.importe or Decimal("0")
        saldo = importe - pagado

        pagos_detalle = [
            PagoDetalleRead(
                id_pago_factura_servicio=p.id_pago_factura_servicio,
                monto=p.monto or Decimal("0"),
                id_moneda=p.id_moneda,
                fecha=p.fecha,
                doc_traza=p.doc_traza,
                codigo_factura=p.factura.codigo_factura if p.factura else None,
            )
            for p in factura.pagos
        ]

        return FacturaPagoValidacion(
            id_factura_servicio=factura.id_factura_servicio,
            codigo_factura=factura.codigo_factura,
            importe=importe,
            pagado=pagado,
            saldo=saldo,
            esta_pagada=saldo <= 0,
            pagos=pagos_detalle,
        )


class PagoFacturaServicioService:
    @staticmethod
    async def create(
        db: AsyncSession, data: PagoFacturaServicioCreate
    ) -> PagoFacturaServicioRead:
        # Verificar si la factura ya está completamente pagada
        if data.id_factura_servicio:
            factura_check = await factura_servicio_repo.get(db, data.id_factura_servicio)
            if factura_check:
                pagado_actual = factura_check.pagado or Decimal("0")
                importe = factura_check.importe or Decimal("0")
                if importe > 0 and pagado_actual >= importe:
                    raise ValueError(
                        f"La factura {factura_check.codigo_factura} ya está completamente pagada "
                        f"(pagado: {pagado_actual}, importe: {importe}). No se puede registrar otro pago."
                    )

        data.monto_disponible = data.monto
        p = await pago_factura_servicio_repo.create(db, obj_in=data)

        if data.id_factura_servicio:
            await factura_servicio_repo.actualizar_pagado(
                db, data.id_factura_servicio, data.monto or Decimal("0")
            )

            factura = await factura_servicio_repo.get(db, data.id_factura_servicio)
            if (
                factura
                and factura.id_certificacion
                and factura.pagado >= factura.importe
            ):
                from src.models.servicio import Certificacion

                stmt = select(Certificacion).where(
                    Certificacion.id_certificacion == factura.id_certificacion
                )
                result = await db.exec(stmt)
                certificacion = result.first()
                if certificacion:
                    certificacion.facturado = True
                    await db.commit()

        await db.commit()
        return PagoFacturaServicioRead(**p.model_dump())

    @staticmethod
    async def get_by_factura(
        db: AsyncSession, id_factura: int
    ) -> List[PagoFacturaServicioRead]:
        items = await pago_factura_servicio_repo.get_by_factura(db, id_factura)
        return [PagoFacturaServicioRead(**i.model_dump()) for i in items]

    @staticmethod
    async def delete(db: AsyncSession, id: int) -> bool:
        pago = await pago_factura_servicio_repo.get(db, id)
        if not pago:
            return False

        # Si el pago ya generó liquidaciones de persona, las eliminamos en
        # cascada (recalculando por_cobrar y el monto disponible del pago).
        # Una liquidación confirmada bloquea el borrado con mensaje claro.
        liquidaciones = (
            await db.exec(
                select(PersonaLiquidacion).where(PersonaLiquidacion.id_pago == id)
            )
        ).all()
        for liq in liquidaciones:
            if liq.confirmado:
                raise BusinessLogicError(
                    "No se puede eliminar: el pago tiene "
                    f"{len(liquidaciones)} liquidación(es) de persona confirmada(s)."
                )
        for liq in liquidaciones:
            await PersonaLiquidacionService.delete(db, liq.id_liquidacion)
        await db.flush()

        if pago.id_factura_servicio:
            await factura_servicio_repo.actualizar_pagado(
                db, pago.id_factura_servicio, -(pago.monto or Decimal("0"))
            )

        obj = await pago_factura_servicio_repo.remove(db, id=id)
        await db.commit()
        return obj is not None


class PersonaLiquidacionService:
    @staticmethod
    async def _resolver_factura_pago(
        db: AsyncSession, id_pago: Optional[int], factura_manual: Optional[str]
    ) -> Optional[str]:
        if not id_pago:
            return factura_manual
        result = await db.exec(
            select(FacturaServicio.codigo_factura)
            .join(
                PagoFacturaServicio,
                PagoFacturaServicio.id_factura_servicio == FacturaServicio.id_factura_servicio,
            )
            .where(PagoFacturaServicio.id_pago_factura_servicio == id_pago)
        )
        codigo = result.first()
        return codigo or factura_manual

    @staticmethod
    async def create(
        db: AsyncSession, data: PersonaLiquidacionCreateInput, denominacion: Optional[str] = None
    ) -> PersonaLiquidacionRead:
        validacion = await PersonaLiquidacionService.validar_liquidar(
            db, data.id_etapa, data.id_persona
        )

        if not validacion.puede_liquidar:
            raise ValueError(
                validacion.mensaje or "No se puede liquidar: no hay pagos registrados"
            )

        from decimal import Decimal

        importe = Decimal("0")

        if data.importe is not None:
            importe = Decimal(str(data.importe))
        elif data.id_pago:
            pago = await pago_factura_servicio_repo.get(db, data.id_pago)
            if pago and pago.monto_disponible:
                importe = Decimal(str(pago.monto_disponible))
            elif pago and pago.monto:
                importe = Decimal(str(pago.monto))
        else:
            statement = select(PersonaEtapa).where(
                PersonaEtapa.id_etapa == data.id_etapa,
                PersonaEtapa.id_persona == data.id_persona,
            )
            result = await db.exec(statement)
            persona_etapa = result.first()
            if persona_etapa and persona_etapa.cobro:
                importe = Decimal(str(persona_etapa.cobro))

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
            id_pago=data.id_pago,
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
            factura=await PersonaLiquidacionService._resolver_factura_pago(
                db, data.id_pago, data.factura
            ),
            observacion=data.observacion,
        )

        anio = fecha_emision.year
        secuencia = await persona_liquidacion_repo.siguiente_secuencia(db, anio)
        liquidacion_data.numero = generar_numero_liquidacion_persona(
            denominacion, anio, secuencia
        )

        liquidacion = await persona_liquidacion_repo.create(db, obj_in=liquidacion_data)

        if data.id_pago and importe > 0:
            pago = await pago_factura_servicio_repo.get(db, data.id_pago)
            if pago:
                disponible = pago.monto_disponible or Decimal("0")
                if importe > disponible:
                    raise BusinessLogicError(
                        f"El importe de la liquidación ({importe:.2f}) excede el monto disponible del pago ({disponible:.2f})"
                    )
                pago.monto_disponible = disponible - importe
                db.add(pago)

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
        old_id_pago = liq.id_pago

        importe = (
            Decimal(str(data.importe))
            if data.importe is not None
            else (liq.importe or Decimal("0"))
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

        id_pago_actualizado = (
            data.id_pago
            if "id_pago" in data.model_fields_set
            else liq.id_pago
        )
        factura_input = (
            data.factura if "factura" in data.model_fields_set else liq.factura
        )
        factura_valor = await PersonaLiquidacionService._resolver_factura_pago(
            db, id_pago_actualizado, factura_input
        )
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
            id_pago=id_pago_actualizado,
            observacion=data.observacion,
        )

        updated = await persona_liquidacion_repo.update(
            db, db_obj=liq, obj_in=update_data
        )

        delta = importe - old_importe
        if delta != 0:
            if data.id_pago and data.id_pago == old_id_pago:
                pago_obj = await pago_factura_servicio_repo.get(db, data.id_pago)
                if pago_obj and pago_obj.monto_disponible is not None:
                    if delta > 0:
                        pago_obj.monto_disponible = max(
                            Decimal("0"), pago_obj.monto_disponible - delta
                        )
                    else:
                        pago_obj.monto_disponible = min(
                            pago_obj.monto or Decimal("0"),
                            pago_obj.monto_disponible + abs(delta),
                        )
                    db.add(pago_obj)

            if updated.confirmado:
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

        validacion = await PersonaLiquidacionService.validar_liquidar(
            db, liquidacion_obj.id_etapa, liquidacion_obj.id_persona,
            liquidacion_obj.id_moneda,
        )

        if not validacion.puede_liquidar:
            raise ValueError(
                validacion.mensaje or "No se puede confirmar: no hay pagos registrados"
            )

        importe = liquidacion_obj.importe or Decimal("0")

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

        validacion_factura = await FacturaServicioService.validar_pago_etapa(
            db, id_etapa
        )

        mensaje = None
        puede_liquidar = True

        # La liquidación puede realizarse aunque la etapa no tenga factura
        # ni pagos asociados. Solo se bloquea si el realizador ya no tiene
        # importe pendiente por cobrar.
        from src.models import PersonaEtapa
        stmt = select(PersonaEtapa).where(
            PersonaEtapa.id_etapa == id_etapa,
            PersonaEtapa.id_persona == id_persona
        )
        if id_moneda is not None:
            stmt = stmt.where(PersonaEtapa.id_moneda == id_moneda)
        result = await db.exec(stmt)
        pe = result.first()
        if pe and pe.por_cobrar is not None and pe.por_cobrar <= 0:
            puede_liquidar = False
            mensaje = "Este realizador ya tiene todo liquidado (por cobrar = 0)"

        return PersonaLiquidacionValidacion(
            puede_liquidar=puede_liquidar,
            id_etapa=id_etapa,
            id_persona=id_persona,
            factura=validacion_factura,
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

            if liquidacion.id_pago and liquidacion.importe:
                pago_obj = await pago_factura_servicio_repo.get(db, liquidacion.id_pago)
                if pago_obj and pago_obj.monto_disponible is not None:
                    pago_obj.monto_disponible = min(
                        pago_obj.monto or Decimal("0"),
                        pago_obj.monto_disponible
                        + (liquidacion.importe or Decimal("0")),
                    )
                    db.add(pago_obj)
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
    async def get_pagos_disponibles_etapa(
        db: AsyncSession, id_etapa: int
    ) -> List[PagoDetalleRead]:
        pagos = await pago_factura_servicio_repo.get_by_etapa(db, id_etapa)
        return [
            PagoDetalleRead(
                id_pago_factura_servicio=p.id_pago_factura_servicio,
                monto=p.monto or Decimal("0"),
                monto_disponible=p.monto_disponible or Decimal("0"),
                id_moneda=p.id_moneda,
                fecha=p.fecha,
                doc_traza=p.doc_traza,
            )
            for p in pagos
        ]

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

        if not persona_etapa or not persona_etapa.cobro:
            return Decimal("0")

        cobro = Decimal(str(persona_etapa.cobro))
        total_liquidado = (
            await persona_liquidacion_repo.get_total_liquidado_by_persona_etapa(
                db, id_etapa, id_persona, id_moneda
            )
        )

        disponible = cobro - total_liquidado
        return disponible if disponible > 0 else Decimal("0")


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


class OfertaServicioService:
    @staticmethod
    async def create(
        db: AsyncSession, data: OfertaCreate, denominacion: Optional[str] = None
    ) -> OfertaRead:
        etapa = None
        if data.id_etapa:
            etapa = await etapa_repo.get(db, data.id_etapa)
            if etapa and etapa.tipo_etapa == "CERTIFICACIONES":
                stmt = select(Certificacion).where(
                    Certificacion.id_etapa == etapa.id_etapa
                )
                result = await db.exec(stmt)
                existing_certs = result.all()
                if not existing_certs:
                    raise Exception(
                        "No hay certificaciones registradas para esta etapa"
                    )
                if not data.id_certificacion:
                    raise Exception(
                        "Para ofertas de etapas de certificaciones debe seleccionar una certificación"
                    )
            elif etapa:
                tareas = await tarea_etapa_repo.get_by_etapa(db, etapa.id_etapa)
                if not tareas:
                    raise Exception("No hay tareas registradas para esta etapa")

        if data.id_certificacion:
            stmt = select(Certificacion).where(
                Certificacion.id_certificacion == data.id_certificacion
            )
            result = await db.exec(stmt)
            certificacion = result.first()

            if not certificacion:
                raise Exception("La certificación seleccionada no existe")

            if certificacion.facturado:
                raise Exception("La certificación ya está facturada")

        data.codigo_oferta = None
        if data.estado is None:
            data.estado = "PENDIENTE"
        tareas_seleccionadas = data.tareas_seleccionadas or []
        data.tareas_seleccionadas = None
        tarea_modifiers = data.tarea_modifiers or {}
        data.tarea_modifiers = None
        certificacion_ajuste_porciento = data.ajuste_porciento
        data.ajuste_porciento = None
        certificacion_ajuste_valor = data.ajuste_valor
        data.ajuste_valor = None

        if data.id_certificacion:
            data.importe = certificacion.a_cobrar
        else:
            importe_total = Decimal("0")
            if tareas_seleccionadas:
                for tarea_id in tareas_seleccionadas:
                    tarea = await tarea_etapa_repo.get(db, tarea_id)
                    if tarea:
                        modifier = tarea_modifiers.get(str(tarea_id))
                        if modifier:
                            cant = Decimal(str(modifier.get("cantidad", 0)))
                            prec = Decimal(str(modifier.get("precio", 0)))
                        else:
                            cant = tarea.cantidad or Decimal("0")
                            prec = tarea.precio_ajustado or Decimal("0")
                        importe_total += cant * prec
            data.importe = importe_total

        if etapa and data.importe > etapa.valor:
            raise BusinessLogicError(
                f"El importe de la oferta ({data.importe:.2f}) no puede ser mayor al valor de la etapa ({etapa.valor:.2f})"
            )

        if etapa and not data.id_certificacion:
            total_ofertas = await oferta_repo.get_total_importe_by_etapa(
                db, etapa.id_etapa
            )
            if total_ofertas + data.importe > etapa.valor:
                raise BusinessLogicError(
                    f"El total de ofertas en la etapa ({total_ofertas + data.importe:.2f}) "
                    f"excedería el valor de la etapa ({etapa.valor:.2f}). "
                    f"Ya existen ofertas por {total_ofertas:.2f}."
                )

        oferta = await oferta_repo.create(db, obj_in=data)
        await db.flush()
        oferta.codigo_oferta = generar_codigo(
            denominacion or "", datetime.now().year, oferta.id_oferta
        )
        db.add(oferta)
        await db.commit()

        oferta = await oferta_repo.get(db, oferta.id_oferta)

        if data.id_certificacion and (
            certificacion_ajuste_porciento is not None
            or certificacion_ajuste_valor is not None
        ):
            stmt = select(Certificacion).where(
                Certificacion.id_certificacion == data.id_certificacion
            )
            result = await db.exec(stmt)
            cert = result.first()
            if cert:
                if certificacion_ajuste_porciento is not None:
                    cert.ajuste_porciento = certificacion_ajuste_porciento
                if certificacion_ajuste_valor is not None:
                    cert.ajuste_valor = certificacion_ajuste_valor
                await db.commit()
                await db.refresh(cert)

        if tareas_seleccionadas:
            for tarea_id in tareas_seleccionadas:
                tarea = await tarea_etapa_repo.get(db, tarea_id)
                if tarea:
                    modifier = tarea_modifiers.get(str(tarea_id))
                    if modifier:
                        cant = Decimal(str(modifier.get("cantidad", 0)))
                        prec = Decimal(str(modifier.get("precio", 0)))
                        ajuste_pct = Decimal(str(modifier.get("ajuste_porciento", 0)))
                        ajuste_val = Decimal(str(modifier.get("ajuste_valor", 0)))
                    else:
                        cant = tarea.cantidad or Decimal("0")
                        prec = tarea.precio_ajustado or Decimal("0")
                        ajuste_pct = Decimal("0.00")
                        ajuste_val = Decimal("0.00")
                    item_data = ItemOfertaCreate(
                        id_oferta=oferta.id_oferta,
                        id_tarea_etapa=tarea_id,
                        codigo_extendido=tarea.codigo_extendido,
                        concepto=tarea.concepto_modificado,
                        unidad_medida=tarea.unidad_medida,
                        cantidad=cant,
                        precio=prec,
                        ajuste_porciento=ajuste_pct,
                        ajuste_valor=ajuste_val,
                    )
                    await item_oferta_repo.create(db, obj_in=item_data)

            await db.commit()

        return OfertaRead(**oferta.model_dump())

    @staticmethod
    async def get_all(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        estado: Optional[str] = None,
    ) -> List[OfertaRead]:
        items = await oferta_repo.get_all_with_details(db, skip, limit, estado=estado)
        return [OfertaRead(**i.model_dump()) for i in items]

    @staticmethod
    async def count_all(db: AsyncSession, estado: Optional[str] = None) -> int:
        return await oferta_repo.count_all(db, estado=estado)

    @staticmethod
    async def get(db: AsyncSession, id: int) -> OfertaRead:
        oferta = await oferta_repo.get(db, id)
        return OfertaRead(**oferta.model_dump()) if oferta else None

    @staticmethod
    async def get_by_etapa(db: AsyncSession, id_etapa: int) -> List[OfertaRead]:
        items = await oferta_repo.get_by_etapa(db, id_etapa)
        return [OfertaRead(**i.model_dump()) for i in items]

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
    async def update(db: AsyncSession, id: int, data: OfertaUpdate) -> OfertaRead:
        oferta = await oferta_repo.get(db, id)
        if not oferta:
            return None

        tareas_seleccionadas = data.tareas_seleccionadas
        delattr(data, "tareas_seleccionadas")
        tarea_modifiers = data.tarea_modifiers or {}
        delattr(data, "tarea_modifiers")
        update_ajuste_porciento = data.ajuste_porciento
        delattr(data, "ajuste_porciento")
        update_ajuste_valor = data.ajuste_valor
        delattr(data, "ajuste_valor")

        if tareas_seleccionadas is not None:
            existing_items = await item_oferta_repo.get_by_oferta(db, id)
            for item in existing_items:
                await db.delete(item)
            await db.commit()

            importe_total = Decimal("0")
            for tarea_id in tareas_seleccionadas:
                tarea = await tarea_etapa_repo.get(db, tarea_id)
                if tarea:
                    modifier = tarea_modifiers.get(str(tarea_id))
                    if modifier:
                        cant = Decimal(str(modifier.get("cantidad", 0)))
                        prec = Decimal(str(modifier.get("precio", 0)))
                        ajuste_pct = Decimal(str(modifier.get("ajuste_porciento", 0)))
                        ajuste_val = Decimal(str(modifier.get("ajuste_valor", 0)))
                    else:
                        cant = tarea.cantidad or Decimal("0")
                        prec = tarea.precio_ajustado or Decimal("0")
                        ajuste_pct = Decimal("0.00")
                        ajuste_val = Decimal("0.00")
                    item_data = ItemOfertaCreate(
                        id_oferta=id,
                        id_tarea_etapa=tarea_id,
                        codigo_extendido=tarea.codigo_extendido,
                        concepto=tarea.concepto_modificado,
                        unidad_medida=tarea.unidad_medida,
                        cantidad=cant,
                        precio=prec,
                        ajuste_porciento=ajuste_pct,
                        ajuste_valor=ajuste_val,
                    )
                    await item_oferta_repo.create(db, obj_in=item_data)

                    importe_total += cant * prec

            data.importe = importe_total

            if oferta.id_etapa:
                etapa = await etapa_repo.get(db, oferta.id_etapa)
                if etapa and data.importe > etapa.valor:
                    raise BusinessLogicError(
                        f"El importe de la oferta ({data.importe:.2f}) no puede ser mayor al valor de la etapa ({etapa.valor:.2f})"
                    )
                if etapa and not oferta.id_certificacion:
                    total_ofertas = await oferta_repo.get_total_importe_by_etapa(
                        db, oferta.id_etapa, exclude_id=id
                    )
                    if total_ofertas + data.importe > etapa.valor:
                        raise BusinessLogicError(
                            f"El total de ofertas en la etapa ({total_ofertas + data.importe:.2f}) "
                            f"excedería el valor de la etapa ({etapa.valor:.2f}). "
                            f"Ya existen ofertas por {total_ofertas:.2f}."
                        )

        if oferta.id_certificacion and (
            update_ajuste_porciento is not None or update_ajuste_valor is not None
        ):
            stmt = select(Certificacion).where(
                Certificacion.id_certificacion == oferta.id_certificacion
            )
            result = await db.exec(stmt)
            cert = result.first()
            if cert:
                if update_ajuste_porciento is not None:
                    cert.ajuste_porciento = update_ajuste_porciento
                if update_ajuste_valor is not None:
                    cert.ajuste_valor = update_ajuste_valor
                await db.commit()
                await db.refresh(cert)

        await db.refresh(oferta)
        updated = await oferta_repo.update(db, db_obj=oferta, obj_in=data)
        return OfertaRead(**updated.model_dump())

    @staticmethod
    async def delete(db: AsyncSession, id: int) -> bool:
        existing_items = await item_oferta_repo.get_by_oferta(db, id)
        for item in existing_items:
            await db.delete(item)
        await db.commit()

        obj = await oferta_repo.remove(db, id=id)
        return obj is not None

    @staticmethod
    async def confirmar(
        db: AsyncSession,
        id: int,
        denominacion: Optional[str] = None,
        tipo: str = "FACTURA",
    ) -> FacturaServicioRead:
        oferta = await oferta_repo.get(db, id)
        if not oferta:
            return None
        if oferta.estado == "CONFIRMADA":
            raise Exception("La oferta ya fue confirmada")

        if oferta.id_certificacion:
            stmt = select(Certificacion).where(
                Certificacion.id_certificacion == oferta.id_certificacion
            )
            result = await db.exec(stmt)
            cert = result.first()
            if cert and cert.facturado:
                raise Exception("La certificación ya está facturada")

        if oferta.id_etapa:
            etapa = await etapa_repo.get(db, oferta.id_etapa)
            if etapa and oferta.importe > etapa.valor:
                raise Exception(
                    f"El importe de la factura ({oferta.importe:.2f}) no puede ser mayor al valor de la etapa ({etapa.valor:.2f})"
                )

        es_prefactura = tipo == "PREFACTURA"
        factura_data = FacturaServicioCreate(
            id_etapa=oferta.id_etapa,
            id_certificacion=oferta.id_certificacion,
            alcance=oferta.alcance,
            id_moneda=oferta.id_moneda,
            fecha=oferta.fecha,
            descripcion=oferta.descripcion,
            observaciones=oferta.observaciones,
            cuenta_factura=oferta.cuenta_factura,
            id_usuario=oferta.id_usuario,
            importe=oferta.importe,
            estado="PENDIENTE" if es_prefactura else "APROBADA",
            tipo="PREFACTURA" if es_prefactura else "FACTURA",
        )
        factura = await factura_servicio_repo.create(db, obj_in=factura_data)
        await db.flush()
        factura.codigo_factura = generar_codigo(
            denominacion or "", datetime.now().year, factura.id_factura_servicio
        )
        db.add(factura)
        await db.commit()

        oferta_items = await item_oferta_repo.get_by_oferta(db, id)
        for item in oferta_items:
            item_data = ItemFacturaServicioCreate(
                id_factura_servicio=factura.id_factura_servicio,
                id_tarea_etapa=item.id_tarea_etapa,
                codigo_extendido=item.codigo_extendido,
                concepto=item.concepto,
                unidad_medida=item.unidad_medida,
                cantidad=item.cantidad,
                precio=item.precio,
                ajuste_porciento=item.ajuste_porciento,
                ajuste_valor=item.ajuste_valor,
            )
            await item_factura_servicio_repo.create(db, obj_in=item_data)

            if not es_prefactura:
                tarea = await tarea_etapa_repo.get(db, item.id_tarea_etapa)
                if tarea:
                    tarea.facturada = True

        oferta.estado = "CONFIRMADA"
        await db.commit()

        factura = await factura_servicio_repo.get(db, factura.id_factura_servicio)
        return FacturaServicioRead(**factura.model_dump())
