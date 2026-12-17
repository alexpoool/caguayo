"""API inicial de competencias, escalas y perfiles RRHH."""
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel, Field as PField
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.database.connection import get_session
from src.models import (
    RrhhCompetencia, RrhhEscalaCompetencia, RrhhNivelEscala,
    RrhhPerfilPuesto, RrhhPerfilPuestoCompetencia,
    RrhhCompetenciaEmpleado, RrhhHistorialCompetencia, RrhhEmpleado,
    RrhhPuesto, RrhhEvidenciaCompetencia, RrhhPlanDesarrollo,
    RrhhAccionDesarrollo, RrhhCurso, RrhhCursoCompetencia, RrhhContrato,
    Usuario, Funcionalidad, GrupoFuncionalidad,
)
from src.utils.auth import require_funcionalidad, verify_auth
from src.services.rrhh_competencias_service import sincronizar_competencias_empleado
from src.services.rrhh_contrato_query import contratos_vigentes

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
    observaciones: Optional[str] = None


class EvidenciaIn(BaseModel):
    tipo: str = PField(min_length=2, max_length=40)
    referencia_documento: Optional[str] = PField(default=None, max_length=500)
    nombre_archivo: Optional[str] = PField(default=None, max_length=255)
    descripcion: Optional[str] = None
    fecha_emision: Optional[date] = None
    fecha_vencimiento: Optional[date] = None

class ActividadPdiBrechaIn(BaseModel):
    descripcion: str = PField(min_length=5, max_length=300)
    fecha_objetivo: Optional[date] = None


class CompetenciaPdiBrechaIn(BaseModel):
    competencia_id: int
    actividades: list[ActividadPdiBrechaIn] = PField(min_length=1)


class PdiDesdeBrechasIn(BaseModel):
    objetivo_general: str = PField(min_length=5, max_length=2000)
    fecha_inicio: date
    fecha_fin: Optional[date] = None
    competencias: list[CompetenciaPdiBrechaIn] = PField(min_length=1)


async def _get(db, model, item_id: int):
    item = await db.get(model, item_id)
    if item is None:
        raise HTTPException(404, "Registro no encontrado")
    return item




async def _snapshot_requisitos_perfil(db: AsyncSession, requisitos: list) -> list[dict]:
    snapshot = []
    for requisito in requisitos:
        competencia = await _get(db, RrhhCompetencia, requisito.competencia_id)
        escala = await _get(db, RrhhEscalaCompetencia, requisito.escala_id)
        nivel = await _get(db, RrhhNivelEscala, requisito.nivel_requerido_id)
        snapshot.append({
            "requisito_id": requisito.id,
            "competencia_id": competencia.id,
            "competencia_codigo": competencia.codigo,
            "competencia_nombre": competencia.nombre,
            "escala_id": escala.id,
            "escala_nombre": escala.nombre,
            "nivel_requerido_id": nivel.id,
            "nivel_codigo": nivel.codigo,
            "nivel_etiqueta": nivel.etiqueta,
            "nivel_valor": str(nivel.valor) if nivel.valor is not None else None,
            "nivel_orden": nivel.orden,
            "obligatoria": requisito.obligatoria,
            "peso": str(requisito.peso) if requisito.peso is not None else None,
            "criticidad": requisito.criticidad,
        })
    return snapshot


async def _sincronizar_empleados_puesto(db: AsyncSession, puesto_id: int) -> None:
    contratos = (await db.exec(select(RrhhContrato).where(
        RrhhContrato.puesto_id == puesto_id,
        RrhhContrato.fecha_inicio <= date.today(),
        (RrhhContrato.fecha_fin.is_(None) | (RrhhContrato.fecha_fin >= date.today())),
        RrhhContrato.estado.in_(["activo", "suspendido", "finalizado"]),
    ))).all()
    for empleado_id in {item.empleado_id for item in contratos}:
        actual = (await contratos_vigentes(db, [empleado_id], date.today())).get(empleado_id)
        if actual and actual.puesto_id == puesto_id:
            await sincronizar_competencias_empleado(db, empleado_id, puesto_id)


