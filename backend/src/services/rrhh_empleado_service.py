"""Servicio del submódulo RRHH — Empleados (Fase 3).

Reglas de negocio de esta fase:
- `codigo_empleado` se captura manualmente en el alta, es obligatorio y único;
  no se puede editar después.
- `carnet_identidad` y `correo` únicos (también lo garantizan los índices).
- Las asignaciones (puesto, departamento, tipo de contrato, supervisor) deben
  existir; el supervisor no puede ser el propio empleado.
- `estado` restringido a los valores del CHECK de BD.
- El horario exige `horario_final > horario_inicio`.
- Baja lógica (`activo=False`) si el empleado es supervisor de alguien o
  es responsable de un departamento; si no, borrado físico.
- El usuario del sistema se relaciona cruzando `usuarios.ci` con
  `empleados.carnet_identidad` (decisión de Fase 0).
"""

from datetime import date
from types import SimpleNamespace
from typing import List, Optional

from fastapi import HTTPException
from sqlmodel import select, func, or_, and_
from sqlmodel.ext.asyncio.session import AsyncSession

from src.dto import (
    ORDENES_LISTADO,
    RrhhEmpleadoCreate,
    RrhhEmpleadoUpdate,
    RrhhEmpleadoRead,
    RrhhEmpleadoListado,
    RrhhEmpleadoDetalle,
    RrhhEmpleadoBusqueda,
    ESTADOS_EMPLEADO,
    TIPOS_ASISTENCIA,
)
from src.dto.rrhh_contrato_dto import RrhhContratoCreate
from src.models import (
    RrhhEmpleado,
    RrhhContrato,
    RrhhDepartamento,
    RrhhPuesto,
    RrhhTipoContrato,
    RrhhAsistencia,
)
from src.models.rrhh_deducciones import RrhhDeduccion, RrhhBonificacion
from src.models.rrhh_nomina import RrhhNominaEmpleado
from src.models.rrhh_solicitud import RrhhSolicitud
from src.models.rrhh_evaluacion import RrhhEvaluacion
from src.models.rrhh_pago_resultado import RrhhPagoResultadoEmpleado
from src.models.usuarios import Usuario
from src.services.rrhh_competencias_service import sincronizar_competencias_empleado


