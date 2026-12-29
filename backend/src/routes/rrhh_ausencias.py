"""API de catálogos y gestión de ausencias de RRHH."""
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.database.connection import get_session
from src.dto.rrhh_ausencias_dto import (
    RrhhTipoAusenciaCreate, RrhhTipoAusenciaUpdate, RrhhTipoAusenciaRead,
    RrhhAusenciaCreate, RrhhAusenciaUpdate, RrhhAusenciaRead,
    RrhhAusenciaEmpleadoCreate, RrhhAusenciaEmpleadoUpdate, RrhhAusenciaEmpleadoRead,
)
from src.models.rrhh_ausencias import (
    RrhhTipoAusencia, RrhhAusencia, RrhhAusenciaEmpleado,
)
from src.models.rrhh_empleado import RrhhEmpleado, RrhhDepartamento

from src.utils.auth import require_funcionalidad, verify_auth

rrhh_ausencias_router = APIRouter(
    prefix="/rrhh/ausencias", tags=["rrhh-ausencias"], dependencies=[Depends(verify_auth)]
)
tipos_ausencia_router = APIRouter(
    prefix="/rrhh/catalogos/tipos-ausencia", tags=["rrhh-catalogos"],
    dependencies=[Depends(verify_auth)]
)
catalogo_ausencias_router = APIRouter(
    prefix="/rrhh/catalogos/ausencias", tags=["rrhh-catalogos"],
    dependencies=[Depends(verify_auth)]
)


def _normalizar_nombre(nombre: str) -> str:
    valor = nombre.strip()
    if not valor:
        raise HTTPException(status_code=400, detail="El nombre es obligatorio")
    return valor


async def _ausencia_read(db: AsyncSession, item: RrhhAusencia) -> RrhhAusenciaRead:
    tipo = await db.get(RrhhTipoAusencia, item.id_tipo_ausencia)
    return RrhhAusenciaRead.model_validate({
        **item.model_dump(), "tipo_ausencia_nombre": tipo.nombre if tipo else None
    })


async def _evento_read(db: AsyncSession, item: RrhhAusenciaEmpleado) -> RrhhAusenciaEmpleadoRead:
    empleado = await db.get(RrhhEmpleado, item.id_empleado)
    ausencia = await db.get(RrhhAusencia, item.id_ausencia)
    tipo = await db.get(RrhhTipoAusencia, ausencia.id_tipo_ausencia) if ausencia else None
    nombre = f"{empleado.nombre} {empleado.apellido}" if empleado else "Empleado"
    departamento = (
        await db.get(RrhhDepartamento, empleado.departamento_id)
        if empleado and empleado.departamento_id
        else None
    )
    return RrhhAusenciaEmpleadoRead(
        id=item.id, id_empleado=item.id_empleado, empleado_nombre=nombre,
        departamento_nombre=departamento.nombre if departamento else None,
        id_ausencia=item.id_ausencia,
        ausencia_nombre=ausencia.nombre if ausencia else "Ausencia",
        tipo_ausencia_nombre=tipo.nombre if tipo else "Tipo",
        fecha_inicio=item.fecha_inicio, fecha_fin=item.fecha_fin,
        porciento_a_descontar=item.porciento_a_descontar,
        justificacion=item.justificacion, observaciones=item.observaciones,
        estado=item.estado, fecha_registro=item.fecha_registro,
        aprobado_por=item.aprobado_por, fecha_aprobacion=item.fecha_aprobacion,
    )


# ── Catálogo: tipos de ausencia ─────────────────────────────────────────────
@tipos_ausencia_router.get("", response_model=list[RrhhTipoAusenciaRead])
async def listar_tipos_ausencia(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    activo: Optional[bool] = None, buscar: Optional[str] = None,
    db: AsyncSession = Depends(get_session),
):
    stmt = select(RrhhTipoAusencia)
    if activo is not None:
        stmt = stmt.where(RrhhTipoAusencia.activo == activo)
    if buscar:
        stmt = stmt.where(RrhhTipoAusencia.nombre.ilike(f"%{buscar.strip()}%"))
    result = await db.exec(stmt.order_by(RrhhTipoAusencia.nombre).offset(skip).limit(limit))
    return result.all()


@tipos_ausencia_router.post("", response_model=RrhhTipoAusenciaRead, status_code=201)
async def crear_tipo_ausencia(
    data: RrhhTipoAusenciaCreate,
    _usuario: dict = Depends(require_funcionalidad("rrhh_catalogos")),
    db: AsyncSession = Depends(get_session),
):
    nombre = _normalizar_nombre(data.nombre)
    existente = await db.exec(select(RrhhTipoAusencia).where(RrhhTipoAusencia.nombre == nombre))
    if existente.first():
        raise HTTPException(status_code=409, detail="Ya existe un tipo de ausencia con ese nombre")
    item = RrhhTipoAusencia(**{**data.model_dump(), "nombre": nombre})
    db.add(item); await db.commit(); await db.refresh(item)
    return item