async def _assert_pdi_employee_scope(db: AsyncSession, usuario: dict, empleado_id: int):
    """Limita el PDI al departamento del usuario, salvo permiso administrador."""
    empleado = await _get(db, RrhhEmpleado, empleado_id)
    account = await db.get(Usuario, usuario.get("id_usuario"))
    if account is None:
        raise HTTPException(403, "No se pudo resolver el usuario de RR.HH.")
    stmt = (
        select(Funcionalidad.nombre)
        .join(GrupoFuncionalidad,
              GrupoFuncionalidad.id_funcionalidad == Funcionalidad.id_funcionalidad)
        .where(GrupoFuncionalidad.id_grupo == account.id_grupo)
    )
    permissions = set((await db.exec(stmt)).all())
    if "rrhh_pdi_admin" in permissions:
        return
    actor = (await db.exec(select(RrhhEmpleado).where(
        RrhhEmpleado.carnet_identidad == account.ci
    ))).first()
    if actor is None or actor.departamento_id is None:
        raise HTTPException(403, "El usuario no tiene un expediente y departamento asignado.")
    if empleado.departamento_id != actor.departamento_id:
        raise HTTPException(403, "No tiene acceso al PDI de otro departamento.")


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
    """Obtiene o crea el único perfil de competencias del puesto."""
    await _get(db, RrhhPuesto, payload.puesto_id)
    item = (await db.exec(select(RrhhPerfilPuesto).where(
        RrhhPerfilPuesto.puesto_id == payload.puesto_id
    ))).first()
    if item is None:
        item = RrhhPerfilPuesto(puesto_id=payload.puesto_id, observaciones=payload.observaciones)
        db.add(item)
        await db.commit()
        await db.refresh(item)
    return item


@router.post("/perfiles/{perfil_id}/requisitos", status_code=201)
async def agregar_requisito(perfil_id: int, payload: RequisitoIn, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    perfil = await _get(db, RrhhPerfilPuesto, perfil_id)
    competencia = await _get(db, RrhhCompetencia, payload.competencia_id)
    if not competencia.activo:
        raise HTTPException(409, "No se puede asignar una competencia inactiva")
    escala = await _get(db, RrhhEscalaCompetencia, payload.escala_id)
    nivel = await _get(db, RrhhNivelEscala, payload.nivel_requerido_id)
    if nivel.escala_id != escala.id:
        raise HTTPException(422, "El nivel seleccionado no pertenece a la escala")
    existente = (await db.exec(select(RrhhPerfilPuestoCompetencia).where(
        RrhhPerfilPuestoCompetencia.perfil_puesto_id == perfil_id,
        RrhhPerfilPuestoCompetencia.competencia_id == payload.competencia_id,
    ))).first()
    if existente:
        raise HTTPException(409, "Esta competencia ya está asignada al perfil del puesto")
    item = RrhhPerfilPuestoCompetencia(perfil_puesto_id=perfil_id, **payload.model_dump())
    db.add(item)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, "Esta competencia ya está asignada al perfil del puesto") from exc
    await _sincronizar_empleados_puesto(db, perfil.puesto_id)
    await db.commit()
    await db.refresh(item)
    return item


