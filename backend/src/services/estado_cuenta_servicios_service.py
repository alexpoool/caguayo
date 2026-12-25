"""Consulta unificada de la cuenta corriente de servicios de un cliente.

Es una proyección de las entidades económicas/documentales existentes; no crea
ni modifica pagos, distribuciones, facturas o movimientos.
"""
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.cliente import Cliente
from src.models.facturacion_documental import AuditoriaDocumental
from src.models.moneda import Moneda
from src.models.movimiento_monetario_cliente import MovimientoMonetarioCliente
from src.models.pago import FacturaCobro
from src.models.servicio import (
    Certificacion,
    Etapa,
    FacturaServicio,
    ProyectoServicio,
)
from src.services.pago_service import PagoService


class EstadoCuentaServiciosService:
    @staticmethod
    async def consultar(
        db: AsyncSession,
        id_cliente: int,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        id_moneda: int | None = None,
        situacion: str | None = None,
        tramo_antiguedad: str | None = None,
        fecha_corte: date | None = None,
        dias_tramo_1: int = 30,
        dias_tramo_2: int = 60,
        dias_tramo_3: int = 90,
        tipo_movimiento: str | None = None,
    ) -> dict:
        if fecha_desde and fecha_hasta and fecha_desde > fecha_hasta:
            raise ValueError("La fecha inicial no puede ser posterior a la fecha final.")
        if tipo_movimiento:
            tipo_movimiento = tipo_movimiento.upper()
            if tipo_movimiento not in {"ENTRADA", "SALIDA"}:
                raise ValueError("Tipo de movimiento no válido.")

        cliente = await db.get(Cliente, id_cliente)
        if not cliente:
            raise LookupError("Cliente no encontrado.")

        stmt = (
            select(FacturaServicio, Etapa, ProyectoServicio)
            .outerjoin(
                Certificacion,
                FacturaServicio.id_certificacion == Certificacion.id_certificacion,
            )
            .join(
                Etapa,
                Etapa.id_etapa
                == func.coalesce(FacturaServicio.id_etapa, Certificacion.id_etapa),
            )
            .join(
                ProyectoServicio,
                Etapa.id_proyecto_servicio == ProyectoServicio.id_proyecto_servicio,
            )
            .where(
                ProyectoServicio.id_cliente == id_cliente,
                FacturaServicio.id_prefactura_origen.is_(None),
                FacturaServicio.tipo.in_([ "FACTURA", "PREFACTURA" ]),
                FacturaServicio.estado.in_(
                    ["APROBADA", "EMITIDA", "CONVERTIDA", "PENDIENTE"]
                ),
            )
            .order_by(FacturaServicio.fecha, FacturaServicio.id_factura_servicio)
        )
        if fecha_desde:
            stmt = stmt.where(FacturaServicio.fecha >= fecha_desde)
        if fecha_hasta:
            stmt = stmt.where(FacturaServicio.fecha <= fecha_hasta)
        if id_moneda:
            stmt = stmt.where(FacturaServicio.id_moneda == id_moneda)

        filas = (await db.execute(stmt)).all()
        documentos = []
        resumen = {}
        pagos_unicos = {}
        fecha_corte = fecha_corte or date.today()
        if not (0 < dias_tramo_1 < dias_tramo_2 < dias_tramo_3):
            raise ValueError("Los límites de antigüedad deben ser positivos y crecientes.")
        tramos_validos = {"SIN_VENCIMIENTO", "NO_VENCIDO", "TRAMO_1", "TRAMO_2", "TRAMO_3", "MAS_3", "SALDADA"}
        if tramo_antiguedad and tramo_antiguedad.upper() not in tramos_validos:
            raise ValueError("Tramo de antigüedad no válido.")

        for factura, etapa, proyecto in filas:
            cobro = (
                await db.execute(
                    select(FacturaCobro).where(
                        FacturaCobro.id_factura_servicio == factura.id_factura_servicio
                    )
                )
            ).scalar_one_or_none()

            importe = await PagoService._importe_servicio(db, factura)
            pagado = (
                await PagoService._pagado_cobro(db, cobro.id_factura_cobro)
                if cobro
                else Decimal("0.00")
            )
            if cobro:
                pagos_documento = await PagoService.listar_pagos_factura(
                    db, "FACTURA_SERVICIO", factura.id_factura_servicio
                )
                for pago in pagos_documento:
                    pagos_unicos[pago["id_pago"]] = pago
            saldo = importe - pagado
            estado_financiero = (
                "PAGADA" if saldo <= 0
                else "PARCIAL" if pagado > 0
                else "PENDIENTE"
            )
            if situacion and estado_financiero != situacion.upper():
                continue

            moneda = await db.get(Moneda, factura.id_moneda) if factura.id_moneda else None
            definitiva = (
                await db.execute(
                    select(FacturaServicio).where(
                        FacturaServicio.id_prefactura_origen
                        == factura.id_factura_servicio
                    )
                )
            ).scalar_one_or_none()

            fecha_vencimiento = factura.fecha_vencimiento
            if fecha_vencimiento is None and factura.fecha and factura.plazo_pago_dias:
                fecha_vencimiento = factura.fecha + timedelta(days=factura.plazo_pago_dias)
            if saldo <= 0:
                situacion_vencimiento = "SALDADA"
                dias_vencida = 0
                tramo = "SALDADA"
            elif fecha_vencimiento is None:
                situacion_vencimiento = "SIN_VENCIMIENTO"
                dias_vencida = None
                tramo = "SIN_VENCIMIENTO"
            elif fecha_vencimiento >= fecha_corte:
                situacion_vencimiento = "NO_VENCIDA"
                dias_vencida = 0
                tramo = "NO_VENCIDO"
            else:
                dias_vencida = (fecha_corte - fecha_vencimiento).days
                situacion_vencimiento = "VENCIDA"
                tramo = (
                    "TRAMO_1" if dias_vencida <= dias_tramo_1
                    else "TRAMO_2" if dias_vencida <= dias_tramo_2
                    else "TRAMO_3" if dias_vencida <= dias_tramo_3
                    else "MAS_3"
                )
            if tramo_antiguedad and tramo != tramo_antiguedad.upper():
                continue

            rectificacion = (
                await db.execute(
                    select(AuditoriaDocumental)
                    .where(
                        AuditoriaDocumental.entidad_tipo == "FACTURA_SERVICIO",
                        AuditoriaDocumental.entidad_id.in_(
                            [x for x in (
                                factura.id_factura_servicio,
                                definitiva.id_factura_servicio if definitiva else None,
                            ) if x is not None]
                        ),
                        AuditoriaDocumental.evento == "RECTIFICACION",
                    )
                    .order_by(AuditoriaDocumental.id_auditoria.desc())
                    .limit(1)
                )
            ).scalar_one_or_none()

            documentos.append({
                "id_factura_cobro": cobro.id_factura_cobro if cobro else None,
                "id_factura_servicio": factura.id_factura_servicio,
                "codigo_factura": definitiva.codigo_factura if definitiva else factura.codigo_factura,
                "tipo_documento": definitiva.tipo if definitiva else factura.tipo,
                "estado_documental": definitiva.estado if definitiva else factura.estado,
                "fecha_emision": definitiva.fecha if definitiva else factura.fecha,
                "id_prefactura_origen": factura.id_factura_servicio if definitiva else None,
                "codigo_prefactura": factura.codigo_factura if definitiva else None,
                "codigo_definitiva": definitiva.codigo_factura if definitiva else None,
                "fecha_rectificacion": rectificacion.creado_en if rectificacion else None,
                "motivo_rectificacion": rectificacion.motivo if rectificacion else None,
                "id_etapa": etapa.id_etapa,
                "id_proyecto_servicio": proyecto.id_proyecto_servicio,
                "id_moneda": factura.id_moneda,
                "moneda": moneda.nombre if moneda else None,
                "simbolo_moneda": moneda.simbolo if moneda else None,
                "importe_original": factura.importe,
                "importe_vigente": importe,
                "pagado": pagado,
                "saldo_pendiente": saldo,
                "estado_financiero": estado_financiero,
                "fecha_vencimiento": fecha_vencimiento,
                "situacion_vencimiento": situacion_vencimiento,
                "dias_vencida": dias_vencida,
                "tramo_antiguedad": tramo,
            })

            key = factura.id_moneda
            if key not in resumen:
                resumen[key] = {
                    "id_moneda": key,
                    "moneda": moneda.nombre if moneda else None,
                    "simbolo_moneda": moneda.simbolo if moneda else None,
                    "total_facturado": Decimal("0.00"),
                    "total_rectificado": Decimal("0.00"),
                    "total_pagado": Decimal("0.00"),
                    "saldo_pendiente": Decimal("0.00"),
                    "saldo_vencido": Decimal("0.00"),
                    "antiguedad": {
                        "TRAMO_1": Decimal("0.00"),
                        "TRAMO_2": Decimal("0.00"),
                        "TRAMO_3": Decimal("0.00"),
                        "MAS_3": Decimal("0.00"),
                    },
                    "cantidad_documentos": 0,
                }
            importe_original = Decimal(str(factura.importe or 0))
            resumen[key]["total_facturado"] += importe
            # Diferencia neta: positivo reduce la obligación; negativo la aumenta.
            resumen[key]["total_rectificado"] += importe_original - importe
            resumen[key]["total_pagado"] += pagado
            resumen[key]["saldo_pendiente"] += saldo
            if saldo > 0 and tramo in {"TRAMO_1", "TRAMO_2", "TRAMO_3", "MAS_3"}:
                resumen[key]["saldo_vencido"] += saldo
                resumen[key]["antiguedad"][tramo] += saldo
            resumen[key]["cantidad_documentos"] += 1

        movimientos_stmt = select(MovimientoMonetarioCliente).where(
            MovimientoMonetarioCliente.id_cliente == id_cliente
        )
        if id_moneda:
            movimientos_stmt = movimientos_stmt.where(
                MovimientoMonetarioCliente.id_moneda == id_moneda
            )
        if fecha_desde:
            movimientos_stmt = movimientos_stmt.where(
                MovimientoMonetarioCliente.fecha_efectiva >= fecha_desde
            )
        if fecha_hasta:
            movimientos_stmt = movimientos_stmt.where(
                MovimientoMonetarioCliente.fecha_efectiva <= fecha_hasta
            )
        if tipo_movimiento:
            movimientos_stmt = movimientos_stmt.where(
                MovimientoMonetarioCliente.tipo == tipo_movimiento
            )
        movimientos = (
            await db.execute(
                movimientos_stmt.order_by(
                    MovimientoMonetarioCliente.fecha_efectiva.desc(),
                    MovimientoMonetarioCliente.id_movimiento.desc(),
                )
            )
        ).scalars().all()

        return {
            "cliente": {
                "id_cliente": cliente.id_cliente,
                "nombre": cliente.nombre,
                "nit": cliente.nit,
            },
            "filtros": {
                "fecha_desde": fecha_desde,
                "fecha_hasta": fecha_hasta,
                "id_moneda": id_moneda,
                "situacion": situacion.upper() if situacion else None,
                "tramo_antiguedad": tramo_antiguedad.upper() if tramo_antiguedad else None,
                "tipo_movimiento": tipo_movimiento,
                "fecha_corte": fecha_corte,
                "limites_antiguedad": {
                    "dias_tramo_1": dias_tramo_1,
                    "dias_tramo_2": dias_tramo_2,
                    "dias_tramo_3": dias_tramo_3,
                },
            },
            "resumen_por_moneda": list(resumen.values()),
            "documentos": documentos,
            "pagos": sorted(
                pagos_unicos.values(),
                key=lambda pago: (pago["fecha"], pago["id_pago"]),
            ),
            "movimientos": [
                {
                    "id_movimiento": m.id_movimiento,
                    "tipo": m.tipo,
                    "estado": m.estado,
                    "concepto": m.concepto,
                    "monto": m.monto,
                    "id_moneda": m.id_moneda,
                    "fecha_efectiva": m.fecha_efectiva,
                    "fecha_prevista": m.fecha_prevista,
                    "creado_en": m.creado_en,
                    "referencia": m.referencia,
                    "justificante": m.justificante,
                    "origen": m.origen,
                    "destino": m.destino,
                    "id_factura_servicio": m.id_factura_servicio,
                    "id_pago": m.id_pago,
                    "id_devolucion": m.id_devolucion,
                    "id_pago_compensatorio": m.id_pago_compensatorio,
                    "id_usuario_anulador": m.id_usuario_anulador,
                    "anulado_en": m.anulado_en,
                    "motivo_anulacion": m.motivo_anulacion,
                    "motivo_rechazo": m.motivo_rechazo,
                    "medio_pago": m.medio_pago,
                    "clave_idempotencia": m.clave_idempotencia,
                    "id_usuario_creador": m.id_usuario_creador,
                    "id_usuario_confirmador": m.id_usuario_confirmador,
                    "confirmado_en": m.confirmado_en,
                    "id_usuario_rechazo": m.id_usuario_rechazo,
                    "rechazado_en": m.rechazado_en,
                    "dias_pendiente": (
                        max((fecha_corte - m.creado_en.date()).days, 0)
                        if m.estado == "PENDIENTE" and m.creado_en else None
                    ),
                }
                for m in movimientos
            ],
            "nota": (
                "Los movimientos pendientes se muestran como seguimiento y no "
                "se suman al saldo confirmado. Los pagos y devoluciones siguen "
                "teniendo como fuente de verdad sus registros económicos."
            ),
        }