@tipos_ausencia_router.put("/{item_id}", response_model=RrhhTipoAusenciaRead)
async def actualizar_tipo_ausencia(
    item_id: int, data: RrhhTipoAusenciaUpdate,
    _usuario: dict = Depends(require_funcionalidad("rrhh_catalogos")),
    db: AsyncSession = Depends(get_session),
):
    item = await db.get(RrhhTipoAusencia, item_id)
    if not item: raise HTTPException(status_code=404, detail="Tipo de ausencia no encontrado")
    values = data.model_dump(exclude_unset=True)
    if "nombre" in values:
        values["nombre"] = _normalizar_nombre(values["nombre"])
        dup = await db.exec(select(RrhhTipoAusencia).where(RrhhTipoAusencia.nombre == values["nombre"], RrhhTipoAusencia.id != item_id))
        if dup.first(): raise HTTPException(status_code=409, detail="Ya existe un tipo de ausencia con ese nombre")
    for key, value in values.items(): setattr(item, key, value)
    item.updated_at = datetime.now()
    db.add(item); await db.commit(); await db.refresh(item)
    return item


@tipos_ausencia_router.delete("/{item_id}")
async def eliminar_tipo_ausencia(
    item_id: int, _usuario: dict = Depends(require_funcionalidad("rrhh_catalogos")),
    db: AsyncSession = Depends(get_session),
):
    item = await db.get(RrhhTipoAusencia, item_id)
    if not item: raise HTTPException(status_code=404, detail="Tipo de ausencia no encontrado")
    usados = await db.exec(select(RrhhAusencia.id).where(RrhhAusencia.id_tipo_ausencia == item_id).limit(1))
    if usados.first():
        item.activo = False; db.add(item); accion = "desactivado"
    else:
        await db.delete(item); accion = "eliminado"
    await db.commit()
    return {"accion": accion, "motivo": "Tiene motivos asociados" if accion == "desactivado" else None}


# ── Catálogo: motivos de ausencia ──────────────────────────────────────────
@catalogo_ausencias_router.get("", response_model=list[RrhhAusenciaRead])
async def listar_catalogo_ausencias(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    activo: Optional[bool] = None, buscar: Optional[str] = None,
    db: AsyncSession = Depends(get_session),
):
    stmt = select(RrhhAusencia)
    if activo is not None: stmt = stmt.where(RrhhAusencia.activo == activo)
    if buscar: stmt = stmt.where(RrhhAusencia.nombre.ilike(f"%{buscar.strip()}%"))
    result = await db.exec(stmt.order_by(RrhhAusencia.nombre).offset(skip).limit(limit))
    return [await _ausencia_read(db, item) for item in result.all()]


@catalogo_ausencias_router.post("", response_model=RrhhAusenciaRead, status_code=201)
async def crear_motivo_ausencia(
    data: RrhhAusenciaCreate,
    _usuario: dict = Depends(require_funcionalidad("rrhh_catalogos")),
    db: AsyncSession = Depends(get_session),
):
    tipo = await db.get(RrhhTipoAusencia, data.id_tipo_ausencia)
    if not tipo or not tipo.activo: raise HTTPException(status_code=400, detail="Selecciona un tipo de ausencia activo")
    nombre = _normalizar_nombre(data.nombre)
    dup = await db.exec(select(RrhhAusencia).where(RrhhAusencia.id_tipo_ausencia == tipo.id, RrhhAusencia.nombre == nombre))
    if dup.first(): raise HTTPException(status_code=409, detail="Ya existe ese motivo para el tipo seleccionado")
    item = RrhhAusencia(**{**data.model_dump(), "nombre": nombre})
    db.add(item); await db.commit(); await db.refresh(item)
    return await _ausencia_read(db, item)


