from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.dto.pago_dto import (
    AplicacionPagoInput,
    DevolucionCreate,
    PagoCreate,
    ReversionDistribucionInput,
)
from src.dto.movimiento_monetario_cliente_dto import MovimientoMonetarioClienteCreate
from src.models.movimiento_monetario_cliente import (
    MovimientoMonetarioCliente,
    MovimientoMonetarioClienteEvento,
)
from src.models.pago import (
    Pago, FacturaCobro, DistribucionPago, DevolucionPago, ReversionDistribucionPago,
)
from src.models.servicio import FacturaServicio, Etapa, ProyectoServicio, Certificacion
from src.services.pago_service import PagoService, _money


class MovimientoMonetarioClienteService:
    @staticmethod
    async def crear(db: AsyncSession, data: MovimientoMonetarioClienteCreate, id_usuario: int):
        if data.tipo == "ENTRADA":
            if not data.id_factura_servicio or data.id_pago:
                raise ValueError("Una entrada debe identificar una factura de servicio y no un pago de origen.")
            documento = await db.get(FacturaServicio, data.id_factura_servicio)
            if not documento:
                raise ValueError("La factura de servicio indicada no existe.")
            if documento.tipo not in {"FACTURA", "PREFACTURA"} or documento.estado not in {"APROBADA", "EMITIDA", "CONVERTIDA", "PENDIENTE"}:
                raise ValueError("Solo se admiten facturas o prefacturas de servicios vigentes.")
            etapa_id = documento.id_etapa
            if not etapa_id and documento.id_certificacion:
                certificacion = await db.get(Certificacion, documento.id_certificacion)
                etapa_id = certificacion.id_etapa if certificacion else None
            etapa = await db.get(Etapa, etapa_id) if etapa_id else None
            proyecto = await db.get(ProyectoServicio, etapa.id_proyecto_servicio) if etapa else None
            if not proyecto or proyecto.id_cliente != data.id_cliente or documento.id_moneda != data.id_moneda:
                raise ValueError("La factura no corresponde al cliente y moneda indicados.")
        else:
            if not data.id_pago or data.id_factura_servicio:
                raise ValueError("Una salida debe identificar el pago original cuya devolución se solicita.")
            pago = await db.get(Pago, data.id_pago)
            if not pago or pago.id_cliente != data.id_cliente or pago.id_moneda != data.id_moneda:
                raise ValueError("El pago de origen no corresponde al cliente y moneda indicados.")
            origenes = (await db.execute(
                select(FacturaCobro.tipo_origen)
                .join(DistribucionPago, DistribucionPago.id_factura_cobro == FacturaCobro.id_factura_cobro)
                .where(DistribucionPago.id_pago == pago.id_pago)
            )).scalars().all()
            if not origenes or any(tipo != "FACTURA_SERVICIO" for tipo in origenes):
                raise ValueError("Las salidas de este circuito solo pueden referirse a pagos aplicados exclusivamente a facturas de servicios.")
        existente = (await db.execute(
            select(MovimientoMonetarioCliente).where(
                MovimientoMonetarioCliente.clave_idempotencia == data.clave_idempotencia
            ).with_for_update()
        )).scalar_one_or_none()
        if existente:
            misma = (
                existente.id_cliente == data.id_cliente
                and existente.tipo == data.tipo
                and existente.id_factura_servicio == data.id_factura_servicio
                and existente.id_pago == data.id_pago
                and existente.id_moneda == data.id_moneda
                and _money(existente.monto) == _money(data.monto)
                and existente.fecha_efectiva == data.fecha_efectiva
                and existente.fecha_prevista == data.fecha_prevista
                and existente.medio_pago == data.medio_pago
                and existente.referencia == data.referencia
                and existente.concepto == data.concepto
                and existente.justificante == data.justificante
                and existente.id_usuario_creador == id_usuario
            )
            if not misma:
                raise ValueError("La clave de idempotencia ya pertenece a otro movimiento.")
            return existente
        movimiento = MovimientoMonetarioCliente(
            id_cliente=data.id_cliente,
            id_moneda=data.id_moneda,
            id_factura_servicio=data.id_factura_servicio,
            id_pago=data.id_pago,
            tipo=data.tipo,
            estado="PENDIENTE",
            concepto=data.concepto,
            monto=_money(data.monto),
            fecha_efectiva=data.fecha_efectiva,
            fecha_prevista=data.fecha_prevista,
            medio_pago=data.medio_pago,
            referencia=data.referencia,
            justificante=data.justificante,
            origen=data.origen,
            destino=data.destino,
            clave_idempotencia=data.clave_idempotencia,
            id_usuario_creador=id_usuario,
        )
        db.add(movimiento)
        await db.flush()
        db.add(MovimientoMonetarioClienteEvento(
            id_movimiento=movimiento.id_movimiento,
            evento="CREADO",
            estado_anterior="",
            estado_nuevo="PENDIENTE",
            id_usuario=id_usuario,
        ))
        await db.commit()
        await db.refresh(movimiento)
        return movimiento

    @staticmethod
    async def _distribuciones_disponibles(db: AsyncSession, id_pago: int):
        filas = (await db.execute(
            select(DistribucionPago)
            .join(FacturaCobro, FacturaCobro.id_factura_cobro == DistribucionPago.id_factura_cobro)
            .where(
                DistribucionPago.id_pago == id_pago,
                FacturaCobro.tipo_origen == "FACTURA_SERVICIO",
            )
            .order_by(DistribucionPago.id_distribucion).with_for_update()
        )).scalars().all()
        resultado = []
        for dist in filas:
            revertido = (await db.execute(
                select(func.coalesce(func.sum(ReversionDistribucionPago.monto_revertido), 0))
                .join(DevolucionPago, DevolucionPago.id_devolucion == ReversionDistribucionPago.id_devolucion)
                .where(
                    DevolucionPago.id_pago == id_pago,
                    ReversionDistribucionPago.id_distribucion == dist.id_distribucion,
                )
            )).scalar_one()
            disponible = _money(dist.monto_aplicado) - _money(revertido or 0)
            if disponible > 0:
                resultado.append((dist, disponible))
        return resultado

    @staticmethod
    async def confirmar(db: AsyncSession, id_movimiento: int, id_usuario: int):
        movimiento = (await db.execute(
            select(MovimientoMonetarioCliente)
            .where(MovimientoMonetarioCliente.id_movimiento == id_movimiento)
            .with_for_update()
        )).scalar_one_or_none()
        if not movimiento:
            raise LookupError("Movimiento monetario no encontrado.")
        if movimiento.estado == "CONFIRMADO":
            return movimiento
        if movimiento.estado != "PENDIENTE":
            raise ValueError("Solo se pueden confirmar movimientos pendientes.")

        id_pago_generado = None
        id_devolucion_generada = None
        if movimiento.tipo == "ENTRADA":
            from src.models.servicio import FacturaServicio
            factura = await db.get(FacturaServicio, movimiento.id_factura_servicio)
            if not factura:
                raise ValueError("La factura de servicio vinculada ya no existe.")
            cobro = await PagoService._cobro_servicio_por_documento(db, factura.id_factura_servicio)
            if not cobro:
                # Una factura definitiva convertida conserva la obligación de su prefactura.
                id_obligacion = factura.id_prefactura_origen or factura.id_factura_servicio
                cobro = await PagoService._ensure_cobro(db, "FACTURA_SERVICIO", id_obligacion)
            _, cliente, moneda, importe, pagado, _ = await PagoService._resolver_factura(db, cobro)
            if cliente != movimiento.id_cliente or moneda != movimiento.id_moneda:
                raise ValueError("La factura no corresponde al cliente y moneda del movimiento.")
            if _money(movimiento.monto) > _money(importe) - _money(pagado):
                raise ValueError("El importe de la entrada supera el saldo pendiente de la factura.")
            referencia = (movimiento.referencia or "").strip() or f"MOVCLI-{movimiento.id_movimiento}"
            pago = await PagoService.create(
                db,
                PagoCreate(
                    id_cliente=movimiento.id_cliente,
                    id_moneda=movimiento.id_moneda,
                    fecha=movimiento.fecha_efectiva,
                    monto=_money(movimiento.monto),
                    tipo_pago=movimiento.medio_pago,
                    referencia=referencia[:100],
                    clave_idempotencia=f"MOVCLI:{movimiento.id_movimiento}:CONFIRMAR",
                    observaciones=f"Confirmación de movimiento {movimiento.id_movimiento}: {movimiento.concepto}",
                    aplicaciones=[AplicacionPagoInput(
                        id_factura_cobro=cobro.id_factura_cobro,
                        monto_aplicado=_money(movimiento.monto),
                    )],
                ),
                id_usuario,
                commit=False,
            )
            id_pago_generado = pago["id_pago"]
            movimiento.id_pago = id_pago_generado
        else:
            pago_origen = (await db.execute(
                select(Pago).where(Pago.id_pago == movimiento.id_pago).with_for_update()
            )).scalar_one_or_none()
            if not pago_origen or pago_origen.id_cliente != movimiento.id_cliente or pago_origen.id_moneda != movimiento.id_moneda:
                raise ValueError("El pago original no corresponde al cliente y moneda del movimiento.")
            origenes = (await db.execute(
                select(FacturaCobro.tipo_origen)
                .join(DistribucionPago, DistribucionPago.id_factura_cobro == FacturaCobro.id_factura_cobro)
                .where(DistribucionPago.id_pago == pago_origen.id_pago)
            )).scalars().all()
            if not origenes or any(tipo != "FACTURA_SERVICIO" for tipo in origenes):
                raise ValueError("La salida solo puede revertir pagos aplicados exclusivamente a facturas de servicios.")
            restante = _money(movimiento.monto)
            reversiones = []
            for dist, disponible in await MovimientoMonetarioClienteService._distribuciones_disponibles(db, pago_origen.id_pago):
                valor = min(restante, disponible)
                if valor > 0:
                    reversiones.append(ReversionDistribucionInput(
                        id_distribucion=dist.id_distribucion,
                        monto_revertido=valor,
                    ))
                    restante -= valor
                if restante == 0:
                    break
            if restante > 0:
                raise ValueError("El importe de la salida supera el importe todavía aplicado y no devuelto del pago original.")
            devolucion = await PagoService.crear_devolucion(
                db,
                pago_origen.id_pago,
                DevolucionCreate(
                    fecha=movimiento.fecha_efectiva,
                    monto=_money(movimiento.monto),
                    razon=f"Movimiento de salida {movimiento.id_movimiento}: {movimiento.concepto}. {movimiento.justificante}"[:2000],
                    tipo="PARCIAL",
                    reversiones=reversiones,
                ),
                id_usuario,
                commit=False,
            )
            id_devolucion_generada = devolucion["id_devolucion"]
            movimiento.id_devolucion = id_devolucion_generada

        ahora = datetime.now(timezone.utc)
        movimiento.estado = "CONFIRMADO"
        movimiento.id_usuario_confirmador = id_usuario
        movimiento.confirmado_en = ahora
        db.add(movimiento)
        db.add(MovimientoMonetarioClienteEvento(
            id_movimiento=id_movimiento,
            evento="CONFIRMADO",
            estado_anterior="PENDIENTE",
            estado_nuevo="CONFIRMADO",
            id_pago_generado=id_pago_generado,
            id_devolucion_generada=id_devolucion_generada,
            id_usuario=id_usuario,
        ))
        await db.commit()
        await db.refresh(movimiento)
        return movimiento

    @staticmethod
    async def rechazar(db: AsyncSession, id_movimiento: int, motivo: str, id_usuario: int):
        motivo = motivo.strip()
        if not motivo:
            raise ValueError("La justificación del rechazo es obligatoria.")
        movimiento = (await db.execute(
            select(MovimientoMonetarioCliente)
            .where(MovimientoMonetarioCliente.id_movimiento == id_movimiento)
            .with_for_update()
        )).scalar_one_or_none()
        if not movimiento:
            raise LookupError("Movimiento monetario no encontrado.")
        if movimiento.estado == "RECHAZADO":
            if movimiento.motivo_rechazo != motivo:
                raise ValueError("El movimiento ya fue rechazado con otra justificación.")
            return movimiento
        if movimiento.estado != "PENDIENTE":
            raise ValueError("Solo se pueden rechazar movimientos pendientes.")
        anterior = movimiento.estado
        movimiento.estado = "RECHAZADO"
        movimiento.id_usuario_rechazo = id_usuario
        movimiento.rechazado_en = datetime.now(timezone.utc)
        movimiento.motivo_rechazo = motivo
        db.add(movimiento)
        db.add(MovimientoMonetarioClienteEvento(
            id_movimiento=id_movimiento, evento="RECHAZADO",
            estado_anterior=anterior, estado_nuevo="RECHAZADO",
            motivo=motivo, id_usuario=id_usuario,
        ))
        await db.commit()
        await db.refresh(movimiento)
        return movimiento

    @staticmethod
    async def anular(db: AsyncSession, id_movimiento: int, motivo: str, id_usuario: int):
        motivo = motivo.strip()
        if not motivo:
            raise ValueError("La justificación de la anulación es obligatoria.")
        movimiento = (await db.execute(
            select(MovimientoMonetarioCliente)
            .where(MovimientoMonetarioCliente.id_movimiento == id_movimiento)
            .with_for_update()
        )).scalar_one_or_none()
        if not movimiento:
            raise LookupError("Movimiento monetario no encontrado.")
        if movimiento.estado == "ANULADO":
            if movimiento.motivo_anulacion != motivo:
                raise ValueError("El movimiento ya fue anulado con otra justificación.")
            return movimiento
        if movimiento.estado != "CONFIRMADO":
            raise ValueError("Solo se pueden anular movimientos confirmados.")
        id_pago_compensatorio = None
        id_devolucion_generada = None
        if movimiento.tipo == "ENTRADA":
            pago = (await db.execute(
                select(Pago).where(Pago.id_pago == movimiento.id_pago).with_for_update()
            )).scalar_one_or_none()
            if not pago:
                raise ValueError("No se encuentra el pago generado por la confirmación.")
            disponibles = await MovimientoMonetarioClienteService._distribuciones_disponibles(db, pago.id_pago)
            total = sum((m for _, m in disponibles), Decimal("0.00"))
            if total <= 0:
                raise ValueError("El pago ya no tiene importe aplicado pendiente de reversión.")
            devolucion = await PagoService.crear_devolucion(
                db, pago.id_pago,
                DevolucionCreate(
                    fecha=datetime.now(timezone.utc).date(),
                    monto=total,
                    razon=f"Anulación del movimiento {id_movimiento}: {motivo}",
                    tipo="ANULACION",
                    reversiones=[ReversionDistribucionInput(
                        id_distribucion=d.id_distribucion, monto_revertido=valor
                    ) for d, valor in disponibles],
                ),
                id_usuario,
                commit=False,
            )
            id_devolucion_generada = devolucion["id_devolucion"]
            movimiento.id_devolucion = id_devolucion_generada
        else:
            if not movimiento.id_devolucion:
                raise ValueError("No se encuentra la devolución generada por la confirmación.")
            reversiones = (await db.execute(
                select(ReversionDistribucionPago, DistribucionPago)
                .join(DistribucionPago, ReversionDistribucionPago.id_distribucion == DistribucionPago.id_distribucion)
                .where(ReversionDistribucionPago.id_devolucion == movimiento.id_devolucion)
                .order_by(DistribucionPago.id_distribucion)
            )).all()
            aplicaciones_por_cobro = {}
            for rev, dist in reversiones:
                aplicaciones_por_cobro[dist.id_factura_cobro] = (
                    aplicaciones_por_cobro.get(dist.id_factura_cobro, Decimal("0.00"))
                    + _money(rev.monto_revertido)
                )
            total = sum(aplicaciones_por_cobro.values(), Decimal("0.00"))
            if total <= 0:
                raise ValueError("La devolución original no contiene aplicaciones que puedan compensarse.")
            pago = await PagoService.create(
                db,
                PagoCreate(
                    id_cliente=movimiento.id_cliente,
                    id_moneda=movimiento.id_moneda,
                    fecha=datetime.now(timezone.utc).date(),
                    monto=total,
                    tipo_pago="OTRO",
                    referencia=f"MOVCLI-{id_movimiento}-ANULACION",
                    clave_idempotencia=f"MOVCLI:{id_movimiento}:ANULACION",
                    observaciones=f"Compensación de la anulación del movimiento {id_movimiento}: {motivo}",
                    aplicaciones=[AplicacionPagoInput(
                        id_factura_cobro=id_cobro, monto_aplicado=valor
                    ) for id_cobro, valor in aplicaciones_por_cobro.items()],
                ),
                id_usuario,
                commit=False,
            )
            id_pago_compensatorio = pago["id_pago"]
            movimiento.id_pago_compensatorio = id_pago_compensatorio

        anterior = movimiento.estado
        movimiento.estado = "ANULADO"
        movimiento.id_usuario_anulador = id_usuario
        movimiento.anulado_en = datetime.now(timezone.utc)
        movimiento.motivo_anulacion = motivo
        db.add(movimiento)
        db.add(MovimientoMonetarioClienteEvento(
            id_movimiento=id_movimiento, evento="ANULADO",
            estado_anterior=anterior, estado_nuevo="ANULADO",
            motivo=motivo,
            id_devolucion_generada=id_devolucion_generada,
            id_pago_compensatorio=id_pago_compensatorio,
            id_usuario=id_usuario,
        ))
        await db.commit()
        await db.refresh(movimiento)
        return movimiento
