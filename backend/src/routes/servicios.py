from pydantic import BaseModel, Field
from decimal import Decimal
from sqlalchemy import select
from src.models.facturacion_documental import AuditoriaDocumental, FacturaVersion
from src.services.pago_service import PagoService
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from sqlmodel.ext.asyncio.session import AsyncSession
from typing import List, Optional
from sqlalchemy.exc import IntegrityError
from src.core.exceptions import BusinessLogicError
from src.database.connection import get_session
from src.utils.auth import verify_auth

import logging

logger = logging.getLogger(__name__)
from src.services.servicio_service import (
    ServicioService,
    ProyectoServicioService,
    EtapaService,
    TareaEtapaService,
    PersonaEtapaService,
    FacturaServicioService,
    PersonaLiquidacionService,
    certificacion_service,
    OfertaServicioService,
    listar_auditoria_documental,
)
from src.repository.servicio_repo import (
    factura_servicio_repo,
    persona_liquidacion_repo,
    servicio_repo,
)
from src.dto.clientes_dto import ClienteRead
from src.dto.servicio_dto import (
    ServicioCreate,
    ServicioRead,
    ServicioUpdate,
    ProyectoServicioCreate,
    ProyectoServicioRead,
    ProyectoServicioUpdate,
    AsignarContratoProyectoInput,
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
    PersonaLiquidacionCreateInput,
    PersonaLiquidacionRead,
    ItemFacturaServicioRead,
    FacturaServicioWithItems,
    PersonaLiquidacionUpdateInput,
    PersonaLiquidacionConfirmar,
    PersonaLiquidacionValidacion,
    CertificacionCreate,
    CertificacionRead,
    CertificacionUpdate,
    OfertaCreate,
    OfertaRead,
    OfertaUpdate,
    ItemOfertaRead,
    OfertaWithItems,
    ConfirmarOfertaRequest,
    AuditoriaDocumentalRead,
)
from src.utils import _get_denominacion_from_token


# ==========================================
# SERVICIOS
# ==========================================
servicios_router = APIRouter(
    prefix="/servicios", tags=["servicios"], redirect_slashes=False
)


@servicios_router.get("", response_model=List[ServicioRead])
async def get_servicios(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_session),
    response: Response = None,
):
    response.headers["X-Total-Count"] = str(await servicio_repo.count(db))
    return await ServicioService.get_all(db, skip, limit)


@servicios_router.get("/{id}", response_model=ServicioRead)
async def get_servicio(id: int, db: AsyncSession = Depends(get_session)):
    result = await ServicioService.get(db, id)
    if not result:
        raise HTTPException(status_code=404, detail="Servicio no encontrado")
    return result


