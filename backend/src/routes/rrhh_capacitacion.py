"""API de Gestión de Capacitación RRHH (Fase 2, sin sesiones)."""
from datetime import date
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.database.connection import get_session
from src.models import (
    RrhhCurso, RrhhCursoCompetencia, RrhhInstructor, RrhhConvocatoria,
    RrhhConvocatoriaInstructor, RrhhInscripcionCapacitacion,
    RrhhAsistenciaConvocatoria,
    RrhhResultadoCapacitacion, RrhhCertificacionEmpleado,
    RrhhPlanDesarrollo, RrhhAccionDesarrollo, RrhhEmpleado, Cliente,
    RrhhCompetencia, RrhhEscalaCompetencia, RrhhNivelEscala, Moneda,
    RrhhPerfilPuesto, RrhhPerfilPuestoCompetencia,
    Usuario, Funcionalidad, GrupoFuncionalidad,
)
from src.utils.auth import require_funcionalidad, verify_auth

router = APIRouter(prefix="/rrhh/capacitacion", tags=["rrhh-capacitacion"],
                   dependencies=[Depends(verify_auth)])


class CursoIn(BaseModel):
    codigo: str = Field(min_length=2, max_length=30)
    nombre: str = Field(min_length=2, max_length=180)
    descripcion: Optional[str] = None
    objetivos: Optional[str] = None
    modalidad: str = "PRESENCIAL"
    duracion_horas: Decimal = Field(gt=0, max_digits=8, decimal_places=2)
    requisitos: Optional[str] = None


class CursoCompetenciaIn(BaseModel):
    competencia_id: int
    escala_id: int
    nivel_objetivo_id: int


class InstructorIn(BaseModel):
    tipo: str
    empleado_id: Optional[int] = None
    proveedor_id: Optional[int] = None
    nombre: Optional[str] = Field(default=None, max_length=160)
    email: Optional[str] = Field(default=None, max_length=120)
    telefono: Optional[str] = Field(default=None, max_length=30)
    especialidad: Optional[str] = Field(default=None, max_length=180)


class ConvocatoriaIn(BaseModel):
    codigo: str = Field(min_length=2, max_length=35)
    curso_id: int
    nombre: str = Field(min_length=2, max_length=180)
    modalidad: str = "PRESENCIAL"
    fecha_inicio: date
    fecha_fin: date
    cupo: Optional[int] = Field(default=None, gt=0)
    lugar: Optional[str] = None
    enlace: Optional[str] = None
    costo_previsto: Optional[Decimal] = Field(default=None, ge=0, max_digits=14, decimal_places=2)
    moneda_id: Optional[int] = None
    responsable_empleado_id: Optional[int] = None
    observaciones: Optional[str] = None


class InscripcionIn(BaseModel):
    empleado_id: int
    origen: str = "SOLICITUD"
    justificacion: Optional[str] = None
    solicitante_empleado_id: Optional[int] = None


class AsistenciaIn(BaseModel):
    estado: str
    observaciones: Optional[str] = None
    registrado_por: Optional[int] = None


class ResultadoIn(BaseModel):
    resultado: str
    metodo_evaluacion: Optional[str] = None
    puntuacion: Optional[Decimal] = None
    escala_puntuacion: Optional[str] = None
    observaciones: Optional[str] = None
    evaluador_empleado_id: Optional[int] = None
    fecha_evaluacion: Optional[date] = None


class PdiIn(BaseModel):
    empleado_id: int
    fecha_inicio: date
    fecha_fin: Optional[date] = None
    objetivo_general: Optional[str] = None
    responsable_empleado_id: Optional[int] = None


class AccionIn(BaseModel):
    descripcion: str
    curso_id: Optional[int] = None
    convocatoria_id: Optional[int] = None
    competencia_id: Optional[int] = None
    fecha_objetivo: Optional[date] = None


class CertificadoIn(BaseModel):
    empleado_id: int
    inscripcion_id: Optional[int] = None
    codigo_certificado: str
    emisor: str
    fecha_emision: date
    fecha_vencimiento: Optional[date] = None
    referencia_documento: Optional[str] = None
    observaciones: Optional[str] = None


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


