from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from src.models.pago import Pago, FacturaCobro, DistribucionPago
from src.models.contrato import Factura, Contrato
from src.models.servicio import FacturaServicio, Etapa, ProyectoServicio, Certificacion
from src.dto.pago_dto import PagoCreate
from src.repository.pago_repo import pago_repo


CENT = Decimal("0.01")


def _money(value) -> Decimal:
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def _normalizar_referencia(value: str) -> str:
    return value.strip().upper()


class PagoService:
    @staticmethod
    async def _resolver_factura(db: AsyncSession, cobro: FacturaCobro):
        if cobro.tipo_origen == "FACTURA":
            factura = await db.get(Factura, cobro.id_factura)
            if not factura:
                raise ValueError("La factura indicada no existe.")
            if factura.tipo != "FACTURA" or factura.estado != "ACTIVA":
                raise ValueError("Solo se pueden cobrar facturas generales activas y aprobadas.")
            contrato = await db.get(Contrato, factura.id_contrato)
            return factura, contrato.id_cliente, factura.id_moneda if hasattr(factura, "id_moneda") else contrato.id_moneda, _money(factura.monto), _money(factura.pago_actual or 0), factura.codigo_factura
        factura = await db.get(FacturaServicio, cobro.id_factura_servicio)
        if not factura:
            raise ValueError("La factura de servicio indicada no existe.")
        if factura.tipo != "FACTURA" or factura.estado != "APROBADA":
            raise ValueError("Solo se pueden cobrar facturas de servicio aprobadas.")
        etapa_id = factura.id_etapa
        if not etapa_id and factura.id_certificacion:
            certificacion = await db.get(Certificacion, factura.id_certificacion)
            etapa_id = certificacion.id_etapa if certificacion else None
        etapa = await db.get(Etapa, etapa_id) if etapa_id else None
        proyecto = await db.get(ProyectoServicio, etapa.id_proyecto_servicio) if etapa else None
        if not proyecto or not proyecto.id_cliente:
            raise ValueError("No se pudo resolver el cliente de la factura de servicio.")
        return factura, proyecto.id_cliente, factura.id_moneda, _money(factura.importe), _money(factura.pagado or 0), factura.codigo_factura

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
            total = _money(factura.monto)
            pagado = _money(factura.pago_actual or 0)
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
                FacturaServicio.estado == "APROBADA",
                FacturaServicio.tipo == "FACTURA",
            )
        )
        for factura, etapa, proyecto in (await db.execute(stmt)).all():
            cobro = (await db.execute(select(FacturaCobro).where(FacturaCobro.id_factura_servicio == factura.id_factura_servicio))).scalar_one_or_none()
            if not cobro:
                continue
            total = _money(factura.importe)
            pagado = _money(factura.pagado or 0)
            if total > pagado:
                resultado.append({"id_factura_cobro": cobro.id_factura_cobro, "tipo_origen": "FACTURA_SERVICIO", "codigo_factura": factura.codigo_factura, "importe": total, "pagado": pagado, "saldo": total-pagado})
        return resultado

    @staticmethod
    async def create(db: AsyncSession, data: PagoCreate, id_usuario: int):
        referencia_normalizada = _normalizar_referencia(data.referencia)
        if not referencia_normalizada:
            raise ValueError("La referencia del pago es obligatoria.")
        if len(data.aplicaciones) == 0:
            raise ValueError("El pago debe distribuirse entre al menos una factura.")
        if len({item.id_factura_cobro for item in data.aplicaciones}) != len(data.aplicaciones):
            raise ValueError("Una factura no puede repetirse dentro de la distribución.")
        total_aplicado = sum((_money(item.monto_aplicado) for item in data.aplicaciones), Decimal("0.00"))
        monto = _money(data.monto)
        if total_aplicado != monto:
            raise ValueError("La suma distribuida debe coincidir exactamente con el monto recibido; no se admiten anticipos.")
        try:
            async with db.begin_nested():
                pago = Pago(id_cliente=data.id_cliente, id_moneda=data.id_moneda, fecha=data.fecha, monto=monto, tipo_pago=data.tipo_pago, referencia=data.referencia.strip(), referencia_normalizada=referencia_normalizada, clave_idempotencia=data.clave_idempotencia, observaciones=data.observaciones, id_usuario=id_usuario)
                db.add(pago)
                await db.flush()
                for index, aplicacion in enumerate(data.aplicaciones):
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
                    db.add(DistribucionPago(id_pago=pago.id_pago, id_factura_cobro=cobro.id_factura_cobro, monto_aplicado=monto_item, fecha_aplicacion=data.fecha, clave_idempotencia=f"{data.clave_idempotencia}:{index}", id_usuario=id_usuario))
                    nuevo_pagado = pagado + monto_item
                    if cobro.tipo_origen == "FACTURA":
                        factura.pago_actual = nuevo_pagado
                    else:
                        factura.pagado = nuevo_pagado
                    db.add(factura)
                await db.flush()
                await db.refresh(pago)
            await db.commit()
            return await PagoService.get(db, pago.id_pago)
        except IntegrityError:
            await db.rollback()
            raise ValueError("La referencia o la clave de idempotencia ya fue utilizada.")


    @staticmethod
    async def listar_pagos_factura(db: AsyncSession, tipo_origen: str, factura_id: int):
        tipo = tipo_origen.upper()
        if tipo not in {"FACTURA", "FACTURA_SERVICIO"}:
            raise ValueError("Tipo de factura no válido.")
        cobro_stmt = select(FacturaCobro).where(
            FacturaCobro.id_factura == factura_id if tipo == "FACTURA"
            else FacturaCobro.id_factura_servicio == factura_id
        )
        cobro = (await db.execute(cobro_stmt)).scalar_one_or_none()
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
        factura, cliente_id, moneda_id, importe, pagado, codigo = await PagoService._resolver_factura(db, cobro)
        monto = _money(data.monto)
        if monto > importe - pagado:
            raise ValueError(f"El pago excede el saldo pendiente de la factura {codigo or factura_id}.")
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
        aplicaciones = (await db.execute(select(DistribucionPago, FacturaCobro).join(FacturaCobro).where(DistribucionPago.id_pago == id_pago))).all()
        total = sum((_money(d.monto_aplicado) for d, c in aplicaciones), Decimal("0.00"))
        return {"id_pago": pago.id_pago, "id_cliente": pago.id_cliente, "id_moneda": pago.id_moneda, "fecha": pago.fecha, "monto": pago.monto, "tipo_pago": pago.tipo_pago, "referencia": pago.referencia, "referencia_normalizada": pago.referencia_normalizada, "estado": pago.estado, "monto_distribuido": total, "monto_sin_distribuir": _money(pago.monto)-total, "aplicaciones": [{"id_distribucion": d.id_distribucion, "id_factura_cobro": c.id_factura_cobro, "tipo_origen": c.tipo_origen, "monto_aplicado": d.monto_aplicado} for d,c in aplicaciones]}

    @staticmethod
    async def list(db: AsyncSession, id_cliente: Optional[int] = None):
        pagos = await pago_repo.list(db, id_cliente)
        return [await PagoService.get(db, pago.id_pago) for pago in pagos]