@servicios_router.post("", response_model=ServicioRead, status_code=201)
async def create_servicio(
    data: ServicioCreate,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    denominacion = await _get_denominacion_from_token(authorization)
    return await ServicioService.create(db, data, denominacion=denominacion)


@servicios_router.put("/{id}", response_model=ServicioRead)
async def update_servicio(
    id: int, data: ServicioUpdate, db: AsyncSession = Depends(get_session)
):
    result = await ServicioService.update(db, id, data)
    if not result:
        raise HTTPException(status_code=404, detail="Servicio no encontrado")
    return result


@servicios_router.delete("/{id}", status_code=204)
async def delete_servicio(
    id: int,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        await verify_auth(authorization, db)
        if not await ServicioService.delete(db, id):
            raise HTTPException(status_code=404, detail="Servicio no encontrado")
    except HTTPException:
        raise
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="No se puede eliminar: el servicio está en uso por tareas u otros registros",
        )
    except Exception:
        await db.rollback()
        logger.error("Error interno al eliminar", exc_info=True)
        raise HTTPException(status_code=500, detail="Error interno del servidor")


# ==========================================
# PROYECTOS DE SERVICIO
# ==========================================
proyectos_servicio_router = APIRouter(
    prefix="/proyectos-servicio",
    tags=["proyectos-servicio"],
    redirect_slashes=False,
)


@proyectos_servicio_router.get("", response_model=List[ProyectoServicioRead])
async def get_proyectos_servicio(
    skip: int = 0,
    limit: int = 100,
    estado: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    no_confirmadas: bool = Query(default=False),
    aprobado: Optional[bool] = Query(default=None),
    db: AsyncSession = Depends(get_session),
    response: Response = None,
):
    # Total con el mismo WHERE que la lista, para el contador de la página de
    # Proyectos. Va en header para no cambiar el shape del body (lista pelada).
    response.headers["X-Total-Count"] = str(
        await ProyectoServicioService.count_all(db, estado=estado, search=search, no_confirmadas=no_confirmadas, aprobado=aprobado)
    )
    return await ProyectoServicioService.get_all(
        db, skip, limit, estado=estado, search=search, no_confirmadas=no_confirmadas, aprobado=aprobado
    )


@proyectos_servicio_router.get("/{id}", response_model=ProyectoServicioRead)
async def get_proyecto(id: int, db: AsyncSession = Depends(get_session)):
    result = await ProyectoServicioService.get(db, id)
    if not result:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    return result


@proyectos_servicio_router.get(
    "/cliente/{cliente_id}", response_model=List[ProyectoServicioRead]
)
async def get_proyectos_by_cliente(
    cliente_id: int, db: AsyncSession = Depends(get_session)
):
    return await ProyectoServicioService.get_by_cliente(db, cliente_id)


@proyectos_servicio_router.get(
    "/contrato/{contrato_id}", response_model=List[ProyectoServicioRead]
)
async def get_proyectos_by_contrato(
    contrato_id: int, db: AsyncSession = Depends(get_session)
):
    return await ProyectoServicioService.get_by_contrato(db, contrato_id)


@proyectos_servicio_router.post("", response_model=ProyectoServicioRead, status_code=201)
async def create_proyecto(
    data: ProyectoServicioCreate,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    denominacion = await _get_denominacion_from_token(authorization)
    return await ProyectoServicioService.create(db, data, denominacion=denominacion)


@proyectos_servicio_router.put("/{id}", response_model=ProyectoServicioRead)
async def update_proyecto(
    id: int,
    data: ProyectoServicioUpdate,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        denominacion = await _get_denominacion_from_token(authorization)
        result = await ProyectoServicioService.update(db, id, data, denominacion=denominacion)
        if not result:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado")
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@proyectos_servicio_router.post("/{id}/confirmar", response_model=ProyectoServicioRead)
async def confirmar_proyecto_servicio(
    id: int,
    db: AsyncSession = Depends(get_session),
):
    try:
        result = await ProyectoServicioService.confirmar(db, id)
        if not result:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado")
        return result
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))


@proyectos_servicio_router.post(
    "/{id}/asignar-contrato", response_model=ProyectoServicioRead
)
async def asignar_contrato_proyecto_servicio(
    id: int,
    data: AsignarContratoProyectoInput,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        denominacion = await _get_denominacion_from_token(authorization)
        result = await ProyectoServicioService.asignar_contrato(
            db,
            id,
            data.id_contrato,
            data.id_suplemento,
            denominacion=denominacion,
        )
        if not result:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado")
        return result
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))


@proyectos_servicio_router.delete("/{id}", status_code=204)
async def delete_proyecto(
    id: int,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        await verify_auth(authorization, db)
        if not await ProyectoServicioService.delete(db, id):
            raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    except HTTPException:
        raise
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="No se puede eliminar: la proyecto tiene etapas, ofertas o facturas asociadas",
        )
    except Exception:
        await db.rollback()
        logger.error("Error interno al eliminar", exc_info=True)
        raise HTTPException(status_code=500, detail="Error interno del servidor")


# ==========================================
# ETAPAS
# ==========================================
etapas_router = APIRouter(prefix="/etapas", tags=["etapas"], redirect_slashes=False)


@etapas_router.get("", response_model=List[EtapaRead])
async def get_all_etapas(
    skip: int = Query(0, ge=0),
    limit: int = Query(10000, ge=1, le=100000),
    db: AsyncSession = Depends(get_session),
):
    return await EtapaService.get_all(db, skip=skip, limit=limit)