async def _department_scope(db: AsyncSession, usuario: dict, admin_permission: str):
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
    if admin_permission in permissions:
        return None
    actor = (await db.exec(select(RrhhEmpleado).where(
        RrhhEmpleado.carnet_identidad == account.ci
    ))).first()
    if actor is None or actor.departamento_id is None:
        raise HTTPException(403, "El usuario no tiene un expediente de empleado y departamento asignado.")
    return actor.departamento_id


async def _assert_employee_scope(
    db: AsyncSession, usuario: dict, empleado_id: int, admin_permission: str,
):
    target = await _get(db, RrhhEmpleado, empleado_id)
    department_id = await _department_scope(db, usuario, admin_permission)
    if department_id is not None and target.departamento_id != department_id:
        raise HTTPException(403, "No tiene acceso al expediente de otro departamento.")



def _permission(code: str):
    return require_funcionalidad(code)


@router.get("/cursos")
async def listar_cursos(buscar: Optional[str] = None, activo: Optional[bool] = True,
                        _=Depends(_permission("rrhh_cursos")),
                        db: AsyncSession = Depends(get_session)):
    stmt = select(RrhhCurso)
    if buscar:
        stmt = stmt.where(RrhhCurso.nombre.ilike(f"%{buscar}%") | RrhhCurso.codigo.ilike(f"%{buscar}%"))
    if activo is not None:
        stmt = stmt.where(RrhhCurso.activo == activo)
    return (await db.exec(stmt.order_by(RrhhCurso.nombre))).all()


@router.post("/cursos", status_code=201)
async def crear_curso(payload: CursoIn, _=Depends(_permission("rrhh_cursos_admin")),
                      db: AsyncSession = Depends(get_session)):
    data = payload.model_dump()
    data["codigo"] = data["codigo"].strip().upper()
    data["nombre"] = data["nombre"].strip()
    data["modalidad"] = data["modalidad"].upper()
    if data["modalidad"] not in {"PRESENCIAL", "DISTANCIA", "MIXTA"}:
        raise HTTPException(422, "Modalidad no válida")
    if (await db.exec(select(RrhhCurso).where(RrhhCurso.codigo == data["codigo"]))).first():
        raise HTTPException(409, "El código del curso ya existe")
    item = RrhhCurso(**data)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.put("/cursos/{curso_id}")
async def actualizar_curso(curso_id: int, payload: CursoIn, _=Depends(_permission("rrhh_cursos_admin")),
                           db: AsyncSession = Depends(get_session)):
    item = await _get(db, RrhhCurso, curso_id)
    data = payload.model_dump()
    data["codigo"] = data["codigo"].strip().upper()
    data["nombre"] = data["nombre"].strip()
    data["modalidad"] = data["modalidad"].upper()
    if data["modalidad"] not in {"PRESENCIAL", "DISTANCIA", "MIXTA"}:
        raise HTTPException(422, "Modalidad no válida")
    duplicate = (await db.exec(select(RrhhCurso).where(RrhhCurso.codigo == data["codigo"], RrhhCurso.id != curso_id))).first()
    if duplicate:
        raise HTTPException(409, "El código del curso ya existe")
    for key, value in data.items():
        setattr(item, key, value)
    await db.commit()
    await db.refresh(item)
    return item


@router.post("/cursos/{curso_id}/desactivar")
async def desactivar_curso(curso_id: int, _=Depends(_permission("rrhh_cursos_admin")),
                           db: AsyncSession = Depends(get_session)):
    item = await _get(db, RrhhCurso, curso_id)
    item.activo = False
    await db.commit()
    return {"ok": True, "activo": False}


@router.get("/cursos/{curso_id}/competencias")
async def listar_curso_competencias(curso_id: int, _=Depends(_permission("rrhh_cursos")), db: AsyncSession = Depends(get_session)):
    await _get(db, RrhhCurso, curso_id)
    return (await db.exec(select(RrhhCursoCompetencia).where(RrhhCursoCompetencia.curso_id == curso_id))).all()