class RrhhEmpleadoService:
    model_name = "Empleado"

    # ── Validaciones ────────────────────────────────────────────────────────

    async def _verificar_puesto(
        self, db: AsyncSession, puesto_id: Optional[int]
    ) -> None:
        if puesto_id is None:
            return
        if not await db.get(RrhhPuesto, puesto_id):
            raise HTTPException(status_code=404, detail="El puesto no existe")

    async def _verificar_departamento(
        self, db: AsyncSession, departamento_id: Optional[int]
    ) -> None:
        if departamento_id is None:
            return
        if not await db.get(RrhhDepartamento, departamento_id):
            raise HTTPException(status_code=404, detail="El departamento no existe")

    async def _verificar_tipo_contrato(
        self, db: AsyncSession, tipo_contrato_id: Optional[int]
    ) -> None:
        if tipo_contrato_id is None:
            return
        if not await db.get(RrhhTipoContrato, tipo_contrato_id):
            raise HTTPException(status_code=404, detail="El tipo de contrato no existe")

    async def _verificar_supervisor(
        self, db: AsyncSession, supervisor: Optional[int], exclude_id: Optional[int] = None
    ) -> None:
        if supervisor is None:
            return
        if supervisor == exclude_id:
            raise HTTPException(
                status_code=400, detail="Un empleado no puede ser su propio supervisor"
            )
        if not await db.get(RrhhEmpleado, supervisor):
            raise HTTPException(status_code=404, detail="El supervisor no existe")

    async def _verificar_estado(self, estado: Optional[str]) -> None:
        if estado is None:
            return
        if estado not in ESTADOS_EMPLEADO:
            raise HTTPException(
                status_code=400,
                detail=f"Estado inválido. Debe ser uno de: {', '.join(ESTADOS_EMPLEADO)}",
            )

    async def _verificar_orden(self, orden: Optional[str]) -> None:
        if orden is None:
            return
        if orden not in ORDENES_LISTADO:
            raise HTTPException(
                status_code=400,
                detail=f"Orden inválido. Debe ser uno de: {', '.join(ORDENES_LISTADO)}",
            )

    async def _verificar_tipo_asistencia(self, tipo: Optional[str]) -> None:
        if tipo is None:
            return
        if tipo not in TIPOS_ASISTENCIA:
            raise HTTPException(
                status_code=400,
                detail=f"Tipo de asistencia inválido. Debe ser: {', '.join(TIPOS_ASISTENCIA)}",
            )

    def _validar_horario(self, inicio, final) -> None:
        if inicio is not None and final is not None and final == inicio:
            raise HTTPException(
                status_code=400,
                detail="El horario de inicio y fin no puede ser el mismo",
            )

    async def _verificar_codigo_unico(
        self, db: AsyncSession, codigo: str, excluir_id: Optional[int] = None
    ) -> None:
        statement = select(RrhhEmpleado).where(
            RrhhEmpleado.codigo_empleado == codigo
        )
        if excluir_id is not None:
            statement = statement.where(RrhhEmpleado.id != excluir_id)
        if (await db.exec(statement)).first():
            raise HTTPException(
                status_code=409, detail="Ya existe un empleado con ese código"
            )

    async def _verificar_carnet_unico(
        self, db: AsyncSession, carnet: Optional[str], excluir_id: Optional[int] = None
    ) -> None:
        if not carnet:
            return
        statement = select(RrhhEmpleado).where(RrhhEmpleado.carnet_identidad == carnet)
        if excluir_id is not None:
            statement = statement.where(RrhhEmpleado.id != excluir_id)
        if (await db.exec(statement)).first():
            raise HTTPException(
                status_code=409, detail="Ya existe un empleado con ese carnet de identidad"
            )

    async def _verificar_correo_unico(
        self, db: AsyncSession, correo: Optional[str], excluir_id: Optional[int] = None
    ) -> None:
        if not correo:
            return
        statement = select(RrhhEmpleado).where(RrhhEmpleado.correo == correo)
        if excluir_id is not None:
            statement = statement.where(RrhhEmpleado.id != excluir_id)
        if (await db.exec(statement)).first():
            raise HTTPException(
                status_code=409, detail="Ya existe un empleado con ese correo"
            )

    # ── Asignaciones resueltas ──────────────────────────────────────────────

    async def _contratos_recientes(self, db: AsyncSession, empleados: List[RrhhEmpleado]) -> dict:
        ids = [e.id for e in empleados if e.id is not None]
        if not ids:
            return {}
        hoy = date.today()
        vigentes = await db.exec(select(RrhhContrato).where(
            RrhhContrato.empleado_id.in_(ids), RrhhContrato.fecha_inicio <= hoy,
            or_(RrhhContrato.fecha_fin.is_(None), RrhhContrato.fecha_fin >= hoy),
        ).order_by(RrhhContrato.fecha_inicio.desc(), RrhhContrato.id_contrato.desc()))
        actuales = {}
        for contrato in vigentes.all():
            actuales.setdefault(contrato.empleado_id, contrato)
        faltantes = set(ids) - set(actuales)
        if faltantes:
            historicos = await db.exec(select(RrhhContrato).where(
                RrhhContrato.empleado_id.in_(faltantes)
            ).order_by(RrhhContrato.fecha_inicio.desc(), RrhhContrato.id_contrato.desc()))
            for contrato in historicos.all():
                actuales.setdefault(contrato.empleado_id, contrato)
        return actuales

    async def _vacaciones_activas(self, db: AsyncSession, empleados: List[RrhhEmpleado]) -> set:
        ids = [e.id for e in empleados if e.id is not None]
        if not ids:
            return set()
        result = await db.exec(select(RrhhSolicitud.empleado_id).where(
            RrhhSolicitud.empleado_id.in_(ids), RrhhSolicitud.tipo == "vacaciones",
            RrhhSolicitud.estado == "aprobada", RrhhSolicitud.fecha_inicio <= date.today(),
            RrhhSolicitud.fecha_fin >= date.today(),
        ).distinct())
        return set(result.all())

    @staticmethod
    def _datos_laborales(empleado: RrhhEmpleado, contrato: Optional[RrhhContrato], vacaciones=False) -> dict:
        data = RrhhEmpleadoRead.model_validate(empleado).model_dump()
        if not contrato:
            if vacaciones: data['estado'] = 'vacaciones'
            return data
        data.update({
            "puesto_id": contrato.puesto_id, "puesto_descripcion": contrato.puesto_descripcion,
            "departamento_id": contrato.departamento_id, "tipo_contrato_id": contrato.tipo_contrato_id,
            "supervisor": contrato.supervisor, "fecha_contratacion": contrato.fecha_inicio,
            "salario": contrato.salario, "tipo_asistencia": contrato.tipo_asistencia,
            "horas_a_trabajar": contrato.horas_a_trabajar, "dias_a_trabajar": contrato.dias_a_trabajar,
            "horario_inicio": contrato.horario_inicio, "horario_final": contrato.horario_final,
            "estado": (
                "terminado" if contrato.estado in ("finalizado", "cancelado")
                and (contrato.fecha_fin is None or contrato.fecha_fin < date.today())
                else "activo" if contrato.estado == "finalizado"
                else "terminado" if contrato.estado == "cancelado"
                else {"activo": "activo", "suspendido": "suspendido"}[contrato.estado]
            ),
        })
        if vacaciones: data['estado'] = 'vacaciones'
        return data

    async def _nombres_asignaciones(
        self, db: AsyncSession, empleados: List[RrhhEmpleado]
    ) -> dict:
        """Resuelve los nombres de puesto/departamento/tipo/supervisor en lote."""
        ids_puesto = {e.puesto_id for e in empleados if e.puesto_id}
        ids_depto = {e.departamento_id for e in empleados if e.departamento_id}
        ids_tipo = {e.tipo_contrato_id for e in empleados if e.tipo_contrato_id}
        ids_sup = {e.supervisor for e in empleados if e.supervisor}

        nombres_puesto: dict[int, str] = {}
        nombres_depto: dict[int, str] = {}
        nombres_tipo: dict[int, str] = {}
        nombres_sup: dict[int, str] = {}

        if ids_puesto:
            res = await db.exec(
                select(RrhhPuesto.id_puesto, RrhhPuesto.nombre).where(
                    RrhhPuesto.id_puesto.in_(ids_puesto)
                )
            )
            nombres_puesto = {row[0]: row[1] for row in res.all()}

        if ids_depto:
            res = await db.exec(
                select(RrhhDepartamento.id_departamento, RrhhDepartamento.nombre).where(
                    RrhhDepartamento.id_departamento.in_(ids_depto)
                )
            )
            nombres_depto = {row[0]: row[1] for row in res.all()}

        if ids_tipo:
            res = await db.exec(
                select(RrhhTipoContrato.id_tipo_contrato, RrhhTipoContrato.nombre).where(
                    RrhhTipoContrato.id_tipo_contrato.in_(ids_tipo)
                )
            )
            nombres_tipo = {row[0]: row[1] for row in res.all()}

        if ids_sup:
            res = await db.exec(
                select(RrhhEmpleado.id, RrhhEmpleado.nombre, RrhhEmpleado.apellido).where(
                    RrhhEmpleado.id.in_(ids_sup)
                )
            )
            nombres_sup = {row[0]: f"{row[1]} {row[2]}".strip() for row in res.all()}

        return {
            "puesto": nombres_puesto,
            "departamento": nombres_depto,
            "tipo_contrato": nombres_tipo,
            "supervisor": nombres_sup,
        }

    async def _usuario_vinculado(
        self, db: AsyncSession, carnet: Optional[str]
    ) -> Optional[str]:
        """Devuelve el alias del usuario del sistema con ese CI, si existe."""
        if not carnet:
            return None
        res = await db.exec(select(Usuario).where(Usuario.ci == carnet))
        usuario = res.first()
        return usuario.alias if usuario else None

    # ── CRUD ────────────────────────────────────────────────────────────────

    async def get(self, db: AsyncSession, id: int) -> RrhhEmpleadoDetalle:
        empleado = await db.get(RrhhEmpleado, id)
        if not empleado:
            raise HTTPException(status_code=404, detail=f"{self.model_name} no encontrado")
        contratos = await self._contratos_recientes(db, [empleado])
        contrato = contratos.get(id)
        vacaciones = id in await self._vacaciones_activas(db, [empleado])
        detalle = RrhhEmpleadoDetalle(**self._datos_laborales(empleado, contrato, vacaciones))
        fuente = SimpleNamespace(
            puesto_id=contrato.puesto_id if contrato else empleado.puesto_id,
            departamento_id=contrato.departamento_id if contrato else empleado.departamento_id,
            tipo_contrato_id=contrato.tipo_contrato_id if contrato else empleado.tipo_contrato_id,
            supervisor=contrato.supervisor if contrato else empleado.supervisor,
        )
        nombres = await self._nombres_asignaciones(db, [fuente])
        detalle.puesto_nombre = nombres["puesto"].get(fuente.puesto_id)
        detalle.departamento_nombre = nombres["departamento"].get(fuente.departamento_id)
        detalle.tipo_contrato_nombre = nombres["tipo_contrato"].get(fuente.tipo_contrato_id)
        detalle.supervisor_nombre = nombres["supervisor"].get(fuente.supervisor)
        detalle.usuario_vinculado = await self._usuario_vinculado(db, empleado.carnet_identidad)
        return detalle

    @staticmethod
    def _filtro_laboral(campo: str, valor):
        hoy = date.today()
        existe = select(RrhhContrato.id_contrato).where(
            RrhhContrato.empleado_id == RrhhEmpleado.id
        ).exists()
        coincide = select(RrhhContrato.id_contrato).where(
            RrhhContrato.empleado_id == RrhhEmpleado.id,
            getattr(RrhhContrato, campo) == valor,
            RrhhContrato.fecha_inicio <= hoy,
            or_(
                and_(RrhhContrato.estado.in_(("activo", "suspendido")),
                     or_(RrhhContrato.fecha_fin.is_(None), RrhhContrato.fecha_fin >= hoy)),
                and_(RrhhContrato.estado == "finalizado", RrhhContrato.fecha_fin >= hoy),
            ),
        ).exists()
        return or_(coincide, and_(~existe, getattr(RrhhEmpleado, campo) == valor))

    @staticmethod
    def _filtro_estado(estado: str):
        hoy = date.today()
        existe = select(RrhhContrato.id_contrato).where(
            RrhhContrato.empleado_id == RrhhEmpleado.id
        ).exists()
        vigente = select(RrhhContrato.id_contrato).where(
            RrhhContrato.empleado_id == RrhhEmpleado.id,
            RrhhContrato.fecha_inicio <= hoy,
            or_(RrhhContrato.fecha_fin.is_(None), RrhhContrato.fecha_fin >= hoy),
            or_(
                RrhhContrato.estado.in_(("activo", "suspendido")),
                and_(RrhhContrato.estado == "finalizado", RrhhContrato.fecha_fin >= hoy),
            ),
        ).exists()
        if estado == "vacaciones":
            solicitud = select(RrhhSolicitud.id).where(
                RrhhSolicitud.empleado_id == RrhhEmpleado.id,
                RrhhSolicitud.tipo == "vacaciones", RrhhSolicitud.estado == "aprobada",
                RrhhSolicitud.fecha_inicio <= hoy, RrhhSolicitud.fecha_fin >= hoy,
            ).exists()
            return or_(solicitud, and_(~vigente, RrhhEmpleado.estado == "vacaciones"))
        if estado == "terminado":
            finalizado = select(RrhhContrato.id_contrato).where(
                RrhhContrato.empleado_id == RrhhEmpleado.id,
                or_(
                    RrhhContrato.estado.in_(("finalizado", "cancelado")),
                    and_(RrhhContrato.estado.in_(("activo", "suspendido")),
                         RrhhContrato.fecha_fin < hoy),
                ),
            ).exists()
            return or_(and_(finalizado, ~vigente), and_(~finalizado, RrhhEmpleado.estado == "terminado"))
        return or_(
            select(RrhhContrato.id_contrato).where(
                RrhhContrato.empleado_id == RrhhEmpleado.id,
                or_(
                    RrhhContrato.estado == estado,
                    and_(estado == "activo", RrhhContrato.estado == "finalizado",
                         RrhhContrato.fecha_fin >= hoy),
                ),
                RrhhContrato.fecha_inicio <= hoy,
                or_(RrhhContrato.fecha_fin.is_(None), RrhhContrato.fecha_fin >= hoy),
            ).exists(),
            and_(~existe, RrhhEmpleado.estado == estado),
        )

    async def listar(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        buscar: Optional[str] = None,
        estado: Optional[str] = None,
        departamento_id: Optional[int] = None,
        puesto_id: Optional[int] = None,
        activo: Optional[bool] = None,
        tipo_asistencia: Optional[str] = None,
        orden: Optional[str] = None,
    ) -> List[RrhhEmpleadoListado]:
        await self._verificar_estado(estado)
        await self._verificar_orden(orden)
        await self._verificar_tipo_asistencia(tipo_asistencia)
        statement = select(RrhhEmpleado)
        if buscar:
            term = f"%{buscar.strip()}%"
            statement = statement.where(
                or_(
                    RrhhEmpleado.nombre.ilike(term),
                    RrhhEmpleado.apellido.ilike(term),
                    RrhhEmpleado.codigo_empleado.ilike(term),
                    RrhhEmpleado.carnet_identidad.ilike(term),
                    RrhhEmpleado.correo.ilike(term),
                )
            )
        if estado:
            statement = statement.where(self._filtro_estado(estado))
        if departamento_id is not None:
            statement = statement.where(self._filtro_laboral("departamento_id", departamento_id))
        if puesto_id is not None:
            statement = statement.where(self._filtro_laboral("puesto_id", puesto_id))
        if activo is not None:
            statement = statement.where(RrhhEmpleado.activo == activo)
        if tipo_asistencia is not None:
            statement = statement.where(self._filtro_laboral("tipo_asistencia", tipo_asistencia))
        # Orden: apellido (por defecto) o creación descendente (scroll tipo feed)
        if orden == "recientes":
            statement = statement.order_by(
                RrhhEmpleado.created_at.desc(), RrhhEmpleado.id.desc()
            )
        else:
            statement = statement.order_by(RrhhEmpleado.apellido, RrhhEmpleado.nombre)
        statement = statement.offset(skip).limit(limit)
        result = await db.exec(statement)
        filas = list(result.all())
        if not filas:
            return []
        contratos = await self._contratos_recientes(db, filas)
        vacaciones = await self._vacaciones_activas(db, filas)
        fuentes = [
            SimpleNamespace(
                puesto_id=contratos[e.id].puesto_id if e.id in contratos else e.puesto_id,
                departamento_id=contratos[e.id].departamento_id if e.id in contratos else e.departamento_id,
                tipo_contrato_id=contratos[e.id].tipo_contrato_id if e.id in contratos else e.tipo_contrato_id,
                supervisor=contratos[e.id].supervisor if e.id in contratos else e.supervisor,
            ) for e in filas
        ]
        nombres = await self._nombres_asignaciones(db, fuentes)
        return [
            RrhhEmpleadoListado(
                **self._datos_laborales(e, contratos.get(e.id), e.id in vacaciones),
                puesto_nombre=nombres["puesto"].get(fuentes[i].puesto_id),
                departamento_nombre=nombres["departamento"].get(fuentes[i].departamento_id),
                tipo_contrato_nombre=nombres["tipo_contrato"].get(fuentes[i].tipo_contrato_id),
                supervisor_nombre=nombres["supervisor"].get(fuentes[i].supervisor),
            )
            for i, e in enumerate(filas)
        ]

    async def buscar(
        self, db: AsyncSession, term: str, tipo_asistencia: Optional[str] = None
    ) -> List[RrhhEmpleadoBusqueda]:
        await self._verificar_tipo_asistencia(tipo_asistencia)
        like = f"%{term.strip()}%"
        statement = select(RrhhEmpleado).where(or_(
            RrhhEmpleado.nombre.ilike(like), RrhhEmpleado.apellido.ilike(like),
            RrhhEmpleado.codigo_empleado.ilike(like), RrhhEmpleado.carnet_identidad.ilike(like),
        ))
        if tipo_asistencia is not None:
            statement = statement.where(self._filtro_laboral("tipo_asistencia", tipo_asistencia))
        statement = statement.order_by(RrhhEmpleado.apellido, RrhhEmpleado.nombre).limit(20)
        empleados = list((await db.exec(statement)).all())
        contratos = await self._contratos_recientes(db, empleados)
        vacaciones = await self._vacaciones_activas(db, empleados)
        return [
            RrhhEmpleadoBusqueda(
                id=e.id, codigo_empleado=e.codigo_empleado, nombre=e.nombre,
                apellido=e.apellido, estado=self._datos_laborales(e, contratos.get(e.id), e.id in vacaciones)["estado"],
                activo=e.activo,
                tipo_asistencia=contratos[e.id].tipo_asistencia if e.id in contratos else e.tipo_asistencia,
            ) for e in empleados
        ]

    async def create_with_contract(self, db: AsyncSession, empleado_in, contrato_in):
        """Alta atómica: expediente personal y primer contrato."""
        empleado_data = empleado_in.model_dump()
        contrato_data = contrato_in.model_dump()
        codigo = (empleado_data.get("codigo_empleado") or "").strip()
        if not codigo:
            raise HTTPException(status_code=400, detail="El código de empleado es obligatorio")
        if contrato_data["estado"] not in ("activo", "suspendido", "finalizado", "cancelado"):
            raise HTTPException(status_code=400, detail="Estado de contrato inválido")
        await self._verificar_codigo_unico(db, codigo)
        await self._verificar_carnet_unico(db, empleado_data.get("carnet_identidad"))
        await self._verificar_correo_unico(db, empleado_data.get("correo"))
        await self._verificar_puesto(db, contrato_data.get("puesto_id"))
        await self._verificar_departamento(db, contrato_data.get("departamento_id"))
        await self._verificar_tipo_contrato(db, contrato_data.get("tipo_contrato_id"))
        await self._verificar_supervisor(db, contrato_data.get("supervisor"))
        await self._verificar_tipo_asistencia(contrato_data.get("tipo_asistencia"))
        if contrato_data.get("tipo_asistencia") == "LIBRE":
            contrato_data["horario_inicio"] = contrato_data["horario_final"] = None
        self._validar_horario(
            contrato_data.get("horario_inicio"), contrato_data.get("horario_final")
        )
        horas = contrato_data.get("horas_a_trabajar")
        dias = contrato_data.get("dias_a_trabajar")
        if horas is not None and not 0 < horas <= 24:
            raise HTTPException(status_code=400, detail="Las horas por día deben estar entre 0 y 24")
        if dias is not None and not 0 < dias <= 31:
            raise HTTPException(status_code=400, detail="Los días por mes deben estar entre 0 y 31")
        if contrato_data.get("fecha_fin") and contrato_data["fecha_fin"] < contrato_data["fecha_inicio"]:
            raise HTTPException(status_code=400, detail="La fecha fin no puede ser anterior al inicio")
        campos_contrato = {
            "puesto_id", "puesto_descripcion", "departamento_id", "fecha_contratacion",
            "tipo_contrato_id", "salario", "supervisor", "estado", "tipo_asistencia",
            "horas_a_trabajar", "dias_a_trabajar", "horario_inicio", "horario_final",
        }
        for campo in campos_contrato:
            empleado_data.pop(campo, None)
        # Compatibilidad de lectura: conserva la fecha de primera contratación.
        empleado_data["fecha_contratacion"] = contrato_data["fecha_inicio"]
        empleado_data["codigo_empleado"] = codigo
        empleado_data["estado"] = {
            "activo": "activo", "suspendido": "suspendido",
            "finalizado": "terminado", "cancelado": "terminado",
        }[contrato_data["estado"]]
        empleado_data.setdefault("activo", True)
        try:
            empleado = RrhhEmpleado(**empleado_data)
            db.add(empleado)
            await db.flush()
            contrato = RrhhContrato(empleado_id=empleado.id, **contrato_data)
            db.add(contrato)
            await db.flush()
            if (contrato.estado in (\"activo\", \"suspendido\")
                    and contrato.fecha_inicio <= date.today()
                    and (contrato.fecha_fin is None or contrato.fecha_fin >= date.today())):
                await sincronizar_competencias_empleado(db, empleado.id, contrato.puesto_id)
            await db.commit()
            await db.refresh(empleado)
            await db.refresh(contrato)
            return {
                "empleado": RrhhEmpleadoRead.model_validate(empleado),
                "contrato": contrato,
            }
        except Exception:
            await db.rollback()
            raise

    async def create(self, db: AsyncSession, obj_in: RrhhEmpleadoCreate) -> RrhhEmpleadoRead:
        """Compatibilidad HTTP: el alta heredada también crea el primer contrato."""
        data = obj_in.model_dump()
        fecha_inicio = data.pop("fecha_contratacion") or date.today()
        estado = data.pop("estado", "activo")
        contrato = RrhhContratoCreate(
            tipo_contrato_id=data.pop("tipo_contrato_id", None),
            puesto_id=data.pop("puesto_id", None),
            puesto_descripcion=data.pop("puesto_descripcion", None),
            departamento_id=data.pop("departamento_id", None),
            supervisor=data.pop("supervisor", None),
            fecha_inicio=fecha_inicio,
            salario=data.pop("salario", None),
            estado={"vacaciones": "activo", "terminado": "finalizado"}.get(estado, estado),
            tipo_asistencia=data.pop("tipo_asistencia", "NO_LIBRE"),
            horas_a_trabajar=data.pop("horas_a_trabajar", None),
            dias_a_trabajar=data.pop("dias_a_trabajar", None),
            horario_inicio=data.pop("horario_inicio", None),
            horario_final=data.pop("horario_final", None),
        )
        empleado = RrhhEmpleadoCreate(**data)
        result = await self.create_with_contract(db, empleado, contrato)
        return result["empleado"]

    async def update(
        self, db: AsyncSession, id: int, obj_in: RrhhEmpleadoUpdate
    ) -> RrhhEmpleadoRead:
        db_obj = await db.get(RrhhEmpleado, id)
        if not db_obj:
            raise HTTPException(status_code=404, detail=f"{self.model_name} no encontrado")
        data = obj_in.model_dump(exclude_unset=True)
        laborales = {
            "puesto_id", "puesto_descripcion", "departamento_id", "fecha_contratacion",
            "tipo_contrato_id", "salario", "supervisor", "estado", "tipo_asistencia",
            "horas_a_trabajar", "dias_a_trabajar", "horario_inicio", "horario_final",
        }
        if laborales.intersection(data):
            raise HTTPException(
                status_code=409,
                detail="Las condiciones laborales se editan desde Contratos; el expediente solo contiene datos personales.",
            )
        if "carnet_identidad" in data:
            await self._verificar_carnet_unico(db, data["carnet_identidad"], excluir_id=id)
        if "correo" in data:
            await self._verificar_correo_unico(db, data["correo"], excluir_id=id)
        for field, value in data.items():
            setattr(db_obj, field, value)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return RrhhEmpleadoRead.model_validate(db_obj)

    async def eliminar(self, db: AsyncSession, id: int) -> dict:
        """Baja lógica si tiene historial o subordinados; si no, borrado físico."""
        db_obj = await db.get(RrhhEmpleado, id)
        if not db_obj:
            raise HTTPException(status_code=404, detail=f"{self.model_name} no encontrado")

        subordinados = await db.exec(
            select(func.count()).select_from(RrhhEmpleado).where(RrhhEmpleado.supervisor == id)
        )
        if (subordinados.one() or 0) > 0:
            return await self._desactivar(db, db_obj, "Tiene empleados a su cargo")

        es_responsable = await db.exec(
            select(func.count())
            .select_from(RrhhDepartamento)
            .where(RrhhDepartamento.responsable == id)
        )
        if (es_responsable.one() or 0) > 0:
            return await self._desactivar(db, db_obj, "Es responsable de un departamento")

        for modelo, campo in (
            (RrhhContrato, RrhhContrato.empleado_id),
            (RrhhAsistencia, RrhhAsistencia.empleado_id),
            (RrhhDeduccion, RrhhDeduccion.empleados_id),
            (RrhhBonificacion, RrhhBonificacion.empleados_id),
            (RrhhNominaEmpleado, RrhhNominaEmpleado.empleados_id),
            (RrhhSolicitud, RrhhSolicitud.empleado_id),
            (RrhhEvaluacion, RrhhEvaluacion.empleado_id),
            (RrhhPagoResultadoEmpleado, RrhhPagoResultadoEmpleado.empleado_id),
        ):
            dependientes = await db.exec(
                select(func.count()).select_from(modelo).where(campo == id)
            )
            if (dependientes.one() or 0) > 0:
                return await self._desactivar(
                    db, db_obj, f"Tiene registros de {modelo.__name__.lower()} asociados"
                )

        await db.delete(db_obj)
        await db.commit()
        return {"accion": "eliminado", "motivo": None}

    async def _desactivar(self, db: AsyncSession, db_obj: RrhhEmpleado, motivo: str) -> dict:
        db_obj.activo = False
        db.add(db_obj)
        await db.commit()
        return {"accion": "desactivado", "motivo": f"{motivo}; se marcó como inactivo."}


rrhh_empleado_service = RrhhEmpleadoService()