@etapas_router.get("/proyecto/{proyecto_id}/paginado", response_model=List[EtapaRead])
async def get_etapas_by_proyecto_paginado(
    proyecto_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    search: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_session),
    response: Response = None,
):
    response.headers["X-Total-Count"] = str(await EtapaService.count_by_proyecto(db, proyecto_id, search=search))
    return await EtapaService.get_by_proyecto_paginado(db, proyecto_id, skip=skip, limit=limit, search=search)


@etapas_router.get("/proyecto/{proyecto_id}", response_model=List[EtapaRead])
async def get_etapas_by_proyecto(
    proyecto_id: int, db: AsyncSession = Depends(get_session)
):
    return await EtapaService.get_by_proyecto(db, proyecto_id)


@etapas_router.get("/{id}", response_model=EtapaRead)
async def get_etapa(id: int, db: AsyncSession = Depends(get_session)):
    result = await EtapaService.get(db, id)
    if not result:
        raise HTTPException(status_code=404, detail="Etapa no encontrada")
    return result


@etapas_router.post("", response_model=EtapaRead, status_code=201)
async def create_etapa(data: EtapaCreate, db: AsyncSession = Depends(get_session)):
    return await EtapaService.create(db, data)


@etapas_router.post("/{id}/concluir-trabajo", response_model=EtapaRead)
async def concluir_trabajo_etapa(
    id: int,
    motivo: str = Query(..., min_length=1),
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        usuario = await verify_auth(authorization, db)
        result = await EtapaService.concluir_trabajo(
            db, id, motivo=motivo, id_usuario=usuario["id_usuario"]
        )
    except HTTPException:
        raise
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not result:
        raise HTTPException(status_code=404, detail="Etapa no encontrada")
    return result


@etapas_router.put("/{id}", response_model=EtapaRead)
async def update_etapa(
    id: int, data: EtapaUpdate, db: AsyncSession = Depends(get_session)
):
    result = await EtapaService.update(db, id, data)
    if not result:
        raise HTTPException(status_code=404, detail="Etapa no encontrada")
    return result


@etapas_router.delete("/{id}", status_code=204)
async def delete_etapa(
    id: int,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        await verify_auth(authorization, db)
        if not await EtapaService.delete(db, id):
            raise HTTPException(status_code=404, detail="Etapa no encontrada")
    except HTTPException:
        raise
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="No se puede eliminar: la etapa tiene facturas, ofertas o liquidaciones asociadas",
        )
    except Exception:
        await db.rollback()
        logger.error("Error interno al eliminar", exc_info=True)
        raise HTTPException(status_code=500, detail="Error interno del servidor")


# ==========================================
# TAREAS ETAPA
# ==========================================
tareas_etapa_router = APIRouter(
    prefix="/tareas-etapa", tags=["tareas-etapa"], redirect_slashes=False
)


@tareas_etapa_router.get("/etapa/{etapa_id}", response_model=List[TareaEtapaRead])
async def get_tareas_by_etapa(etapa_id: int, db: AsyncSession = Depends(get_session)):
    return await TareaEtapaService.get_by_etapa(db, etapa_id)


@tareas_etapa_router.post("", response_model=TareaEtapaRead, status_code=201)
async def create_tarea_etapa(
    data: TareaEtapaCreate,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    denominacion = await _get_denominacion_from_token(authorization)
    return await TareaEtapaService.create(db, data, denominacion=denominacion)


@tareas_etapa_router.put("/{id}", response_model=TareaEtapaRead)
async def update_tarea_etapa(
    id: int, data: TareaEtapaUpdate, db: AsyncSession = Depends(get_session)
):
    result = await TareaEtapaService.update(db, id, data)
    if not result:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    return result


@tareas_etapa_router.delete("/{id}", status_code=204)
async def delete_tarea_etapa(
    id: int,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        await verify_auth(authorization, db)
        if not await TareaEtapaService.delete(db, id):
            raise HTTPException(status_code=404, detail="Tarea no encontrada")
    except HTTPException:
        raise
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="No se puede eliminar: la tarea está en usada por facturas u ofertas",
        )
    except Exception:
        await db.rollback()
        logger.error("Error interno al eliminar", exc_info=True)
        raise HTTPException(status_code=500, detail="Error interno del servidor")


# ==========================================
# PERSONA ETAPA
# ==========================================
persona_etapa_router = APIRouter(
    prefix="/persona-etapa", tags=["persona-etapa"], redirect_slashes=False
)


@persona_etapa_router.get("/etapa/{etapa_id}/clientes", response_model=List[ClienteRead])
async def get_clientes_by_etapa(
    etapa_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    search: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_session),
    response: Response = None,
):
    response.headers["X-Total-Count"] = str(await PersonaEtapaService.count_clientes_by_etapa(db, etapa_id, search=search))
    return await PersonaEtapaService.get_clientes_by_etapa(db, etapa_id, skip=skip, limit=limit, search=search)


@persona_etapa_router.get("/etapa/{etapa_id}", response_model=List[PersonaEtapaRead])
async def get_personas_by_etapa(etapa_id: int, db: AsyncSession = Depends(get_session)):
    return await PersonaEtapaService.get_by_etapa(db, etapa_id)


@persona_etapa_router.post("", response_model=PersonaEtapaRead, status_code=201)
async def create_persona_etapa(
    data: PersonaEtapaCreate, db: AsyncSession = Depends(get_session)
):
    return await PersonaEtapaService.create(db, data)


@persona_etapa_router.put("/{etapa_id}/{persona_id}/{moneda_id}", response_model=PersonaEtapaRead)
async def update_persona_etapa(
    etapa_id: int,
    persona_id: int,
    moneda_id: int,
    data: PersonaEtapaUpdate,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        await verify_auth(authorization, db)
        result = await PersonaEtapaService.update(db, etapa_id, persona_id, moneda_id, data)
        if not result:
            raise HTTPException(status_code=404, detail="Registro no encontrado")
        return result
    except HTTPException:
        raise
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        await db.rollback()
        logger.error("Error interno al actualizar realizador", exc_info=True)
        raise HTTPException(status_code=500, detail="Error interno del servidor")


@persona_etapa_router.delete("/{etapa_id}/{persona_id}", status_code=204)
async def delete_persona_etapa(
    etapa_id: int,
    persona_id: int,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        await verify_auth(authorization, db)
        if not await PersonaEtapaService.delete(db, etapa_id, persona_id):
            raise HTTPException(status_code=404, detail="Registro no encontrado")
    except HTTPException:
        raise
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="No se puede eliminar: la realización tiene liquidaciones de persona asociadas",
        )
    except Exception:
        await db.rollback()
        logger.error("Error interno al eliminar", exc_info=True)
        raise HTTPException(status_code=500, detail="Error interno del servidor")


# ==========================================
# FACTURAS DE SERVICIO
# ==========================================
facturas_servicio_router = APIRouter(
    prefix="/facturas-servicio", tags=["facturas-servicio"], redirect_slashes=False
)


@facturas_servicio_router.get("", response_model=List[FacturaServicioRead])
async def get_facturas_servicio(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_session),
    response: Response = None,
):
    response.headers["X-Total-Count"] = str(await factura_servicio_repo.count(db))
    return await FacturaServicioService.get_all(db, skip, limit)


class RectificacionServicio(BaseModel):
    importe: Decimal = Field(ge=0, max_digits=15, decimal_places=2)
    motivo: str = Field(min_length=1)
    clave_idempotencia: str = Field(min_length=1, max_length=100)


@facturas_servicio_router.post("/{id}/rectificaciones", status_code=201)
async def rectificar_servicio(id: int, datos: RectificacionServicio,
                             db: AsyncSession = Depends(get_session),
                             authorization: Optional[str] = Header(None)):
    usuario = await verify_auth(authorization, db)
    try:
        return await PagoService.rectificar_factura_servicio(
            db, id, datos.importe, datos.motivo, datos.clave_idempotencia,
            usuario["id_usuario"],
        )
    except ValueError as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        await db.rollback()
        raise


@facturas_servicio_router.get("/{id}/versiones")
async def versiones_factura_servicio(
    id: int, db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    await verify_auth(authorization, db)
    filas = (await db.execute(select(FacturaVersion).where(
        FacturaVersion.entidad_tipo == "FACTURA_SERVICIO",
        FacturaVersion.entidad_id == id,
    ).order_by(FacturaVersion.numero_version))).scalars().all()
    return [fila.model_dump() for fila in filas]


@facturas_servicio_router.get("/{id}/versiones/comparar")
async def comparar_versiones_factura_servicio(
    id: int, desde: int, hasta: int,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    await verify_auth(authorization, db)
    filas = (await db.execute(select(FacturaVersion).where(
        FacturaVersion.entidad_tipo == "FACTURA_SERVICIO",
        FacturaVersion.entidad_id == id,
        FacturaVersion.numero_version.in_([desde, hasta]),
    ))).scalars().all()
    por_numero = {fila.numero_version: fila for fila in filas}
    if desde not in por_numero or hasta not in por_numero or desde == hasta:
        raise HTTPException(status_code=404, detail="No se encontraron las dos versiones solicitadas.")
    anterior, actual = por_numero[desde], por_numero[hasta]
    a, b = anterior.snapshot, actual.snapshot
    claves = set(a) | set(b)
    diferencias = {k: {"anterior": a.get(k), "nuevo": b.get(k)}
                   for k in claves if a.get(k) != b.get(k)}
    return {"entidad_tipo": "FACTURA_SERVICIO", "entidad_id": id,
            "desde": desde, "hasta": hasta,
            "version_anterior": anterior.model_dump(),
            "version_nueva": actual.model_dump(),
            "diferencias": diferencias}


@facturas_servicio_router.get("/{id}/historial")
async def historial_servicio(id: int, db: AsyncSession = Depends(get_session),
                             authorization: Optional[str] = Header(None)):
    await verify_auth(authorization, db)
    registros = (await db.execute(select(AuditoriaDocumental).where(
        AuditoriaDocumental.entidad_tipo == "FACTURA_SERVICIO",
        AuditoriaDocumental.entidad_id == id,
    ).order_by(AuditoriaDocumental.id_auditoria))).scalars().all()
    return [r.model_dump() for r in registros]


@facturas_servicio_router.get("/{id}", response_model=FacturaServicioRead)
async def get_factura_servicio(id: int, db: AsyncSession = Depends(get_session)):
    result = await FacturaServicioService.get(db, id)
    if not result:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    return result


@facturas_servicio_router.get(
    "/etapa/{etapa_id}", response_model=List[FacturaServicioRead]
)
async def get_facturas_by_etapa(etapa_id: int, db: AsyncSession = Depends(get_session)):
    return await FacturaServicioService.get_by_etapa(db, etapa_id)


@facturas_servicio_router.post("", response_model=FacturaServicioRead, status_code=201)
async def create_factura_servicio(
    data: FacturaServicioCreate,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    usuario = await verify_auth(authorization, db)
    denominacion = await _get_denominacion_from_token(authorization)
    try:
        return await FacturaServicioService.create(
            db, data, denominacion=denominacion, id_usuario=usuario["id_usuario"]
        )
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))


@facturas_servicio_router.put("/{id}", response_model=FacturaServicioRead)
async def update_factura_servicio(
    id: int, data: FacturaServicioUpdate, db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    usuario = await verify_auth(authorization, db)
    try:
        result = await FacturaServicioService.update(db, id, data, id_usuario=usuario["id_usuario"])
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not result:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    return result


@facturas_servicio_router.delete("/{id}", status_code=204)
async def delete_factura_servicio(
    id: int, db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    usuario = await verify_auth(authorization, db)
    try:
        if not await FacturaServicioService.delete(db, id, id_usuario=usuario["id_usuario"]):
            raise HTTPException(status_code=404, detail="Factura no encontrada")
    except BusinessLogicError as e:
        raise HTTPException(status_code=409, detail=str(e))


@facturas_servicio_router.get(
    "/{id}/items", response_model=List[ItemFacturaServicioRead]
)
async def get_factura_servicio_items(id: int, db: AsyncSession = Depends(get_session)):
    return await FacturaServicioService.get_items(db, id)


@facturas_servicio_router.get(
    "/{id}/with-items", response_model=FacturaServicioWithItems
)
async def get_factura_servicio_with_items(
    id: int, db: AsyncSession = Depends(get_session)
):
    result = await FacturaServicioService.get_with_items(db, id)
    if not result:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    return result


@facturas_servicio_router.post(
    "/{id}/aprobar", response_model=FacturaServicioRead
)
async def aprobar_factura_servicio(
    id: int,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        usuario = await verify_auth(authorization, db)
        denominacion = await _get_denominacion_from_token(authorization)
        result = await FacturaServicioService.aprobar_prefactura(
            db, id, denominacion=denominacion, id_usuario=usuario["id_usuario"]
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not result:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    return result


# ==========================================
# OFERTA SERVICIO
# ==========================================
ofertas_router = APIRouter(
    prefix="/ofertas", tags=["ofertas"], redirect_slashes=False
)


@ofertas_router.get(
    "/auditoria/{entidad_tipo}/{entidad_id}",
    response_model=List[AuditoriaDocumentalRead],
)
async def obtener_auditoria_documental(
    entidad_tipo: str,
    entidad_id: int,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    await verify_auth(authorization, db)
    return await listar_auditoria_documental(db, entidad_tipo, entidad_id)


@ofertas_router.get("", response_model=List[OfertaRead])
async def get_ofertas(
    skip: int = 0,
    limit: int = 100,
    estado: Optional[str] = None,
    db: AsyncSession = Depends(get_session),
    response: Response = None,
):
    response.headers["X-Total-Count"] = str(
        await OfertaServicioService.count_all(db, estado=estado)
    )
    return await OfertaServicioService.get_all(db, skip, limit, estado=estado)


@ofertas_router.get("/{id}", response_model=OfertaRead)
async def get_oferta(id: int, db: AsyncSession = Depends(get_session)):
    result = await OfertaServicioService.get(db, id)
    if not result:
        raise HTTPException(status_code=404, detail="Oferta no encontrada")
    return result


@ofertas_router.get("/etapa/{etapa_id}", response_model=List[OfertaRead])
async def get_ofertas_by_etapa(etapa_id: int, db: AsyncSession = Depends(get_session)):
    return await OfertaServicioService.get_by_etapa(db, etapa_id)


@ofertas_router.post("", response_model=OfertaRead, status_code=201)
async def create_oferta(
    data: OfertaCreate,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    usuario = await verify_auth(authorization, db)
    denominacion = await _get_denominacion_from_token(authorization)
    try:
        return await OfertaServicioService.create(
            db, data, denominacion=denominacion, id_usuario=usuario["id_usuario"]
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@ofertas_router.put("/{id}", response_model=OfertaRead)
async def update_oferta(
    id: int, data: OfertaUpdate, db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        usuario = await verify_auth(authorization, db)
        result = await OfertaServicioService.update(db, id, data, id_usuario=usuario["id_usuario"])
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not result:
        raise HTTPException(status_code=404, detail="Oferta no encontrada")
    return result


@ofertas_router.delete("/{id}", status_code=204)
async def delete_oferta(
    id: int, db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    usuario = await verify_auth(authorization, db)
    try:
        if not await OfertaServicioService.delete(db, id, id_usuario=usuario["id_usuario"]):
            raise HTTPException(status_code=404, detail="Oferta no encontrada")
    except BusinessLogicError as e:
        raise HTTPException(status_code=409, detail=str(e))


@ofertas_router.get("/{id}/items", response_model=List[ItemOfertaRead])
async def get_oferta_items(id: int, db: AsyncSession = Depends(get_session)):
    return await OfertaServicioService.get_items(db, id)


@ofertas_router.get("/{id}/with-items", response_model=OfertaWithItems)
async def get_oferta_with_items(id: int, db: AsyncSession = Depends(get_session)):
    result = await OfertaServicioService.get_with_items(db, id)
    if not result:
        raise HTTPException(status_code=404, detail="Oferta no encontrada")
    return result


@ofertas_router.post("/{id}/rechazar", response_model=OfertaRead)
async def rechazar_oferta(
    id: int,
    motivo: str = Query(..., min_length=1),
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        usuario = await verify_auth(authorization, db)
        result = await OfertaServicioService.rechazar(
            db, id, motivo=motivo, id_usuario=usuario["id_usuario"]
        )
    except HTTPException:
        raise
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not result:
        raise HTTPException(status_code=404, detail="Oferta no encontrada")
    return result


@ofertas_router.post("/{id}/nueva-version", response_model=OfertaRead)
async def crear_nueva_version_oferta(
    id: int,
    data: OfertaUpdate,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        usuario = await verify_auth(authorization, db)
        result = await OfertaServicioService.crear_nueva_version(
            db, id, data, id_usuario=usuario["id_usuario"]
        )
    except HTTPException:
        raise
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not result:
        raise HTTPException(status_code=404, detail="Oferta no encontrada")
    return result


@ofertas_router.post("/{id}/aceptar", response_model=OfertaRead)
async def aceptar_oferta(
    id: int,
    motivo: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        usuario = await verify_auth(authorization, db)
        result = await OfertaServicioService.aceptar(
            db, id, id_usuario=usuario["id_usuario"], motivo=motivo
        )
    except HTTPException:
        raise
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not result:
        raise HTTPException(status_code=404, detail="Oferta no encontrada")
    return result


@ofertas_router.post("/{id}/confirmar", response_model=FacturaServicioRead)
async def confirmar_oferta(
    id: int,
    body: ConfirmarOfertaRequest,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    usuario = await verify_auth(authorization, db)
    denominacion = await _get_denominacion_from_token(authorization)
    tipo = (body.tipo or "FACTURA").upper()
    if tipo not in ("FACTURA", "PREFACTURA"):
        raise HTTPException(status_code=400, detail="tipo debe ser FACTURA o PREFACTURA")
    try:
        result = await OfertaServicioService.confirmar(db, id, denominacion=denominacion, tipo=tipo, id_usuario=usuario["id_usuario"])
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not result:
        raise HTTPException(status_code=404, detail="Oferta no encontrada")
    return result


# ==========================================
# PERSONA LIQUIDACION
# ==========================================
persona_liquidacion_router = APIRouter(
    prefix="/persona-liquidacion", tags=["persona-liquidacion"], redirect_slashes=False
)


@persona_liquidacion_router.get("", response_model=List[PersonaLiquidacionRead])
async def get_liquidaciones(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_session),
    response: Response = None,
):
    response.headers["X-Total-Count"] = str(await persona_liquidacion_repo.count(db))
    return await PersonaLiquidacionService.get_all(db, skip, limit)


@persona_liquidacion_router.get(
    "/disponible",
)
async def get_disponible_liquidar(
    id_etapa: int = Query(...),
    id_persona: int = Query(...),
    id_moneda: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_session),
):
    """Obtiene el monto disponible para liquidar a una persona en una etapa."""

    disponible = await PersonaLiquidacionService.get_disponible_liquidar(
        db, id_etapa, id_persona, id_moneda
    )
    return {"disponible": float(disponible)}


@persona_liquidacion_router.get(
    "/validar/{id_etapa}/{id_persona}", response_model=PersonaLiquidacionValidacion
)
async def validar_liquidar_persona(
    id_etapa: int,
    id_persona: int,
    id_moneda: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_session),
):
    """Valida el derecho pendiente y los cobros aplicados a facturas de la etapa."""
    return await PersonaLiquidacionService.validar_liquidar(
        db, id_etapa, id_persona, id_moneda
    )


@persona_liquidacion_router.get(
    "/etapa/{id_etapa}/persona/{id_persona}",
    response_model=List[PersonaLiquidacionRead],
)
async def get_liquidaciones_by_etapa_persona(
    id_etapa: int, id_persona: int, db: AsyncSession = Depends(get_session)
):
    """Obtiene las liquidaciones de una persona en una etapa."""
    return await PersonaLiquidacionService.get_by_etapa_persona(
        db, id_etapa, id_persona
    )


@persona_liquidacion_router.get(
    "/persona/{id_persona}",
    response_model=List[PersonaLiquidacionRead],
)
async def get_liquidaciones_by_persona(
    id_persona: int, db: AsyncSession = Depends(get_session)
):
    """Obtiene todas las liquidaciones de una persona."""
    return await PersonaLiquidacionService.get_by_persona(db, id_persona)


@persona_liquidacion_router.get("/{id}", response_model=PersonaLiquidacionRead)
async def get_liquidacion(id: int, db: AsyncSession = Depends(get_session)):
    result = await PersonaLiquidacionService.get(db, id)
    if not result:
        raise HTTPException(status_code=404, detail="Liquidación no encontrada")
    return result


@persona_liquidacion_router.post(
    "", response_model=PersonaLiquidacionRead, status_code=201
)
async def create_liquidacion(
    data: PersonaLiquidacionCreateInput,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    denominacion = await _get_denominacion_from_token(authorization)
    try:
        return await PersonaLiquidacionService.create(db, data, denominacion=denominacion)
    except (ValueError, BusinessLogicError) as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@persona_liquidacion_router.put("/{id}", response_model=PersonaLiquidacionRead)
async def update_liquidacion(
    id: int,
    data: PersonaLiquidacionUpdateInput,
    db: AsyncSession = Depends(get_session),
):
    try:
        result = await PersonaLiquidacionService.update(db, id, data)
    except (ValueError, BusinessLogicError) as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    if not result:
        raise HTTPException(status_code=404, detail="Liquidación no encontrada")
    return result


@persona_liquidacion_router.post(
    "/{id}/confirmar", response_model=PersonaLiquidacionRead
)
async def confirmar_liquidacion(
    id: int,
    data: PersonaLiquidacionConfirmar,
    db: AsyncSession = Depends(get_session),
):
    """Confirmar una liquidación de persona (marcar como liquidada)."""
    try:
        result = await PersonaLiquidacionService.confirmar(db, id, data)
        if not result:
            raise HTTPException(status_code=404, detail="Liquidación no encontrada")
        return result
    except (ValueError, BusinessLogicError) as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@persona_liquidacion_router.delete("/{id}", status_code=204)
async def delete_liquidacion(
    id: int,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        await verify_auth(authorization, db)
        if not await PersonaLiquidacionService.delete(db, id):
            raise HTTPException(
                status_code=404, detail="Liquidación no encontrada"
            )
    except HTTPException:
        raise
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="No se puede eliminar: la liquidación tiene registros asociados",
        )
    except Exception:
        await db.rollback()
        logger.error("Error interno al eliminar", exc_info=True)
        raise HTTPException(status_code=500, detail="Error interno del servidor")


# ==========================================
# CERTIFICACIONES
# ==========================================
certificaciones_router = APIRouter(
    prefix="/certificaciones", tags=["certificaciones"], redirect_slashes=False
)


@certificaciones_router.get("", response_model=List[CertificacionRead])
async def get_certificaciones(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_session),
    response: Response = None,
):
    response.headers["X-Total-Count"] = str(await certificacion_service.count_all(db))
    return await certificacion_service.get_all(db)


@certificaciones_router.get("/etapa/{id_etapa}", response_model=List[CertificacionRead])
async def get_certificaciones_by_etapa(
    id_etapa: int, db: AsyncSession = Depends(get_session)
):
    return await certificacion_service.get_by_etapa(db, id_etapa)


@certificaciones_router.get("/{id}", response_model=CertificacionRead)
async def get_certificacion(id: int, db: AsyncSession = Depends(get_session)):
    result = await certificacion_service.get_by_id(db, id)
    if not result:
        raise HTTPException(status_code=404, detail="Certificación no encontrada")
    return result


@certificaciones_router.post("", response_model=CertificacionRead, status_code=201)
async def create_certificacion(
    data: CertificacionCreate, db: AsyncSession = Depends(get_session)
):
    return await certificacion_service.create(db, data)


@certificaciones_router.put("/{id}", response_model=CertificacionRead)
async def update_certificacion(
    id: int, data: CertificacionUpdate, db: AsyncSession = Depends(get_session)
):
    result = await certificacion_service.update(db, id, data)
    if not result:
        raise HTTPException(status_code=404, detail="Certificación no encontrada")
    return result


@certificaciones_router.delete("/{id}", status_code=204)
async def delete_certificacion(
    id: int,
    db: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
):
    try:
        await verify_auth(authorization, db)
        if not await certificacion_service.delete(db, id):
            raise HTTPException(
                status_code=404, detail="Certificación no encontrada"
            )
    except HTTPException:
        raise
    except BusinessLogicError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="No se puede eliminar: la certificación está en una factura u oferta",
        )
    except Exception:
        await db.rollback()
        logger.error("Error interno al eliminar", exc_info=True)
        raise HTTPException(status_code=500, detail="Error interno del servidor")