@router.post("/cursos/{curso_id}/competencias", status_code=201)
async def agregar_curso_competencia(curso_id: int, payload: CursoCompetenciaIn,
                                    _=Depends(_permission("rrhh_cursos_admin")),
                                    db: AsyncSession = Depends(get_session)):
    await _get(db, RrhhCurso, curso_id)
    await _get(db, RrhhCompetencia, payload.competencia_id)
    escala = await _get(db, RrhhEscalaCompetencia, payload.escala_id)
    nivel = await _get(db, RrhhNivelEscala, payload.nivel_objetivo_id)
    if nivel.escala_id != escala.id:
        raise HTTPException(422, "El nivel objetivo no pertenece a la escala")
    if (await db.exec(select(RrhhCursoCompetencia).where(
        RrhhCursoCompetencia.curso_id == curso_id,
        RrhhCursoCompetencia.competencia_id == payload.competencia_id))).first():
        raise HTTPException(409, "La competencia ya está asociada al curso")
    item = RrhhCursoCompetencia(curso_id=curso_id, **payload.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.get("/instructores")
async def listar_instructores(_=Depends(_permission("rrhh_capacitacion")), db: AsyncSession = Depends(get_session)):
    return (await db.exec(select(RrhhInstructor).where(RrhhInstructor.activo.is_(True)).order_by(RrhhInstructor.nombre))).all()


@router.post("/instructores", status_code=201)
async def crear_instructor(payload: InstructorIn, _=Depends(_permission("rrhh_capacitacion_admin")),
                           db: AsyncSession = Depends(get_session)):
    data = payload.model_dump()
    data["tipo"] = data["tipo"].upper()
    if data["tipo"] == "INTERNO":
        if not data["empleado_id"]:
            raise HTTPException(422, "Seleccione el empleado")
        empleado = await _get(db, RrhhEmpleado, data["empleado_id"])
        data["nombre"] = f"{empleado.nombre} {empleado.apellido}"
        data["proveedor_id"] = None
    elif data["tipo"] == "EXTERNO":
        if data["empleado_id"] is not None or not data["nombre"]:
            raise HTTPException(422, "El instructor externo requiere nombre y no puede vincularse como empleado")
        if data["proveedor_id"]:
            proveedor = await _get(db, Cliente, data["proveedor_id"])
            if proveedor.tipo_relacion not in {"PROVEEDOR", "AMBAS"} or proveedor.estado != "ACTIVO":
                raise HTTPException(422, "El tercero seleccionado no es un proveedor activo")
    else:
        raise HTTPException(422, "Tipo debe ser INTERNO o EXTERNO")
    item = RrhhInstructor(**data)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.post("/instructores/{instructor_id}/desactivar")
async def desactivar_instructor(
    instructor_id: int, _=Depends(_permission("rrhh_capacitacion_admin")),
    db: AsyncSession = Depends(get_session),
):
    item = await _get(db, RrhhInstructor, instructor_id)
    item.activo = False
    await db.commit()
    return {"ok": True, "activo": False}


@router.post("/convocatorias", status_code=201)
async def crear_convocatoria(payload: ConvocatoriaIn, _=Depends(_permission("rrhh_capacitacion_admin")),
                             db: AsyncSession = Depends(get_session)):
    await _get(db, RrhhCurso, payload.curso_id)
    if payload.fecha_fin < payload.fecha_inicio:
        raise HTTPException(422, "La fecha final no puede ser anterior a la inicial")
    if payload.modalidad.upper() not in {"PRESENCIAL", "DISTANCIA", "MIXTA", "AUTOSUPERACION"}:
        raise HTTPException(422, "Modalidad no válida")
    if payload.costo_previsto is not None and payload.moneda_id is None:
        raise HTTPException(422, "Debe seleccionar la moneda del costo previsto")
    if payload.moneda_id is not None:
        await _get(db, Moneda, payload.moneda_id)
    if (await db.exec(select(RrhhConvocatoria).where(RrhhConvocatoria.codigo == payload.codigo.upper()))).first():
        raise HTTPException(409, "El código de convocatoria ya existe")
    item = RrhhConvocatoria(**{**payload.model_dump(), "codigo": payload.codigo.upper(),
                               "modalidad": payload.modalidad.upper()})
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.get("/convocatorias")
async def listar_convocatorias(estado: Optional[str] = None, _=Depends(_permission("rrhh_capacitacion")), db: AsyncSession = Depends(get_session)):
    stmt = select(RrhhConvocatoria)
    if estado:
        stmt = stmt.where(RrhhConvocatoria.estado == estado.upper())
    return (await db.exec(stmt.order_by(RrhhConvocatoria.fecha_inicio.desc()))).all()


@router.post("/convocatorias/{convocatoria_id}/estado")
async def cambiar_estado_convocatoria(convocatoria_id: int, estado: str,
                                      _=Depends(_permission("rrhh_capacitacion_admin")),
                                      db: AsyncSession = Depends(get_session)):
    item = await _get(db, RrhhConvocatoria, convocatoria_id)
    transiciones = {"BORRADOR": {"PENDIENTE_APROBACION", "CANCELADA"},
                   "PENDIENTE_APROBACION": {"APROBADA", "CANCELADA"},
                   "APROBADA": {"ABIERTA", "CANCELADA"},
                   "ABIERTA": {"EN_CURSO", "CANCELADA"},
                   "EN_CURSO": {"FINALIZADA", "CANCELADA"}}
    nuevo = estado.upper()
    if nuevo not in transiciones.get(item.estado, set()):
        raise HTTPException(409, f"No se permite pasar de {item.estado} a {nuevo}")
    item.estado = nuevo
    await db.commit()
    return {"ok": True, "estado": item.estado}


@router.post("/convocatorias/{convocatoria_id}/instructores", status_code=201)
async def asignar_instructor(convocatoria_id: int, instructor_id: int, tipo_instructor: str = "INSTRUCTOR",
                             _=Depends(_permission("rrhh_capacitacion_admin")),
                             db: AsyncSession = Depends(get_session)):
    await _get(db, RrhhConvocatoria, convocatoria_id)
    instructor = await _get(db, RrhhInstructor, instructor_id)
    if not instructor.activo:
        raise HTTPException(409, "El instructor está inactivo")
    rol = tipo_instructor.strip().upper()
    if rol not in {"COORDINADOR", "EVALUADOR", "INSTRUCTOR"}:
        raise HTTPException(422, "Tipo de instructor no válido")
    item = RrhhConvocatoriaInstructor(
        convocatoria_id=convocatoria_id, instructor_id=instructor_id, tipo_instructor=rol
    )
    db.add(item)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "El instructor ya está asignado")
    return {"ok": True}


