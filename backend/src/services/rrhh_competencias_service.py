"""Sincronización de competencias asignadas según el puesto vigente."""

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.models import (
    RrhhCompetenciaEmpleado,
    RrhhHistorialCompetencia,
    RrhhPerfilPuestoCompetencia,
    RrhhPerfilPuesto,
)


async def sincronizar_competencias_empleado(
    db: AsyncSession, empleado_id: int, puesto_id: int | None
) -> dict:
    """Alinea las competencias activas del empleado con el perfil vigente.

    Conserva niveles demostrados para competencias compartidas y el historial
    de competencias que dejan de pertenecer al puesto.
    """
    if not puesto_id:
        return {"asignadas": 0, "nuevas": 0, "conservadas": 0, "desactivadas": 0, "perfil_id": None}

    perfil = (await db.exec(
        select(RrhhPerfilPuesto).where(RrhhPerfilPuesto.puesto_id == puesto_id)
    )).first()

    requisitos = (await db.exec(
        select(RrhhPerfilPuestoCompetencia).where(
            RrhhPerfilPuestoCompetencia.perfil_puesto_id == perfil.id
        )
    )).all() if perfil else []
    existentes = (await db.exec(
        select(RrhhCompetenciaEmpleado).where(
            RrhhCompetenciaEmpleado.empleado_id == empleado_id
        )
    )).all()
    por_competencia = {item.competencia_id: item for item in existentes}
    requisitos = requisitos if perfil else []
    requeridas = {item.competencia_id for item in requisitos}
    nuevas = conservadas = desactivadas = 0

    for item in existentes:
        if item.activo and item.competencia_id not in requeridas:
            item.activo = False
            db.add(RrhhHistorialCompetencia(
                competencia_empleado_id=item.id,
                nivel_anterior_id=item.nivel_id,
                nivel_nuevo_id=item.nivel_id,
                estado_anterior=item.estado_valoracion,
                estado_nuevo=item.estado_valoracion,
                fuente="CAMBIO_PUESTO",
                observaciones="La competencia dejó de ser requerida por el perfil actual; se conserva su valoración e historial.",
            ))
            desactivadas += 1

    for requisito in requisitos:
        item = por_competencia.get(requisito.competencia_id)
        if item is None:
            item = RrhhCompetenciaEmpleado(
                empleado_id=empleado_id,
                competencia_id=requisito.competencia_id,
                escala_id=requisito.escala_id,
                nivel_id=None,
                estado_valoracion="NO_EVALUADO",
                fuente="ASIGNACION_PUESTO",
            )
            db.add(item)
            await db.flush()
            db.add(RrhhHistorialCompetencia(
                competencia_empleado_id=item.id,
                nivel_nuevo_id=None,
                estado_nuevo="NO_EVALUADO",
                fuente="ASIGNACION_PUESTO",
                observaciones="Competencia asignada por el perfil actual del puesto.",
            ))
            nuevas += 1
            continue

        conservadas += 1
        if not item.activo:
            item.activo = True
            db.add(RrhhHistorialCompetencia(
                competencia_empleado_id=item.id,
                nivel_anterior_id=item.nivel_id,
                nivel_nuevo_id=item.nivel_id,
                estado_anterior=item.estado_valoracion,
                estado_nuevo=item.estado_valoracion,
                fuente="ASIGNACION_PUESTO",
                observaciones="La competencia vuelve a ser requerida por el perfil actual del puesto.",
            ))
        if item.escala_id != requisito.escala_id:
            estado_anterior = item.estado_valoracion
            nivel_anterior = item.nivel_id
            item.escala_id = requisito.escala_id
            item.nivel_id = None
            item.estado_valoracion = "NO_EVALUADO"
            item.fecha_valoracion = None
            item.fuente = "ASIGNACION_PUESTO"
            db.add(RrhhHistorialCompetencia(
                competencia_empleado_id=item.id,
                nivel_anterior_id=nivel_anterior,
                nivel_nuevo_id=None,
                estado_anterior=estado_anterior,
                estado_nuevo="NO_EVALUADO",
                fuente="ASIGNACION_PUESTO",
                observaciones="La competencia cambió de escala en el nuevo perfil; requiere nueva valoración.",
            ))

    await db.flush()
    return {
        "asignadas": len(requisitos),
        "nuevas": nuevas,
        "conservadas": conservadas,
        "desactivadas": desactivadas,
        "perfil_id": perfil.id if perfil else None,
    }
