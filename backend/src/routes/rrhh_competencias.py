"""API inicial de competencias, escalas y perfiles RRHH."""
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field as PField
from sqlalchemy import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.database.connection import get_session
from src.models import (
    RrhhCompetencia, RrhhEscalaCompetencia, RrhhNivelEscala,
    RrhhVersionPerfilPuesto, RrhhPerfilPuestoCompetencia,
    RrhhCompetenciaEmpleado, RrhhHistorialCompetencia, RrhhEmpleado,
    RrhhPuesto, RrhhEvidenciaCompetencia,
)
from src.utils.auth import require_funcionalidad, verify_auth

router = APIRouter(prefix="/rrhh/competencias", tags=["rrhh-competencias"], dependencies=[Depends(verify_auth)])
permiso = require_funcionalidad("rrhh_competencias")


class CompetenciaIn(BaseModel):
    codigo: str = PField(min_length=2, max_length=30)
    nombre: str = PField(min_length=2, max_length=150)
    descripcion: Optional[str] = None
    tipo: str = "TECNICA"
    familia: Optional[str] = None
    responsable: Optional[str] = None


class EscalaIn(BaseModel):
    nombre: str = PField(min_length=2, max_length=100)
    descripcion: Optional[str] = None
    tipo: str = "NUMERICA"


class NivelIn(BaseModel):
    codigo: str = PField(min_length=1, max_length=20)
    etiqueta: str = PField(min_length=1, max_length=80)
    valor: Optional[Decimal] = None
    descripcion: Optional[str] = None
    orden: int = PField(default=1, ge=1)


class PerfilIn(BaseModel):
    puesto_id: int
    fecha_inicio: date
    observaciones: Optional[str] = None


class RequisitoIn(BaseModel):
    competencia_id: int
    escala_id: int
    nivel_requerido_id: int
    obligatoria: bool = True
    peso: Optional[Decimal] = PField(default=None, ge=0, le=100)
    criticidad: str = "MEDIA"


class ValoracionIn(BaseModel):
    competencia_id: int
    escala_id: int
    nivel_id: Optional[int] = None
    estado_valoracion: str = "NO_EVALUADO"
    fecha_valoracion: Optional[date] = None
    fuente: str = "MANUAL"
    observaciones: Optional[str] = None


class ValoracionUpdate(BaseModel):
    nivel_id: Optional[int] = None
    estado_valoracion: str
    fecha_valoracion: Optional[date] = None
    fuente: str = PField(min_length=1, max_length=40)
    observaciones: Optional[str] = None


class PerfilUpdate(BaseModel):
    fecha_inicio: date
    observaciones: Optional[str] = None


class EvidenciaIn(BaseModel):
    tipo: str = PField(min_length=2, max_length=40)
    referencia_documento: Optional[str] = PField(default=None, max_length=500)
    nombre_archivo: Optional[str] = PField(default=None, max_length=255)
    descripcion: Optional[str] = None
    fecha_emision: Optional[date] = None
    fecha_vencimiento: Optional[date] = None


async def _get(db, model, item_id: int):
    item = await db.get(model, item_id)
    if item is None:
        raise HTTPException(404, "Registro no encontrado")
    return item


@router.get("/catalogo")
async def listar_competencias(
    buscar: Optional[str] = None, tipo: Optional[str] = None,
    activo: Optional[bool] = True, db: AsyncSession = Depends(get_session),
):
    stmt = select(RrhhCompetencia)
    if buscar:
        stmt = stmt.where(RrhhCompetencia.nombre.ilike(f"%{buscar}%") | RrhhCompetencia.codigo.ilike(f"%{buscar}%"))
    if tipo:
        stmt = stmt.where(RrhhCompetencia.tipo == tipo.upper())
    if activo is not None:
        stmt = stmt.where(RrhhCompetencia.activo == activo)
    return (await db.exec(stmt.order_by(RrhhCompetencia.nombre))).all()


