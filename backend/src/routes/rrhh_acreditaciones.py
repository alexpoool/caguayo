"""API del expediente de acreditaciones del empleado."""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.database.connection import get_session
from src.models import RrhhAcreditacionEmpleado, RrhhTipoAcreditacion, RrhhEmpleado, RrhhCurso
from src.utils.auth import require_funcionalidad, verify_auth

router = APIRouter(prefix="/rrhh/acreditaciones", tags=["rrhh-acreditaciones"],
                   dependencies=[Depends(verify_auth)])
admin = require_funcionalidad("rrhh_acreditaciones")


class TipoAcreditacionIn(BaseModel):
    codigo: str = Field(min_length=2, max_length=30)
    nombre: str = Field(min_length=2, max_length=120)
    descripcion: Optional[str] = None
    requiere_vencimiento: bool = False


class AcreditacionIn(BaseModel):
    tipo_id: int
    nombre: str = Field(min_length=2, max_length=180)
    institucion: Optional[str] = Field(default=None, max_length=180)
    numero: Optional[str] = Field(default=None, max_length=100)
    fecha_emision: date
    fecha_vencimiento: Optional[date] = None
    origen: str = "EXTERNA"
    archivo_referencia: Optional[str] = Field(default=None, max_length=500)
    observaciones: Optional[str] = None
    curso_id: Optional[int] = None


@router.get("/tipos")
async def listar_tipos(db: AsyncSession = Depends(get_session)):
    return (await db.exec(select(RrhhTipoAcreditacion).where(
        RrhhTipoAcreditacion.activo.is_(True)
    ).order_by(RrhhTipoAcreditacion.nombre))).all()


@router.post("/tipos", status_code=201)
async def crear_tipo(payload: TipoAcreditacionIn, _user=Depends(admin), db: AsyncSession = Depends(get_session)):
    codigo = payload.codigo.strip().upper()
    nombre = payload.nombre.strip()
    duplicado = (await db.exec(select(RrhhTipoAcreditacion).where(
        (RrhhTipoAcreditacion.codigo == codigo) | (RrhhTipoAcreditacion.nombre == nombre)
    ))).first()
    if duplicado:
        raise HTTPException(409, "Ya existe un tipo con ese código o nombre")
    item = RrhhTipoAcreditacion(**{**payload.model_dump(), "codigo": codigo, "nombre": nombre})
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.put("/tipos/{tipo_id}")
async def actualizar_tipo(tipo_id: int, payload: TipoAcreditacionIn,
                          _user=Depends(admin), db: AsyncSession = Depends(get_session)):
    item = await db.get(RrhhTipoAcreditacion, tipo_id)
    if item is None:
        raise HTTPException(404, "Tipo de acreditación no encontrado")
    codigo = payload.codigo.strip().upper()
    nombre = payload.nombre.strip()
    duplicado = (await db.exec(select(RrhhTipoAcreditacion).where(
        RrhhTipoAcreditacion.id != tipo_id,
        (RrhhTipoAcreditacion.codigo == codigo) | (RrhhTipoAcreditacion.nombre == nombre)
    ))).first()
    if duplicado:
        raise HTTPException(409, "Ya existe otro tipo con ese código o nombre")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    item.codigo, item.nombre = codigo, nombre
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.post("/tipos/{tipo_id}/desactivar")
async def desactivar_tipo(tipo_id: int, _user=Depends(admin), db: AsyncSession = Depends(get_session)):
    item = await db.get(RrhhTipoAcreditacion, tipo_id)
    if item is None:
        raise HTTPException(404, "Tipo de acreditación no encontrado")
    item.activo = False
    db.add(item)
    await db.commit()
    return {"ok": True, "activo": False}


@router.get("/empleados/{empleado_id}")
async def listar_acreditaciones(empleado_id: int, db: AsyncSession = Depends(get_session)):
    if await db.get(RrhhEmpleado, empleado_id) is None:
        raise HTTPException(404, "Empleado no encontrado")
    stmt = (select(RrhhAcreditacionEmpleado, RrhhTipoAcreditacion.nombre.label("tipo_nombre"))
            .join(RrhhTipoAcreditacion, RrhhTipoAcreditacion.id == RrhhAcreditacionEmpleado.tipo_id)
            .where(RrhhAcreditacionEmpleado.empleado_id == empleado_id)
            .order_by(RrhhAcreditacionEmpleado.fecha_emision.desc()))
    return [{"acreditacion": row[0], "tipo_nombre": row[1]} for row in (await db.exec(stmt)).all()]