@catalogo_ausencias_router.put("/{item_id}", response_model=RrhhAusenciaRead)
async def actualizar_motivo_ausencia(
    item_id: int, data: RrhhAusenciaUpdate,
    _usuario: dict = Depends(require_funcionalidad("rrhh_catalogos")),
    db: AsyncSession = Depends(get_session),
):
    item = await db.get(RrhhAusencia, item_id)
    if not item: raise HTTPException(status_code=404, detail="Motivo de ausencia no encontrado")
    values = data.model_dump(exclude_unset=True)
    tipo_id = values.get("id_tipo_ausencia", item.id_tipo_ausencia)
    tipo = await db.get(RrhhTipoAusencia, tipo_id)
    if not tipo or not tipo.activo: raise HTTPException(status_code=400, detail="Selecciona un tipo de ausencia activo")
    if "nombre" in values: values["nombre"] = _normalizar_nombre(values["nombre"])
    dup = await db.exec(select(RrhhAusencia).where(RrhhAusencia.id_tipo_ausencia == tipo_id, RrhhAusencia.nombre == values.get("nombre", item.nombre), RrhhAusencia.id != item_id))
    if dup.first(): raise HTTPException(status_code=409, detail="Ya existe ese motivo para el tipo seleccionado")
    for key, value in values.items(): setattr(item, key, value)
    item.updated_at = datetime.now()
    db.add(item); await db.commit(); await db.refresh(item)
    return await _ausencia_read(db, item)


@catalogo_ausencias_router.delete("/{item_id}")
async def eliminar_motivo_ausencia(
    item_id: int, _usuario: dict = Depends(require_funcionalidad("rrhh_catalogos")),
    db: AsyncSession = Depends(get_session),
):
    item = await db.get(RrhhAusencia, item_id)
    if not item: raise HTTPException(status_code=404, detail="Motivo de ausencia no encontrado")
    usado = await db.exec(select(RrhhAusenciaEmpleado.id).where(RrhhAusenciaEmpleado.id_ausencia == item_id).limit(1))
    if usado.first(): item.activo = False; db.add(item); accion = "desactivado"
    else: await db.delete(item); accion = "eliminado"
    await db.commit()
    return {"accion": accion, "motivo": "Tiene registros de ausencias asociados" if accion == "desactivado" else None}


# ── Registro de ausencias de empleados ──────────────────────────────────────
@rrhh_ausencias_router.get("", response_model=list[RrhhAusenciaEmpleadoRead])
async def listar_ausencias(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
    empleado_id: Optional[int] = None, departamento_id: Optional[int] = None,
    estado: Optional[str] = None, desde: Optional[date] = None,
    hasta: Optional[date] = None, buscar: Optional[str] = None,
    db: AsyncSession = Depends(get_session),
):
    stmt = select(RrhhAusenciaEmpleado).join(RrhhEmpleado, RrhhEmpleado.id == RrhhAusenciaEmpleado.id_empleado)
    if empleado_id is not None: stmt = stmt.where(RrhhAusenciaEmpleado.id_empleado == empleado_id)
    if departamento_id is not None: stmt = stmt.where(RrhhEmpleado.departamento_id == departamento_id)
    if estado: stmt = stmt.where(RrhhAusenciaEmpleado.estado == estado)
    if desde: stmt = stmt.where(RrhhAusenciaEmpleado.fecha_fin >= desde)
    if hasta: stmt = stmt.where(RrhhAusenciaEmpleado.fecha_inicio <= hasta)
    if buscar:
        term = f"%{buscar.strip()}%"
        stmt = stmt.where(or_(RrhhEmpleado.nombre.ilike(term), RrhhEmpleado.apellido.ilike(term), RrhhEmpleado.codigo_empleado.ilike(term)))
    result = await db.exec(stmt.order_by(RrhhAusenciaEmpleado.fecha_inicio.desc(), RrhhAusenciaEmpleado.id.desc()).offset(skip).limit(limit))
    return [await _evento_read(db, item) for item in result.all()]


@rrhh_ausencias_router.post("", response_model=RrhhAusenciaEmpleadoRead, status_code=201)
async def crear_ausencia(
    data: RrhhAusenciaEmpleadoCreate,
    _usuario: dict = Depends(require_funcionalidad("rrhh_asistencia")),
    db: AsyncSession = Depends(get_session),
):
    empleado = await db.get(RrhhEmpleado, data.id_empleado)
    if not empleado or not empleado.activo: raise HTTPException(status_code=404, detail="Empleado activo no encontrado")
    motivo = await db.get(RrhhAusencia, data.id_ausencia)
    if not motivo or not motivo.activo: raise HTTPException(status_code=400, detail="Selecciona un motivo de ausencia activo")
    if data.fecha_fin < data.fecha_inicio: raise HTTPException(status_code=400, detail="La fecha final no puede ser anterior a la inicial")
    solapada = await db.exec(select(RrhhAusenciaEmpleado.id).where(
        RrhhAusenciaEmpleado.id_empleado == data.id_empleado,
        RrhhAusenciaEmpleado.estado.notin_(["rechazada", "anulada"]),
        RrhhAusenciaEmpleado.fecha_inicio <= data.fecha_fin,
        RrhhAusenciaEmpleado.fecha_fin >= data.fecha_inicio,
    ).limit(1))
    if solapada.first(): raise HTTPException(status_code=409, detail="El empleado ya tiene una ausencia registrada que coincide con ese período")
    porcentaje = data.porciento_a_descontar if data.porciento_a_descontar is not None else motivo.porciento_a_descontar_default
    item = RrhhAusenciaEmpleado(
        id_empleado=data.id_empleado, id_ausencia=data.id_ausencia,
        fecha_inicio=data.fecha_inicio, fecha_fin=data.fecha_fin,
        porciento_a_descontar=porcentaje, justificacion=data.justificacion,
        observaciones=data.observaciones, estado="pendiente",
    )
    db.add(item); await db.commit(); await db.refresh(item)
    return await _evento_read(db, item)


