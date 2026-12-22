"""Bridge purchase/sale document lines into the unified stock ledger."""
from decimal import Decimal
from typing import Iterable

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.models import Anexo, Dependencia, ItemAnexo, Movimiento, TipoMovimiento
from src.services.saldo_service import SaldoService
from src.services.stock_service import StockService


async def registrar_lineas_en_stock(
    db: AsyncSession,
    *,
    detalles: Iterable,
    tipo: str,
    id_cliente: int,
    fecha,
    codigo_documento: str,
) -> None:
    """Create and apply one auditable movement per document line.

    The caller owns the transaction. Every line must explicitly identify its
    physical dependency and origin annex; item_anexo is optional and must match
    the selected product and annex. No FIFO or automatic source allocation.
    """
    tipo_movimiento = (
        await db.exec(select(TipoMovimiento).where(TipoMovimiento.tipo == tipo))
    ).first()
    if tipo_movimiento is None:
        raise ValueError(f"No existe el tipo de movimiento '{tipo}'")

    factor_esperado = 1 if tipo == "compra" else -1
    if tipo_movimiento.factor != factor_esperado:
        raise ValueError(
            f"El factor configurado para '{tipo}' debe ser {factor_esperado}"
        )

    for detalle in detalles:
        if detalle.id_dependencia is None:
            raise ValueError(
                f"La línea {detalle.id_detalle} no tiene dependencia física asignada"
            )
        dependencia = await db.get(Dependencia, detalle.id_dependencia)
        if dependencia is None:
            raise ValueError(
                f"No existe la dependencia {detalle.id_dependencia}"
            )

        anexo = await db.get(Anexo, detalle.id_anexo)
        if anexo is None:
            raise ValueError(f"No existe el anexo de origen {detalle.id_anexo}")

        if detalle.id_item_anexo is not None:
            item = await db.get(ItemAnexo, detalle.id_item_anexo)
            if (
                item is None
                or item.id_producto != detalle.id_producto
                or item.id_anexo != detalle.id_anexo
            ):
                raise ValueError(
                    f"El artículo de anexo {detalle.id_item_anexo} no corresponde "
                    f"al producto {detalle.id_producto} y anexo {detalle.id_anexo}"
                )

        movimiento = Movimiento(
            id_tipo_movimiento=tipo_movimiento.id_tipo_movimiento,
            tipo_movimiento=tipo_movimiento,
            id_dependencia=detalle.id_dependencia,
            id_anexo=detalle.id_anexo,
            id_item_anexo=detalle.id_item_anexo,
            id_producto=detalle.id_producto,
            cantidad=Decimal(detalle.cantidad),
            fecha=fecha,
            estado="pendiente",
            codigo=f"{codigo_documento}-DET-{detalle.id_detalle}",
            id_cliente=id_cliente,
            precio_compra=(
                Decimal(detalle.precio_unitario) if tipo == "compra" else None
            ),
            precio_venta=(
                Decimal(detalle.precio_unitario) if tipo == "venta" else None
            ),
            observacion=f"Generado desde {codigo_documento}",
        )
        db.add(movimiento)
        await db.flush()

        if factor_esperado < 0:
            disponible = await StockService.validar_salida(db, movimiento)
            if disponible < Decimal(movimiento.cantidad):
                raise ValueError(
                    f"Stock insuficiente para el producto {detalle.id_producto} "
                    f"en la dependencia {detalle.id_dependencia}, "
                    f"anexo {detalle.id_anexo}. Disponible: {disponible}; "
                    f"solicitado: {movimiento.cantidad}"
                )

        await StockService.aplicar_movimiento(db, movimiento)
        movimiento.stock_aplicado = True
        movimiento.estado = "confirmado"
        await SaldoService.registrar_confirmacion(
            db, movimiento, tipo_movimiento.factor
        )
        db.add(movimiento)
