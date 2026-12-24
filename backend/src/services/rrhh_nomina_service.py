"""Servicio del submódulo RRHH — Nómina y pagos (Fase 6 v2).

La nómina pasa a ser un **lote**: una cabecera con descripción, periodo
(referencia al catálogo compartido `periodo_evaluaciones`), rango, moneda,
tasa y porcentaje de impuesto, y un detalle por empleado en
`nomina_empleados`. Al guardar la selección se **recalculan y congelan** los
importes de cada empleado:

- `salario_base` + `horas_extras` = horas trabajadas del periodo (extras
  incluidas) × tarifa horaria derivada del salario mensual.
- `bonificaciones` / `deducciones` = suma de los movimientos del empleado que
  solapan el periodo (los porcentuales se convierten sobre el salario).
- `devengado` = A cobrar + bonificaciones.
- `impuesto` = max(0, devengado − salario promedio) × porcentaje del lote.
- `neto_a_cobrar` = devengado − impuesto − deducciones.

Ciclo de vida: `pre_nomina` (editable) → `nomina` (confirmada, de solo
lectura). Una nómina confirmada no se edita ni su detalle cambia: al
eliminarla queda **anulada** (borrado lógico) conservando el detalle y los
pagos; las pre-nómina se borran físicamente. El pago se registra por
empleado una vez confirmada la nómina y se guarda en `nomina_empleados`
(fecha, monto, método y referencia).
"""

from datetime import date, datetime
from types import SimpleNamespace
from decimal import Decimal
from typing import List, Optional

from fastapi import HTTPException
from sqlalchemy import or_, and_
from sqlmodel import select, func
from sqlmodel.ext.asyncio.session import AsyncSession

from src.domain.rrhh_asistencia_calc import (
    calcular_horas_extras,
    calcular_horas_trabajadas,
)
from src.services.rrhh_contrato_query import contratos_vigentes, contratos_para_registros
from src.domain.rrhh_nomina_calc import (
    impuesto_sobre_promedio,
    monto_aplicado,
    neto_a_cobrar,
    pago_por_horas,
    redondear,
    tarifa_hora,
)
from src.dto import (
    RrhhNominaCreate,
    RrhhNominaUpdate,
    RrhhNominaListado,
    RrhhNominaDetalle,
    RrhhNominaEmpleadoRead,
    RrhhNominaCandidato,
    RrhhNominaSeleccion,
    RrhhNominaPagosEntrada,
    RrhhPagoListado,
    RrhhCostoDepartamento,
    RrhhReporteCosto,
)
from src.models import (
    RrhhContrato,
    RrhhNomina,
    RrhhNominaEmpleado,
    RrhhCondicionExtra,
    RrhhNominaEmpleadoCondicionExtra,
    StockVacaciones,
    StockSalarios,
    RrhhEmpleado,
    RrhhDepartamento,
    RrhhPuesto,
    RrhhDeduccion,
    RrhhBonificacion,
    RrhhTipoDeduccion,
    RrhhTipoBonificacion,
    RrhhTipoPago,
    RrhhAsistencia,
    RrhhPeriodoEvaluacion,
    Moneda,
)

CERO = Decimal("0.00")


