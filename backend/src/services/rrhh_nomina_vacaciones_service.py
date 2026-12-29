"""Casos de uso de nómina de vacaciones y consumo de acumulados."""

from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from types import SimpleNamespace

from fastapi import HTTPException
from sqlalchemy import or_, func
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.domain.rrhh_nomina_calc import impuesto_sobre_promedio, neto_a_cobrar
from src.domain.rrhh_vacaciones_calc import dias_laborables_vacaciones
from src.models import (
    Moneda, RrhhEmpleado, RrhhDepartamento, RrhhPuesto, RrhhTipoPago,
    RrhhNomina, StockVacaciones, StockSalarios,
    RrhhNominaVacaciones, RrhhNominaVacacionesEmpleado,
    RrhhNominaVacacionesEmpleadoCondicionExtra, RrhhNominaVacacionesSolicitud,
    RrhhSolicitud, RrhhCondicionExtra,
)
from src.dto.rrhh_nomina_vacaciones_dto import (
    RrhhNominaVacacionesCreate, RrhhNominaVacacionesUpdate,
    RrhhNominaVacacionesConceptosUpdate, RrhhNominaVacacionesSeleccion,
    RrhhNominaVacacionesPagosEntrada, RrhhNominaVacacionesListado,
    RrhhNominaVacacionesDetalle, RrhhNominaVacacionesEmpleadoRead,
    RrhhNominaVacacionesCandidato,
    RrhhNominaVacacionesCondicionExtraRead,
    RrhhNominaVacacionesSolicitudRead,
)

CERO = Decimal("0.00")
CUATRO = Decimal("0.0001")