@rrhh_ausencias_router.put("/{item_id}", response_model=RrhhAusenciaEmpleadoRead)
async def actualizar_ausencia(
    item_id: int, data: RrhhAusenciaEmpleadoUpdate,
    _usuario: dict = Depends(require_funcionalidad("rrhh_asistencia")),
    db: AsyncSession = Depends(get_session),
):
    item = await db.get(RrhhAusenciaEmpleado, item_id)
    if not item: raise HTTPException(status_code=404, detail="Ausencia no encontrada")
    if item.estado != "pendiente": raise HTTPException(status_code=409, detail="Solo se pueden editar ausencias pendientes")
    values = data.model_dump(exclude_unset=True)
    inicio = values.get("fecha_inicio", item.fecha_inicio)
    fin = values.get("fecha_fin", item.fecha_fin)
    if fin < inicio:
        raise HTTPException(status_code=400, detail="La fecha final no puede ser anterior a la inicial")
    if "id_ausencia" in values:
        motivo = await db.get(RrhhAusencia, values["id_ausencia"])
        if not motivo or not motivo.activo:
            raise HTTPException(status_code=400, detail="Selecciona un motivo de ausencia activo")
    solapada = await db.exec(select(RrhhAusenciaEmpleado.id).where(
        RrhhAusenciaEmpleado.id_empleado == item.id_empleado,
        RrhhAusenciaEmpleado.id != item_id,
        RrhhAusenciaEmpleado.estado.notin_(["rechazada", "anulada"]),
        RrhhAusenciaEmpleado.fecha_inicio <= fin,
        RrhhAusenciaEmpleado.fecha_fin >= inicio,
    ).limit(1))
    if solapada.first():
        raise HTTPException(status_code=409, detail="El empleado ya tiene otra ausencia registrada que coincide con ese período")
    for key, value in values.items():
        setattr(item, key, value)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return await _evento_read(db, item)


async def _cambiar_estado(db: AsyncSession, item_id: int, estado: str):
    item = await db.get(RrhhAusenciaEmpleado, item_id)
    if not item: raise HTTPException(status_code=404, detail="Ausencia no encontrada")
    if estado == "anulada":
        if item.estado not in ("pendiente", "aprobada"):
            raise HTTPException(status_code=409, detail="Solo se pueden anular ausencias pendientes o aprobadas")
    elif item.estado != "pendiente":
        raise HTTPException(status_code=409, detail="Solo se puede cambiar el estado de una ausencia pendiente")
    item.estado = estado
    if estado == "aprobada":
        item.fecha_aprobacion = datetime.now()
    db.add(item); await db.commit(); await db.refresh(item)
    return await _evento_read(db, item)


@rrhh_ausencias_router.post("/{item_id}/aprobar", response_model=RrhhAusenciaEmpleadoRead)
async def aprobar_ausencia(item_id: int, _usuario: dict = Depends(require_funcionalidad("rrhh_asistencia")), db: AsyncSession = Depends(get_session)):
    return await _cambiar_estado(db, item_id, "aprobada")


@rrhh_ausencias_router.post("/{item_id}/rechazar", response_model=RrhhAusenciaEmpleadoRead)
async def rechazar_ausencia(item_id: int, _usuario: dict = Depends(require_funcionalidad("rrhh_asistencia")), db: AsyncSession = Depends(get_session)):
    return await _cambiar_estado(db, item_id, "rechazada")


@rrhh_ausencias_router.post("/{item_id}/anular", response_model=RrhhAusenciaEmpleadoRead)
async def anular_ausencia(item_id: int, _usuario: dict = Depends(require_funcionalidad("rrhh_asistencia")), db: AsyncSession = Depends(get_session)):
    return await _cambiar_estado(db, item_id, "anulada")