class RrhhNominaService:
    """Cabecera del lote, selección de empleados, pagos y costo."""

    # ── Resolución en lote ─────────────────────────────────────────────────

    async def _empleados_por_id(self, db: AsyncSession, ids) -> dict:
        if not ids:
            return {}
        res = await db.exec(select(RrhhEmpleado).where(RrhhEmpleado.id.in_(ids)))
        return {e.id: e for e in res.all()}

    async def _departamentos_por_id(self, db: AsyncSession, ids) -> dict:
        if not ids:
            return {}
        res = await db.exec(
            select(RrhhDepartamento.id_departamento, RrhhDepartamento.nombre).where(
                RrhhDepartamento.id_departamento.in_(ids)
            )
        )
        return {row[0]: row[1] for row in res.all()}

    async def _puestos_por_id(self, db: AsyncSession, ids) -> dict:
        if not ids:
            return {}
        res = await db.exec(
            select(RrhhPuesto.id_puesto, RrhhPuesto.nombre).where(
                RrhhPuesto.id_puesto.in_(ids)
            )
        )
        return {row[0]: row[1] for row in res.all()}

    async def _monedas_por_id(self, db: AsyncSession, ids) -> dict:
        if not ids:
            return {}
        res = await db.exec(select(Moneda).where(Moneda.id_moneda.in_(ids)))
        return {m.id_moneda: m for m in res.all()}

    async def _periodos_por_id(self, db: AsyncSession, ids) -> dict:
        if not ids:
            return {}
        res = await db.exec(
            select(
                RrhhPeriodoEvaluacion.id_periodo_evaluacion,
                RrhhPeriodoEvaluacion.nombre,
            ).where(RrhhPeriodoEvaluacion.id_periodo_evaluacion.in_(ids))
        )
        return {row[0]: row[1] for row in res.all()}

    @staticmethod
    def _nombre_completo(empleado) -> Optional[str]:
        if not empleado:
            return None
        return f"{empleado.nombre} {empleado.apellido}".strip()

    async def _resolucion_listado(self, db: AsyncSession, filas: List) -> dict:
        """Carga monedas, periodos, totales de detalle y pagos en lote."""
        monedas = await self._monedas_por_id(db, {f.moneda_id for f in filas})
        periodos = await self._periodos_por_id(
            db, {f.periodo_id for f in filas if f.periodo_id}
        )
        metodos_pago = await self._tipos_pago(
            db, {f.metodo_pago_id for f in filas if f.metodo_pago_id}
        )
        nomina_ids = [f.id for f in filas]

        totales: dict[int, tuple] = {}
        pagos_por_nomina: dict[int, tuple] = {}
        if nomina_ids:
            res = await db.exec(
                select(
                    RrhhNominaEmpleado.nomina_id,
                    func.count().label("cantidad"),
                    func.coalesce(func.sum(RrhhNominaEmpleado.devengado), 0),
                    func.coalesce(func.sum(RrhhNominaEmpleado.impuesto), 0),
                    func.coalesce(func.sum(RrhhNominaEmpleado.deducciones), 0),
                    func.coalesce(func.sum(RrhhNominaEmpleado.neto_a_cobrar), 0),
                )
                .where(RrhhNominaEmpleado.nomina_id.in_(nomina_ids))
                .group_by(RrhhNominaEmpleado.nomina_id)
            )
            totales = {
                row[0]: (row[1], row[2], row[3], row[4], row[5])
                for row in res.all()
            }

            res = await db.exec(
                select(
                    RrhhNominaEmpleado.nomina_id,
                    func.count(RrhhNominaEmpleado.fecha_pago).label("cantidad"),
                    func.coalesce(func.sum(RrhhNominaEmpleado.monto), 0),
                )
                .where(RrhhNominaEmpleado.nomina_id.in_(nomina_ids))
                .group_by(RrhhNominaEmpleado.nomina_id)
            )
            pagos_por_nomina = {row[0]: (row[1], row[2]) for row in res.all()}

        return {
            "monedas": monedas,
            "periodos": periodos,
            "metodos_pago": metodos_pago,
            "totales": totales,
            "pagos": pagos_por_nomina,
        }

    def _construir_listado(self, fila, resolucion: dict) -> RrhhNominaListado:
        moneda = resolucion["monedas"].get(fila.moneda_id)
        cantidad, devengado, impuesto, deducciones, neto = resolucion[
            "totales"
        ].get(fila.id, (0, CERO, CERO, CERO, CERO))
        cantidad_pagos, total_pagado = resolucion["pagos"].get(fila.id, (0, CERO))
        return RrhhNominaListado(
            id=fila.id,
            descripcion=fila.descripcion,
            periodo_id=fila.periodo_id,
            periodo_nombre=resolucion["periodos"].get(fila.periodo_id),
            inicio_periodo=fila.inicio_periodo,
            fin_periodo=fila.fin_periodo,
            moneda_id=fila.moneda_id,
            tasa=fila.tasa,
            porcentaje_impuesto=fila.porcentaje_impuesto,
            estado=fila.estado,
            moneda_nombre=moneda.nombre if moneda else None,
            moneda_simbolo=moneda.simbolo if moneda else None,
            metodo_pago_id=fila.metodo_pago_id,
            metodo_pago_nombre=resolucion["metodos_pago"].get(
                fila.metodo_pago_id
            ),
            cantidad_empleados=int(cantidad),
            total_devengado=Decimal(str(devengado)),
            total_impuesto=Decimal(str(impuesto)),
            total_deducciones=Decimal(str(deducciones)),
            total_neto=Decimal(str(neto)),
            total_pagado=Decimal(str(total_pagado)),
            cantidad_pagos=int(cantidad_pagos),
            created_at=fila.created_at,
            updated_at=fila.updated_at,
        )

    # ── Validaciones ───────────────────────────────────────────────────────

    async def _validar_cabecera(self, db: AsyncSession, datos: dict) -> None:
        inicio = datos.get("inicio_periodo")
        fin = datos.get("fin_periodo")
        if inicio is not None and fin is not None and fin < inicio:
            raise HTTPException(
                status_code=422,
                detail="El fin del periodo debe ser posterior o igual al inicio",
            )
        periodo_id = datos.get("periodo_id")
        if periodo_id is not None and not await db.get(
            RrhhPeriodoEvaluacion, periodo_id
        ):
            raise HTTPException(status_code=404, detail="El periodo no existe")
        moneda_id = datos.get("moneda_id")
        if moneda_id is not None and not await db.get(Moneda, moneda_id):
            raise HTTPException(status_code=404, detail="La moneda no existe")
        metodo_pago_id = datos.get("metodo_pago_id")
        if metodo_pago_id is not None and not await db.get(
            RrhhTipoPago, metodo_pago_id
        ):
            raise HTTPException(
                status_code=404, detail="El método de pago no existe"
            )

    async def _buscar_o_404(self, db: AsyncSession, id: int) -> RrhhNomina:
        nomina = await db.get(RrhhNomina, id)
        if not nomina:
            raise HTTPException(status_code=404, detail="Nómina no encontrada")
        return nomina

    @staticmethod
    def _exigir_pre_nomina(nomina: RrhhNomina, accion: str) -> None:
        if nomina.estado != "pre_nomina":
            raise HTTPException(
                status_code=409,
                detail=f"La nómina ya está confirmada; no se puede {accion}",
            )

    async def _acumulados_stock(self, db: AsyncSession, empleado_ids: set[int]) -> dict:
        """Suma los stocks de nóminas confirmadas; excluye pre-nóminas y anuladas."""
        if not empleado_ids:
            return {}
        vacaciones = await db.exec(
            select(
                StockVacaciones.id_empleado,
                func.coalesce(func.sum(StockVacaciones.dias_acumulados), 0),
            )
            .join(RrhhNomina, RrhhNomina.id == StockVacaciones.id_nomina)
            .where(
                StockVacaciones.id_empleado.in_(empleado_ids),
                RrhhNomina.estado == "nomina",
            )
            .group_by(StockVacaciones.id_empleado)
        )
        salarios = await db.exec(
            select(
                StockSalarios.id_empleado,
                func.coalesce(func.sum(StockSalarios.salario_acumulado), 0),
            )
            .join(RrhhNomina, RrhhNomina.id == StockSalarios.id_nomina)
            .where(
                StockSalarios.id_empleado.in_(empleado_ids),
                RrhhNomina.estado == "nomina",
            )
            .group_by(StockSalarios.id_empleado)
        )
        salida = {}
        for empleado_id, total in vacaciones.all():
            salida.setdefault(empleado_id, {})["dias"] = Decimal(str(total))
        for empleado_id, total in salarios.all():
            salida.setdefault(empleado_id, {})["salario"] = Decimal(str(total))
        return salida

    @staticmethod
    def _proyeccion_stock(fila, salario) -> tuple[Decimal, Decimal]:
        """Acumulado estimado del periodo actual, aún no persistido."""
        dias = (Decimal(str(fila.dias_trabajados)) * Decimal("0.0909")).quantize(
            Decimal("0.0001")
        )
        importe = (Decimal("8") * Decimal(str(salario or 0)) * dias).quantize(
            Decimal("0.01")
        )
        return dias, importe

    # ── Lectura ─────────────────────────────────────────────────────────────

    async def listar(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        estado: Optional[str] = None,
        desde: Optional[date] = None,
        hasta: Optional[date] = None,
        buscar: Optional[str] = None,
    ) -> List[RrhhNominaListado]:
        statement = select(RrhhNomina)
        if estado:
            statement = statement.where(RrhhNomina.estado == estado)
        else:
            # Las nóminas anuladas (borrado lógico) salen del listado.
            statement = statement.where(RrhhNomina.estado != "anulada")
        if desde is not None:
            statement = statement.where(RrhhNomina.fin_periodo >= desde)
        if hasta is not None:
            statement = statement.where(RrhhNomina.inicio_periodo <= hasta)
        if buscar:
            statement = statement.outerjoin(
                RrhhPeriodoEvaluacion,
                RrhhNomina.periodo_id
                == RrhhPeriodoEvaluacion.id_periodo_evaluacion,
            ).where(
                or_(
                    RrhhNomina.descripcion.ilike(f"%{buscar}%"),
                    RrhhPeriodoEvaluacion.nombre.ilike(f"%{buscar}%"),
                )
            )

        statement = (
            statement.order_by(RrhhNomina.inicio_periodo.desc(), RrhhNomina.id.desc())
            .offset(skip)
            .limit(limit)
        )
        filas = list((await db.exec(statement)).all())
        if not filas:
            return []
        resolucion = await self._resolucion_listado(db, filas)
        return [self._construir_listado(f, resolucion) for f in filas]

    async def get(self, db: AsyncSession, id: int) -> RrhhNominaDetalle:
        fila = await self._buscar_o_404(db, id)
        resolucion = await self._resolucion_listado(db, [fila])
        base = self._construir_listado(fila, resolucion)
        empleados = await self._detalle_empleados(db, [fila])
        return RrhhNominaDetalle(
            **base.model_dump(),
            empleados=empleados,
        )

    async def _detalle_empleados(
        self, db: AsyncSession, nominas: List[RrhhNomina]
    ) -> List[RrhhNominaEmpleadoRead]:
        nomina_ids = [n.id for n in nominas]
        filas = list((await db.exec(
            select(RrhhNominaEmpleado).where(
                RrhhNominaEmpleado.nomina_id.in_(nomina_ids)
            ).order_by(RrhhNominaEmpleado.id_nomina_empleado)
        )).all())
        if not filas:
            return []
        empleados = await self._empleados_por_id(db, {f.empleados_id for f in filas})
        nominas_por_id = {n.id: n for n in nominas}
        res_dias = await db.exec(
            select(RrhhNominaEmpleado.id_nomina_empleado, func.count(RrhhAsistencia.id))
            .join(RrhhNomina, RrhhNomina.id == RrhhNominaEmpleado.nomina_id)
            .join(RrhhAsistencia, and_(
                RrhhAsistencia.empleado_id == RrhhNominaEmpleado.empleados_id,
                RrhhAsistencia.fecha >= RrhhNomina.inicio_periodo,
                RrhhAsistencia.fecha <= RrhhNomina.fin_periodo,
                RrhhAsistencia.estado.in_(("presente", "tardanza")),
            ))
            .where(RrhhNominaEmpleado.id_nomina_empleado.in_([f.id_nomina_empleado for f in filas]))
            .group_by(RrhhNominaEmpleado.id_nomina_empleado)
        )
        asistencias_por_fila = {row[0]: int(row[1]) for row in res_dias.all()}
        referencias = [
            SimpleNamespace(
                id=f.id_nomina_empleado, empleado_id=f.empleados_id,
                fecha=nominas_por_id[f.nomina_id].fin_periodo,
            ) for f in filas
        ]
        contratos = await contratos_para_registros(db, referencias, "empleado_id", "fecha")
        puesto_ids = {c.puesto_id for c in contratos.values() if c.puesto_id}
        depto_ids = {c.departamento_id for c in contratos.values() if c.departamento_id}
        puestos = await self._puestos_por_id(db, puesto_ids)
        departamentos = await self._departamentos_por_id(db, depto_ids)
        metodos = await self._tipos_pago(db, {f.metodo_id for f in filas if f.metodo_id})
        acumulados = await self._acumulados_stock(db, {f.empleados_id for f in filas})
        salida = []
        for fila in filas:
            empleado = empleados.get(fila.empleados_id)
            contrato = contratos.get(fila.id_nomina_empleado)
            puesto_id = contrato.puesto_id if contrato else (empleado.puesto_id if empleado else None)
            depto_id = contrato.departamento_id if contrato else (empleado.departamento_id if empleado else None)
            stock = acumulados.get(fila.empleados_id, {})
            dias_stock = stock.get("dias", Decimal("0"))
            salario_stock = stock.get("salario", Decimal("0"))
            nomina_actual = nominas_por_id[fila.nomina_id]
            if nomina_actual.estado == "pre_nomina":
                dias_preview, salario_preview = self._proyeccion_stock(
                    fila, contrato.salario if contrato else (empleado.salario if empleado else 0)
                )
                dias_stock += dias_preview
                salario_stock += salario_preview
            salida.append(RrhhNominaEmpleadoRead(
                id_nomina_empleado=fila.id_nomina_empleado,
                empleado_id=fila.empleados_id,
                empleado_codigo=empleado.codigo_empleado if empleado else None,
                empleado_nombre=self._nombre_completo(empleado),
                puesto_nombre=puestos.get(puesto_id) if puesto_id else None,
                departamento_id=depto_id,
                departamento_nombre=departamentos.get(depto_id) if depto_id else None,
                salario_base=fila.salario_base, horas_extras=fila.horas_extras,
                dias_trabajados=fila.dias_trabajados,
                vacaciones=Decimal(fila.dias_trabajados) * Decimal("0.0909"),
                dias_vacaciones_acumulados=dias_stock,
                salario_acumulado=salario_stock,
                deducciones=fila.deducciones, bonificaciones=fila.bonificaciones,
                deducciones_calculadas=fila.deducciones_calculadas,
                bonificaciones_calculadas=fila.bonificaciones_calculadas,
                pat_calculado=fila.pat_calculado, pat=fila.pat, bonificaciones_ajustadas=fila.bonificaciones_ajustadas,
                deducciones_ajustadas=fila.deducciones_ajustadas, pat_ajustado=fila.pat_ajustado,
                salario_neto=fila.salario_neto, devengado=fila.devengado,
                impuesto=fila.impuesto, neto_a_cobrar=fila.neto_a_cobrar,
                fecha_pago=fila.fecha_pago, monto=fila.monto, metodo_id=fila.metodo_id,
                metodo_nombre=metodos.get(fila.metodo_id) if fila.metodo_id else None,
                referencia=fila.referencia,
            ))
        return salida

    async def _tipos_pago(self, db: AsyncSession, ids) -> dict:
        if not ids:
            return {}
        res = await db.exec(
            select(RrhhTipoPago).where(RrhhTipoPago.id_tipo_pago.in_(ids))
        )
        return {t.id_tipo_pago: t.nombre for t in res.all()}

    async def listar_pagos(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        nomina_id: Optional[int] = None,
        metodo_id: Optional[int] = None,
        desde: Optional[date] = None,
        hasta: Optional[date] = None,
    ) -> List[RrhhPagoListado]:
        """Pagos por empleado de las nóminas confirmadas."""
        statement = (
            select(RrhhNominaEmpleado, RrhhNomina)
            .join(RrhhNomina, RrhhNominaEmpleado.nomina_id == RrhhNomina.id)
            .where(
                RrhhNominaEmpleado.fecha_pago.is_not(None),
                RrhhNominaEmpleado.monto.is_not(None),
            )
        )
        if nomina_id is not None:
            statement = statement.where(RrhhNominaEmpleado.nomina_id == nomina_id)
        if metodo_id is not None:
            statement = statement.where(RrhhNominaEmpleado.metodo_id == metodo_id)
        if desde is not None:
            statement = statement.where(RrhhNominaEmpleado.fecha_pago >= desde)
        if hasta is not None:
            statement = statement.where(RrhhNominaEmpleado.fecha_pago <= hasta)

        statement = (
            statement.order_by(
                RrhhNominaEmpleado.fecha_pago.desc(),
                RrhhNominaEmpleado.id_nomina_empleado.desc(),
            )
            .offset(skip)
            .limit(limit)
        )
        filas = list((await db.exec(statement)).all())
        if not filas:
            return []

        empleados = await self._empleados_por_id(
            db, {f.RrhhNominaEmpleado.empleados_id for f in filas}
        )
        tipos = await self._tipos_pago(
            db, {f.RrhhNominaEmpleado.metodo_id for f in filas}
        )
        periodos = await self._periodos_por_id(
            db, {f.RrhhNomina.periodo_id for f in filas if f.RrhhNomina.periodo_id}
        )

        salida: List[RrhhPagoListado] = []
        for fila in filas:
            detalle = fila.RrhhNominaEmpleado
            nomina = fila.RrhhNomina
            empleado = empleados.get(detalle.empleados_id)
            salida.append(
                RrhhPagoListado(
                    id=detalle.id_nomina_empleado,
                    nomina_id=detalle.nomina_id,
                    nomina_descripcion=nomina.descripcion,
                    empleado_id=detalle.empleados_id,
                    empleado_codigo=(
                        empleado.codigo_empleado if empleado else None
                    ),
                    empleado_nombre=self._nombre_completo(empleado),
                    fecha_pago=detalle.fecha_pago,
                    monto=detalle.monto,
                    metodo_id=detalle.metodo_id,
                    metodo_nombre=tipos.get(detalle.metodo_id),
                    referencia=detalle.referencia,
                    periodo_id=nomina.periodo_id,
                    periodo_nombre=periodos.get(nomina.periodo_id),
                    inicio_periodo=nomina.inicio_periodo,
                    fin_periodo=nomina.fin_periodo,
                    estado_nomina=nomina.estado,
                    created_at=detalle.created_at,
                )
            )
        return salida

    # ── Cabecera: alta, edición y borrado ─────────────────────────────────

    async def create(
        self, db: AsyncSession, entrada: RrhhNominaCreate
    ) -> RrhhNominaDetalle:
        datos = entrada.model_dump()
        await self._validar_cabecera(db, datos)
        nomina = RrhhNomina(**datos, estado="pre_nomina")
        db.add(nomina)
        await db.commit()
        await db.refresh(nomina)
        return await self.get(db, nomina.id)

    async def update(
        self, db: AsyncSession, id: int, entrada: RrhhNominaUpdate
    ) -> RrhhNominaDetalle:
        nomina = await self._buscar_o_404(db, id)
        self._exigir_pre_nomina(nomina, "editar")

        datos = {
            campo: valor
            for campo, valor in entrada.model_dump(exclude_unset=True).items()
            if valor is not None
        }
        inicio = datos.get("inicio_periodo", nomina.inicio_periodo)
        fin = datos.get("fin_periodo", nomina.fin_periodo)
        await self._validar_cabecera(
            db,
            {**datos, "inicio_periodo": inicio, "fin_periodo": fin},
        )

        for campo, valor in datos.items():
            setattr(nomina, campo, valor)
        nomina.updated_at = datetime.now()
        db.add(nomina)
        await db.flush()

        # Si cambió el periodo o el porcentaje, los importes del detalle
        # quedarían viejos: se recalculan con los datos nuevos.
        if {"inicio_periodo", "fin_periodo", "porcentaje_impuesto"} & set(datos):
            await self._recalcular_detalle(db, nomina)

        await db.commit()
        return await self.get(db, id)

    async def eliminar(self, db: AsyncSession, id: int) -> dict:
        """ Elimina la nómina según su estado (política de eliminaciones).

        - `pre_nomina` (no confirmada): borrado físico; el detalle cae en
          cascada y los movimientos que cubría vuelven a estar disponibles.
        - `nomina` (confirmada, ya con pagos de salario reales): **anulación
          lógica** — pasa a `estado='anulada'`, conserva el detalle y los
          pagos registrados para trazabilidad, y desaparece de los listados.
        """
        nomina = await self._buscar_o_404(db, id)
        if nomina.estado == "pre_nomina":
            await db.delete(nomina)
            await db.commit()
            return {"accion": "eliminado", "motivo": None}
        if nomina.estado == "anulada":
            return {"accion": "anulada", "motivo": "La nómina ya estaba anulada."}
        nomina.estado = "anulada"
        nomina.updated_at = datetime.now()
        db.add(nomina)
        await db.commit()
        return {
            "accion": "anulada",
            "motivo": (
                "La nómina estaba confirmada: se anuló y conservó el "
                "detalle y los pagos ya registrados."
            ),
        }

    async def confirmar(self, db: AsyncSession, id: int) -> RrhhNominaDetalle:
        nomina = await self._buscar_o_404(db, id)
        self._exigir_pre_nomina(nomina, "confirmar")
        seleccion = await db.exec(
            select(RrhhNominaEmpleado, RrhhEmpleado)
            .join(RrhhEmpleado, RrhhEmpleado.id == RrhhNominaEmpleado.empleados_id)
            .where(RrhhNominaEmpleado.nomina_id == id)
        )
        filas_seleccionadas = seleccion.all()
        empleados_no_elegibles = [
            fila.empleados_id
            for fila, empleado in filas_seleccionadas
            if not empleado.activo or empleado.estado not in ("activo", "vacaciones")
        ]
        if empleados_no_elegibles:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Hay empleados seleccionados suspendidos, terminados o inactivos. "
                    "Actualiza la selección antes de confirmar la nómina."
                ),
            )
        cantidad = await db.exec(
            select(func.count())
            .select_from(RrhhNominaEmpleado)
            .where(RrhhNominaEmpleado.nomina_id == id)
        )
        if (cantidad.one() or 0) == 0:
            raise HTTPException(
                status_code=400,
                detail="Selecciona al menos un empleado antes de confirmar la nómina",
            )
        # Congelar ambos acumulados junto con la confirmación de la nómina.
        # El salario se toma del contrato vigente al cierre del período.
        contratos = await contratos_vigentes(
            db,
            {fila.empleados_id for fila, _empleado in filas_seleccionadas},
            nomina.fin_periodo,
        )
        acumulaciones = []
        for fila, _empleado in filas_seleccionadas:
            dias_acumulados = (
                Decimal(fila.dias_trabajados) * Decimal("0.0909")
            ).quantize(Decimal("0.0001"))
            contrato = contratos.get(fila.empleados_id)
            if contrato is None or contrato.salario is None:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"El empleado {fila.empleados_id} no tiene un contrato "
                        "vigente con salario para calcular el stock salarial."
                    ),
                )
            salario_acumulado = (
                Decimal("8") * Decimal(contrato.salario) * dias_acumulados
            ).quantize(Decimal("0.01"))
            acumulaciones.extend([
                StockVacaciones(
                    id_empleado=fila.empleados_id,
                    id_nomina=id,
                    dias_acumulados=dias_acumulados,
                ),
                StockSalarios(
                    id_empleado=fila.empleados_id,
                    id_nomina=id,
                    salario_acumulado=salario_acumulado,
                ),
            ])
        db.add_all(acumulaciones)
        nomina.estado = "nomina"
        nomina.updated_at = datetime.now()
        db.add(nomina)
        await db.commit()
        return await self.get(db, id)

    # ── Selección de empleados y cálculos ─────────────────────────────────

    async def _empleados_activos(self, db: AsyncSession, fecha: date) -> List[RrhhEmpleado]:
        existe = select(RrhhContrato.id_contrato).where(
            RrhhContrato.empleado_id == RrhhEmpleado.id
        ).exists()
        vigente = select(RrhhContrato.id_contrato).where(
            RrhhContrato.empleado_id == RrhhEmpleado.id,
            RrhhContrato.fecha_inicio <= fecha,
            or_(RrhhContrato.fecha_fin.is_(None), RrhhContrato.fecha_fin >= fecha),
            or_(RrhhContrato.estado == "activo",
                and_(RrhhContrato.estado == "finalizado", RrhhContrato.fecha_fin >= fecha)),
        ).exists()
        res = await db.exec(select(RrhhEmpleado).where(
            RrhhEmpleado.activo == True,  # noqa: E712
            or_(vigente, and_(~existe, RrhhEmpleado.estado.in_(("activo", "vacaciones")))),
        ).order_by(RrhhEmpleado.apellido, RrhhEmpleado.nombre))
        return list(res.all())

    async def candidatos(
        self, db: AsyncSession, id: int
    ) -> List[RrhhNominaCandidato]:
        """Todos los empleados activos con sus importes calculados."""
        nomina = await self._buscar_o_404(db, id)
        empleados = await self._empleados_activos(db, nomina.fin_periodo)
        calculos = await self._calcular_para(db, nomina, empleados)

        res = await db.exec(
            select(RrhhNominaEmpleado).where(
                RrhhNominaEmpleado.nomina_id == id
            )
        )
        seleccionados = {
            fila.empleados_id: fila for fila in res.all()
        }

        contratos = await contratos_vigentes(db, {e.id for e in empleados}, nomina.fin_periodo)
        puesto_ids = {
            contratos[e.id].puesto_id if e.id in contratos else e.puesto_id
            for e in empleados
        }
        depto_ids = {
            contratos[e.id].departamento_id if e.id in contratos else e.departamento_id
            for e in empleados
        }
        puestos = await self._puestos_por_id(db, {i for i in puesto_ids if i})
        departamentos = await self._departamentos_por_id(db, {i for i in depto_ids if i})

        acumulados = await self._acumulados_stock(db, {e.id for e in empleados})
        salida = []
        for empleado in empleados:
            contrato = contratos.get(empleado.id)
            puesto_id = contrato.puesto_id if contrato else empleado.puesto_id
            departamento_id = contrato.departamento_id if contrato else empleado.departamento_id
            valores = dict(calculos[empleado.id])
            fila_guardada = seleccionados.get(empleado.id)
            if fila_guardada is not None:
                # Los importes aplicados en el detalle persistido prevalecen
                # sobre el cálculo base de candidatos, igual que en el detalle.
                valores.update({
                    "dias_trabajados": fila_guardada.dias_trabajados,
                    "bonificaciones": fila_guardada.bonificaciones,
                    "deducciones": fila_guardada.deducciones,
                    "pat": fila_guardada.pat,
                    "pat_calculado": fila_guardada.pat_calculado,
                    "bonificaciones_calculadas": fila_guardada.bonificaciones_calculadas,
                    "deducciones_calculadas": fila_guardada.deducciones_calculadas,
                })
                devengado = redondear(
                    valores["salario_base"] + valores["horas_extras"]
                    + fila_guardada.bonificaciones + fila_guardada.pat
                )
                impuesto = impuesto_sobre_promedio(
                    devengado, nomina.porcentaje_impuesto
                )
                neto = neto_a_cobrar(
                    devengado, impuesto, fila_guardada.deducciones
                )
                valores.update({
                    "devengado": devengado,
                    "impuesto": impuesto,
                    "neto_a_cobrar": neto,
                    "salario_neto": neto,
                })
            valores["vacaciones"] = (
                Decimal(str(valores["dias_trabajados"])) * Decimal("0.0909")
            )
            stock = acumulados.get(empleado.id, {})
            dias_stock = stock.get("dias", Decimal("0"))
            salario_stock = stock.get("salario", Decimal("0"))
            if nomina.estado == "pre_nomina":
                dias_preview, salario_preview = self._proyeccion_stock(
                    SimpleNamespace(dias_trabajados=valores["dias_trabajados"]),
                    contrato.salario if contrato else empleado.salario,
                )
                dias_stock += dias_preview
                salario_stock += salario_preview
            valores["dias_vacaciones_acumulados"] = dias_stock
            valores["salario_acumulado"] = salario_stock
            salida.append(
                RrhhNominaCandidato(
                    id_nomina_empleado=(fila_guardada.id_nomina_empleado if fila_guardada else None),
                    seleccionado=fila_guardada is not None,
                    empleado_id=empleado.id,
                    empleado_codigo=empleado.codigo_empleado,
                    empleado_nombre=self._nombre_completo(empleado),
                    puesto_nombre=(
                        puestos.get(puesto_id) if puesto_id else None
                    ),
                    departamento_id=departamento_id,
                    departamento_nombre=departamentos.get(departamento_id) if departamento_id else None,
                    **valores,
                )
            )
        return salida

    async def guardar_empleados(
        self, db: AsyncSession, id: int, entrada: RrhhNominaSeleccion
    ) -> RrhhNominaDetalle:
        """Fija la selección del lote y recalcula los importes congelados."""
        nomina = await self._buscar_o_404(db, id)
        self._exigir_pre_nomina(nomina, "editar la selección de empleados")

        ids = sorted(set(entrada.empleado_ids))
        empleados: List[RrhhEmpleado] = []
        if ids:
            res = await db.exec(
                select(RrhhEmpleado).where(
                    RrhhEmpleado.id.in_(ids),
                    RrhhEmpleado.activo == True,  # noqa: E712
                    or_(
                        select(RrhhContrato.id_contrato).where(
                            RrhhContrato.empleado_id == RrhhEmpleado.id,
                            RrhhContrato.fecha_inicio <= nomina.fin_periodo,
                            or_(RrhhContrato.fecha_fin.is_(None), RrhhContrato.fecha_fin >= nomina.fin_periodo),
                            or_(RrhhContrato.estado == "activo",
                                and_(RrhhContrato.estado == "finalizado", RrhhContrato.fecha_fin >= nomina.fin_periodo)),
                        ).exists(),
                        and_(
                            ~select(RrhhContrato.id_contrato).where(
                                RrhhContrato.empleado_id == RrhhEmpleado.id
                            ).exists(),
                            RrhhEmpleado.estado.in_(("activo", "vacaciones")),
                        ),
                    ),
                )
            )
            empleados = list(res.all())
            encontrados = {e.id for e in empleados}
            faltantes = [i for i in ids if i not in encontrados]
            if faltantes:
                raise HTTPException(
                    status_code=404,
                    detail=(
                        "Empleados inexistentes o inactivos: "
                        f"{', '.join(str(i) for i in faltantes)}"
                    ),
                )

        calculos = await self._calcular_para(db, nomina, empleados)

        res = await db.exec(
            select(RrhhNominaEmpleado).where(
                RrhhNominaEmpleado.nomina_id == id
            )
        )
        existentes = {fila.empleados_id: fila for fila in res.all()}

        for empleado in empleados:
            valores = calculos[empleado.id]
            fila = existentes.pop(empleado.id, None)
            if fila is None:
                fila = RrhhNominaEmpleado(
                    nomina_id=id,
                    empleados_id=empleado.id,
                    dias_trabajados=valores.get("dias_trabajados", 0),
                    **{k: v for k, v in valores.items() if k != "dias_trabajados"},
                )
            else:
                for campo, valor in valores.items():
                    if campo == "dias_trabajados":
                        continue
                    if campo == "bonificaciones" and fila.bonificaciones_ajustadas:
                        continue
                    if campo == "deducciones" and fila.deducciones_ajustadas:
                        continue
                    setattr(fila, campo, valor)
                fila.updated_at = datetime.now()
            self._recalcular_importes_aplicados(fila, nomina)
            db.add(fila)

        # Los que ya no están seleccionados salen del lote.
        for fila in existentes.values():
            condiciones = await db.exec(select(RrhhNominaEmpleadoCondicionExtra).where(
                RrhhNominaEmpleadoCondicionExtra.id_nomina == id,
                RrhhNominaEmpleadoCondicionExtra.id_empleado == fila.empleados_id,
            ))
            for condicion in condiciones.all():
                await db.delete(condicion)
            await db.delete(fila)

        await db.commit()
        return await self.get(db, id)

    async def _recalcular_detalle(
        self, db: AsyncSession, nomina: RrhhNomina
    ) -> None:
        """Recalcula los importes de los empleados ya seleccionados."""
        res = await db.exec(
            select(RrhhNominaEmpleado).where(
                RrhhNominaEmpleado.nomina_id == nomina.id
            )
        )
        filas = list(res.all())
        if not filas:
            return
        empleados = await self._empleados_por_id(
            db, {f.empleados_id for f in filas}
        )
        lista = [
            e for e in empleados.values()
            if e.activo and e.estado in ("activo", "vacaciones")
        ]
        calculos = await self._calcular_para(db, nomina, lista)
        ids_elegibles = {e.id for e in lista}
        for fila in filas:
            if fila.empleados_id not in ids_elegibles:
                await db.delete(fila)
                continue
            valores = calculos.get(fila.empleados_id)
            if valores is None:
                continue
            for campo, valor in valores.items():
                if campo == "dias_trabajados":
                    continue
                if campo == "bonificaciones" and fila.bonificaciones_ajustadas:
                    continue
                if campo == "deducciones" and fila.deducciones_ajustadas:
                    continue
                setattr(fila, campo, valor)
            self._recalcular_importes_aplicados(fila, nomina)
            fila.updated_at = datetime.now()
            db.add(fila)

    @staticmethod
    def _recalcular_importes_aplicados(fila: RrhhNominaEmpleado, nomina: RrhhNomina) -> None:
        """Recalcula los totales derivados usando los importes realmente aplicados."""
        devengado = redondear(
            fila.salario_base + fila.horas_extras + fila.bonificaciones + fila.pat
        )
        impuesto = impuesto_sobre_promedio(devengado, nomina.porcentaje_impuesto)
        neto = neto_a_cobrar(devengado, impuesto, fila.deducciones)
        fila.devengado = devengado
        fila.impuesto = impuesto
        fila.neto_a_cobrar = neto
        fila.salario_neto = neto

    async def _calcular_para(
        self, db: AsyncSession, nomina: RrhhNomina, empleados: List[RrhhEmpleado]
    ) -> dict:
        """Calcula la nómina según el tipo de asistencia del contrato vigente.

        FIJO: salario mensual convertido a tarifa horaria y pago por minutos
        registrados, separando las horas extras.
        LIBRE: conserva el salario mensual completo; no aplica tarifa horaria,
        marcaciones ni cálculo automático de horas extras.
        """
        if not empleados:
            return {}
        ids = {e.id for e in empleados}
        contratos = await contratos_vigentes(db, ids, nomina.fin_periodo)
        salario_por_empleado = {
            e.id: (contratos[e.id].salario if e.id in contratos else e.salario)
            for e in empleados
        }

        minutos_trabajados: dict[int, int] = {}
        minutos_extras: dict[int, int] = {}
        res_dias = await db.exec(
            select(RrhhAsistencia.empleado_id, func.count(RrhhAsistencia.id))
            .where(
                RrhhAsistencia.empleado_id.in_(ids),
                RrhhAsistencia.fecha >= nomina.inicio_periodo,
                RrhhAsistencia.fecha <= nomina.fin_periodo,
                RrhhAsistencia.estado.in_(("presente", "tardanza")),
            ).group_by(RrhhAsistencia.empleado_id)
        )
        dias_trabajados = {row[0]: int(row[1]) for row in res_dias.all()}
        # Solo se consultan marcaciones para empleados con jornada FIJA.
        fijos = []
        for empleado in empleados:
            contrato = contratos.get(empleado.id)
            tipo = contrato.tipo_asistencia if contrato else empleado.tipo_asistencia
            if tipo != "LIBRE":
                fijos.append(empleado)
        if fijos:
            res = await db.exec(
                select(RrhhAsistencia).where(
                    RrhhAsistencia.empleado_id.in_({e.id for e in fijos}),
                    RrhhAsistencia.fecha >= nomina.inicio_periodo,
                    RrhhAsistencia.fecha <= nomina.fin_periodo,
                    RrhhAsistencia.estado.in_(("presente", "tardanza")),
                )
            )
            por_id = {e.id: e for e in fijos}
            for marcacion in res.all():
                empleado = por_id.get(marcacion.empleado_id)
                if not empleado:
                    continue
                trabajados = calcular_horas_trabajadas(
                    marcacion.hora_entrada, marcacion.hora_salida
                )
                contrato = contratos.get(empleado.id)
                horas_pactadas = (
                    contrato.horas_a_trabajar if contrato
                    else empleado.horas_a_trabajar
                )
                extras = calcular_horas_extras(
                    marcacion.hora_entrada,
                    marcacion.hora_salida,
                    horas_pactadas,
                )
                minutos_trabajados[empleado.id] = (
                    minutos_trabajados.get(empleado.id, 0) + trabajados
                )
                minutos_extras[empleado.id] = (
                    minutos_extras.get(empleado.id, 0) + extras
                )

        bonificaciones = await self._sumar_movimientos(
            db, nomina, empleados, "bonificacion", salario_por_empleado
        )
        deducciones = await self._sumar_movimientos(
            db, nomina, empleados, "deduccion", salario_por_empleado
        )

        salida = {}
        for empleado in empleados:
            contrato = contratos.get(empleado.id)
            tipo_asistencia = (
                contrato.tipo_asistencia if contrato else empleado.tipo_asistencia
            )
            salario = salario_por_empleado.get(empleado.id)
            if tipo_asistencia == "LIBRE":
                # El horario libre no convierte el salario mensual a horas:
                # conserva el salario pactado, independientemente de marcaciones.
                base = redondear(Decimal(salario or 0))
                extras = CERO
            else:
                tarifa = tarifa_hora(
                    salario,
                    contrato.horas_a_trabajar if contrato else empleado.horas_a_trabajar,
                    contrato.dias_a_trabajar if contrato else empleado.dias_a_trabajar,
                )
                base, extras = pago_por_horas(
                    minutos_trabajados.get(empleado.id, 0),
                    minutos_extras.get(empleado.id, 0),
                    tarifa,
                )

            total_bonificaciones = bonificaciones.get(empleado.id, CERO)
            total_deducciones = deducciones.get(empleado.id, CERO)
            if empleado.id in ids:
                res_pat = await db.exec(
                    select(RrhhNominaEmpleadoCondicionExtra).where(
                        RrhhNominaEmpleadoCondicionExtra.id_empleado == empleado.id,
                        RrhhNominaEmpleadoCondicionExtra.id_nomina == nomina.id,
                    )
                )
                total_pat = redondear(sum((x.pago for x in res_pat.all()), CERO))
            else:
                total_pat = CERO
            devengado = redondear(base + extras + total_bonificaciones + total_pat)
            impuesto = impuesto_sobre_promedio(
                devengado, nomina.porcentaje_impuesto
            )
            neto = neto_a_cobrar(devengado, impuesto, total_deducciones)
            salida[empleado.id] = {
                "dias_trabajados": dias_trabajados.get(empleado.id, 0),
                "salario_base": base,
                "horas_extras": extras,
                "deducciones": total_deducciones,
                "bonificaciones": total_bonificaciones,
                "deducciones_calculadas": total_deducciones,
                "bonificaciones_calculadas": total_bonificaciones,
                "pat_calculado": total_pat,
                "pat": total_pat,
                "salario_neto": neto,
                "devengado": devengado,
                "impuesto": impuesto,
                "neto_a_cobrar": neto,
            }
        return salida

    async def _sumar_movimientos(
        self,
        db: AsyncSession,
        nomina: RrhhNomina,
        empleados: List[RrhhEmpleado],
        clase: str,
        salario_por_empleado: Optional[dict] = None,
    ) -> dict:
        """Suma bonificaciones o deducciones del empleado dentro del periodo."""
        ids = {e.id for e in empleados}
        if clase == "bonificacion":
            statement = select(RrhhBonificacion).where(
                RrhhBonificacion.empleados_id.in_(ids),
                RrhhBonificacion.fin_periodo >= nomina.inicio_periodo,
                RrhhBonificacion.inicio_periodo <= nomina.fin_periodo,
            )
        else:
            statement = select(RrhhDeduccion).where(
                RrhhDeduccion.empleados_id.in_(ids),
                RrhhDeduccion.fin_periodo >= nomina.inicio_periodo,
                RrhhDeduccion.inicio_periodo <= nomina.fin_periodo,
            )
        movimientos = list((await db.exec(statement)).all())
        if not movimientos:
            return {}

        if clase == "bonificacion":
            tipo_ids = {m.tipo_bonificaciones_id for m in movimientos}
            res = await db.exec(
                select(RrhhTipoBonificacion).where(
                    RrhhTipoBonificacion.id_tipos_bonificaciones.in_(tipo_ids)
                )
            )
            tipos = {t.id_tipos_bonificaciones: t for t in res.all()}
            campo_tipo = "tipo_bonificaciones_id"
        else:
            tipo_ids = {m.tipo_deducciones_id for m in movimientos}
            res = await db.exec(
                select(RrhhTipoDeduccion).where(
                    RrhhTipoDeduccion.id_tipos_deducciones.in_(tipo_ids)
                )
            )
            tipos = {t.id_tipos_deducciones: t for t in res.all()}
            campo_tipo = "tipo_deducciones_id"

        por_empleado = {e.id: e for e in empleados}
        acumulado: dict[int, Decimal] = {}
        for movimiento in movimientos:
            empleado = por_empleado.get(movimiento.empleados_id)
            if not empleado:
                continue
            tipo = tipos.get(getattr(movimiento, campo_tipo))
            monto = monto_aplicado(
                movimiento.valor,
                bool(tipo.es_porcentaje) if tipo else False,
                (salario_por_empleado or {}).get(empleado.id, empleado.salario),
            )
            acumulado[empleado.id] = (
                acumulado.get(empleado.id, CERO) + monto
            )
        return acumulado

    async def listar_condiciones_extra_empleado(self, db: AsyncSession, nomina_id: int, empleado_id: int):
        nomina = await self._buscar_o_404(db, nomina_id)
        result = await db.exec(
            select(RrhhNominaEmpleadoCondicionExtra, RrhhCondicionExtra)
            .join(RrhhCondicionExtra, RrhhCondicionExtra.id == RrhhNominaEmpleadoCondicionExtra.id_condicion_extra)
            .where(RrhhNominaEmpleadoCondicionExtra.id_nomina == nomina.id,
                   RrhhNominaEmpleadoCondicionExtra.id_empleado == empleado_id)
            .order_by(RrhhCondicionExtra.nombre)
        )
        return [
            {"id": item.id, "condicion_extra_id": condicion.id, "nombre": condicion.nombre,
             "cantidad_horas": item.cantidad_horas, "tarifa_hora_aplicada": item.tarifa_hora_aplicada,
             "pago": item.pago}
            for item, condicion in result.all()
        ]

    async def listar_condiciones_extra(self, db: AsyncSession):
        result = await db.exec(select(RrhhCondicionExtra).where(RrhhCondicionExtra.activo == True).order_by(RrhhCondicionExtra.nombre))  # noqa: E712
        return result.all()

    async def crear_condicion_extra(self, db: AsyncSession, datos):
        condicion = RrhhCondicionExtra(**datos.model_dump())
        db.add(condicion)
        await db.commit()
        await db.refresh(condicion)
        return condicion

    async def actualizar_conceptos_empleado(self, db: AsyncSession, nomina_id: int, empleado_id: int, datos):
        nomina = await self._buscar_o_404(db, nomina_id)
        self._exigir_pre_nomina(nomina, "editar conceptos")
        result = await db.exec(select(RrhhNominaEmpleado).where(
            RrhhNominaEmpleado.nomina_id == nomina_id,
            RrhhNominaEmpleado.empleados_id == empleado_id,
        ))
        fila = result.first()
        if not fila:
            raise HTTPException(status_code=404, detail="El empleado no pertenece a esta nómina")
        cambios = datos.model_dump(exclude_unset=True)
        if cambios.get("dias_trabajados") is not None:
            fila.dias_trabajados = cambios["dias_trabajados"]
            if set(cambios).issubset({"dias_trabajados"}):
                fila.updated_at = datetime.now()
                db.add(fila)
                await db.commit()
                return await self.get(db, nomina_id)
        if cambios.get("bonificaciones") is not None:
            fila.bonificaciones = redondear(cambios["bonificaciones"])
            fila.bonificaciones_ajustadas = True
        if cambios.get("deducciones") is not None:
            fila.deducciones = redondear(cambios["deducciones"])
            fila.deducciones_ajustadas = True
        # Cuando el cliente envía la lista de condiciones, esta es la fuente
        # autoritativa del P.A.T. No aplicar el valor pat que el formulario
        # conserva de una lectura anterior: podría duplicar A cobrar.
        if cambios.get("condiciones_extra") is not None:
            result = await db.exec(select(RrhhNominaEmpleadoCondicionExtra).where(
                RrhhNominaEmpleadoCondicionExtra.id_nomina == nomina_id,
                RrhhNominaEmpleadoCondicionExtra.id_empleado == empleado_id,
            ))
            for anterior in result.all():
                await db.delete(anterior)
            ids = [x["condicion_extra_id"] for x in cambios["condiciones_extra"]]
            if len(ids) != len(set(ids)):
                raise HTTPException(status_code=422, detail="No repitas una condición extra en el mismo empleado")
            catalogo = {}
            if ids:
                result = await db.exec(select(RrhhCondicionExtra).where(RrhhCondicionExtra.id.in_(ids), RrhhCondicionExtra.activo == True))  # noqa: E712
                catalogo = {x.id: x for x in result.all()}
            if len(catalogo) != len(set(ids)):
                raise HTTPException(status_code=422, detail="Una condición extra no existe o está inactiva")
            total_pat = CERO
            for item in cambios["condiciones_extra"]:
                condicion = catalogo[item["condicion_extra_id"]]
                horas = redondear(item["cantidad_horas"])
                pago = redondear(horas * condicion.tarifa_x_hora)
                db.add(RrhhNominaEmpleadoCondicionExtra(
                    id_empleado=empleado_id, id_condicion_extra=condicion.id,
                    id_nomina=nomina_id, cantidad_horas=horas,
                    tarifa_hora_aplicada=condicion.tarifa_x_hora, pago=pago,
                ))
                total_pat += pago
            fila.pat_calculado = redondear(total_pat)
            fila.pat = redondear(total_pat)
            fila.pat_ajustado = False
        devengado = redondear(fila.salario_base + fila.horas_extras + fila.bonificaciones + fila.pat)
        fila.devengado = devengado
        fila.impuesto = impuesto_sobre_promedio(devengado, nomina.porcentaje_impuesto)
        fila.neto_a_cobrar = neto_a_cobrar(devengado, fila.impuesto, fila.deducciones)
        fila.salario_neto = fila.neto_a_cobrar
        fila.updated_at = datetime.now()
        db.add(fila)
        await db.commit()
        return await self.get(db, nomina_id)

    # ── Pagos ───────────────────────────────────────────────────────────────

    async def guardar_pagos(
        self,
        db: AsyncSession,
        nomina_id: int,
        entrada: RrhhNominaPagosEntrada,
    ) -> RrhhNominaDetalle:
        """Guarda (o corrige) el pago de cada empleado del lote confirmado.

        Cada fila enviada se interpreta así:

        - Sin `fecha_pago` ni `metodo_id`: se borra el pago (queda pendiente).
        - Con ambos: se guarda el monto (obligatorio y mayor que cero), la
          referencia y la fecha (hoy si no se indicó).
        - Con solo uno de los dos: se devuelve `422`.

        El monto es libre (puede ser distinto del neto) y se puede corregir
        volviendo a enviar la fila.
        """
        nomina = await self._buscar_o_404(db, nomina_id)
        if nomina.estado != "nomina":
            raise HTTPException(
                status_code=409,
                detail="Confirma la nómina antes de registrar los pagos",
            )

        res = await db.exec(
            select(RrhhNominaEmpleado).where(
                RrhhNominaEmpleado.nomina_id == nomina_id
            )
        )
        por_empleado = {fila.empleados_id: fila for fila in res.all()}

        vistos: set[int] = set()
        metodos_ids = {
            item.metodo_id
            for item in entrada.pagos
            if item.metodo_id is not None
        }
        metodos: set[int] = set()
        if metodos_ids:
            res = await db.exec(
                select(RrhhTipoPago.id_tipo_pago).where(
                    RrhhTipoPago.id_tipo_pago.in_(metodos_ids)
                )
            )
            metodos = set(res.all())

        for item in entrada.pagos:
            if item.empleado_id in vistos:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "El empleado "
                        f"{item.empleado_id} aparece más de una vez en los pagos"
                    ),
                )
            vistos.add(item.empleado_id)

            fila = por_empleado.get(item.empleado_id)
            if not fila:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "El empleado "
                        f"{item.empleado_id} no forma parte de esta nómina"
                    ),
                )

            # Sin fecha ni método se considera que el pago se quita.
            if item.fecha_pago is None and item.metodo_id is None:
                fila.fecha_pago = None
                fila.monto = None
                fila.metodo_id = None
                fila.referencia = None
                fila.updated_at = datetime.now()
                db.add(fila)
                continue

            if item.monto is None:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Indica el monto pagado al empleado "
                        f"{item.empleado_id}"
                    ),
                )
            if item.metodo_id is None:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Indica el método de pago del empleado "
                        f"{item.empleado_id}"
                    ),
                )
            if item.metodo_id not in metodos:
                raise HTTPException(
                    status_code=404, detail="El método de pago no existe"
                )

            fila.fecha_pago = item.fecha_pago or date.today()
            fila.monto = Decimal(item.monto)
            fila.metodo_id = item.metodo_id
            fila.referencia = (item.referencia or "").strip() or None
            fila.updated_at = datetime.now()
            db.add(fila)

        nomina.updated_at = datetime.now()
        db.add(nomina)
        await db.commit()
        return await self.get(db, nomina_id)

    # ── Reporte de costo ────────────────────────────────────────────────────

    async def reporte_costo(
        self,
        db: AsyncSession,
        desde: Optional[date] = None,
        hasta: Optional[date] = None,
        departamento_id: Optional[int] = None,
    ) -> RrhhReporteCosto:
        """Costo por departamento de las nóminas confirmadas del rango."""
        statement = (
            select(RrhhNominaEmpleado, RrhhNomina)
            .join(RrhhNomina, RrhhNominaEmpleado.nomina_id == RrhhNomina.id)
            .where(RrhhNomina.estado == "nomina")
        )
        if desde is not None:
            statement = statement.where(RrhhNomina.fin_periodo >= desde)
        if hasta is not None:
            statement = statement.where(RrhhNomina.inicio_periodo <= hasta)

        filas = list((await db.exec(statement)).all())
        if not filas:
            return RrhhReporteCosto(desde=desde, hasta=hasta)

        empleados = await self._empleados_por_id(
            db, {f.RrhhNominaEmpleado.empleados_id for f in filas}
        )
        referencias = [
            SimpleNamespace(
                id=f.RrhhNominaEmpleado.id_nomina_empleado,
                empleado_id=f.RrhhNominaEmpleado.empleados_id,
                fecha=f.RrhhNomina.fin_periodo,
            ) for f in filas
        ]
        contratos = await contratos_para_registros(db, referencias, "empleado_id", "fecha")
        departamentos_por_fila = {}
        for referencia in referencias:
            contrato = contratos.get(referencia.id)
            empleado = empleados.get(referencia.empleado_id)
            departamentos_por_fila[referencia.id] = (
                contrato.departamento_id if contrato
                else empleado.departamento_id if empleado else None
            )
        if departamento_id is not None:
            filas = [
                f for f in filas
                if departamentos_por_fila.get(f.RrhhNominaEmpleado.id_nomina_empleado)
                == departamento_id
            ]
        depto_ids = {d for d in departamentos_por_fila.values() if d}
        departamentos = await self._departamentos_por_id(db, depto_ids)

        grupos: dict = {}
        nominas_vistas = set()
        for fila in filas:
            detalle = fila.RrhhNominaEmpleado
            nomina = fila.RrhhNomina
            nominas_vistas.add(nomina.id)
            empleado = empleados.get(detalle.empleados_id)
            clave = departamentos_por_fila.get(detalle.id_nomina_empleado)
            grupo = grupos.setdefault(
                clave,
                {
                    "cantidad": 0,
                    "salario_base": CERO,
                    "horas_extras": CERO,
                    "deducciones": CERO,
                    "bonificaciones": CERO,
                    "neto": CERO,
                },
            )
            grupo["cantidad"] += 1
            grupo["salario_base"] += detalle.salario_base or CERO
            grupo["horas_extras"] += detalle.horas_extras or CERO
            grupo["deducciones"] += detalle.deducciones or CERO
            grupo["bonificaciones"] += detalle.bonificaciones or CERO
            grupo["neto"] += detalle.neto_a_cobrar or CERO

        departamentos_lista = []
        for clave in sorted(grupos, key=lambda k: (k is not None, k or 0)):
            g = grupos[clave]
            departamentos_lista.append(
                RrhhCostoDepartamento(
                    departamento_id=clave,
                    departamento_nombre=departamentos.get(
                        clave, "Sin departamento"
                    ),
                    cantidad_empleados=g["cantidad"],
                    salario_base=g["salario_base"],
                    horas_extras=g["horas_extras"],
                    deducciones=g["deducciones"],
                    bonificaciones=g["bonificaciones"],
                    salario_neto=g["neto"],
                )
            )

        return RrhhReporteCosto(
            desde=desde,
            hasta=hasta,
            total_salario_base=sum(
                (g["salario_base"] for g in grupos.values()), CERO
            ),
            total_horas_extras=sum(
                (g["horas_extras"] for g in grupos.values()), CERO
            ),
            total_deducciones=sum(
                (g["deducciones"] for g in grupos.values()), CERO
            ),
            total_bonificaciones=sum(
                (g["bonificaciones"] for g in grupos.values()), CERO
            ),
            total_neto=sum((g["neto"] for g in grupos.values()), CERO),
            cantidad_nominas=len(nominas_vistas),
            departamentos=departamentos_lista,
        )


rrhh_nomina_service = RrhhNominaService()
