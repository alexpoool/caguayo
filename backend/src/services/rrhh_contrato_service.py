"""Casos de uso de contratos laborales y renovaciones."""

from datetime import date, timedelta
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlmodel import select, or_, and_
from sqlmodel.ext.asyncio.session import AsyncSession

from src.models import RrhhContrato, RrhhEmpleado, RrhhPuesto, RrhhDepartamento, RrhhTipoContrato
from src.dto.rrhh_contrato_dto import RrhhContratoCreate, RrhhContratoUpdate, RrhhContratoListado
from src.services.rrhh_contrato_query import contratos_vigentes
from src.services.rrhh_competencias_service import sincronizar_competencias_empleado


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
        if not empleado.activo:
            raise HTTPException(409, "El expediente está inactivo; reactívalo antes de crear un contrato")
        if data.fecha_fin and data.fecha_fin < data.fecha_inicio:
            raise HTTPException(400, "La fecha fin no puede ser anterior al inicio")
        if data.estado not in ("activo", "suspendido", "finalizado", "cancelado"):
            raise HTTPException(400, "Estado de contrato inválido")
        if data.tipo_asistencia not in ("LIBRE", "NO_LIBRE"):
            raise HTTPException(400, "Tipo de asistencia inválido")
        if data.tipo_asistencia == "LIBRE":
            data.horario_inicio = data.horario_final = None
        if data.supervisor is not None:
            if data.supervisor == empleado_id or not await db.get(RrhhEmpleado, data.supervisor):
                raise HTTPException(400, "Supervisor inválido")
        if data.puesto_id is not None and not await db.get(RrhhPuesto, data.puesto_id):
            raise HTTPException(404, "El puesto no existe")
        if data.departamento_id is not None and not await db.get(RrhhDepartamento, data.departamento_id):
            raise HTTPException(404, "El departamento no existe")
        if data.tipo_contrato_id is not None and not await db.get(RrhhTipoContrato, data.tipo_contrato_id):
            raise HTTPException(404, "El tipo de contrato no existe")
        if data.horario_inicio and data.horario_final and data.tipo_asistencia != "LIBRE" and data.horario_inicio == data.horario_final:
            raise HTTPException(400, "El horario de fin debe ser distinto al de inicio")
        if data.horas_a_trabajar is not None and not 0 < data.horas_a_trabajar <= 24:
            raise HTTPException(400, "Las horas por día deben estar entre 0 y 24")
        if data.dias_a_trabajar is not None and not 0 < data.dias_a_trabajar <= 31:
            raise HTTPException(400, "Los días por mes deben estar entre 0 y 31")

        if data.supervisor == empleado_id:
            raise HTTPException(400, "Un empleado no puede ser su propio supervisor")
        try:
            existentes = (await db.exec(select(RrhhContrato).where(
                RrhhContrato.empleado_id == empleado_id,
            ).order_by(RrhhContrato.fecha_inicio.desc()))).all()
            nuevo_fin = data.fecha_fin or date.max
            for previo in existentes:
                # Un contrato finalizado/cancelado sin fecha fin es histórico:
                # la fecha exacta de cierre no existía en el modelo anterior.
                previo_fin = previo.fecha_fin or (
                    date.max if previo.estado in ("activo", "suspendido")
                    else previo.fecha_inicio
                )
                solapa = previo.fecha_inicio <= nuevo_fin and previo_fin >= data.fecha_inicio
                if not solapa:
                    continue
                puede_cerrar = (
                    data.estado in ("activo", "suspendido")
                    and previo.estado in ("activo", "suspendido")
                    and previo.fecha_inicio < data.fecha_inicio
                )
                if not puede_cerrar:
                    raise HTTPException(
                        409, "El periodo del contrato se solapa con otro contrato del empleado"
                    )
                previo.fecha_fin = data.fecha_inicio - timedelta(days=1)
                previo.estado = "finalizado"
            obj = RrhhContrato(empleado_id=empleado_id, **data.model_dump())
            db.add(obj)
            empleado.estado = {"activo": "activo", "suspendido": "suspendido", "finalizado": "terminado", "cancelado": "terminado"}[data.estado]
            db.add(empleado)
            await db.flush()
            contrato_actual = (await contratos_vigentes(db, [empleado_id], date.today())).get(empleado_id)
            if contrato_actual:
                await sincronizar_competencias_empleado(db, empleado_id, contrato_actual.puesto_id)
            await db.commit()
            await db.refresh(obj)
            return obj
        except IntegrityError as exc:
            await db.rollback()
            raise HTTPException(409, "Ya existe un contrato vigente para este empleado") from exc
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
        if values.get("estado", obj.estado) not in ("activo", "suspendido", "finalizado", "cancelado"):
            raise HTTPException(400, "Estado de contrato inválido")
        if values.get("estado", obj.estado) in ("activo", "suspendido"):
            otros = await db.exec(select(RrhhContrato).where(
                RrhhContrato.empleado_id == obj.empleado_id,
                RrhhContrato.id_contrato != contrato_id,
                RrhhContrato.estado.in_(("activo", "suspendido")),
            ))
            if otros.first():
                raise HTTPException(409, "Para renovar un contrato crea uno nuevo; no reactives un contrato histórico.")
        otros_periodos = (await db.exec(select(RrhhContrato).where(
            RrhhContrato.empleado_id == obj.empleado_id,
            RrhhContrato.id_contrato != contrato_id,
        ))).all()
        nuevo_fin = fin or date.max
        for otro in otros_periodos:
            otro_fin = otro.fecha_fin or (
                date.max if otro.estado in ("activo", "suspendido")
                else otro.fecha_inicio
            )
            if otro.fecha_inicio <= nuevo_fin and otro_fin >= inicio:
                raise HTTPException(
                    409, "El periodo del contrato se solapa con otro contrato del empleado"
                )
        tipo_asistencia = values.get("tipo_asistencia", obj.tipo_asistencia)
        if tipo_asistencia == "LIBRE":
            values["horario_inicio"] = values["horario_final"] = None
        else:
            inicio_hora = values.get("horario_inicio", obj.horario_inicio)
            fin_hora = values.get("horario_final", obj.horario_final)
            if inicio_hora and fin_hora and inicio_hora == fin_hora:
                raise HTTPException(400, "El horario de fin debe ser distinto al de inicio")
        supervisor = values.get("supervisor", obj.supervisor)
        if supervisor is not None and (
            supervisor == obj.empleado_id or not await db.get(RrhhEmpleado, supervisor)
        ):
            raise HTTPException(400, "Supervisor inválido")
        for campo, modelo, mensaje in (
            ("puesto_id", RrhhPuesto, "El puesto no existe"),
            ("departamento_id", RrhhDepartamento, "El departamento no existe"),
            ("tipo_contrato_id", RrhhTipoContrato, "El tipo de contrato no existe"),
        ):
            valor = values.get(campo, getattr(obj, campo))
            if valor is not None and not await db.get(modelo, valor):
                raise HTTPException(404, mensaje)
        horas = values.get("horas_a_trabajar", obj.horas_a_trabajar)
        dias = values.get("dias_a_trabajar", obj.dias_a_trabajar)
        if horas is not None and not 0 < horas <= 24:
            raise HTTPException(400, "Las horas por día deben estar entre 0 y 24")
        if dias is not None and not 0 < dias <= 31:
            raise HTTPException(400, "Los días por mes deben estar entre 0 y 31")
        for key, value in values.items():
            setattr(obj, key, value)
        try:
            db.add(obj)
            await db.flush()
            empleado = await db.get(RrhhEmpleado, obj.empleado_id)
            contrato_actual = (await contratos_vigentes(
                db, [obj.empleado_id], date.today()
            )).get(obj.empleado_id)
            if empleado and contrato_actual:
                await sincronizar_competencias_empleado(db, obj.empleado_id, contrato_actual.puesto_id)
            if empleado:
                empleado.estado = (
                    "terminado" if contrato_actual is None
                    else "suspendido" if contrato_actual.estado == "suspendido"
                    else "activo"
                )
                db.add(empleado)
            await db.commit()
            await db.refresh(obj)
            return obj
        except IntegrityError as exc:
            await db.rollback()
            raise HTTPException(409, "Ya existe otro contrato vigente para este empleado") from exc
        except Exception:
            await db.rollback()
            raise



rrhh_contrato_service = RrhhContratoService()
