"""Casos de uso de contratos laborales y renovaciones."""

from datetime import timedelta
from fastapi import HTTPException
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.models import RrhhContrato, RrhhEmpleado, RrhhPuesto, RrhhDepartamento, RrhhTipoContrato
from src.dto.rrhh_contrato_dto import RrhhContratoCreate, RrhhContratoUpdate, RrhhContratoListado


class RrhhContratoService:
    async def listar(self, db: AsyncSession, empleado_id=None, estado=None, skip=0, limit=100):
        stmt = select(RrhhContrato, RrhhEmpleado, RrhhPuesto, RrhhDepartamento, RrhhTipoContrato)
        stmt = stmt.join(RrhhEmpleado, RrhhEmpleado.id == RrhhContrato.empleado_id)
        stmt = stmt.outerjoin(RrhhPuesto, RrhhPuesto.id_puesto == RrhhContrato.puesto_id)
        stmt = stmt.outerjoin(RrhhDepartamento, RrhhDepartamento.id_departamento == RrhhContrato.departamento_id)
        stmt = stmt.outerjoin(RrhhTipoContrato, RrhhTipoContrato.id_tipo_contrato == RrhhContrato.tipo_contrato_id)
        if empleado_id is not None:
            stmt = stmt.where(RrhhContrato.empleado_id == empleado_id)
        if estado:
            stmt = stmt.where(RrhhContrato.estado == estado)
        rows = (await db.exec(stmt.order_by(RrhhContrato.fecha_inicio.desc()).offset(skip).limit(limit))).all()
        return [RrhhContratoListado(
            **RrhhContrato.model_validate(c).model_dump(),
            empleado_codigo=e.codigo_empleado, empleado_nombre=f"{e.apellido}, {e.nombre}",
            puesto_nombre=p.nombre if p else None, departamento_nombre=d.nombre if d else None,
            tipo_contrato_nombre=t.nombre if t else None,
        ) for c, e, p, d, t in rows]

    async def obtener(self, db: AsyncSession, contrato_id: int):
        obj = await db.get(RrhhContrato, contrato_id)
        if not obj:
            raise HTTPException(404, "Contrato no encontrado")
        return obj

    async def crear(self, db: AsyncSession, empleado_id: int, data: RrhhContratoCreate):
        empleado = await db.get(RrhhEmpleado, empleado_id)
        if not empleado:
            raise HTTPException(404, "Empleado no encontrado")
        if data.fecha_fin and data.fecha_fin < data.fecha_inicio:
            raise HTTPException(400, "La fecha fin no puede ser anterior al inicio")
        if data.supervisor == empleado_id:
            raise HTTPException(400, "Un empleado no puede ser su propio supervisor")
        try:
            if data.estado == "activo":
                previos = (await db.exec(select(RrhhContrato).where(
                    RrhhContrato.empleado_id == empleado_id,
                    RrhhContrato.estado == "activo",
                ).order_by(RrhhContrato.fecha_inicio.desc()))).all()
                for previo in previos:
                    if previo.fecha_inicio >= data.fecha_inicio:
                        raise HTTPException(409, "La renovación debe comenzar después del contrato vigente")
                    previo.fecha_fin = data.fecha_inicio - timedelta(days=1)
                    previo.estado = "finalizado"
            obj = RrhhContrato(empleado_id=empleado_id, **data.model_dump())
            db.add(obj)
            empleado.estado = "suspendido" if data.estado == "suspendido" else "activo"
            db.add(empleado)
            await db.commit()
            await db.refresh(obj)
            return obj
        except Exception:
            await db.rollback()
            raise

    async def actualizar(self, db: AsyncSession, contrato_id: int, data: RrhhContratoUpdate):
        obj = await self.obtener(db, contrato_id)
        values = data.model_dump(exclude_unset=True)
        inicio = values.get("fecha_inicio", obj.fecha_inicio)
        fin = values.get("fecha_fin", obj.fecha_fin)
        if fin and fin < inicio:
            raise HTTPException(400, "La fecha fin no puede ser anterior al inicio")
        if values.get("supervisor", obj.supervisor) == obj.empleado_id:
            raise HTTPException(400, "Un empleado no puede ser su propio supervisor")
        for key, value in values.items():
            setattr(obj, key, value)
        try:
            db.add(obj)
            await db.commit()
            await db.refresh(obj)
            return obj
        except Exception:
            await db.rollback()
            raise


rrhh_contrato_service = RrhhContratoService()