@router.post("/empleados/{empleado_id}", status_code=201)
async def crear_acreditacion(empleado_id: int, payload: AcreditacionIn,
                             _user=Depends(admin), db: AsyncSession = Depends(get_session)):
    if await db.get(RrhhEmpleado, empleado_id) is None:
        raise HTTPException(404, "Empleado no encontrado")
    tipo = await db.get(RrhhTipoAcreditacion, payload.tipo_id)
    if tipo is None or not tipo.activo:
        raise HTTPException(422, "Tipo de acreditación no válido")
    if payload.curso_id is not None and await db.get(RrhhCurso, payload.curso_id) is None:
        raise HTTPException(422, "Curso asociado no válido")
    data = payload.model_dump()
    data["nombre"] = data["nombre"].strip()
    data["origen"] = data["origen"].upper()
    if data["origen"] not in {"INTERNA", "EXTERNA"}:
        raise HTTPException(422, "El origen debe ser INTERNA o EXTERNA")
    if data["fecha_vencimiento"] and data["fecha_vencimiento"] < data["fecha_emision"]:
        raise HTTPException(422, "La fecha de vencimiento no puede ser anterior a la emisión")
    item = RrhhAcreditacionEmpleado(empleado_id=empleado_id, **data)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.put("/{acreditacion_id}")
async def actualizar_acreditacion(acreditacion_id: int, payload: AcreditacionIn,
                                  _user=Depends(admin), db: AsyncSession = Depends(get_session)):
    item = await db.get(RrhhAcreditacionEmpleado, acreditacion_id)
    if item is None:
        raise HTTPException(404, "Acreditación no encontrada")
    tipo = await db.get(RrhhTipoAcreditacion, payload.tipo_id)
    if tipo is None or not tipo.activo:
        raise HTTPException(422, "Tipo de acreditación no válido")
    if payload.curso_id is not None and await db.get(RrhhCurso, payload.curso_id) is None:
        raise HTTPException(422, "Curso asociado no válido")
    data = payload.model_dump()
    data["nombre"] = data["nombre"].strip()
    data["origen"] = data["origen"].upper()
    if data["origen"] not in {"INTERNA", "EXTERNA"}:
        raise HTTPException(422, "El origen debe ser INTERNA o EXTERNA")
    if data["fecha_vencimiento"] and data["fecha_vencimiento"] < data["fecha_emision"]:
        raise HTTPException(422, "La fecha de vencimiento no puede ser anterior a la emisión")
    for key, value in data.items():
        setattr(item, key, value)
    # Cualquier modificación posterior invalida la revisión anterior.
    item.estado_validacion = "PENDIENTE"
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.post("/{acreditacion_id}/rechazar")
async def rechazar_acreditacion(acreditacion_id: int, _user=Depends(admin),
                                db: AsyncSession = Depends(get_session)):
    item = await db.get(RrhhAcreditacionEmpleado, acreditacion_id)
    if item is None:
        raise HTTPException(404, "Acreditación no encontrada")
    if item.estado_validacion != "PENDIENTE":
        raise HTTPException(409, "Solo se pueden rechazar acreditaciones pendientes")
    item.estado_validacion = "RECHAZADA"
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.post("/{acreditacion_id}/validar")
async def validar_acreditacion(acreditacion_id: int, _user=Depends(admin),
                               db: AsyncSession = Depends(get_session)):
    item = await db.get(RrhhAcreditacionEmpleado, acreditacion_id)
    if item is None:
        raise HTTPException(404, "Acreditación no encontrada")
    if item.estado_validacion != "PENDIENTE":
        raise HTTPException(409, "Solo se pueden validar acreditaciones pendientes")
    item.estado_validacion = "VALIDADA"
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item