@router.post("/catalogo", status_code=201)
async def crear_competencia(payload: CompetenciaIn, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    data = payload.model_dump()
    data["codigo"] = data["codigo"].strip().upper()
    data["nombre"] = data["nombre"].strip()
    data["tipo"] = data["tipo"].upper()
    if data["tipo"] not in {"TECNICA", "CONDUCTUAL"}:
        raise HTTPException(422, "Tipo debe ser TECNICA o CONDUCTUAL")
    if (await db.exec(select(RrhhCompetencia).where(RrhhCompetencia.codigo == data["codigo"]))).first():
        raise HTTPException(409, "Ya existe una competencia con ese código")
    item = RrhhCompetencia(**data)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.put("/catalogo/{item_id}")
async def actualizar_competencia(item_id: int, payload: CompetenciaIn, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    item = await _get(db, RrhhCompetencia, item_id)
    data = payload.model_dump()
    data["codigo"] = data["codigo"].strip().upper()
    data["nombre"] = data["nombre"].strip()
    data["tipo"] = data["tipo"].upper()
    if data["tipo"] not in {"TECNICA", "CONDUCTUAL"}:
        raise HTTPException(422, "Tipo debe ser TECNICA o CONDUCTUAL")
    duplicate = (await db.exec(select(RrhhCompetencia).where(RrhhCompetencia.codigo == data["codigo"], RrhhCompetencia.id != item_id))).first()
    if duplicate:
        raise HTTPException(409, "Ya existe una competencia con ese código")
    for key, value in data.items():
        setattr(item, key, value)
    await db.commit()
    await db.refresh(item)
    return item


@router.delete("/catalogo/{item_id}")
async def desactivar_competencia(item_id: int, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    item = await _get(db, RrhhCompetencia, item_id)
    item.activo = False
    await db.commit()
    return {"ok": True, "activo": False}


@router.get("/escalas")
async def listar_escalas(db: AsyncSession = Depends(get_session)):
    return (await db.exec(select(RrhhEscalaCompetencia).order_by(RrhhEscalaCompetencia.nombre))).all()


@router.post("/escalas", status_code=201)
async def crear_escala(payload: EscalaIn, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    tipo = payload.tipo.upper()
    if tipo not in {"NUMERICA", "CUALITATIVA", "BINARIA"}:
        raise HTTPException(422, "Tipo de escala no válido")
    item = RrhhEscalaCompetencia(nombre=payload.nombre.strip(), descripcion=payload.descripcion, tipo=tipo)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.post("/escalas/{escala_id}/niveles", status_code=201)
async def crear_nivel(escala_id: int, payload: NivelIn, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    escala = await _get(db, RrhhEscalaCompetencia, escala_id)
    duplicate = (await db.exec(select(RrhhNivelEscala).where(RrhhNivelEscala.escala_id == escala_id, RrhhNivelEscala.codigo == payload.codigo))).first()
    if duplicate:
        raise HTTPException(409, "El código ya existe en esta escala")
    item = RrhhNivelEscala(escala_id=escala.id, **payload.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.get("/escalas/{escala_id}/niveles")
async def listar_niveles(escala_id: int, db: AsyncSession = Depends(get_session)):
    await _get(db, RrhhEscalaCompetencia, escala_id)
    return (await db.exec(select(RrhhNivelEscala).where(RrhhNivelEscala.escala_id == escala_id).order_by(RrhhNivelEscala.orden))).all()


@router.post("/perfiles", status_code=201)
async def crear_perfil(payload: PerfilIn, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    await _get(db, RrhhPuesto, payload.puesto_id)
    borrador = (await db.exec(select(RrhhVersionPerfilPuesto).where(RrhhVersionPerfilPuesto.puesto_id == payload.puesto_id, RrhhVersionPerfilPuesto.estado == "BORRADOR"))).first()
    if borrador:
        raise HTTPException(409, "Ya existe un borrador para este puesto; complételo antes de crear otro")
    ultimo = (await db.exec(select(RrhhVersionPerfilPuesto).where(RrhhVersionPerfilPuesto.puesto_id == payload.puesto_id).order_by(RrhhVersionPerfilPuesto.numero_version.desc()))).first()
    item = RrhhVersionPerfilPuesto(puesto_id=payload.puesto_id, numero_version=(ultimo.numero_version + 1 if ultimo else 1), fecha_inicio=payload.fecha_inicio, observaciones=payload.observaciones)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.post("/perfiles/{perfil_id}/requisitos", status_code=201)
async def agregar_requisito(perfil_id: int, payload: RequisitoIn, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    perfil = await _get(db, RrhhVersionPerfilPuesto, perfil_id)
    if perfil.estado != "BORRADOR":
        raise HTTPException(409, "La versión publicada es inmutable; cree una nueva versión")
    await _get(db, RrhhCompetencia, payload.competencia_id)
    escala = await _get(db, RrhhEscalaCompetencia, payload.escala_id)
    nivel = await _get(db, RrhhNivelEscala, payload.nivel_requerido_id)
    if nivel.escala_id != escala.id:
        raise HTTPException(422, "El nivel seleccionado no pertenece a la escala")
    item = RrhhPerfilPuestoCompetencia(version_perfil_id=perfil_id, **payload.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.delete("/perfiles/{perfil_id}/requisitos/{requisito_id}")
async def quitar_requisito(perfil_id: int, requisito_id: int, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    perfil = await _get(db, RrhhVersionPerfilPuesto, perfil_id)
    if perfil.estado != "BORRADOR":
        raise HTTPException(409, "No se pueden modificar requisitos de una versión publicada")
    requisito = await _get(db, RrhhPerfilPuestoCompetencia, requisito_id)
    if requisito.version_perfil_id != perfil_id:
        raise HTTPException(404, "El requisito no pertenece a esta versión")
    await db.delete(requisito)
    await db.commit()
    return {"ok": True}


@router.get("/perfiles/{perfil_id}")
async def detalle_perfil(perfil_id: int, db: AsyncSession = Depends(get_session)):
    perfil = await _get(db, RrhhVersionPerfilPuesto, perfil_id)
    requisitos = (await db.exec(select(RrhhPerfilPuestoCompetencia).where(RrhhPerfilPuestoCompetencia.version_perfil_id == perfil_id).order_by(RrhhPerfilPuestoCompetencia.competencia_id))).all()
    return {"perfil": perfil, "requisitos": requisitos}


@router.put("/perfiles/{perfil_id}")
async def actualizar_perfil(perfil_id: int, payload: PerfilUpdate, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    perfil = await _get(db, RrhhVersionPerfilPuesto, perfil_id)
    if perfil.estado != "BORRADOR":
        raise HTTPException(409, "La versión publicada es inmutable; cree una nueva versión")
    anterior = (await db.exec(select(RrhhVersionPerfilPuesto).where(RrhhVersionPerfilPuesto.puesto_id == perfil.puesto_id, RrhhVersionPerfilPuesto.id != perfil_id, RrhhVersionPerfilPuesto.fecha_inicio > payload.fecha_inicio))).first()
    if anterior:
        raise HTTPException(422, "La fecha de inicio no puede solaparse con una versión posterior")
    perfil.fecha_inicio = payload.fecha_inicio
    perfil.observaciones = payload.observaciones
    await db.commit()
    await db.refresh(perfil)
    return perfil


@router.post("/perfiles/{perfil_id}/publicar")
async def publicar_perfil(perfil_id: int, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    perfil = await _get(db, RrhhVersionPerfilPuesto, perfil_id)
    if perfil.estado != "BORRADOR":
        raise HTTPException(409, "Solo se pueden publicar versiones en borrador")
    if perfil.fecha_inicio > date.today():
        raise HTTPException(422, "La fecha de inicio no puede estar en el futuro")
    requisitos = (await db.exec(select(RrhhPerfilPuestoCompetencia).where(RrhhPerfilPuestoCompetencia.version_perfil_id == perfil_id))).all()
    if not requisitos:
        raise HTTPException(422, "El perfil debe tener al menos una competencia requerida")
    vigente = (await db.exec(select(RrhhVersionPerfilPuesto).where(RrhhVersionPerfilPuesto.puesto_id == perfil.puesto_id, RrhhVersionPerfilPuesto.estado == "VIGENTE"))).first()
    if vigente:
        if perfil.fecha_inicio <= vigente.fecha_inicio:
            raise HTTPException(422, "La nueva versión debe iniciar después de la versión vigente")
        vigente.fecha_fin = date.fromordinal(perfil.fecha_inicio.toordinal() - 1)
        vigente.estado = "HISTORICA"
    perfil.estado = "VIGENTE"
    await db.commit()
    await db.refresh(perfil)
    return perfil


@router.get("/perfiles")
async def listar_perfiles(puesto_id: Optional[int] = None, db: AsyncSession = Depends(get_session)):
    stmt = select(RrhhVersionPerfilPuesto)
    if puesto_id:
        stmt = stmt.where(RrhhVersionPerfilPuesto.puesto_id == puesto_id)
    return (await db.exec(stmt.order_by(RrhhVersionPerfilPuesto.puesto_id, RrhhVersionPerfilPuesto.numero_version.desc()))).all()


@router.get("/empleados/{empleado_id}")
async def perfil_competencias_empleado(empleado_id: int, db: AsyncSession = Depends(get_session)):
    await _get(db, RrhhEmpleado, empleado_id)
    return (await db.exec(select(RrhhCompetenciaEmpleado).where(RrhhCompetenciaEmpleado.empleado_id == empleado_id).order_by(RrhhCompetenciaEmpleado.competencia_id))).all()


@router.post("/empleados/{empleado_id}", status_code=201)
async def registrar_competencia_empleado(empleado_id: int, payload: ValoracionIn, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    await _get(db, RrhhEmpleado, empleado_id)
    await _get(db, RrhhCompetencia, payload.competencia_id)
    escala = await _get(db, RrhhEscalaCompetencia, payload.escala_id)
    if payload.estado_valoracion not in {"VIGENTE", "NO_EVALUADO", "SIN_EVIDENCIA", "PENDIENTE_VALIDACION"}:
        raise HTTPException(422, "Estado de valoración no válido")
    nivel = None
    if payload.nivel_id is not None:
        nivel = await _get(db, RrhhNivelEscala, payload.nivel_id)
        if nivel.escala_id != escala.id:
            raise HTTPException(422, "El nivel no pertenece a la escala indicada")
    if payload.estado_valoracion == "VIGENTE" and nivel is None:
        raise HTTPException(422, "Una valoración vigente requiere nivel")
    if payload.estado_valoracion != "VIGENTE" and nivel is not None:
        raise HTTPException(422, "Solo una valoración vigente puede tener nivel")
    existente = (await db.exec(select(RrhhCompetenciaEmpleado).where(
        RrhhCompetenciaEmpleado.empleado_id == empleado_id,
        RrhhCompetenciaEmpleado.competencia_id == payload.competencia_id,
    ))).first()
    if existente:
        raise HTTPException(409, "El empleado ya tiene esta competencia registrada; actualice su valoración para conservar el historial")
    item = RrhhCompetenciaEmpleado(empleado_id=empleado_id, **payload.model_dump())
    db.add(item)
    await db.flush()
    db.add(RrhhHistorialCompetencia(competencia_empleado_id=item.id, nivel_nuevo_id=item.nivel_id, estado_nuevo=item.estado_valoracion, fuente=item.fuente or "MANUAL", observaciones=item.observaciones))
    await db.commit()
    await db.refresh(item)
    return item


@router.put("/valoraciones/{valoracion_id}")
async def actualizar_valoracion(valoracion_id: int, payload: ValoracionUpdate, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    item = await _get(db, RrhhCompetenciaEmpleado, valoracion_id)
    estado = payload.estado_valoracion.upper()
    if estado not in {"VIGENTE", "NO_EVALUADO", "SIN_EVIDENCIA", "PENDIENTE_VALIDACION"}:
        raise HTTPException(422, "Estado de valoración no válido")
    nivel = None
    if payload.nivel_id is not None:
        nivel = await _get(db, RrhhNivelEscala, payload.nivel_id)
        if nivel.escala_id != item.escala_id:
            raise HTTPException(422, "El nivel no pertenece a la escala de la valoración")
    if estado == "VIGENTE" and nivel is None:
        raise HTTPException(422, "Una valoración vigente requiere nivel")
    if estado != "VIGENTE" and nivel is not None:
        raise HTTPException(422, "Solo una valoración vigente puede tener nivel")
    anterior_nivel = item.nivel_id
    anterior_estado = item.estado_valoracion
    item.nivel_id = payload.nivel_id
    item.estado_valoracion = estado
    item.fecha_valoracion = payload.fecha_valoracion
    item.fuente = payload.fuente.strip().upper()
    item.observaciones = payload.observaciones
    item.updated_at = datetime.now()
    db.add(RrhhHistorialCompetencia(
        competencia_empleado_id=item.id, nivel_anterior_id=anterior_nivel,
        nivel_nuevo_id=item.nivel_id, estado_anterior=anterior_estado,
        estado_nuevo=estado, fuente=item.fuente, observaciones=item.observaciones,
    ))
    await db.commit()
    await db.refresh(item)
    return item


@router.get("/empleados/{empleado_id}/historial")
async def historial_competencias_empleado(empleado_id: int, db: AsyncSession = Depends(get_session)):
    await _get(db, RrhhEmpleado, empleado_id)
    stmt = select(RrhhHistorialCompetencia).join(RrhhCompetenciaEmpleado).where(RrhhCompetenciaEmpleado.empleado_id == empleado_id).order_by(RrhhHistorialCompetencia.fecha_cambio.desc())
    return (await db.exec(stmt)).all()


@router.get("/empleados/{empleado_id}/evidencias")
async def listar_evidencias_empleado(empleado_id: int, db: AsyncSession = Depends(get_session)):
    await _get(db, RrhhEmpleado, empleado_id)
    stmt = (select(RrhhEvidenciaCompetencia)
            .join(RrhhCompetenciaEmpleado)
            .where(RrhhCompetenciaEmpleado.empleado_id == empleado_id)
            .order_by(RrhhEvidenciaCompetencia.created_at.desc()))
    return (await db.exec(stmt)).all()


@router.get("/valoraciones/{valoracion_id}/evidencias")
async def listar_evidencias_valoracion(valoracion_id: int, db: AsyncSession = Depends(get_session)):
    await _get(db, RrhhCompetenciaEmpleado, valoracion_id)
    stmt = select(RrhhEvidenciaCompetencia).where(
        RrhhEvidenciaCompetencia.competencia_empleado_id == valoracion_id
    ).order_by(RrhhEvidenciaCompetencia.created_at.desc())
    return (await db.exec(stmt)).all()


@router.post("/valoraciones/{valoracion_id}/evidencias", status_code=201)
async def crear_evidencia(valoracion_id: int, payload: EvidenciaIn, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    valoracion = await _get(db, RrhhCompetenciaEmpleado, valoracion_id)
    if payload.fecha_emision and payload.fecha_vencimiento and payload.fecha_vencimiento < payload.fecha_emision:
        raise HTTPException(422, "La fecha de vencimiento no puede ser anterior a la emisión")
    item = RrhhEvidenciaCompetencia(
        competencia_empleado_id=valoracion.id, tipo=payload.tipo.strip().upper(),
        referencia_documento=payload.referencia_documento, nombre_archivo=payload.nombre_archivo,
        descripcion=payload.descripcion, fecha_emision=payload.fecha_emision,
        fecha_vencimiento=payload.fecha_vencimiento, validada=False,
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.post("/evidencias/{evidencia_id}/validar")
async def validar_evidencia(evidencia_id: int, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    item = await _get(db, RrhhEvidenciaCompetencia, evidencia_id)
    item.validada = True
    await db.commit()
    await db.refresh(item)
    return item


@router.delete("/evidencias/{evidencia_id}")
async def eliminar_evidencia(evidencia_id: int, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    item = await _get(db, RrhhEvidenciaCompetencia, evidencia_id)
    await db.delete(item)
    await db.commit()
    return {"ok": True}


@router.get("/empleados/{empleado_id}/brecha")
async def brecha_competencias_empleado(empleado_id: int, db: AsyncSession = Depends(get_session)):
    empleado = await _get(db, RrhhEmpleado, empleado_id)
    if not empleado.puesto_id:
        return {"empleado_id": empleado_id, "perfil": None, "brechas": []}
    hoy = date.today()
    perfil = (await db.exec(
        select(RrhhVersionPerfilPuesto).where(
            RrhhVersionPerfilPuesto.puesto_id == empleado.puesto_id,
            RrhhVersionPerfilPuesto.estado == "VIGENTE",
            RrhhVersionPerfilPuesto.fecha_inicio <= hoy,
        ).order_by(RrhhVersionPerfilPuesto.fecha_inicio.desc())
    )).first()
    if not perfil or (perfil.fecha_fin and perfil.fecha_fin < hoy):
        return {"empleado_id": empleado_id, "perfil": None, "brechas": []}
    requisitos = (await db.exec(
        select(RrhhPerfilPuestoCompetencia).where(
            RrhhPerfilPuestoCompetencia.version_perfil_id == perfil.id
        )
    )).all()
    valoraciones = (await db.exec(
        select(RrhhCompetenciaEmpleado).where(
            RrhhCompetenciaEmpleado.empleado_id == empleado_id
        ).order_by(RrhhCompetenciaEmpleado.fecha_valoracion.desc().nullslast(), RrhhCompetenciaEmpleado.created_at.desc())
    )).all()
    resultado = []
    for requisito in requisitos:
        valoracion = next((v for v in valoraciones
                           if v.competencia_id == requisito.competencia_id
                           and v.estado_valoracion == "VIGENTE"
                           and v.escala_id == requisito.escala_id), None)
        nivel_requerido = await _get(db, RrhhNivelEscala, requisito.nivel_requerido_id)
        nivel_actual = await db.get(RrhhNivelEscala, valoracion.nivel_id) if valoracion and valoracion.nivel_id else None
        brecha = None
        comparabilidad = "SIN_VALORACION"
        if valoracion:
            comparabilidad = "NO_COMPARABLE"
            if (nivel_actual and nivel_actual.valor is not None
                    and nivel_requerido.valor is not None):
                brecha = nivel_actual.valor - nivel_requerido.valor
                comparabilidad = "COMPARABLE"
        resultado.append({
            "competencia_id": requisito.competencia_id,
            "escala_id": requisito.escala_id,
            "nivel_requerido_id": requisito.nivel_requerido_id,
            "nivel_actual_id": nivel_actual.id if nivel_actual else None,
            "estado_valoracion": valoracion.estado_valoracion if valoracion else "NO_EVALUADO",
            "comparabilidad": comparabilidad,
            "brecha_numerica": brecha,
            "obligatoria": requisito.obligatoria,
            "peso": requisito.peso,
            "criticidad": requisito.criticidad,
        })
    return {
        "empleado_id": empleado_id,
        "perfil": {"id": perfil.id, "puesto_id": perfil.puesto_id,
                   "numero_version": perfil.numero_version,
                   "fecha_inicio": perfil.fecha_inicio, "fecha_fin": perfil.fecha_fin},
        "brechas": resultado,
    }
