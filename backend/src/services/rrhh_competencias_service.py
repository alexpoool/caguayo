"""Sincronización de competencias asignadas según el puesto vigente."""

from datetime import date

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.models import (
    RrhhCompetenciaEmpleado,
    RrhhHistorialCompetencia,
    RrhhPerfilPuestoCompetencia,
    RrhhVersionPerfilPuesto,
)


async def sincronizar_competencias_empleado(
    db: AsyncSession, empleado_id: int, puesto_id: int | None
) -> dict:
    """Alinea las competencias activas del empleado con el perfil vigente.

    Conserva niveles demostrados para competencias compartidas y el historial
    de competencias que dejan de pertenecer al puesto.
    """
    if not puesto_id:
        return {"asignadas": 0, "nuevas": 0, "conservadas": 0}

    hoy = date.today()
    perfil = (await db.exec(
        select(RrhhVersionPerfilPuesto).where(
            RrhhVersionPerfilPuesto.puesto_id == puesto_id,
            RrhhVersionPerfilPuesto.estado == "VIGENTE",
            RrhhVersionPerfilPuesto.fecha_inicio <= hoy,
        ).order_by(RrhhVersionPerfilPuesto.fecha_inicio.desc())
    )).first()
    if not perfil or (perfil.fecha_fin and perfil.fecha_fin < hoy):
        return {"asignadas": 0, "nuevas": 0, "conservadas": 0}

    requisitos = (await db.exec(
        select(RrhhPerfilPuestoCompetencia).where(
            RrhhPerfilPuestoCompetencia.version_perfil_id == perfil.id
        )
    )).all()
    existentes = (await db.exec(
        select(RrhhCompetenciaEmpleado).where(
            RrhhCompetenciaEmpleado.empleado_id == empleado_id
        )
    )).all()
    por_competencia = {item.competencia_id: item for item in existentes}
    nuevas = conservadas = 0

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
                observaciones=f"Competencia asignada por perfil de puesto versión {perfil.numero_version}.",
            ))
            nuevas += 1
            continue

        conservadas += 1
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
        "perfil_id": perfil.id,
    }
