"""Consultas comunes para resolver el contrato efectivo por fecha."""

from datetime import date
from sqlmodel import select, or_, and_
from sqlmodel.ext.asyncio.session import AsyncSession

from src.models import RrhhContrato


async def contratos_vigentes(db: AsyncSession, empleado_ids, fecha: date) -> dict:
    ids = set(empleado_ids)
    if not ids:
        return {}
    result = await db.exec(select(RrhhContrato).where(
        RrhhContrato.empleado_id.in_(ids),
        RrhhContrato.fecha_inicio <= fecha,
        (RrhhContrato.fecha_fin.is_(None)) | (RrhhContrato.fecha_fin >= fecha),
        or_(
            RrhhContrato.estado.in_(("activo", "suspendido")),
            and_(RrhhContrato.estado == "finalizado", RrhhContrato.fecha_fin >= fecha),
        ),
    ).order_by(RrhhContrato.fecha_inicio.desc(), RrhhContrato.id_contrato.desc()))
    encontrados = {}
    for contrato in result.all():
        encontrados.setdefault(contrato.empleado_id, contrato)
    return encontrados


async def contratos_para_registros(db: AsyncSession, registros, empleado_attr: str, fecha_attr: str, id_attr: str = "id") -> dict:
    """Resuelve en una consulta el contrato aplicable a cada registro fechado."""
    if not registros:
        return {}
    ids = {getattr(r, empleado_attr) for r in registros}
    fechas = [getattr(r, fecha_attr) for r in registros]
    result = await db.exec(select(RrhhContrato).where(
        RrhhContrato.empleado_id.in_(ids),
        RrhhContrato.fecha_inicio <= max(fechas),
        (RrhhContrato.fecha_fin.is_(None)) | (RrhhContrato.fecha_fin >= min(fechas)),
        RrhhContrato.estado != "cancelado",
    ).order_by(RrhhContrato.fecha_inicio.desc(), RrhhContrato.id_contrato.desc()))
    por_empleado = {}
    for contrato in result.all():
        por_empleado.setdefault(contrato.empleado_id, []).append(contrato)
    salida = {}
    for registro in registros:
        empleado_id = getattr(registro, empleado_attr)
        fecha = getattr(registro, fecha_attr)
        contrato = next((c for c in por_empleado.get(empleado_id, [])
                         if c.fecha_inicio <= fecha and
                         (c.fecha_fin is None or c.fecha_fin >= fecha)), None)
        if contrato:
            salida[getattr(registro, id_attr)] = contrato
    return salida