@router.delete("/perfiles/{perfil_id}/requisitos/{requisito_id}")
async def quitar_requisito(perfil_id: int, requisito_id: int, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    perfil = await _get(db, RrhhPerfilPuesto, perfil_id)
    requisito = await _get(db, RrhhPerfilPuestoCompetencia, requisito_id)
    if requisito.perfil_puesto_id != perfil_id:
        raise HTTPException(404, "El requisito no pertenece al perfil de este puesto")
    await db.delete(requisito)
    await _sincronizar_empleados_puesto(db, perfil.puesto_id)
    await db.commit()
    return {"ok": True}


@router.get("/perfiles/{perfil_id}")
async def detalle_perfil(perfil_id: int, db: AsyncSession = Depends(get_session)):
    perfil = await _get(db, RrhhPerfilPuesto, perfil_id)
    requisitos = (await db.exec(select(RrhhPerfilPuestoCompetencia).where(
        RrhhPerfilPuestoCompetencia.perfil_puesto_id == perfil_id
    ).order_by(RrhhPerfilPuestoCompetencia.competencia_id))).all()
    return {"perfil": perfil, "requisitos": requisitos}


@router.put("/perfiles/{perfil_id}")
async def actualizar_perfil(perfil_id: int, payload: PerfilUpdate, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    perfil = await _get(db, RrhhPerfilPuesto, perfil_id)
    perfil.observaciones = payload.observaciones
    await db.commit()
    await db.refresh(perfil)
    return perfil


@router.get("/perfiles")
async def listar_perfiles(puesto_id: Optional[int] = None, db: AsyncSession = Depends(get_session)):
    stmt = select(RrhhPerfilPuesto)
    if puesto_id:
        stmt = stmt.where(RrhhPerfilPuesto.puesto_id == puesto_id)
    return (await db.exec(stmt.order_by(RrhhPerfilPuesto.puesto_id))).all()


@router.post("/empleados/{empleado_id}/sincronizar-puesto")
async def sincronizar_competencias_puesto(
    empleado_id: int, _user=Depends(permiso), db: AsyncSession = Depends(get_session)
):
    """Asigna al empleado las competencias del perfil de su puesto vigente."""
    empleado = await _get(db, RrhhEmpleado, empleado_id)
    contrato = (await contratos_vigentes(db, [empleado_id], date.today())).get(empleado_id)
    puesto_id = contrato.puesto_id if contrato else empleado.puesto_id
    resultado = await sincronizar_competencias_empleado(db, empleado_id, puesto_id)
    await db.commit()
    return resultado


@router.get("/empleados/{empleado_id}")
async def perfil_competencias_empleado(empleado_id: int, db: AsyncSession = Depends(get_session)):
    empleado = await _get(db, RrhhEmpleado, empleado_id)
    contrato = (await contratos_vigentes(db, [empleado_id], date.today())).get(empleado_id)
    puesto_id = contrato.puesto_id if contrato else empleado.puesto_id
    if not puesto_id:
        return []
    perfil = (await db.exec(select(RrhhPerfilPuesto).where(
        RrhhPerfilPuesto.puesto_id == puesto_id
    ))).first()
    if not perfil:
        return []
    requisitos = (await db.exec(select(RrhhPerfilPuestoCompetencia).where(
        RrhhPerfilPuestoCompetencia.perfil_puesto_id == perfil.id
    ))).all()
    filas = (await db.exec(select(RrhhCompetenciaEmpleado).where(
        RrhhCompetenciaEmpleado.empleado_id == empleado_id,
        RrhhCompetenciaEmpleado.activo.is_(True),
        RrhhCompetenciaEmpleado.competencia_id.in_([r.competencia_id for r in requisitos]),
    ).order_by(RrhhCompetenciaEmpleado.competencia_id))).all() if requisitos else []
    por_id = {r.competencia_id: r for r in requisitos}
    resultado = []
    for item in filas:
        requisito = por_id[item.competencia_id]
        nivel_requerido = await _get(db, RrhhNivelEscala, requisito.nivel_requerido_id)
        resultado.append({
            **item.model_dump(),
            "nivel_requerido_id": requisito.nivel_requerido_id,
            "nivel_requerido": nivel_requerido.etiqueta,
            "escala_id": requisito.escala_id,
            "perfil_id": perfil.id,
        })
    return resultado


@router.post("/empleados/{empleado_id}", status_code=201)
async def registrar_competencia_empleado(empleado_id: int, payload: ValoracionIn, _user=Depends(permiso), db: AsyncSession = Depends(get_session)):
    empleado = await _get(db, RrhhEmpleado, empleado_id)
    contrato = (await contratos_vigentes(db, [empleado_id], date.today())).get(empleado_id)
    puesto_id = contrato.puesto_id if contrato else empleado.puesto_id
    perfil = (await db.exec(select(RrhhPerfilPuesto).where(
        RrhhPerfilPuesto.puesto_id == puesto_id
    ))).first() if puesto_id else None
    requisito = (await db.exec(select(RrhhPerfilPuestoCompetencia).where(
        RrhhPerfilPuestoCompetencia.perfil_puesto_id == perfil.id,
        RrhhPerfilPuestoCompetencia.competencia_id == payload.competencia_id,
    ))).first() if perfil else None
    if not requisito:
        raise HTTPException(409, "La competencia no pertenece al perfil vigente del puesto")
    await _get(db, RrhhCompetencia, payload.competencia_id)
    escala = await _get(db, RrhhEscalaCompetencia, payload.escala_id)
    if requisito.escala_id != payload.escala_id:
        raise HTTPException(422, "La escala debe coincidir con la definida en el perfil del puesto")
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
async def brecha_competencias_empleado(
    empleado_id: int,
    usuario: dict = Depends(require_funcionalidad("rrhh_competencias")),
    db: AsyncSession = Depends(get_session),
):
    """Compara valoración vigente con el perfil de puesto vigente."""
    empleado = await _get(db, RrhhEmpleado, empleado_id)
    contrato = (await contratos_vigentes(db, [empleado_id], date.today())).get(empleado_id)
    puesto_id = contrato.puesto_id if contrato else empleado.puesto_id
    if not puesto_id:
        return {"empleado_id": empleado_id, "perfil": None, "resumen": {
            "total": 0, "cubiertas": 0, "brechas": 0, "sin_valoracion": 0,
            "no_comparables": 0, "porcentaje_cobertura": 0,
        }, "brechas": []}

    perfil = (await db.exec(
        select(RrhhPerfilPuesto).where(RrhhPerfilPuesto.puesto_id == puesto_id)
    )).first()
    if not perfil:
        return {"empleado_id": empleado_id, "perfil": None, "resumen": {
            "total": 0, "cubiertas": 0, "brechas": 0, "sin_valoracion": 0,
            "no_comparables": 0, "porcentaje_cobertura": 0,
        }, "brechas": []}

    requisitos = (await db.exec(
        select(RrhhPerfilPuestoCompetencia).where(
            RrhhPerfilPuestoCompetencia.perfil_puesto_id == perfil.id
        )
    )).all()
    valoraciones = (await db.exec(
        select(RrhhCompetenciaEmpleado).where(
            RrhhCompetenciaEmpleado.empleado_id == empleado_id,
            RrhhCompetenciaEmpleado.activo.is_(True),
        ).order_by(
            RrhhCompetenciaEmpleado.fecha_valoracion.desc().nullslast(),
            RrhhCompetenciaEmpleado.created_at.desc(),
        )
    )).all()

    resultado = []
    for requisito in requisitos:
        valoracion = next((v for v in valoraciones
            if v.competencia_id == requisito.competencia_id
            and v.estado_valoracion == "VIGENTE"
            and v.escala_id == requisito.escala_id), None)
        competencia = await _get(db, RrhhCompetencia, requisito.competencia_id)
        nivel_requerido = await _get(db, RrhhNivelEscala, requisito.nivel_requerido_id)
        nivel_actual = await db.get(RrhhNivelEscala, valoracion.nivel_id) if valoracion and valoracion.nivel_id else None
        tipo_brecha = "SIN_VALORACION"
        diferencia = None
        comparabilidad = "SIN_VALORACION"
        if valoracion:
            comparabilidad = "NO_COMPARABLE"
            tipo_brecha = "NO_COMPARABLE"
            if nivel_actual and nivel_actual.escala_id == requisito.escala_id:
                # El orden representa progresión incluso en escalas cualitativas.
                diferencia = nivel_actual.orden - nivel_requerido.orden
                comparabilidad = "COMPARABLE"
                tipo_brecha = "CUBIERTA" if diferencia >= 0 else "BRECHA"
        cursos = (await db.exec(
            select(RrhhCurso).join(
                RrhhCursoCompetencia,
                RrhhCursoCompetencia.curso_id == RrhhCurso.id,
            ).where(
                RrhhCursoCompetencia.competencia_id == requisito.competencia_id,
                RrhhCursoCompetencia.escala_id == requisito.escala_id,
                RrhhCurso.activo.is_(True),
            ).order_by(RrhhCurso.nombre)
        )).all()
        resultado.append({
            "competencia_id": requisito.competencia_id,
            "competencia": competencia.nombre,
            "codigo": competencia.codigo,
            "escala_id": requisito.escala_id,
            "nivel_requerido_id": requisito.nivel_requerido_id,
            "nivel_requerido": nivel_requerido.etiqueta,
            "nivel_actual_id": nivel_actual.id if nivel_actual else None,
            "nivel_actual": nivel_actual.etiqueta if nivel_actual else None,
            "estado_valoracion": valoracion.estado_valoracion if valoracion else "NO_EVALUADO",
            "comparabilidad": comparabilidad,
            "tipo_brecha": tipo_brecha,
            "brecha_niveles": diferencia,
            "brecha_numerica": (
                nivel_actual.valor - nivel_requerido.valor
                if nivel_actual and nivel_actual.valor is not None
                and nivel_requerido.valor is not None else None
            ),
            "obligatoria": requisito.obligatoria,
            "peso": requisito.peso,
            "criticidad": requisito.criticidad,
            "cursos_recomendados": [
                {"id": curso.id, "codigo": curso.codigo, "nombre": curso.nombre}
                for curso in cursos
            ],
        })

    total = len(resultado)
    cubiertas = sum(1 for item in resultado if item["tipo_brecha"] == "CUBIERTA")
    brechas = sum(1 for item in resultado if item["tipo_brecha"] == "BRECHA")
    sin_valoracion = sum(1 for item in resultado if item["tipo_brecha"] == "SIN_VALORACION")
    no_comparables = sum(1 for item in resultado if item["tipo_brecha"] == "NO_COMPARABLE")
    evaluables = total - no_comparables
    return {
        "empleado_id": empleado_id,
        "perfil": {"id": perfil.id, "puesto_id": perfil.puesto_id},
        "resumen": {
            "total": total, "cubiertas": cubiertas, "brechas": brechas,
            "sin_valoracion": sin_valoracion, "no_comparables": no_comparables,
            "porcentaje_cobertura": round(cubiertas * 100 / evaluables, 2) if evaluables else 0,
        },
        "brechas": resultado,
    }


@router.post("/empleados/{empleado_id}/pdi/generar-desde-brechas", status_code=201)
async def generar_pdi_desde_brechas(
    empleado_id: int,
    payload: PdiDesdeBrechasIn,
    usuario: dict = Depends(require_funcionalidad("rrhh_pdi_admin")),
    db: AsyncSession = Depends(get_session),
):
    """Crea un PDI borrador con competencias y actividades elegidas por RR.HH."""
    await _assert_pdi_employee_scope(db, usuario, empleado_id)
    empleado = await _get(db, RrhhEmpleado, empleado_id)
    hoy = date.today()
    if payload.fecha_fin and payload.fecha_fin < payload.fecha_inicio:
        raise HTTPException(422, "La fecha final no puede ser anterior al inicio")
    if not payload.objetivo_general.strip():
        raise HTTPException(422, "El objetivo general no puede estar vacío")
    contrato = (await contratos_vigentes(db, [empleado_id], hoy)).get(empleado_id)
    puesto_id = contrato.puesto_id if contrato else empleado.puesto_id
    if not puesto_id:
        raise HTTPException(409, "El empleado no tiene un puesto asignado")
    perfil = (await db.exec(select(RrhhPerfilPuesto).where(
        RrhhPerfilPuesto.puesto_id == puesto_id
    ))).first()
    if not perfil:
        raise HTTPException(409, "El puesto no tiene un perfil de competencias vigente")
    existente = (await db.exec(select(RrhhPlanDesarrollo).where(
        RrhhPlanDesarrollo.empleado_id == empleado_id,
        RrhhPlanDesarrollo.estado.in_(["BORRADOR", "ACTIVO"]),
        RrhhPlanDesarrollo.perfil_puesto_snapshot["puesto_id"].astext == str(puesto_id),
    ))).first()
    if existente:
        raise HTTPException(409, "Ya existe un PDI abierto para este empleado")

    requisitos = (await db.exec(select(RrhhPerfilPuestoCompetencia).where(
        RrhhPerfilPuestoCompetencia.perfil_puesto_id == perfil.id
    ))).all()
    por_competencia = {item.competencia_id: item for item in requisitos}
    ids = [item.competencia_id for item in payload.competencias]
    if len(ids) != len(set(ids)):
        raise HTTPException(422, "No repitas competencias en la selección")
    valoraciones = (await db.exec(select(RrhhCompetenciaEmpleado).where(
        RrhhCompetenciaEmpleado.empleado_id == empleado_id,
        RrhhCompetenciaEmpleado.activo.is_(True),
    ))).all()
    valoraciones = sorted(valoraciones, key=lambda item: (
        item.fecha_valoracion or date.min, item.updated_at or item.created_at,
    ), reverse=True)
    acciones_data = []
    for seleccion in payload.competencias:
        requisito = por_competencia.get(seleccion.competencia_id)
        if requisito is None:
            raise HTTPException(422, f"La competencia {seleccion.competencia_id} no pertenece al perfil vigente")
        valoracion = next((v for v in valoraciones if
            v.competencia_id == requisito.competencia_id and
            v.escala_id == requisito.escala_id and v.estado_valoracion == "VIGENTE"), None)
        nivel_actual = await db.get(RrhhNivelEscala, valoracion.nivel_id) if valoracion and valoracion.nivel_id else None
        if valoracion and (nivel_actual is None or nivel_actual.escala_id != requisito.escala_id):
            raise HTTPException(409, f"La competencia {seleccion.competencia_id} no es comparable con la escala del perfil")
        nivel_objetivo = await _get(db, RrhhNivelEscala, requisito.nivel_requerido_id)
        if nivel_actual and nivel_actual.escala_id == requisito.escala_id and nivel_actual.orden >= nivel_objetivo.orden:
            raise HTTPException(409, f"La competencia {seleccion.competencia_id} ya está cubierta; actualiza el análisis")
        competencia = await _get(db, RrhhCompetencia, requisito.competencia_id)
        curso_rel = (await db.exec(select(RrhhCursoCompetencia).join(
            RrhhCurso, RrhhCurso.id == RrhhCursoCompetencia.curso_id
        ).where(
            RrhhCursoCompetencia.competencia_id == requisito.competencia_id,
            RrhhCursoCompetencia.escala_id == requisito.escala_id,
            RrhhCurso.activo.is_(True),
        ).order_by(RrhhCurso.nombre))).first()
        for actividad in seleccion.actividades:
            if not actividad.descripcion.strip():
                raise HTTPException(422, "La descripción de cada actividad es obligatoria")
            if actividad.fecha_objetivo and actividad.fecha_objetivo < payload.fecha_inicio:
                raise HTTPException(422, "La fecha objetivo no puede ser anterior al inicio del PDI")
            if payload.fecha_fin and actividad.fecha_objetivo and actividad.fecha_objetivo > payload.fecha_fin:
                raise HTTPException(422, "La fecha objetivo de una actividad supera la fecha final del PDI")
            acciones_data.append({
                "descripcion": actividad.descripcion.strip(),
                "competencia_id": competencia.id,
                "curso_id": curso_rel.curso_id if curso_rel else None,
                "fecha_objetivo": actividad.fecha_objetivo,
                "estado": "PENDIENTE",
            })
    if not acciones_data:
        raise HTTPException(422, "Añade al menos una actividad para crear el PDI")
    plan = RrhhPlanDesarrollo(
        empleado_id=empleado_id, fecha_inicio=payload.fecha_inicio,
        fecha_fin=payload.fecha_fin, estado="BORRADOR",
        objetivo_general=payload.objetivo_general.strip(),
        perfil_puesto_snapshot={
            "perfil_puesto_id": perfil.id, "puesto_id": perfil.puesto_id,
            "observaciones": perfil.observaciones, "capturado_en": hoy.isoformat(),
            "requisitos": await _snapshot_requisitos_perfil(db, requisitos),
        },
    )
    db.add(plan)
    await db.flush()
    acciones = [RrhhAccionDesarrollo(plan_id=plan.id, **data) for data in acciones_data]
    db.add_all(acciones)
    await db.commit()
    await db.refresh(plan)
    return {"plan": plan, "acciones_creadas": len(acciones)}



