from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from src.models.pago import (Pago, FacturaCobro, DistribucionPago, DevolucionPago, ReversionDistribucionPago, EntregaDevolucion)
from src.models.contrato import Factura, Contrato
from src.models.servicio import FacturaServicio, ItemFacturaServicio, Etapa, ProyectoServicio, Certificacion
from src.dto.pago_dto import PagoCreate, DevolucionCreate, EntregaDevolucionCreate
from src.repository.pago_repo import pago_repo
from src.models.facturacion_documental import AuditoriaDocumental, crear_version_factura
from datetime import date
from fastapi.encoders import jsonable_encoder


CENT = Decimal("0.01")


def _money(value) -> Decimal:
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def _normalizar_referencia(value: str) -> str:
    return value.strip().upper()


class IdempotencyConflictError(ValueError):
    """La misma clave técnica fue reutilizada con datos distintos."""


class PagoReferenciaDuplicadaError(ValueError):
    """La referencia de negocio ya pertenece a otro pago."""


class PagoService:
    @staticmethod
    async def _ultima_rectificacion(db: AsyncSession, id_factura: int):
        return (await db.execute(select(AuditoriaDocumental).where(
            AuditoriaDocumental.entidad_tipo == "FACTURA",
            AuditoriaDocumental.entidad_id == id_factura,
            AuditoriaDocumental.evento == "RECTIFICACION",
        ).order_by(AuditoriaDocumental.id_auditoria.desc()).limit(1))).scalar_one_or_none()

    @staticmethod
    async def _importe_factura(db: AsyncSession, factura: Factura):
        ultima = await PagoService._ultima_rectificacion(db, factura.id_factura)
        return _money(ultima.valores_nuevos["importe_rectificado"] if ultima else factura.monto)

    @staticmethod
    async def _importe_servicio(db: AsyncSession, factura: FacturaServicio):
        # Las rectificaciones de cualquiera de los dos documentos forman una
        # sola secuencia documental; ambos pertenecen a la misma obligación.
        ids_documentales = [factura.id_factura_servicio]
        if factura.id_prefactura_origen:
            ids_documentales.append(factura.id_prefactura_origen)
        else:
            # La prefactura y su factura definitiva comparten una obligación.
            id_definitiva = (await db.execute(
                select(FacturaServicio.id_factura_servicio).where(
                    FacturaServicio.id_prefactura_origen == factura.id_factura_servicio
                )
            )).scalar_one_or_none()
            if id_definitiva:
                ids_documentales.append(id_definitiva)
        ultima = (await db.execute(select(AuditoriaDocumental).where(
            AuditoriaDocumental.entidad_tipo == "FACTURA_SERVICIO",
            AuditoriaDocumental.entidad_id.in_(ids_documentales),
            AuditoriaDocumental.evento == "RECTIFICACION",
        ).order_by(AuditoriaDocumental.id_auditoria.desc()).limit(1))).scalar_one_or_none()
        return _money(ultima.valores_nuevos["importe_rectificado"] if ultima else factura.importe)

    @staticmethod
    async def _pagado_cobro(db: AsyncSession, id_factura_cobro: int) -> Decimal:
        """Importe neto aplicado: distribuciones menos todas sus reversiones."""
        reversiones = (
            select(
                ReversionDistribucionPago.id_distribucion.label("id_distribucion"),
                func.sum(ReversionDistribucionPago.monto_revertido).label("total_revertido"),
            )
            .group_by(ReversionDistribucionPago.id_distribucion)
            .subquery()
        )
        total = (await db.execute(
            select(func.coalesce(func.sum(
                DistribucionPago.monto_aplicado - func.coalesce(reversiones.c.total_revertido, 0)
            ), 0))
            .outerjoin(reversiones, reversiones.c.id_distribucion == DistribucionPago.id_distribucion)
            .where(DistribucionPago.id_factura_cobro == id_factura_cobro)
        )).scalar_one()
        return _money(total or 0)

    @staticmethod
    async def _sincronizar_proyeccion_servicio(
        db: AsyncSession, cobro: FacturaCobro, factura: FacturaServicio
    ) -> Decimal:
        """Actualiza pagado como proyección; la fuente de verdad son las distribuciones."""
        pagado = await PagoService._pagado_cobro(db, cobro.id_factura_cobro)
        original = await db.get(FacturaServicio, cobro.id_factura_servicio) if cobro.id_factura_servicio else None
        if original:
            original.pagado = pagado
            db.add(original)
            definitiva = (await db.execute(select(FacturaServicio).where(
                FacturaServicio.id_prefactura_origen == original.id_factura_servicio
            ))).scalar_one_or_none()
            if definitiva:
                definitiva.pagado = pagado
                db.add(definitiva)
        factura.pagado = pagado
        db.add(factura)
        return pagado

    @staticmethod
    async def rectificar_factura_proyecto(db: AsyncSession, id_factura: int,
                                         importe: Decimal, motivo: str,
                                         clave: str, id_usuario: int):
        importe = _money(importe)
        motivo, clave = motivo.strip(), clave.strip()
        if importe < 0 or not motivo or not clave or len(clave) > 100:
            raise ValueError("Indique importe no negativo, motivo y clave de idempotencia.")
        cobro = (await db.execute(select(FacturaCobro).where(
            FacturaCobro.id_factura == id_factura
        ).with_for_update())).scalar_one_or_none()
        if not cobro:
            raise ValueError("La factura no tiene obligación cobrable.")
        factura = await db.get(Factura, id_factura, populate_existing=True)
        if not factura or factura.tipo != "FACTURA" or factura.estado != "ACTIVA":
            raise ValueError("Solo se rectifican facturas de proyecto emitidas y activas.")
        historial = (await db.execute(select(AuditoriaDocumental).where(
            AuditoriaDocumental.entidad_tipo == "FACTURA",
            AuditoriaDocumental.entidad_id == id_factura,
            AuditoriaDocumental.evento == "RECTIFICACION",
        ))).scalars().all()
        for registro in historial:
            datos = registro.valores_nuevos or {}
            if datos.get("clave_idempotencia") == clave:
                if (_money(datos["importe_rectificado"]) != importe
                    or registro.motivo != motivo or registro.id_usuario != id_usuario):
                    raise IdempotencyConflictError("La clave ya se usó con otros datos.")
                return registro.model_dump()
        anterior = await PagoService._importe_factura(db, factura)
        pagado = _money(factura.pago_actual or 0)
        exceso = max(Decimal("0.00"), pagado - importe)
        restante = exceso
        devoluciones = []
        if exceso:
            filas = (await db.execute(select(DistribucionPago).where(
                DistribucionPago.id_factura_cobro == cobro.id_factura_cobro
            ).order_by(DistribucionPago.id_distribucion.desc()))).scalars().all()
            for dist in filas:
                if restante <= 0:
                    break
                revertido = (await db.execute(select(func.coalesce(
                    func.sum(ReversionDistribucionPago.monto_revertido), 0
                )).where(ReversionDistribucionPago.id_distribucion == dist.id_distribucion))).scalar_one()
                disponible = _money(dist.monto_aplicado) - _money(revertido)
                valor = min(restante, disponible)
                if valor <= 0:
                    continue
                pago = await pago_repo.get(db, dist.id_pago, lock=True)
                if not pago:
                    raise ValueError("No se encontró el pago de origen.")
                devolucion = DevolucionPago(
                    id_pago=dist.id_pago, tipo="PARCIAL", fecha=date.today(),
                    monto=valor, razon="Pago indebido por rectificación: " + motivo,
                    id_usuario=id_usuario,
                )
                db.add(devolucion)
                await db.flush()
                db.add(ReversionDistribucionPago(
                    id_devolucion=devolucion.id_devolucion,
                    id_distribucion=dist.id_distribucion, monto_revertido=valor,
                ))
                devoluciones.append({"id_devolucion": devolucion.id_devolucion,
                                     "id_pago": dist.id_pago, "monto": str(valor)})
                restante -= valor
            if restante:
                raise ValueError("El cobro registrado no coincide con sus distribuciones vigentes.")
            factura.pago_actual = pagado - exceso
            db.add(factura)
        registro = AuditoriaDocumental(
            entidad_tipo="FACTURA", entidad_id=id_factura, evento="RECTIFICACION",
            id_usuario=id_usuario, motivo=motivo,
            valores_anteriores={"importe": str(anterior), "importe_original": str(factura.monto),
                                "pagado": str(pagado)},
            valores_nuevos={"importe_rectificado": str(importe),
                            "diferencia": str(importe - anterior),
                            "pago_indebido": str(exceso), "devoluciones": devoluciones,
                            "clave_idempotencia": clave},
        )
        db.add(registro)
        await db.flush()
        from src.models.item_factura import ItemFactura
        items_version = (await db.execute(
            select(ItemFactura).where(ItemFactura.id_factura == id_factura)
        )).scalars().all()
        await crear_version_factura(
            db, "FACTURA", id_factura,
            jsonable_encoder({
                "cabecera": factura.model_dump(),
                "items": [item.model_dump() for item in items_version],
                "importe_vigente": str(importe),
                "rectificacion": registro.valores_nuevos,
            }),
            "RECTIFICACION", motivo, id_usuario,
        )
        resultado = registro.model_dump()
        await db.commit()
        return resultado

    @staticmethod
    async def rectificar_factura_servicio(db: AsyncSession, id_factura: int,
                                         importe: Decimal, motivo: str,
                                         clave: str, id_usuario: int):
        importe = _money(importe)
        motivo, clave = motivo.strip(), clave.strip()
        if importe < 0 or not motivo or not clave or len(clave) > 100:
            raise ValueError("Indique importe no negativo, motivo y clave de idempotencia.")
        cobro = await PagoService._cobro_servicio_por_documento(db, id_factura)
        if cobro:
            cobro = (await db.execute(select(FacturaCobro).where(
                FacturaCobro.id_factura_cobro == cobro.id_factura_cobro
            ).with_for_update())).scalar_one()
        if not cobro:
            raise ValueError("La factura no tiene obligación cobrable.")
        factura = await db.get(FacturaServicio, id_factura, populate_existing=True)
        if not factura or factura.tipo != "FACTURA" or factura.estado not in {"APROBADA", "EMITIDA"}:
            raise ValueError("Solo se rectifican facturas definitivas de servicio emitidas y vigentes.")
        historial = (await db.execute(select(AuditoriaDocumental).where(
            AuditoriaDocumental.entidad_tipo == "FACTURA_SERVICIO",
            AuditoriaDocumental.entidad_id == id_factura,
            AuditoriaDocumental.evento == "RECTIFICACION",
        ))).scalars().all()
        for registro in historial:
            datos = registro.valores_nuevos or {}
            if datos.get("clave_idempotencia") == clave:
                if (_money(datos["importe_rectificado"]) != importe
                    or registro.motivo != motivo or registro.id_usuario != id_usuario):
                    raise IdempotencyConflictError("La clave ya se usó con otros datos.")
                return registro.model_dump()
        anterior = await PagoService._importe_servicio(db, factura)
        pagado = await PagoService._pagado_cobro(db, cobro.id_factura_cobro)
        exceso = max(Decimal("0.00"), pagado - importe)
        restante = exceso
        devoluciones = []
        if exceso:
            filas = (await db.execute(select(DistribucionPago).where(
                DistribucionPago.id_factura_cobro == cobro.id_factura_cobro
            ).order_by(DistribucionPago.id_distribucion.desc()))).scalars().all()
            for dist in filas:
                if restante <= 0:
                    break
                revertido = (await db.execute(select(func.coalesce(
                    func.sum(ReversionDistribucionPago.monto_revertido), 0
                )).where(ReversionDistribucionPago.id_distribucion == dist.id_distribucion))).scalar_one()
                disponible = _money(dist.monto_aplicado) - _money(revertido)
                valor = min(restante, disponible)
                if valor <= 0:
                    continue
                pago = await pago_repo.get(db, dist.id_pago, lock=True)
                if not pago:
                    raise ValueError("No se encontró el pago de origen.")
                devolucion = DevolucionPago(
                    id_pago=dist.id_pago, tipo="PARCIAL", fecha=date.today(),
                    monto=valor, razon="Pago indebido por rectificación: " + motivo,
                    id_usuario=id_usuario,
                )
                db.add(devolucion)
                await db.flush()
                db.add(ReversionDistribucionPago(
                    id_devolucion=devolucion.id_devolucion,
                    id_distribucion=dist.id_distribucion, monto_revertido=valor,
                ))
                devoluciones.append({"id_devolucion": devolucion.id_devolucion,
                                     "id_pago": dist.id_pago, "monto": str(valor)})
                restante -= valor
            if restante:
                raise ValueError("El cobro registrado no coincide con sus distribuciones vigentes.")
        await db.flush()
        await PagoService._sincronizar_proyeccion_servicio(db, cobro, factura)
        registro = AuditoriaDocumental(
            entidad_tipo="FACTURA_SERVICIO", entidad_id=id_factura, evento="RECTIFICACION",
            id_usuario=id_usuario, motivo=motivo,
            valores_anteriores={"importe": str(anterior), "importe_original": str(factura.importe),
                                "pagado": str(pagado)},
            valores_nuevos={"importe_rectificado": str(importe),
                            "diferencia": str(importe - anterior),
                            "pago_indebido": str(exceso), "devoluciones": devoluciones,
                            "clave_idempotencia": clave},
        )
        db.add(registro)
        await db.flush()
        items_version = (await db.execute(
            select(ItemFacturaServicio).where(
                ItemFacturaServicio.id_factura_servicio == id_factura
            )
        )).scalars().all()
        await crear_version_factura(
            db, "FACTURA_SERVICIO", id_factura,
            jsonable_encoder({
                "cabecera": factura.model_dump(),
                "items": [item.model_dump() for item in items_version],
                "importe_vigente": str(importe),
                "rectificacion": registro.valores_nuevos,
            }),
            "RECTIFICACION", motivo, id_usuario,
        )
        resultado = registro.model_dump()
        await db.commit()
        return resultado

    @staticmethod
    async def _cobro_servicio_por_documento(db: AsyncSession, factura_id: int):
        documento = await db.get(FacturaServicio, factura_id)
        if not documento:
            return None
        cobro = (await db.execute(
            select(FacturaCobro).where(
                FacturaCobro.id_factura_servicio == factura_id
            )
        )).scalar_one_or_none()
        if cobro or not documento.id_prefactura_origen:
            return cobro
        return (await db.execute(
            select(FacturaCobro).where(
                FacturaCobro.id_factura_servicio == documento.id_prefactura_origen
            )
        )).scalar_one_or_none()

    @staticmethod
    async def _resolver_factura(db: AsyncSession, cobro: FacturaCobro):
        if cobro.tipo_origen == "FACTURA":
            factura = await db.get(Factura, cobro.id_factura)
            if not factura:
                raise ValueError("La factura indicada no existe.")
            if factura.tipo != "FACTURA" or factura.estado != "ACTIVA":
                raise ValueError("Solo se pueden cobrar facturas generales activas y aprobadas.")
            contrato = await db.get(Contrato, factura.id_contrato)
            pagado = await PagoService._pagado_cobro(db, cobro.id_factura_cobro)
            return factura, contrato.id_cliente, factura.id_moneda if hasattr(factura, "id_moneda") else contrato.id_moneda, await PagoService._importe_factura(db, factura), pagado, factura.codigo_factura
        factura = await db.get(FacturaServicio, cobro.id_factura_servicio)
        if not factura:
            raise ValueError("La factura de servicio indicada no existe.")
        if factura.tipo not in {"FACTURA", "PREFACTURA"} or factura.estado not in {"APROBADA", "EMITIDA", "PENDIENTE", "CONVERTIDA"}:
            raise ValueError("Solo se pueden cobrar documentos de servicio emitidos y vigentes.")
        etapa_id = factura.id_etapa
        if not etapa_id and factura.id_certificacion:
            certificacion = await db.get(Certificacion, factura.id_certificacion)
            etapa_id = certificacion.id_etapa if certificacion else None
        etapa = await db.get(Etapa, etapa_id) if etapa_id else None
        proyecto = await db.get(ProyectoServicio, etapa.id_proyecto_servicio) if etapa else None
        if not proyecto or not proyecto.id_cliente:
            raise ValueError("No se pudo resolver el cliente de la factura de servicio.")
        pagado = await PagoService._pagado_cobro(db, cobro.id_factura_cobro)
        return factura, proyecto.id_cliente, factura.id_moneda, await PagoService._importe_servicio(db, factura), pagado, factura.codigo_factura

    @staticmethod
    async def _ensure_cobro(db: AsyncSession, tipo: str, factura_id: int) -> FacturaCobro:
        if tipo == "FACTURA":
            stmt = select(FacturaCobro).where(FacturaCobro.id_factura == factura_id)
            row = (await db.execute(stmt)).scalar_one_or_none()
            if row:
                return row
            row = FacturaCobro(tipo_origen=tipo, id_factura=factura_id)
        else:
            stmt = select(FacturaCobro).where(FacturaCobro.id_factura_servicio == factura_id)
            row = (await db.execute(stmt)).scalar_one_or_none()
            if row:
                return row
            row = FacturaCobro(tipo_origen=tipo, id_factura_servicio=factura_id)
        db.add(row)
        await db.flush()
        return row

    @staticmethod
    async def listar_facturas_pendientes(db: AsyncSession, id_cliente: int, id_moneda: int):
        resultado = []
        facturas = (await db.execute(select(Factura).join(Contrato).where(Contrato.id_cliente == id_cliente, Contrato.id_moneda == id_moneda, Factura.tipo == "FACTURA", Factura.estado == "ACTIVA"))).scalars().all()
        for factura in facturas:
            cobro = (await db.execute(select(FacturaCobro).where(FacturaCobro.id_factura == factura.id_factura))).scalar_one_or_none()
            if not cobro:
                continue
            total = await PagoService._importe_factura(db, factura)
            pagado = await PagoService._pagado_cobro(db, cobro.id_factura_cobro)
            if total > pagado:
                resultado.append({"id_factura_cobro": cobro.id_factura_cobro, "tipo_origen": "FACTURA", "codigo_factura": factura.codigo_factura, "importe": total, "pagado": pagado, "saldo": total-pagado})
        stmt = (
            select(FacturaServicio, Etapa, ProyectoServicio)
            .outerjoin(Certificacion, FacturaServicio.id_certificacion == Certificacion.id_certificacion)
            .join(Etapa, Etapa.id_etapa == func.coalesce(FacturaServicio.id_etapa, Certificacion.id_etapa))
            .join(ProyectoServicio, Etapa.id_proyecto_servicio == ProyectoServicio.id_proyecto_servicio)
            .where(
                ProyectoServicio.id_cliente == id_cliente,
                FacturaServicio.id_moneda == id_moneda,
                FacturaServicio.estado.in_(["APROBADA", "EMITIDA", "CONVERTIDA"]),
                FacturaServicio.tipo.in_(["FACTURA", "PREFACTURA"]),
                FacturaServicio.id_prefactura_origen.is_(None),
            )
        )
        for factura, etapa, proyecto in (await db.execute(stmt)).all():
            cobro = (await db.execute(select(FacturaCobro).where(FacturaCobro.id_factura_servicio == factura.id_factura_servicio))).scalar_one_or_none()
            if not cobro:
                continue
            total = await PagoService._importe_servicio(db, factura)
            pagado = await PagoService._pagado_cobro(db, cobro.id_factura_cobro)
            if total > pagado:
                resultado.append({"id_factura_cobro": cobro.id_factura_cobro, "tipo_origen": "FACTURA_SERVICIO", "codigo_factura": factura.codigo_factura, "importe": total, "pagado": pagado, "saldo": total-pagado})
        return resultado

    @staticmethod
    async def _pago_coincide_con_solicitud(
        db: AsyncSession, pago: Pago, data: PagoCreate, id_usuario: int
    ) -> bool:
        """Compara el contenido de la solicitud con el pago y sus distribuciones persistidas."""
        if (
            pago.id_usuario != id_usuario
            or pago.id_cliente != data.id_cliente
            or pago.id_moneda != data.id_moneda
            or pago.fecha != data.fecha
            or _money(pago.monto) != _money(data.monto)
            or pago.tipo_pago != data.tipo_pago
            or pago.referencia_normalizada != _normalizar_referencia(data.referencia)
            or (pago.observaciones or None) != (data.observaciones or None)
        ):
            return False

        existentes = (await db.execute(
            select(DistribucionPago.id_factura_cobro, DistribucionPago.monto_aplicado)
            .where(DistribucionPago.id_pago == pago.id_pago)
        )).all()
        guardadas = {
            int(id_cobro): _money(importe)
            for id_cobro, importe in existentes
        }
        solicitadas = {
            int(item.id_factura_cobro): _money(item.monto_aplicado)
            for item in data.aplicaciones
        }
        return guardadas == solicitadas

    @staticmethod
    async def _resolver_reintento_idempotente(
        db: AsyncSession, data: PagoCreate, id_usuario: int
    ):
        pago = (await db.execute(
            select(Pago).where(Pago.clave_idempotencia == data.clave_idempotencia)
        )).scalar_one_or_none()
        if not pago:
            return None
        if not await PagoService._pago_coincide_con_solicitud(db, pago, data, id_usuario):
            raise IdempotencyConflictError(
                "La clave de idempotencia ya fue utilizada con datos diferentes. "
                "No se creó un nuevo pago; revisa el registro original."
            )
        return await PagoService.get(db, pago.id_pago)

    @staticmethod
    async def create(db: AsyncSession, data: PagoCreate, id_usuario: int, *, commit: bool = True):
        referencia_normalizada = _normalizar_referencia(data.referencia)
        if not referencia_normalizada:
            raise ValueError("La referencia del pago es obligatoria.")
        if len(data.aplicaciones) == 0:
            raise ValueError("El pago debe distribuirse entre al menos una factura.")
        if len({item.id_factura_cobro for item in data.aplicaciones}) != len(data.aplicaciones):
            raise ValueError("Una factura no puede repetirse dentro de la distribución.")

        # Primero resolver reintentos: es esencial hacerlo antes de validar saldos,
        # porque el primer intento ya pudo haber actualizado las facturas.
        existente = await PagoService._resolver_reintento_idempotente(db, data, id_usuario)
        if existente is not None:
            return existente

        total_aplicado = sum((_money(item.monto_aplicado) for item in data.aplicaciones), Decimal("0.00"))
        monto = _money(data.monto)
        if total_aplicado != monto:
            raise ValueError("La suma distribuida debe coincidir exactamente con el monto recibido; no se admiten anticipos.")

        try:
            async with db.begin_nested():
                pago = Pago(
                    id_cliente=data.id_cliente,
                    id_moneda=data.id_moneda,
                    fecha=data.fecha,
                    monto=monto,
                    tipo_pago=data.tipo_pago,
                    referencia=data.referencia.strip(),
                    referencia_normalizada=referencia_normalizada,
                    clave_idempotencia=data.clave_idempotencia,
                    observaciones=data.observaciones,
                    id_usuario=id_usuario,
                )
                db.add(pago)
                await db.flush()

                # Las claves de las distribuciones se derivan de la clave del pago
                # y del ID estable de la obligación, nunca de la posición en la lista.
                for aplicacion in data.aplicaciones:
                    cobro = await pago_repo.get_factura_cobro(db, aplicacion.id_factura_cobro, lock=True)
                    if not cobro:
                        raise ValueError(f"La factura cobrable {aplicacion.id_factura_cobro} no existe.")
                    factura, cliente_id, moneda_id, importe, pagado, codigo = await PagoService._resolver_factura(db, cobro)
                    if cliente_id != data.id_cliente:
                        raise ValueError("No se pueden mezclar clientes en un mismo pago.")
                    if moneda_id != data.id_moneda:
                        raise ValueError("No se pueden mezclar monedas en un mismo pago.")
                    monto_item = _money(aplicacion.monto_aplicado)
                    if monto_item > importe - pagado:
                        raise ValueError(f"La aplicación a {codigo or cobro.id_factura_cobro} excede el saldo pendiente.")

                    clave_distribucion = f"{data.clave_idempotencia}:{cobro.id_factura_cobro}"
                    db.add(DistribucionPago(
                        id_pago=pago.id_pago,
                        id_factura_cobro=cobro.id_factura_cobro,
                        monto_aplicado=monto_item,
                        fecha_aplicacion=data.fecha,
                        clave_idempotencia=clave_distribucion,
                        id_usuario=id_usuario,
                    ))
                    if cobro.tipo_origen == "FACTURA":
                        factura.pago_actual = pagado + monto_item
                        db.add(factura)
                    # Para servicios se sincroniza después del INSERT de la distribución.

                await db.flush()
                for aplicacion in data.aplicaciones:
                    cobro = await pago_repo.get_factura_cobro(db, aplicacion.id_factura_cobro)
                    if cobro and cobro.tipo_origen == "FACTURA_SERVICIO":
                        factura_servicio = await db.get(FacturaServicio, cobro.id_factura_servicio)
                        if factura_servicio:
                            await PagoService._sincronizar_proyeccion_servicio(db, cobro, factura_servicio)
                await db.refresh(pago)
            if commit:
                await db.commit()
            return await PagoService.get(db, pago.id_pago)
        except IntegrityError:
            # Puede ser una carrera: otra solicitud con la misma clave ganó el INSERT.
            # Tras rollback, PostgreSQL permite recuperar el resultado confirmado.
            await db.rollback()
            existente = await PagoService._resolver_reintento_idempotente(db, data, id_usuario)
            if existente is not None:
                return existente
            referencia_existente = (await db.execute(
                select(Pago.id_pago).where(
                    Pago.referencia_normalizada == referencia_normalizada
                )
            )).scalar_one_or_none()
            if referencia_existente is not None:
                raise PagoReferenciaDuplicadaError(
                    "La referencia normalizada ya pertenece a otro pago. No se puede reutilizar."
                )
            raise


    @staticmethod
    async def listar_pagos_factura(db: AsyncSession, tipo_origen: str, factura_id: int):
        tipo = tipo_origen.upper()
        if tipo not in {"FACTURA", "FACTURA_SERVICIO"}:
            raise ValueError("Tipo de factura no válido.")
        if tipo == "FACTURA":
            cobro = (await db.execute(
                select(FacturaCobro).where(FacturaCobro.id_factura == factura_id)
            )).scalar_one_or_none()
        else:
            cobro = await PagoService._cobro_servicio_por_documento(db, factura_id)
        if not cobro:
            return []
        distribuciones = (await db.execute(
            select(DistribucionPago.id_pago, DistribucionPago.monto_aplicado).where(
                DistribucionPago.id_factura_cobro == cobro.id_factura_cobro
            ).order_by(DistribucionPago.fecha_aplicacion, DistribucionPago.id_distribucion)
        )).all()
        resultado = []
        for id_pago, monto_aplicado in distribuciones:
            pago = await PagoService.get(db, id_pago)
            if pago:
                pago["monto_aplicado_factura"] = monto_aplicado
                resultado.append(pago)
        return resultado

    @staticmethod
    async def crear_pago_factura(db: AsyncSession, tipo_origen: str, factura_id: int, data, id_usuario: int):
        tipo = tipo_origen.upper()
        if tipo not in {"FACTURA", "FACTURA_SERVICIO"}:
            raise ValueError("Tipo de factura no válido.")
        cobro = await PagoService._ensure_cobro(db, tipo, factura_id)
        _, cliente_id, moneda_id, _, _, _ = await PagoService._resolver_factura(db, cobro)
        monto = _money(data.monto)
        # La comprobación de saldo se realiza dentro de create(), después de
        # resolver una posible repetición idempotente. Así, un reintento válido
        # no falla porque el primer intento ya consumió el saldo de la factura.
        payload = PagoCreate(
            id_cliente=cliente_id,
            id_moneda=moneda_id,
            fecha=data.fecha,
            monto=monto,
            tipo_pago=data.tipo_pago,
            referencia=data.referencia,
            clave_idempotencia=data.clave_idempotencia,
            observaciones=data.observaciones,
            aplicaciones=[{"id_factura_cobro": cobro.id_factura_cobro, "monto_aplicado": monto}],
        )
        return await PagoService.create(db, payload, id_usuario)

    @staticmethod
    async def get(db: AsyncSession, id_pago: int):
        pago = await pago_repo.get(db, id_pago)
        if not pago:
            return None
        aplicaciones = (await db.execute(select(DistribucionPago, FacturaCobro).join(FacturaCobro).where(DistribucionPago.id_pago == id_pago).order_by(DistribucionPago.fecha_aplicacion, DistribucionPago.id_distribucion))).all()
        total = sum((_money(d.monto_aplicado) for d, c in aplicaciones), Decimal("0.00"))
        detalle_aplicaciones = []
        for distribucion, cobro in aplicaciones:
            if cobro.tipo_origen == "FACTURA":
                factura = await db.get(Factura, cobro.id_factura)
                codigo = factura.codigo_factura if factura else None
                importe = await PagoService._importe_factura(db, factura) if factura else Decimal("0.00")
                pagado = await PagoService._pagado_cobro(db, cobro.id_factura_cobro) if factura else Decimal("0.00")
            else:
                factura = await db.get(FacturaServicio, cobro.id_factura_servicio)
                codigo = factura.codigo_factura if factura else None
                importe = await PagoService._importe_servicio(db, factura) if factura else Decimal("0.00")
                pagado = await PagoService._pagado_cobro(db, cobro.id_factura_cobro) if factura else Decimal("0.00")
            detalle_aplicaciones.append({
                "id_distribucion": distribucion.id_distribucion,
                "id_factura_cobro": cobro.id_factura_cobro,
                "tipo_origen": cobro.tipo_origen,
                "id_factura": cobro.id_factura,
                "id_factura_servicio": cobro.id_factura_servicio,
                "codigo_factura": codigo,
                "fecha_aplicacion": distribucion.fecha_aplicacion,
                "monto_aplicado": distribucion.monto_aplicado,
                "importe_factura": importe,
                "pagado_actual_factura": pagado,
                "saldo_actual_factura": importe - pagado,
            })
        devoluciones = (await db.execute(
            select(DevolucionPago)
            .where(DevolucionPago.id_pago == id_pago)
            .order_by(DevolucionPago.fecha.desc(), DevolucionPago.id_devolucion.desc())
        )).scalars().all()
        return {
            "id_pago": pago.id_pago,
            "id_cliente": pago.id_cliente,
            "id_moneda": pago.id_moneda,
            "fecha": pago.fecha,
            "monto": pago.monto,
            "tipo_pago": pago.tipo_pago,
            "referencia": pago.referencia,
            "referencia_normalizada": pago.referencia_normalizada,
            "observaciones": pago.observaciones,
            "creado_en": pago.creado_en,
            "estado": pago.estado,
            "id_usuario": pago.id_usuario,
            "monto_distribuido": total,
            "monto_sin_distribuir": _money(pago.monto) - total,
            "aplicaciones": detalle_aplicaciones,
            "devoluciones": [await PagoService._devolucion_read(db, row) for row in devoluciones],
        }

    @staticmethod
    async def list(db: AsyncSession, id_cliente: Optional[int] = None):
        pagos = await pago_repo.list(db, id_cliente)
        return [await PagoService.get(db, pago.id_pago) for pago in pagos]


    @staticmethod
    async def _devolucion_read(db: AsyncSession, devolucion: DevolucionPago):
        entregas = (await db.execute(
            select(EntregaDevolucion).where(
                EntregaDevolucion.id_devolucion == devolucion.id_devolucion
            ).order_by(EntregaDevolucion.fecha, EntregaDevolucion.id_entrega)
        )).scalars().all()
        reversiones = (await db.execute(
            select(ReversionDistribucionPago, DistribucionPago, FacturaCobro)
            .join(DistribucionPago, ReversionDistribucionPago.id_distribucion == DistribucionPago.id_distribucion)
            .join(FacturaCobro, DistribucionPago.id_factura_cobro == FacturaCobro.id_factura_cobro)
            .where(ReversionDistribucionPago.id_devolucion == devolucion.id_devolucion)
        )).all()
        entregado = sum((_money(e.monto) for e in entregas), Decimal("0.00"))
        pendiente = _money(devolucion.monto) - entregado
        estado = "PENDIENTE" if entregado == 0 else ("EJECUTADA" if pendiente == 0 else "PARCIALMENTE_EJECUTADA")
        return {
            "id_devolucion": devolucion.id_devolucion,
            "id_pago": devolucion.id_pago,
            "tipo": devolucion.tipo,
            "fecha": devolucion.fecha,
            "monto": devolucion.monto,
            "razon": devolucion.razon,
            "monto_entregado": entregado,
            "saldo_pendiente": pendiente,
            "estado": estado,
            "entregas": [{
                "id_entrega": e.id_entrega, "fecha": e.fecha, "monto": e.monto,
                "tipo_pago": e.tipo_pago, "referencia": e.referencia,
                "observaciones": e.observaciones,
            } for e in entregas],
            "reversiones": [{
                "id_distribucion": d.id_distribucion,
                "id_factura_cobro": cobro.id_factura_cobro,
                "tipo_origen": cobro.tipo_origen,
                "monto_revertido": rev.monto_revertido,
            } for rev, d, cobro in reversiones],
        }

    @staticmethod
    async def listar_devoluciones(db: AsyncSession, id_pago: int):
        pago = await pago_repo.get(db, id_pago)
        if not pago:
            raise ValueError("Pago no encontrado.")
        rows = (await db.execute(
            select(DevolucionPago).where(DevolucionPago.id_pago == id_pago)
            .order_by(DevolucionPago.fecha.desc(), DevolucionPago.id_devolucion.desc())
        )).scalars().all()
        return [await PagoService._devolucion_read(db, row) for row in rows]

    @staticmethod
    async def crear_devolucion(db: AsyncSession, id_pago: int, data: DevolucionCreate, id_usuario: int, *, commit: bool = True):
        monto = _money(data.monto)
        razon = data.razon.strip()
        if not razon:
            raise ValueError("La razón de la devolución es obligatoria.")
        if len({r.id_distribucion for r in data.reversiones}) != len(data.reversiones):
            raise ValueError("Una aplicación no puede repetirse en la misma devolución.")
        total_reversion = sum((_money(r.monto_revertido) for r in data.reversiones), Decimal("0.00"))
        if total_reversion != monto:
            raise ValueError("La suma de las reversiones debe coincidir con el importe de la devolución.")
        async with db.begin_nested():
            pago = await pago_repo.get(db, id_pago, lock=True)
            if not pago:
                raise ValueError("Pago no encontrado.")
            devoluciones_previas = (await db.execute(
                select(DevolucionPago).where(DevolucionPago.id_pago == id_pago)
                .with_for_update()
            )).scalars().all()
            total_devuelto = sum((_money(d.monto) for d in devoluciones_previas), Decimal("0.00"))
            pendiente_pago = _money(pago.monto) - total_devuelto
            if monto > pendiente_pago:
                raise ValueError("La devolución supera el importe todavía no devuelto del pago.")
            if data.tipo == "ANULACION" and monto != pendiente_pago:
                raise ValueError("La anulación debe devolver todo el importe pendiente del pago.")
            if data.tipo == "ANULACION" and pago.estado == "ANULADO":
                raise ValueError("El pago ya fue anulado.")
            ids = [r.id_distribucion for r in data.reversiones]
            distribuciones = (await db.execute(
                select(DistribucionPago).where(
                    DistribucionPago.id_pago == id_pago,
                    DistribucionPago.id_distribucion.in_(ids),
                ).with_for_update()
            )).scalars().all()
            if len(distribuciones) != len(ids):
                raise ValueError("Todas las aplicaciones deben pertenecer al pago indicado.")
            por_id = {d.id_distribucion: d for d in distribuciones}
            reversiones_anteriores = (await db.execute(
                select(ReversionDistribucionPago.id_distribucion, func.sum(ReversionDistribucionPago.monto_revertido))
                .join(DevolucionPago, DevolucionPago.id_devolucion == ReversionDistribucionPago.id_devolucion)
                .where(DevolucionPago.id_pago == id_pago)
                .group_by(ReversionDistribucionPago.id_distribucion)
            )).all()
            acumulado = {int(i): _money(v) for i, v in reversiones_anteriores}
            cobros = {}
            for item in data.reversiones:
                distribucion = por_id[item.id_distribucion]
                ya_revertido = acumulado.get(item.id_distribucion, Decimal("0.00"))
                valor = _money(item.monto_revertido)
                if valor > _money(distribucion.monto_aplicado) - ya_revertido:
                    raise ValueError(f"La reversión supera el importe aún aplicado de la distribución {item.id_distribucion}.")
                cobro = await pago_repo.get_factura_cobro(db, distribucion.id_factura_cobro, lock=True)
                factura, cliente, moneda, importe, pagado, codigo = await PagoService._resolver_factura(db, cobro)
                if valor > pagado:
                    raise ValueError(f"La reversión supera el importe pagado vigente de {codigo or cobro.id_factura_cobro}.")
                cobros[item.id_distribucion] = (distribucion, cobro, factura, pagado, valor)
            if data.tipo == "ANULACION":
                # Una anulación debe revertir la totalidad de cada aplicación aún vigente.
                restante = {
                    d.id_distribucion: _money(d.monto_aplicado) - acumulado.get(d.id_distribucion, Decimal("0.00"))
                    for d in (await db.execute(select(DistribucionPago).where(DistribucionPago.id_pago == id_pago))).scalars().all()
                }
                solicitado = {r.id_distribucion: _money(r.monto_revertido) for r in data.reversiones}
                if any(restante[k] != solicitado.get(k, Decimal("0.00")) for k in restante):
                    raise ValueError("La anulación debe revertir todas las aplicaciones pendientes del pago.")
            devolucion = DevolucionPago(
                id_pago=id_pago, tipo=data.tipo, fecha=data.fecha, monto=monto,
                razon=razon, id_usuario=id_usuario,
            )
            db.add(devolucion)
            await db.flush()
            for item in data.reversiones:
                distribucion, cobro, factura, pagado, valor = cobros[item.id_distribucion]
                db.add(ReversionDistribucionPago(
                    id_devolucion=devolucion.id_devolucion,
                    id_distribucion=distribucion.id_distribucion,
                    monto_revertido=valor,
                ))
                if cobro.tipo_origen == "FACTURA":
                    factura.pago_actual = _money(pagado) - valor
                    db.add(factura)
                # La proyección de servicio se recalcula tras persistir las reversiones.
            await db.flush()
            for _, cobro, factura, _, _ in cobros.values():
                if cobro.tipo_origen == "FACTURA_SERVICIO":
                    await PagoService._sincronizar_proyeccion_servicio(db, cobro, factura)
            if data.tipo == "ANULACION":
                pago.estado = "ANULADO"
                db.add(pago)
            else:
                pago.estado = "DEVUELTO" if total_devuelto + monto == _money(pago.monto) else "DEVOLUCION_PARCIAL"
                db.add(pago)
            await db.flush()
        if commit:
            await db.commit()
        return await PagoService._devolucion_read(db, devolucion)

    @staticmethod
    async def registrar_entrega_devolucion(db: AsyncSession, id_devolucion: int, data: EntregaDevolucionCreate, id_usuario: int):
        async with db.begin_nested():
            devolucion = (await db.execute(
                select(DevolucionPago).where(DevolucionPago.id_devolucion == id_devolucion).with_for_update()
            )).scalar_one_or_none()
            if not devolucion:
                raise ValueError("Devolución no encontrada.")
            entregas = (await db.execute(
                select(EntregaDevolucion).where(EntregaDevolucion.id_devolucion == id_devolucion).with_for_update()
            )).scalars().all()
            total = sum((_money(e.monto) for e in entregas), Decimal("0.00"))
            valor = _money(data.monto)
            if valor > _money(devolucion.monto) - total:
                raise ValueError("La entrega supera el saldo pendiente de la devolución.")
            entrega = EntregaDevolucion(
                id_devolucion=id_devolucion, fecha=data.fecha, monto=valor,
                tipo_pago=data.tipo_pago, referencia=(data.referencia.strip() or None) if data.referencia else None,
                observaciones=data.observaciones, id_usuario=id_usuario,
            )
            db.add(entrega)
            await db.flush()
        await db.commit()
        return await PagoService._devolucion_read(db, devolucion)

    @staticmethod
    async def listar_devoluciones_factura(db: AsyncSession, tipo_origen: str, factura_id: int):
        tipo = tipo_origen.upper()
        if tipo not in {"FACTURA", "FACTURA_SERVICIO"}:
            raise ValueError("Tipo de factura no válido.")
        if tipo == "FACTURA":
            cobro = (await db.execute(
                select(FacturaCobro).where(FacturaCobro.id_factura == factura_id)
            )).scalar_one_or_none()
        else:
            cobro = await PagoService._cobro_servicio_por_documento(db, factura_id)
        if not cobro:
            return []
        ids = (await db.execute(
            select(ReversionDistribucionPago.id_devolucion)
            .join(DistribucionPago, ReversionDistribucionPago.id_distribucion == DistribucionPago.id_distribucion)
            .where(DistribucionPago.id_factura_cobro == cobro.id_factura_cobro)
            .distinct()
        )).scalars().all()
        resultado = []
        for id_devolucion in ids:
            devolucion = await db.get(DevolucionPago, id_devolucion)
            read = await PagoService._devolucion_read(db, devolucion)
            read["monto_revertido_factura"] = sum(
                (_money(x["monto_revertido"]) for x in read["reversiones"] if x["id_factura_cobro"] == cobro.id_factura_cobro),
                Decimal("0.00"),
            )
            resultado.append(read)
        return resultado