@router.get("/convocatorias/{convocatoria_id}/instructores")
async def listar_instructores_convocatoria(
    convocatoria_id: int, _=Depends(_permission("rrhh_capacitacion")), db: AsyncSession = Depends(get_session),
):
    await _get(db, RrhhConvocatoria, convocatoria_id)
    stmt = (
        select(RrhhConvocatoriaInstructor, RrhhInstructor)
        .join(RrhhInstructor,
              RrhhConvocatoriaInstructor.instructor_id == RrhhInstructor.id)
        .where(RrhhConvocatoriaInstructor.convocatoria_id == convocatoria_id)
        .order_by(RrhhInstructor.nombre)
    )
    rows = (await db.exec(stmt)).all()
    return [
        {
            "id": assignment.id,
            "instructor_id": instructor.id,
            "nombre": instructor.nombre,
            "tipo": instructor.tipo,
            "tipo_instructor": assignment.tipo_instructor,
            "especialidad": instructor.especialidad,
        }
        for assignment, instructor in rows
    ]


@router.post("/convocatorias/{convocatoria_id}/inscripciones", status_code=201)
async def inscribir_empleado(convocatoria_id: int, payload: InscripcionIn,
                             _=Depends(_permission("rrhh_capacitacion_admin")),
                             db: AsyncSession = Depends(get_session)):
    convocatoria = await _get(db, RrhhConvocatoria, convocatoria_id)
    await _get(db, RrhhEmpleado, payload.empleado_id)
    if convocatoria.estado not in {"ABIERTA", "APROBADA"}:
        raise HTTPException(409, "La convocatoria no admite inscripciones")
    if (await db.exec(select(RrhhInscripcionCapacitacion).where(
        RrhhInscripcionCapacitacion.convocatoria_id == convocatoria_id,
        RrhhInscripcionCapacitacion.empleado_id == payload.empleado_id))).first():
        raise HTTPException(409, "El empleado ya tiene una inscripción en esta convocatoria")
    if convocatoria.cupo is not None:
        ocupadas = await db.exec(select(func.count()).select_from(RrhhInscripcionCapacitacion).where(
            RrhhInscripcionCapacitacion.convocatoria_id == convocatoria_id,
            RrhhInscripcionCapacitacion.estado.in_(["APROBADA", "CONFIRMADA", "COMPLETADA"])))
        if ocupadas.one() >= convocatoria.cupo:
            raise HTTPException(409, "La convocatoria alcanzó su cupo")
    item = RrhhInscripcionCapacitacion(convocatoria_id=convocatoria_id, **payload.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.get("/convocatorias/{convocatoria_id}/inscripciones")
async def listar_inscripciones(convocatoria_id: int, usuario: dict = Depends(_permission("rrhh_capacitacion")), db: AsyncSession = Depends(get_session)):
    await _get(db, RrhhConvocatoria, convocatoria_id)
    department_id = await _department_scope(db, usuario, "rrhh_capacitacion_admin")
    stmt = select(RrhhInscripcionCapacitacion).where(RrhhInscripcionCapacitacion.convocatoria_id == convocatoria_id)
    if department_id is not None:
        stmt = stmt.join(RrhhEmpleado, RrhhEmpleado.id == RrhhInscripcionCapacitacion.empleado_id).where(RrhhEmpleado.departamento_id == department_id)
    return (await db.exec(stmt.order_by(RrhhInscripcionCapacitacion.fecha_solicitud.desc()))).all()


@router.post("/inscripciones/{inscripcion_id}/decision")
async def decidir_inscripcion(inscripcion_id: int, aprobada: bool, aprobador_empleado_id: Optional[int] = None,
                              usuario: dict = Depends(_permission("rrhh_capacitacion_aprobar")),
                              db: AsyncSession = Depends(get_session)):
    item = await _get(db, RrhhInscripcionCapacitacion, inscripcion_id)
    await _assert_employee_scope(db, usuario, item.empleado_id, "rrhh_capacitacion_admin")
    if item.estado not in {"PENDIENTE_APROBACION", "PROPUESTA"}:
        raise HTTPException(409, "La inscripción ya fue decidida")
    item.estado = "APROBADA" if aprobada else "RECHAZADA"
    item.aprobador_empleado_id = aprobador_empleado_id
    item.fecha_decision = date.today()
    await db.commit()
    await db.refresh(item)
    return item


@router.put("/convocatorias/{convocatoria_id}/inscripciones/{inscripcion_id}/asistencia")
async def registrar_asistencia(
    convocatoria_id: int, inscripcion_id: int, payload: AsistenciaIn,
    usuario: dict = Depends(_permission("rrhh_capacitacion_impartir")),
    db: AsyncSession = Depends(get_session),
):
    await _get(db, RrhhConvocatoria, convocatoria_id)
    inscripcion = await _get(db, RrhhInscripcionCapacitacion, inscripcion_id)
    await _assert_employee_scope(db, usuario, inscripcion.empleado_id, "rrhh_capacitacion_admin")
    if inscripcion.convocatoria_id != convocatoria_id:
        raise HTTPException(422, "La inscripción no pertenece a esta convocatoria")
    estado = payload.estado.strip().upper()
    if estado not in {"PRESENTE", "AUSENTE", "JUSTIFICADO", "TARDANZA", "NO_APLICA"}:
        raise HTTPException(422, "Estado de asistencia no válido")
    item = (await db.exec(select(RrhhAsistenciaConvocatoria).where(
        RrhhAsistenciaConvocatoria.convocatoria_id == convocatoria_id,
        RrhhAsistenciaConvocatoria.inscripcion_id == inscripcion_id,
    ))).first()
    if item is None:
        item = RrhhAsistenciaConvocatoria(
            convocatoria_id=convocatoria_id,
            inscripcion_id=inscripcion_id,
            estado=estado,
            observaciones=payload.observaciones,
            registrado_por=payload.registrado_por,
        )
    else:
        item.estado = estado
        item.observaciones = payload.observaciones
        item.registrado_por = payload.registrado_por
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.get("/convocatorias/{convocatoria_id}/asistencias")
async def listar_asistencias_convocatoria(
    convocatoria_id: int,
    usuario: dict = Depends(_permission("rrhh_capacitacion")),
    db: AsyncSession = Depends(get_session),
):
    await _get(db, RrhhConvocatoria, convocatoria_id)
    department_id = await _department_scope(db, usuario, "rrhh_capacitacion_admin")
    stmt = (
        select(RrhhAsistenciaConvocatoria)
        .join(RrhhInscripcionCapacitacion,
              RrhhInscripcionCapacitacion.id == RrhhAsistenciaConvocatoria.inscripcion_id)
        .join(RrhhEmpleado, RrhhEmpleado.id == RrhhInscripcionCapacitacion.empleado_id)
        .where(RrhhAsistenciaConvocatoria.convocatoria_id == convocatoria_id)
    )
    if department_id is not None:
        stmt = stmt.where(RrhhEmpleado.departamento_id == department_id)
    return (await db.exec(stmt.order_by(RrhhAsistenciaConvocatoria.id))).all()


@router.put("/inscripciones/{inscripcion_id}/resultado")
async def guardar_resultado(inscripcion_id: int, payload: ResultadoIn,
                            usuario: dict = Depends(_permission("rrhh_capacitacion_impartir")),
                            db: AsyncSession = Depends(get_session)):
    inscripcion = await _get(db, RrhhInscripcionCapacitacion, inscripcion_id)
    await _assert_employee_scope(db, usuario, inscripcion.empleado_id, "rrhh_capacitacion_admin")
    estado = payload.resultado.upper()
    if estado not in {"PENDIENTE", "APROBADO", "DESAPROBADO", "NO_EVALUADO"}:
        raise HTTPException(422, "Resultado no válido")
    item = (await db.exec(select(RrhhResultadoCapacitacion).where(
        RrhhResultadoCapacitacion.inscripcion_id == inscripcion_id))).first()
    if item is None:
        item = RrhhResultadoCapacitacion(inscripcion_id=inscripcion.id, **{**payload.model_dump(), "resultado": estado})
        db.add(item)
    else:
        for key, value in payload.model_dump().items():
            setattr(item, key, value)
        item.resultado = estado
    if estado == "APROBADO":
        inscripcion.estado = "COMPLETADA"
    await db.commit()
    await db.refresh(item)
    return item


@router.get("/empleados")
async def listar_empleados_capacitacion(
    usuario: dict = Depends(_permission("rrhh_capacitacion")),
    db: AsyncSession = Depends(get_session),
):
    department_id = await _department_scope(db, usuario, "rrhh_capacitacion_admin")
    stmt = select(
        RrhhEmpleado.id, RrhhEmpleado.codigo_empleado,
        RrhhEmpleado.nombre, RrhhEmpleado.apellido,
    ).where(RrhhEmpleado.estado == "activo")
    if department_id is not None:
        stmt = stmt.where(RrhhEmpleado.departamento_id == department_id)
    rows = (await db.exec(stmt.order_by(
        RrhhEmpleado.nombre, RrhhEmpleado.apellido
    ))).all()
    return [
        {"id": row.id, "codigo_empleado": row.codigo_empleado,
         "nombre": row.nombre, "apellido": row.apellido}
        for row in rows
    ]


@router.get("/empleados/{empleado_id}/historial")
async def historial_empleado(empleado_id: int, usuario: dict = Depends(_permission("rrhh_capacitacion")), db: AsyncSession = Depends(get_session)):
    await _assert_employee_scope(db, usuario, empleado_id, "rrhh_capacitacion_admin")
    inscripciones = (await db.exec(select(RrhhInscripcionCapacitacion).where(
        RrhhInscripcionCapacitacion.empleado_id == empleado_id).order_by(
            RrhhInscripcionCapacitacion.fecha_solicitud.desc()))).all()
    return inscripciones


@router.post("/empleados/{empleado_id}/pdi", status_code=201)
async def crear_pdi(empleado_id: int, payload: PdiIn, usuario: dict = Depends(_permission("rrhh_pdi_admin")),
                    db: AsyncSession = Depends(get_session)):
    if payload.empleado_id != empleado_id:
        raise HTTPException(422, "El empleado de la ruta y del PDI no coincide")
    if payload.fecha_fin and payload.fecha_fin < payload.fecha_inicio:
        raise HTTPException(422, "La fecha final del PDI no puede ser anterior al inicio")
    await _assert_employee_scope(db, usuario, empleado_id, "rrhh_pdi_admin")
    empleado = await _get(db, RrhhEmpleado, empleado_id)
    perfil_snapshot = None
    if empleado.puesto_id:
        perfil = (await db.exec(select(RrhhPerfilPuesto).where(
            RrhhPerfilPuesto.puesto_id == empleado.puesto_id
        ))).first()
        if perfil:
            requisitos = (await db.exec(select(RrhhPerfilPuestoCompetencia).where(
                RrhhPerfilPuestoCompetencia.perfil_puesto_id == perfil.id
            ).order_by(RrhhPerfilPuestoCompetencia.competencia_id))).all()
            perfil_snapshot = {
                "perfil_puesto_id": perfil.id,
                "puesto_id": perfil.puesto_id,
                "observaciones": perfil.observaciones,
                "capturado_en": date.today().isoformat(),
                "requisitos": await _snapshot_requisitos_perfil(db, requisitos),
            }
    item = RrhhPlanDesarrollo(
        **payload.model_dump(),
        perfil_puesto_snapshot=perfil_snapshot,
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.put("/pdi/{plan_id}/estado")
async def cambiar_estado_pdi(
    plan_id: int, estado: str, usuario: dict = Depends(_permission("rrhh_pdi_admin")),
    db: AsyncSession = Depends(get_session),
):
    item = await _get(db, RrhhPlanDesarrollo, plan_id)
    await _assert_employee_scope(db, usuario, item.empleado_id, "rrhh_pdi_admin")
    nuevo = estado.upper()
    if nuevo not in {"BORRADOR", "ACTIVO", "CERRADO"}:
        raise HTTPException(422, "Estado de PDI no válido")
    item.estado = nuevo
    await db.commit()
    return {"ok": True, "estado": item.estado}


@router.get("/empleados/{empleado_id}/pdi")
async def listar_pdi(empleado_id: int, usuario: dict = Depends(_permission("rrhh_pdi")), db: AsyncSession = Depends(get_session)):
    await _assert_employee_scope(db, usuario, empleado_id, "rrhh_pdi_admin")
    return (await db.exec(select(RrhhPlanDesarrollo).where(
        RrhhPlanDesarrollo.empleado_id == empleado_id).order_by(RrhhPlanDesarrollo.fecha_inicio.desc()))).all()


@router.post("/pdi/{plan_id}/acciones", status_code=201)
async def crear_accion_pdi(plan_id: int, payload: AccionIn, usuario: dict = Depends(_permission("rrhh_pdi_admin")),
                           db: AsyncSession = Depends(get_session)):
    plan = await _get(db, RrhhPlanDesarrollo, plan_id)
    await _assert_employee_scope(db, usuario, plan.empleado_id, "rrhh_pdi_admin")
    if plan.estado == "CERRADO":
        raise HTTPException(409, "No se pueden añadir acciones a un PDI cerrado")
    if payload.curso_id is not None:
        await _get(db, RrhhCurso, payload.curso_id)
    if payload.convocatoria_id is not None:
        await _get(db, RrhhConvocatoria, payload.convocatoria_id)
    if payload.competencia_id is not None:
        await _get(db, RrhhCompetencia, payload.competencia_id)
    item = RrhhAccionDesarrollo(plan_id=plan_id, **payload.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.put("/pdi/acciones/{accion_id}/estado")
async def cambiar_estado_accion_pdi(
    accion_id: int, estado: str, usuario: dict = Depends(_permission("rrhh_pdi_admin")),
    db: AsyncSession = Depends(get_session),
):
    item = await _get(db, RrhhAccionDesarrollo, accion_id)
    plan = await _get(db, RrhhPlanDesarrollo, item.plan_id)
    await _assert_employee_scope(db, usuario, plan.empleado_id, "rrhh_pdi_admin")
    if plan.estado == "CERRADO":
        raise HTTPException(409, "No se puede modificar una acción de un PDI cerrado")
    nuevo = estado.upper()
    if nuevo not in {"PENDIENTE", "EN_CURSO", "COMPLETADA", "CANCELADA"}:
        raise HTTPException(422, "Estado de acción no válido")
    item.estado = nuevo
    await db.commit()
    return {"ok": True, "estado": item.estado}


@router.get("/pdi/{plan_id}/acciones")
async def listar_acciones_pdi(plan_id: int, usuario: dict = Depends(_permission("rrhh_pdi")), db: AsyncSession = Depends(get_session)):
    plan = await _get(db, RrhhPlanDesarrollo, plan_id)
    await _assert_employee_scope(db, usuario, plan.empleado_id, "rrhh_pdi_admin")
    return (await db.exec(select(RrhhAccionDesarrollo).where(RrhhAccionDesarrollo.plan_id == plan_id))).all()


@router.post("/certificaciones", status_code=201)
async def crear_certificacion(payload: CertificadoIn, _=Depends(_permission("rrhh_certificaciones_admin")),
                              db: AsyncSession = Depends(get_session)):
    await _get(db, RrhhEmpleado, payload.empleado_id)
    if payload.inscripcion_id:
        inscripcion = await _get(db, RrhhInscripcionCapacitacion, payload.inscripcion_id)
        if inscripcion.empleado_id != payload.empleado_id:
            raise HTTPException(422, "La inscripción no pertenece al empleado")
        resultado = (await db.exec(select(RrhhResultadoCapacitacion).where(
            RrhhResultadoCapacitacion.inscripcion_id == inscripcion.id))).first()
        if resultado is None or resultado.resultado != "APROBADO":
            raise HTTPException(409, "Solo se certifican inscripciones con resultado APROBADO")
    if payload.fecha_vencimiento and payload.fecha_vencimiento < payload.fecha_emision:
        raise HTTPException(422, "El vencimiento no puede ser anterior a la emisión")
    duplicate = (await db.exec(select(RrhhCertificacionEmpleado).where(RrhhCertificacionEmpleado.codigo_certificado == payload.codigo_certificado))).first()
    if duplicate:
        raise HTTPException(409, "El código de certificado ya existe")
    item = RrhhCertificacionEmpleado(**payload.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.post("/certificaciones/{certificacion_id}/validar")
async def validar_certificacion(
    certificacion_id: int, _=Depends(_permission("rrhh_certificaciones_admin")),
    db: AsyncSession = Depends(get_session),
):
    item = await _get(db, RrhhCertificacionEmpleado, certificacion_id)
    item.validada = True
    await db.commit()
    return {"ok": True, "validada": True}


@router.get("/empleados/{empleado_id}/certificaciones")
async def listar_certificaciones(empleado_id: int, usuario: dict = Depends(_permission("rrhh_certificaciones")), db: AsyncSession = Depends(get_session)):
    await _assert_employee_scope(db, usuario, empleado_id, "rrhh_certificaciones_admin")
    return (await db.exec(select(RrhhCertificacionEmpleado).where(
        RrhhCertificacionEmpleado.empleado_id == empleado_id).order_by(
            RrhhCertificacionEmpleado.fecha_emision.desc()))).all()