def _dinero(valor) -> Decimal:
    return Decimal(str(valor or 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _dias(valor) -> Decimal:
    return Decimal(str(valor or 0)).quantize(CUATRO, rounding=ROUND_HALF_UP)


class RrhhNominaVacacionesService:
    """Gestiona nóminas vacacionales sin alterar la nómina ordinaria."""

    async def _cabecera(self, db: AsyncSession, nomina_id: int):
        fila = await db.get(RrhhNominaVacaciones, nomina_id)
        if fila is None:
            raise HTTPException(404, "Nómina de vacaciones no encontrada")
        return fila

    @staticmethod
    def _editable(fila):
        if fila.estado != "pre_nomina":
            raise HTTPException(409, "La nómina de vacaciones está confirmada y es de solo lectura")

    async def _reconciliar_consumos(self, db: AsyncSession) -> None:
        """Convierte reservas en consumos cuando termina el período disfrutado."""
        asociaciones = (await db.exec(
            select(RrhhNominaVacacionesSolicitud)
            .join(
                RrhhSolicitud,
                RrhhSolicitud.id == RrhhNominaVacacionesSolicitud.solicitud_id,
            )
            .join(
                RrhhNominaVacacionesEmpleado,
                RrhhNominaVacacionesEmpleado.id
                == RrhhNominaVacacionesSolicitud.id_nomina_vacaciones_empleado,
            )
            .join(
                RrhhNominaVacaciones,
                RrhhNominaVacaciones.id
                == RrhhNominaVacacionesEmpleado.id_nomina_vacaciones,
            )
            .where(
                RrhhNominaVacacionesSolicitud.estado == "reservada",
                RrhhNominaVacaciones.estado == "nomina",
                RrhhSolicitud.fecha_fin <= date.today(),
            )
            .with_for_update()
        )).all()
        if not asociaciones:
            return
        for asociacion in asociaciones:
            solicitud = solicitudes_map[asociacion.solicitud_id]
            asociacion.estado = (
                "consumida" if solicitud.fecha_fin <= date.today() else "reservada"
            )
            db.add(asociacion)
        await db.commit()

    async def _validar_catalogos(self, db, moneda_id, metodo_id):
        if moneda_id is not None and not await db.get(Moneda, moneda_id):
            raise HTTPException(404, "La moneda no existe")
        if metodo_id is not None and not await db.get(RrhhTipoPago, metodo_id):
            raise HTTPException(404, "El método de pago no existe")

    async def _balances(self, db: AsyncSession, empleado_ids: set[int], bloquear=False):
        """Saldo acumulado menos consumos de nóminas confirmadas no anuladas."""
        if not empleado_ids:
            return {}
        stock_v = select(StockVacaciones).join(
            RrhhNomina, RrhhNomina.id == StockVacaciones.id_nomina
        ).where(
            StockVacaciones.id_empleado.in_(empleado_ids),
            RrhhNomina.estado == "nomina",
        ).order_by(StockVacaciones.id_empleado, StockVacaciones.id)
        stock_s = select(StockSalarios).join(
            RrhhNomina, RrhhNomina.id == StockSalarios.id_nomina
        ).where(
            StockSalarios.id_empleado.in_(empleado_ids),
            RrhhNomina.estado == "nomina",
        ).order_by(StockSalarios.id_empleado, StockSalarios.id)
        if bloquear:
            stock_v = stock_v.with_for_update()
            stock_s = stock_s.with_for_update()
        filas_v = (await db.exec(stock_v)).all()
        filas_s = (await db.exec(stock_s)).all()

        usados = await db.exec(
            select(
                RrhhNominaVacacionesEmpleado.id_empleado,
                func.coalesce(func.sum(RrhhNominaVacacionesEmpleado.dias_consumidos), 0),
                func.coalesce(func.sum(RrhhNominaVacacionesEmpleado.salario_consumido), 0),
            )
            .join(
                RrhhNominaVacaciones,
                RrhhNominaVacaciones.id == RrhhNominaVacacionesEmpleado.id_nomina_vacaciones,
            )
            .where(
                RrhhNominaVacacionesEmpleado.id_empleado.in_(empleado_ids),
                RrhhNominaVacaciones.estado == "nomina",
            )
            .group_by(RrhhNominaVacacionesEmpleado.id_empleado)
        )
        salida = {i: {"dias": Decimal("0"), "salario": CERO} for i in empleado_ids}
        for fila in filas_v:
            salida[fila.id_empleado]["dias"] += Decimal(fila.dias_acumulados)
        for fila in filas_s:
            salida[fila.id_empleado]["salario"] += Decimal(fila.salario_acumulado)
        for empleado_id, dias, salario in usados.all():
            salida[empleado_id]["dias"] -= Decimal(str(dias))
            salida[empleado_id]["salario"] -= Decimal(str(salario))
        for saldo in salida.values():
            saldo["dias"] = max(Decimal("0"), _dias(saldo["dias"]))
            saldo["salario"] = max(CERO, _dinero(saldo["salario"]))
        return salida

    async def _resumen(self, db, filas):
        moneda_ids = {x.moneda_id for x in filas}
        metodo_ids = {x.metodo_pago_id for x in filas if x.metodo_pago_id}
        monedas = {
            x.id_moneda: x for x in (await db.exec(
                select(Moneda).where(Moneda.id_moneda.in_(moneda_ids))
            )).all()
        } if moneda_ids else {}
        metodos = {
            x.id_tipo_pago: x.nombre for x in (await db.exec(
                select(RrhhTipoPago).where(RrhhTipoPago.id_tipo_pago.in_(metodo_ids))
            )).all()
        } if metodo_ids else {}
        ids = [x.id for x in filas]
        totales = {}
        if ids:
            result = await db.exec(
                select(
                    RrhhNominaVacacionesEmpleado.id_nomina_vacaciones,
                    func.count(),
                    func.coalesce(func.sum(RrhhNominaVacacionesEmpleado.devengado), 0),
                    func.coalesce(func.sum(RrhhNominaVacacionesEmpleado.impuesto), 0),
                    func.coalesce(func.sum(RrhhNominaVacacionesEmpleado.deducciones), 0),
                    func.coalesce(func.sum(RrhhNominaVacacionesEmpleado.neto_a_cobrar), 0),
                    func.count(RrhhNominaVacacionesEmpleado.fecha_pago),
                    func.coalesce(func.sum(RrhhNominaVacacionesEmpleado.monto), 0),
                ).where(
                    RrhhNominaVacacionesEmpleado.id_nomina_vacaciones.in_(ids)
                ).group_by(RrhhNominaVacacionesEmpleado.id_nomina_vacaciones)
            )
            totales = {r[0]: r[1:] for r in result.all()}
        salida = []
        for fila in filas:
            moneda = monedas.get(fila.moneda_id)
            t = totales.get(fila.id, (0, CERO, CERO, CERO, CERO, 0, CERO))
            salida.append(RrhhNominaVacacionesListado(
                id=fila.id, descripcion=fila.descripcion, fecha=fila.fecha,
                moneda_id=fila.moneda_id, moneda_nombre=moneda.nombre if moneda else None,
                moneda_simbolo=moneda.simbolo if moneda else None,
                metodo_pago_id=fila.metodo_pago_id,
                metodo_pago_nombre=metodos.get(fila.metodo_pago_id),
                tasa=fila.tasa, porcentaje_impuesto=fila.porcentaje_impuesto,
                estado=fila.estado, cantidad_empleados=int(t[0]),
                total_devengado=_dinero(t[1]), total_impuesto=_dinero(t[2]),
                total_deducciones=_dinero(t[3]), total_neto=_dinero(t[4]),
                cantidad_pagos=int(t[5]), total_pagado=_dinero(t[6]),
                created_at=fila.created_at, updated_at=fila.updated_at,
            ))
        return salida

    async def listar(self, db, estado=None, buscar=None):
        await self._reconciliar_consumos(db)
        query = select(RrhhNominaVacaciones)
        if estado:
            query = query.where(RrhhNominaVacaciones.estado == estado)
        else:
            query = query.where(RrhhNominaVacaciones.estado != "anulada")
        if buscar:
            query = query.where(RrhhNominaVacaciones.descripcion.ilike(f"%{buscar}%"))
        filas = (await db.exec(
            query.order_by(RrhhNominaVacaciones.fecha.desc(), RrhhNominaVacaciones.id.desc())
        )).all()
        return await self._resumen(db, filas)

    async def create(self, db, datos: RrhhNominaVacacionesCreate):
        await self._validar_catalogos(db, datos.moneda_id, datos.metodo_pago_id)
        fila = RrhhNominaVacaciones(**datos.model_dump(), estado="pre_nomina")
        db.add(fila)
        await db.commit()
        await db.refresh(fila)
        return await self.get(db, fila.id)

    async def update(self, db, nomina_id, datos: RrhhNominaVacacionesUpdate):
        fila = await self._cabecera(db, nomina_id)
        self._editable(fila)
        cambios = datos.model_dump(exclude_unset=True)
        await self._validar_catalogos(
            db, cambios.get("moneda_id"), cambios.get("metodo_pago_id")
        )
        for key, value in cambios.items():
            if value is not None:
                setattr(fila, key, value)
        if "porcentaje_impuesto" in cambios:
            detalles = (await db.exec(select(RrhhNominaVacacionesEmpleado).where(
                RrhhNominaVacacionesEmpleado.id_nomina_vacaciones == nomina_id
            ))).all()
            for detalle in detalles:
                detalle.devengado = _dinero(
                    detalle.salario_consumido + detalle.bonificaciones + detalle.pat
                )
                detalle.impuesto = _dinero(
                    impuesto_sobre_promedio(detalle.devengado, fila.porcentaje_impuesto)
                )
                detalle.neto_a_cobrar = neto_a_cobrar(
                    detalle.devengado, detalle.impuesto, detalle.deducciones
                )
                detalle.salario_neto = detalle.neto_a_cobrar
                detalle.updated_at = datetime.now()
                db.add(detalle)
        fila.updated_at = datetime.now()
        db.add(fila)
        await db.commit()
        return await self.get(db, nomina_id)

    async def eliminar(self, db, nomina_id):
        fila = await self._cabecera(db, nomina_id)
        if fila.estado == "pre_nomina":
            await db.delete(fila)
            await db.commit()
            return {"accion": "eliminado"}
        if fila.estado == "nomina":
            pagos = (await db.exec(select(RrhhNominaVacacionesEmpleado).where(
                RrhhNominaVacacionesEmpleado.id_nomina_vacaciones == nomina_id,
                or_(
                    RrhhNominaVacacionesEmpleado.fecha_pago.is_not(None),
                    RrhhNominaVacacionesEmpleado.monto.is_not(None),
                ),
            ))).all()
            if pagos:
                raise HTTPException(
                    409,
                    "No se puede anular una nómina de vacaciones con pagos registrados. "
                    "Primero debe resolverse la reversión del pago.",
                )
            asociaciones = (await db.exec(
                select(RrhhNominaVacacionesSolicitud)
                .join(
                    RrhhNominaVacacionesEmpleado,
                    RrhhNominaVacacionesEmpleado.id
                    == RrhhNominaVacacionesSolicitud.id_nomina_vacaciones_empleado,
                )
                .where(RrhhNominaVacacionesEmpleado.id_nomina_vacaciones == nomina_id)
            )).all()
            for asociacion in asociaciones:
                asociacion.estado = "liberada"
                db.add(asociacion)
            fila.estado = "anulada"
            fila.updated_at = datetime.now()
            db.add(fila)
            await db.commit()
        return {"accion": "anulada"}

    async def _empleados(self, db, fecha):
        from src.services.rrhh_nomina_service import rrhh_nomina_service
        return await rrhh_nomina_service._empleados_activos(db, fecha)

    async def candidatos(self, db, nomina_id):
        await self._reconciliar_consumos(db)
        cabecera = await self._cabecera(db, nomina_id)
        empleados = await self._empleados(db, cabecera.fecha)
        ids = {e.id for e in empleados}
        balances = await self._balances(db, ids)
        detalle = (await db.exec(select(RrhhNominaVacacionesEmpleado).where(
            RrhhNominaVacacionesEmpleado.id_nomina_vacaciones == nomina_id
        ))).all()
        seleccionados = {x.id_empleado: x for x in detalle}
        from src.services.rrhh_nomina_service import rrhh_nomina_service
        from src.services.rrhh_contrato_query import contratos_vigentes
        contratos = await contratos_vigentes(db, ids, cabecera.fecha)
        salarios = {i: contrato.salario for i, contrato in contratos.items() if contrato.salario is not None}
        ventana = SimpleNamespace(inicio_periodo=cabecera.fecha, fin_periodo=cabecera.fecha)
        bonificaciones_calculadas = await rrhh_nomina_service._sumar_movimientos(
            db, ventana, empleados, "bonificacion", salarios
        )
        deducciones_calculadas = await rrhh_nomina_service._sumar_movimientos(
            db, ventana, empleados, "deduccion", salarios
        )
        dept_ids = {c.departamento_id for c in contratos.values() if c.departamento_id}
        puesto_ids = {c.puesto_id for c in contratos.values() if c.puesto_id}
        departamentos = {
            x.id_departamento: x.nombre for x in (await db.exec(
                select(RrhhDepartamento).where(RrhhDepartamento.id_departamento.in_(dept_ids))
            )).all()
        } if dept_ids else {}
        puestos = {
            x.id_puesto: x.nombre for x in (await db.exec(
                select(RrhhPuesto).where(RrhhPuesto.id_puesto.in_(puesto_ids))
            )).all()
        } if puesto_ids else {}
        solicitudes = (await db.exec(
            select(RrhhSolicitud).where(
                RrhhSolicitud.empleado_id.in_(ids or {-1}),
                RrhhSolicitud.tipo == "vacaciones",
                RrhhSolicitud.estado == "aprobada",
            ).order_by(RrhhSolicitud.fecha_inicio, RrhhSolicitud.id)
        )).all() if ids else []
        asociaciones_activas = (await db.exec(
            select(RrhhNominaVacacionesSolicitud, RrhhNominaVacacionesEmpleado.id_nomina_vacaciones)
            .join(
                RrhhNominaVacacionesEmpleado,
                RrhhNominaVacacionesEmpleado.id
                == RrhhNominaVacacionesSolicitud.id_nomina_vacaciones_empleado,
            )
            .join(
                RrhhNominaVacaciones,
                RrhhNominaVacaciones.id == RrhhNominaVacacionesEmpleado.id_nomina_vacaciones,
            )
            .where(
                RrhhNominaVacacionesSolicitud.estado != "liberada",
                RrhhNominaVacaciones.estado != "anulada",
            )
        )).all()
        solicitud_asignada = {asoc.solicitud_id: (asoc, nomina_asignada) for asoc, nomina_asignada in asociaciones_activas}
        solicitudes_por_empleado = {}
        for solicitud in solicitudes:
            asociacion_actual = solicitud_asignada.get(solicitud.id)
            if asociacion_actual and asociacion_actual[1] != nomina_id:
                continue
            dias_laborables = dias_laborables_vacaciones(
                solicitud.fecha_inicio, solicitud.fecha_fin
            )
            if dias_laborables <= 0:
                continue
            solicitudes_por_empleado.setdefault(solicitud.empleado_id, []).append({
                "solicitud_id": solicitud.id,
                "fecha_inicio": solicitud.fecha_inicio,
                "fecha_fin": solicitud.fecha_fin,
                "motivo": solicitud.motivo,
                "dias_laborables": dias_laborables,
                "estado": asociacion_actual[0].estado if asociacion_actual else "disponible",
            })

        salida = []
        for empleado in empleados:
            saldo = balances.get(empleado.id, {"dias": Decimal("0"), "salario": CERO})
            fila = seleccionados.get(empleado.id)
            solicitudes_empleado = solicitudes_por_empleado.get(empleado.id, [])
            if fila is None and not solicitudes_empleado:
                continue
            dias = fila.dias_disponibles if fila else saldo["dias"]
            salario = fila.salario_disponible if fila else saldo["salario"]
            dias_origen = sum(x["dias_laborables"] for x in solicitudes_empleado)
            dias_consumidos = fila.dias_consumidos if fila else _dias(dias_origen)
            salario_consumido = fila.salario_consumido if fila else (
                _dinero(salario * dias_consumidos / dias) if dias else CERO
            )
            bon = fila.bonificaciones if fila else bonificaciones_calculadas.get(empleado.id, CERO)
            ded = fila.deducciones if fila else deducciones_calculadas.get(empleado.id, CERO)
            pat = fila.pat if fila else CERO
            dev = _dinero(salario_consumido + bon + pat)
            impuesto = impuesto_sobre_promedio(dev, cabecera.porcentaje_impuesto)
            neto = neto_a_cobrar(dev, impuesto, ded)
            salida.append(RrhhNominaVacacionesCandidato(
                id=fila.id if fila else None,
                empleado_id=empleado.id,
                empleado_codigo=empleado.codigo_empleado,
                empleado_nombre=f"{empleado.nombre} {empleado.apellido}".strip(),
                puesto_nombre=puestos.get(contratos[empleado.id].puesto_id if empleado.id in contratos else empleado.puesto_id),
                departamento_id=contratos[empleado.id].departamento_id if empleado.id in contratos else empleado.departamento_id,
                departamento_nombre=departamentos.get(contratos[empleado.id].departamento_id if empleado.id in contratos else empleado.departamento_id),
                dias_disponibles=_dias(dias), salario_disponible=_dinero(salario),
                dias_consumidos=_dias(dias_consumidos),
                salario_consumido=_dinero(salario_consumido),
                bonificaciones=_dinero(bon), deducciones=_dinero(ded), pat=_dinero(pat),
                devengado=dev, impuesto=_dinero(impuesto), neto_a_cobrar=_dinero(neto),
                fecha_pago=fila.fecha_pago if fila else None,
                monto=fila.monto if fila else None,
                metodo_id=fila.metodo_id if fila else None,
                metodo_nombre=None, referencia=fila.referencia if fila else None,
                seleccionado=fila is not None,
                solicitudes=[
                    RrhhNominaVacacionesSolicitudRead(**item)
                    for item in solicitudes_empleado
                ],
            ))
        return salida

    async def get(self, db, nomina_id):
        await self._reconciliar_consumos(db)
        cabecera = await self._cabecera(db, nomina_id)
        resumen = (await self._resumen(db, [cabecera]))[0]
        filas = (await db.exec(select(RrhhNominaVacacionesEmpleado).where(
            RrhhNominaVacacionesEmpleado.id_nomina_vacaciones == nomina_id
        ).order_by(RrhhNominaVacacionesEmpleado.id))).all()
        empleados = {x.id: x for x in (await db.exec(
            select(RrhhEmpleado).where(RrhhEmpleado.id.in_({f.id_empleado for f in filas}))
        )).all()} if filas else {}
        metodos = {x.id_tipo_pago: x.nombre for x in (await db.exec(
            select(RrhhTipoPago).where(RrhhTipoPago.id_tipo_pago.in_(
                {f.metodo_id for f in filas if f.metodo_id}
            ))
        )).all()} if any(f.metodo_id for f in filas) else {}
        from src.services.rrhh_contrato_query import contratos_vigentes
        contratos = await contratos_vigentes(db, set(empleados), cabecera.fecha)
        dept_ids = {c.departamento_id for c in contratos.values() if c.departamento_id}
        puesto_ids = {c.puesto_id for c in contratos.values() if c.puesto_id}
        departamentos = {x.id_departamento: x.nombre for x in (await db.exec(
            select(RrhhDepartamento).where(RrhhDepartamento.id_departamento.in_(dept_ids))
        )).all()} if dept_ids else {}
        puestos = {x.id_puesto: x.nombre for x in (await db.exec(
            select(RrhhPuesto).where(RrhhPuesto.id_puesto.in_(puesto_ids))
        )).all()} if puesto_ids else {}
        asociaciones = (await db.exec(
            select(RrhhNominaVacacionesSolicitud).where(
                RrhhNominaVacacionesSolicitud.id_nomina_vacaciones_empleado.in_(
                    {f.id for f in filas}
                )
            ).order_by(RrhhNominaVacacionesSolicitud.id)
        )).all() if filas else []
        solicitud_ids = {a.solicitud_id for a in asociaciones}
        solicitudes_map = {x.id: x for x in (await db.exec(
            select(RrhhSolicitud).where(RrhhSolicitud.id.in_(solicitud_ids))
        )).all()} if solicitud_ids else {}
        solicitudes_por_detalle = {}
        for asociacion in asociaciones:
            solicitud = solicitudes_map.get(asociacion.solicitud_id)
            if solicitud is None:
                continue
            solicitudes_por_detalle.setdefault(
                asociacion.id_nomina_vacaciones_empleado, []
            ).append(RrhhNominaVacacionesSolicitudRead(
                solicitud_id=solicitud.id,
                fecha_inicio=solicitud.fecha_inicio,
                fecha_fin=solicitud.fecha_fin,
                motivo=solicitud.motivo,
                dias_laborables=asociacion.dias_laborables,
                estado=asociacion.estado,
            ))
        detalle = []
        for fila in filas:
            emp = empleados.get(fila.id_empleado)
            detalle.append(RrhhNominaVacacionesEmpleadoRead(
                id=fila.id, empleado_id=fila.id_empleado,
                empleado_codigo=emp.codigo_empleado if emp else None,
                empleado_nombre=f"{emp.nombre} {emp.apellido}".strip() if emp else None,
                puesto_nombre=puestos.get(contratos[fila.id_empleado].puesto_id if fila.id_empleado in contratos else emp.puesto_id) if emp else None,
                departamento_id=contratos[fila.id_empleado].departamento_id if fila.id_empleado in contratos else (emp.departamento_id if emp else None),
                departamento_nombre=departamentos.get(contratos[fila.id_empleado].departamento_id if fila.id_empleado in contratos else (emp.departamento_id if emp else None)),
                dias_disponibles=fila.dias_disponibles, salario_disponible=fila.salario_disponible,
                dias_consumidos=fila.dias_consumidos, salario_consumido=fila.salario_consumido,
                bonificaciones=fila.bonificaciones, deducciones=fila.deducciones, pat=fila.pat,
                devengado=fila.devengado, impuesto=fila.impuesto,
                neto_a_cobrar=fila.neto_a_cobrar, fecha_pago=fila.fecha_pago,
                monto=fila.monto, metodo_id=fila.metodo_id,
                metodo_nombre=metodos.get(fila.metodo_id), referencia=fila.referencia,
                solicitudes=solicitudes_por_detalle.get(fila.id, []),
            ))
        return RrhhNominaVacacionesDetalle(**resumen.model_dump(), empleados=detalle)

    async def guardar_empleados(self, db, nomina_id, datos: RrhhNominaVacacionesSeleccion):
        cabecera = await self._cabecera(db, nomina_id)
        self._editable(cabecera)
        if len(datos.empleado_ids) != len(set(datos.empleado_ids)):
            raise HTTPException(422, "No repitas empleados en la selección")
        candidatos = {x.empleado_id: x for x in await self.candidatos(db, nomina_id)}
        if any(i not in candidatos for i in datos.empleado_ids):
            raise HTTPException(422, "La selección contiene empleados no elegibles")
        existentes = (await db.exec(select(RrhhNominaVacacionesEmpleado).where(
            RrhhNominaVacacionesEmpleado.id_nomina_vacaciones == nomina_id
        ))).all()
        por_id = {x.id_empleado: x for x in existentes}
        for empleado_id in set(por_id) - set(datos.empleado_ids):
            condiciones = (await db.exec(select(RrhhNominaVacacionesEmpleadoCondicionExtra).where(
                RrhhNominaVacacionesEmpleadoCondicionExtra.id_nomina_vacaciones == nomina_id,
                RrhhNominaVacacionesEmpleadoCondicionExtra.id_empleado == empleado_id,
            ))).all()
            for condicion in condiciones:
                await db.delete(condicion)
            await db.delete(por_id[empleado_id])
        for empleado_id in datos.empleado_ids:
            c = candidatos[empleado_id]
            detalle_empleado = por_id.get(empleado_id)
            ids_asociados = set()
            if detalle_empleado is not None:
                asociaciones_existentes = (await db.exec(
                    select(RrhhNominaVacacionesSolicitud).where(
                        RrhhNominaVacacionesSolicitud.id_nomina_vacaciones_empleado == detalle_empleado.id,
                        RrhhNominaVacacionesSolicitud.estado != "liberada",
                    )
                )).all()
                ids_asociados = {a.solicitud_id for a in asociaciones_existentes}
                if not any(x.solicitud_id not in ids_asociados for x in c.solicitudes):
                    continue
            if not c.solicitudes:
                raise HTTPException(422, f"El empleado {empleado_id} no tiene solicitudes de vacaciones aprobadas y disponibles")
            dias_solicitados = _dias(sum(x.dias_laborables for x in c.solicitudes))
            dias_disponibles = _dias(c.dias_disponibles)
            salario_disponible = _dinero(c.salario_disponible)
            if dias_solicitados > dias_disponibles or dias_disponibles <= 0:
                raise HTTPException(409, f"Las solicitudes del empleado {empleado_id} exceden su saldo de días")
            salario = _dinero(salario_disponible * dias_solicitados / dias_disponibles)
            bon = _dinero(detalle_empleado.bonificaciones if detalle_empleado else c.bonificaciones)
            ded = _dinero(detalle_empleado.deducciones if detalle_empleado else c.deducciones)
            pat = _dinero(detalle_empleado.pat if detalle_empleado else c.pat)
            dev = _dinero(salario + bon + pat)
            impuesto = _dinero(impuesto_sobre_promedio(dev, cabecera.porcentaje_impuesto))
            neto = neto_a_cobrar(dev, impuesto, ded)
            if detalle_empleado is None:
                detalle_empleado = RrhhNominaVacacionesEmpleado(
                    id_nomina_vacaciones=nomina_id, id_empleado=empleado_id,
                    bonificaciones=bon, deducciones=ded, pat=pat,
                )
            detalle_empleado.dias_disponibles = dias_disponibles
            detalle_empleado.salario_disponible = salario_disponible
            detalle_empleado.dias_consumidos = dias_solicitados
            detalle_empleado.salario_consumido = salario
            detalle_empleado.devengado = dev
            detalle_empleado.impuesto = impuesto
            detalle_empleado.salario_neto = neto
            detalle_empleado.neto_a_cobrar = neto
            detalle_empleado.updated_at = datetime.now()
            db.add(detalle_empleado)
            await db.flush()
            for solicitud in c.solicitudes:
                if solicitud.solicitud_id in ids_asociados:
                    continue
                db.add(RrhhNominaVacacionesSolicitud(
                    id_nomina_vacaciones_empleado=detalle_empleado.id,
                    solicitud_id=solicitud.solicitud_id,
                    dias_laborables=solicitud.dias_laborables,
                    estado="asignada",
                ))
        await db.commit()
        return await self.get(db, nomina_id)

    async def actualizar_conceptos(self, db, nomina_id, empleado_id, datos: RrhhNominaVacacionesConceptosUpdate):
        cabecera = await self._cabecera(db, nomina_id)
        self._editable(cabecera)
        fila = (await db.exec(select(RrhhNominaVacacionesEmpleado).where(
            RrhhNominaVacacionesEmpleado.id_nomina_vacaciones == nomina_id,
            RrhhNominaVacacionesEmpleado.id_empleado == empleado_id,
        ))).first()
        if not fila:
            raise HTTPException(404, "El empleado no pertenece a esta nómina de vacaciones")
        dias = _dias(datos.dias_consumidos)
        asociaciones = (await db.exec(select(RrhhNominaVacacionesSolicitud).where(
            RrhhNominaVacacionesSolicitud.id_nomina_vacaciones_empleado == fila.id,
            RrhhNominaVacacionesSolicitud.estado != "liberada",
        ))).all()
        dias_origen = _dias(sum(a.dias_laborables for a in asociaciones))
        if dias != dias_origen:
            raise HTTPException(
                422,
                f"Los días consumidos deben coincidir con las solicitudes aprobadas asociadas ({dias_origen}).",
            )
        if dias > fila.dias_disponibles:
            raise HTTPException(422, "Los días a consumir superan el saldo disponible")
        if fila.dias_disponibles == 0 and dias > 0:
            raise HTTPException(422, "El empleado no tiene días de vacaciones disponibles")
        salario = (
            _dinero(fila.salario_disponible * dias / fila.dias_disponibles)
            if fila.dias_disponibles else CERO
        )
        fila.dias_consumidos = dias
        fila.salario_consumido = salario
        fila.bonificaciones = _dinero(datos.bonificaciones)
        fila.deducciones = _dinero(datos.deducciones)
        if datos.condiciones_extra is not None:
            anteriores = (await db.exec(select(RrhhNominaVacacionesEmpleadoCondicionExtra).where(
                RrhhNominaVacacionesEmpleadoCondicionExtra.id_nomina_vacaciones == nomina_id,
                RrhhNominaVacacionesEmpleadoCondicionExtra.id_empleado == empleado_id,
            ))).all()
            for anterior in anteriores:
                await db.delete(anterior)
            ids = [x.condicion_extra_id for x in datos.condiciones_extra]
            if len(ids) != len(set(ids)):
                raise HTTPException(422, "No repitas una condición extra en el mismo empleado")
            catalogo = {}
            if ids:
                catalogo = {x.id: x for x in (await db.exec(select(RrhhCondicionExtra).where(
                    RrhhCondicionExtra.id.in_(ids), RrhhCondicionExtra.activo == True
                ))).all()}
            if len(catalogo) != len(set(ids)):
                raise HTTPException(422, "Una condición extra no existe o está inactiva")
            total_pat = CERO
            for item in datos.condiciones_extra:
                condicion = catalogo[item.condicion_extra_id]
                horas = _dinero(item.cantidad_horas)
                pago = _dinero(horas * condicion.tarifa_x_hora)
                total_pat += pago
                db.add(RrhhNominaVacacionesEmpleadoCondicionExtra(
                    id_nomina_vacaciones=nomina_id, id_empleado=empleado_id,
                    id_condicion_extra=condicion.id, cantidad_horas=horas,
                    tarifa_hora_aplicada=condicion.tarifa_x_hora, pago=pago,
                ))
            fila.pat = _dinero(total_pat)
        elif datos.pat is not None:
            fila.pat = _dinero(datos.pat)
        fila.devengado = _dinero(salario + fila.bonificaciones + fila.pat)
        fila.impuesto = _dinero(impuesto_sobre_promedio(fila.devengado, cabecera.porcentaje_impuesto))
        fila.neto_a_cobrar = neto_a_cobrar(fila.devengado, fila.impuesto, fila.deducciones)
        fila.salario_neto = fila.neto_a_cobrar
        fila.updated_at = datetime.now()
        db.add(fila)
        await db.commit()
        return await self.get(db, nomina_id)


    async def listar_condiciones_extra_empleado(self, db, nomina_id, empleado_id):
        await self._cabecera(db, nomina_id)
        filas = (await db.exec(
            select(RrhhNominaVacacionesEmpleadoCondicionExtra, RrhhCondicionExtra)
            .join(
                RrhhCondicionExtra,
                RrhhCondicionExtra.id == RrhhNominaVacacionesEmpleadoCondicionExtra.id_condicion_extra,
            )
            .where(
                RrhhNominaVacacionesEmpleadoCondicionExtra.id_nomina_vacaciones == nomina_id,
                RrhhNominaVacacionesEmpleadoCondicionExtra.id_empleado == empleado_id,
            )
            .order_by(RrhhNominaVacacionesEmpleadoCondicionExtra.id)
        )).all()
        return [
            RrhhNominaVacacionesCondicionExtraRead(
                id=fila.id, condicion_extra_id=fila.id_condicion_extra,
                nombre=condicion.nombre, cantidad_horas=fila.cantidad_horas,
                tarifa_hora_aplicada=fila.tarifa_hora_aplicada, pago=fila.pago,
            )
            for fila, condicion in filas
        ]

    async def confirmar(self, db, nomina_id):
        await self._reconciliar_consumos(db)
        cabecera = await self._cabecera(db, nomina_id)
        self._editable(cabecera)
        filas = (await db.exec(select(RrhhNominaVacacionesEmpleado).where(
            RrhhNominaVacacionesEmpleado.id_nomina_vacaciones == nomina_id
        ).order_by(RrhhNominaVacacionesEmpleado.id_empleado))).all()
        if not filas:
            raise HTTPException(400, "Selecciona al menos un empleado antes de confirmar")
        # La solicitud aprobada es la fuente auditable del consumo. Se bloquean
        # sus filas y se valida que sigan aprobadas y pertenezcan al empleado.
        detalle_ids = {f.id for f in filas}
        asociaciones = (await db.exec(
            select(RrhhNominaVacacionesSolicitud)
            .where(
                RrhhNominaVacacionesSolicitud.id_nomina_vacaciones_empleado.in_(detalle_ids),
                RrhhNominaVacacionesSolicitud.estado == "asignada",
            )
            .with_for_update()
        )).all()
        if not asociaciones:
            raise HTTPException(409, "Asocia solicitudes de vacaciones aprobadas antes de confirmar")
        solicitudes_map = {x.id: x for x in (await db.exec(
            select(RrhhSolicitud)
            .where(RrhhSolicitud.id.in_({a.solicitud_id for a in asociaciones}))
            .with_for_update()
        )).all()}
        detalle_por_id = {f.id: f for f in filas}
        dias_por_detalle = {}
        for asociacion in asociaciones:
            solicitud = solicitudes_map.get(asociacion.solicitud_id)
            detalle = detalle_por_id.get(asociacion.id_nomina_vacaciones_empleado)
            if (
                solicitud is None or detalle is None
                or solicitud.estado != "aprobada"
                or solicitud.tipo != "vacaciones"
                or solicitud.empleado_id != detalle.id_empleado
            ):
                raise HTTPException(409, "Una solicitud asociada ya no está aprobada o no corresponde al empleado")
            dias_por_detalle[detalle.id] = (
                dias_por_detalle.get(detalle.id, 0) + asociacion.dias_laborables
            )
        for detalle in filas:
            if detalle.id not in dias_por_detalle:
                raise HTTPException(409, f"El empleado {detalle.id_empleado} no tiene una solicitud aprobada asociada")
            if _dias(dias_por_detalle.get(detalle.id, 0)) != _dias(detalle.dias_consumidos):
                raise HTTPException(409, f"Los días consumidos del empleado {detalle.id_empleado} no coinciden con sus solicitudes")
        # Bloquea los registros fuente; dos nóminas concurrentes no podrán
        # consumir el mismo saldo sin que la segunda vuelva a validar.
        balances = await self._balances(db, {f.id_empleado for f in filas}, bloquear=True)
        for fila in filas:
            saldo = balances[fila.id_empleado]
            if fila.dias_consumidos > saldo["dias"] or fila.salario_consumido > saldo["salario"]:
                raise HTTPException(
                    409,
                    f"El saldo de vacaciones de {fila.id_empleado} cambió. Actualiza la selección antes de confirmar.",
                )
        for asociacion in asociaciones:
            asociacion.estado = "consumida"
            db.add(asociacion)
        cabecera.estado = "nomina"
        cabecera.updated_at = datetime.now()
        db.add(cabecera)
        await db.commit()
        return await self.get(db, nomina_id)

    async def guardar_pagos(self, db, nomina_id, datos: RrhhNominaVacacionesPagosEntrada):
        await self._reconciliar_consumos(db)
        cabecera = await self._cabecera(db, nomina_id)
        if cabecera.estado != "nomina":
            raise HTTPException(409, "Confirma la nómina antes de registrar pagos")
        filas = (await db.exec(select(RrhhNominaVacacionesEmpleado).where(
            RrhhNominaVacacionesEmpleado.id_nomina_vacaciones == nomina_id
        ))).all()
        por_empleado = {x.id_empleado: x for x in filas}
        ids = [x.empleado_id for x in datos.pagos]
        if len(ids) != len(set(ids)):
            raise HTTPException(422, "No repitas empleados en los pagos")
        metodos = {x.id_tipo_pago for x in (await db.exec(select(RrhhTipoPago))).all()}
        for item in datos.pagos:
            fila = por_empleado.get(item.empleado_id)
            if not fila:
                raise HTTPException(422, f"El empleado {item.empleado_id} no pertenece a esta nómina")
            if item.fecha_pago is None and item.metodo_id is None and item.monto is None:
                fila.fecha_pago = fila.monto = fila.metodo_id = fila.referencia = None
            else:
                if item.monto is None or item.metodo_id is None:
                    raise HTTPException(422, "Indica monto y método de pago")
                if item.metodo_id not in metodos:
                    raise HTTPException(404, "El método de pago no existe")
                fila.fecha_pago = item.fecha_pago or date.today()
                fila.monto = _dinero(item.monto)
                fila.metodo_id = item.metodo_id
                fila.referencia = (item.referencia or "").strip() or None
            fila.updated_at = datetime.now()
            db.add(fila)
        await db.commit()
        return await self.get(db, nomina_id)


rrhh_nomina_vacaciones_service = RrhhNominaVacacionesService()
