from typing import Dict, List, Optional
import logging
import os
from datetime import datetime, timezone
from decimal import Decimal
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select, func
from sqlalchemy.orm import selectinload
import psycopg2
from src.repository import movimiento_repo
from src.repository.existencia_repo import existencia_repo
from src.services.existencia_service import ExistenciaService
from src.services.saldo_service import SaldoService
from src.services.stock_service import StockService
from src.services.productos_en_liquidacion_service import ProductosEnLiquidacionService
from src.models import (
    Movimiento,
    TipoMovimiento,
    TipoConvenio,
    Convenio,
    Anexo,
    Productos,
    Dependencia,
    ItemAnexo,
    ProductosEnLiquidacion,
)
from src.models.productos_en_liquidacion import TipoCompra
from src.dto import (
    MovimientoCreate,
    MovimientoRead,
    AjusteCreate,
    MovimientoAjusteRead,
)
from src.utils import generar_codigo_item_anexo
from src.utils.nombres import nombres_completos_por_cliente

logger = logging.getLogger(__name__)


class MovimientoService:
    @staticmethod
    async def _completar_nombres_clientes(
        db: AsyncSession, movimientos: List[MovimientoRead]
    ) -> List[MovimientoRead]:
        """Rellena ``cliente.nombre_completo`` en los DTO de movimientos."""
        nombres = await nombres_completos_por_cliente(
            db, [m.id_cliente for m in movimientos if m.id_cliente]
        )
        for movimiento in movimientos:
            if movimiento.cliente is not None:
                movimiento.cliente.nombre_completo = (
                    nombres.get(movimiento.id_cliente)
                    or movimiento.cliente.nombre
                )
        return movimientos

    @staticmethod
    async def _revertir_devolucion_anexo(
        db: AsyncSession, movimiento: Movimiento
    ) -> bool:
        """Restaura la `entrada` de un item cuando la devolucion ya la habia descontado.

        Las devoluciones creadas desde la edicion de un anexo descuentan la
        `entrada` de `item_anexo` en el momento de crearse y guardan el item
        exacto en `movimiento.id_item_anexo`. Por eso confirmar NO debe volver a
        aplicar el efecto, y cancelar o eliminar el movimiento deben devolver la
        cantidad al item original (no mediante el FIFO de `vendido`, que puede
        caer en otro anexo).

        Returns True si se restauro algo.
        """
        if not movimiento.id_item_anexo:
            return False

        stmt = select(ItemAnexo).where(
            ItemAnexo.id_item_anexo == movimiento.id_item_anexo
        )
        item = (await db.exec(stmt)).first()
        if not item:
            # El item fue borrado por mantenimiento: no hay nada que restaurar.
            logger.warning(
                "Devolucion %s referencia el item %s que ya no existe",
                movimiento.id_movimiento,
                movimiento.id_item_anexo,
            )
            return False

        item.entrada += movimiento.cantidad
        db.add(item)
        return True

    @staticmethod
    async def create_movimiento(
        db: AsyncSession, movimiento: MovimientoCreate
    ) -> MovimientoRead:
        logger.info(f"Creando movimiento en servicio: {movimiento}")

        # Validar que la dependencia existe
        dep = await db.get(Dependencia, movimiento.id_dependencia)
        if not dep:
            raise ValueError(
                f"La dependencia con id {movimiento.id_dependencia} no existe"
            )

        # Validar que el producto existe
        prod = await db.get(Productos, movimiento.id_producto)
        if not prod:
            raise ValueError(f"El producto con id {movimiento.id_producto} no existe")

        # Validar que el tipo de movimiento existe
        tipo_mov = await db.get(TipoMovimiento, movimiento.id_tipo_movimiento)
        if not tipo_mov:
            raise ValueError(
                f"El tipo de movimiento con id {movimiento.id_tipo_movimiento} no existe"
            )

        # Auto-asignar convenio y anexo base para RECEPCION
        if tipo_mov.tipo == "RECEPCION":
            obj_data = movimiento.dict()
            if not obj_data.get("id_convenio"):
                base_convenio = (
                    await db.exec(select(Convenio).where(Convenio.codigo == "BASE-REC"))
                ).first()
                if base_convenio:
                    obj_data["id_convenio"] = base_convenio.id_convenio
            if not obj_data.get("id_anexo"):
                base_anexo = (
                    await db.exec(
                        select(Anexo).where(Anexo.codigo_anexo == "ANEXO-BASE-REC")
                    )
                ).first()
                if not base_anexo and obj_data.get("id_convenio"):
                    base_anexo = Anexo(
                        id_convenio=obj_data["id_convenio"],
                        nombre_anexo="Anexo Base Recepción",
                        fecha=datetime.now().date(),
                        codigo_anexo="ANEXO-BASE-REC",
                    )
                    db.add(base_anexo)
                    await db.flush()
                if base_anexo and base_anexo.id_anexo:
                    obj_data["id_anexo"] = base_anexo.id_anexo

            # Regenerar el código con los IDs ya resueltos si el entrante
            # viene vacío o con componentes en cero (convenio/anexo desconocidos)
            codigo_entrante = obj_data.get("codigo") or ""
            partes_codigo = codigo_entrante.split(".") if codigo_entrante else []
            codigo_con_ceros = not codigo_entrante or (
                len(partes_codigo) == 4 and "0" in partes_codigo[1:3]
            )
            if (
                codigo_con_ceros
                and obj_data.get("id_convenio")
                and obj_data.get("id_anexo")
            ):
                obj_data["codigo"] = (
                    f"{datetime.now().year}.{obj_data['id_convenio']}.{obj_data['id_anexo']}.{obj_data['id_producto']}"
                )

            movimiento = MovimientoCreate(**obj_data)

        # Crear el movimiento
        db_movimiento = await movimiento_repo.create(db, obj_in=movimiento)
        logger.info(f"Movimiento creado en repo: {db_movimiento}")

        # Si el código no viene del frontend, no se autogenera
        if not db_movimiento.codigo:
            logger.info("Código no proporcionado por frontend, se guardará sin código")

        try:
            # Recargar el movimiento con todas sus relaciones
            if db_movimiento.id_movimiento is None:
                raise ValueError("El movimiento no tiene ID asignado")
            db_movimiento_con_relaciones = await movimiento_repo.get(
                db, db_movimiento.id_movimiento
            )
            if db_movimiento_con_relaciones is None:
                raise ValueError("No se pudo recargar el movimiento con relaciones")

            result = MovimientoRead.model_validate(db_movimiento_con_relaciones)
            result = (
                await MovimientoService._completar_nombres_clientes(db, [result])
            )[0]
            logger.info("Movimiento convertido a DTO exitosamente")
            return result
        except Exception as e:
            logger.error(
                f"Error al convertir movimiento a DTO: {str(e)}", exc_info=True
            )
            raise

    @staticmethod
    async def get_movimiento(
        db: AsyncSession, movimiento_id: int
    ) -> Optional[MovimientoRead]:
        db_movimiento = await movimiento_repo.get(db, id=movimiento_id)
        if not db_movimiento:
            return None
        movimiento = MovimientoRead.from_orm(db_movimiento)
        return (
            await MovimientoService._completar_nombres_clientes(db, [movimiento])
        )[0]

    @staticmethod
    async def get_movimientos(
        db: AsyncSession,
        skip: int = 0,
        limit: int | None = None,
        tipo: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[MovimientoRead]:
        db_movimientos = await movimiento_repo.get_multi(
            db, skip=skip, limit=limit, tipo=tipo, search=search
        )
        results = []
        for m in db_movimientos:
            try:
                results.append(MovimientoRead.model_validate(m, from_attributes=True))
            except Exception as e:
                logger.warning(f"Error validating movimiento {m.id_movimiento}: {e}")
                continue
        return await MovimientoService._completar_nombres_clientes(db, results)

    @staticmethod
    async def get_movimientos_pendientes(db: AsyncSession) -> List[MovimientoRead]:
        db_movimientos = await movimiento_repo.get_pendientes(db)
        results = []
        for m in db_movimientos:
            try:
                results.append(MovimientoRead.model_validate(m, from_attributes=True))
            except Exception as e:
                logger.warning(f"Error validating movimiento {m.id_movimiento}: {e}")
                continue
        return await MovimientoService._completar_nombres_clientes(db, results)

    @staticmethod
    async def confirmar_movimiento(
        db: AsyncSession, movimiento_id: int
    ) -> MovimientoRead:
        """Confirmar un movimiento cambiando su estado a 'confirmado'.

        Al confirmar, se aplican los cambios de stock en productos.stock
        y se registra la venta en item_anexo si el tipo es 'venta'.

        Args:
            db: Sesión de base de datos
            movimiento_id: ID del movimiento a confirmar

        Returns:
            MovimientoRead: El movimiento confirmado

        Raises:
            ValueError: Si el movimiento no existe
        """
        # Bloquear el movimiento para que dos confirmaciones concurrentes
        # no apliquen dos veces el mismo delta al stock.
        stmt_movimiento = (
            select(Movimiento)
            .options(
                selectinload(Movimiento.tipo_movimiento),
                selectinload(Movimiento.producto),
            )
            .where(Movimiento.id_movimiento == movimiento_id)
        )
        if db.get_bind().dialect.name != "sqlite":
            stmt_movimiento = stmt_movimiento.with_for_update()
        db_movimiento = (await db.exec(stmt_movimiento)).first()
        if not db_movimiento:
            raise ValueError("Movimiento no encontrado")

        # Si ya está confirmado, recargar y devolver
        if db_movimiento.estado == "confirmado":
            movimiento = MovimientoRead.from_orm(db_movimiento)
            return (
                await MovimientoService._completar_nombres_clientes(
                    db, [movimiento]
                )
            )[0]

        # No permitir confirmar movimientos cancelados
        if db_movimiento.estado == "cancelado":
            raise ValueError(
                "No se puede confirmar un movimiento que ha sido cancelado"
            )

        # Resolver y validar el origen comercial antes de consultar disponibilidad.
        tipo = db_movimiento.tipo_movimiento
        if db_movimiento.id_item_anexo is not None:
            item_origen = await db.get(ItemAnexo, db_movimiento.id_item_anexo)
            if (
                item_origen is None
                or item_origen.id_producto != db_movimiento.id_producto
                or (
                    db_movimiento.id_anexo is not None
                    and item_origen.id_anexo != db_movimiento.id_anexo
                )
            ):
                raise ValueError(
                    "El artículo de origen no corresponde al producto y anexo del movimiento."
                )
            db_movimiento.id_anexo = item_origen.id_anexo
        elif db_movimiento.id_anexo and db_movimiento.id_anexo != 1:
            stmt_origen = select(ItemAnexo).where(
                ItemAnexo.id_anexo == db_movimiento.id_anexo,
                ItemAnexo.id_producto == db_movimiento.id_producto,
            )
            item_origen = (await db.exec(stmt_origen)).first()
            if item_origen is not None:
                db_movimiento.id_item_anexo = item_origen.id_item_anexo

        # Validar las salidas contra el origen exacto del stock unificado.
        if tipo.factor < 0:
            disponible = await StockService.validar_salida(db, db_movimiento)
            if disponible < Decimal(db_movimiento.cantidad):
                raise ValueError(
                    f"Stock insuficiente para '{db_movimiento.producto.nombre}'. "
                    f"Disponible: {disponible}, "
                    f"Solicitado: {db_movimiento.cantidad}"
                )

        # Crear ProductosEnLiquidacion para ventas (factura y venta efectivo)
        if tipo.tipo == "venta" and db_movimiento.id_anexo:
            codigo = await ProductosEnLiquidacionService.generate_codigo(
                db, modulo="V"
            )
            tipo_compra = "FACTURA" if db_movimiento.id_factura else (
                "VENTA_EFECTIVO" if db_movimiento.id_venta_efectivo else None
            )
            if tipo_compra:
                # Resolver proveedor desde Anexo → Convenio
                proveedor_id = None
                anexo_rec = await db.get(Anexo, db_movimiento.id_anexo)
                if anexo_rec and anexo_rec.id_convenio:
                    convenio_rec = await db.get(Convenio, anexo_rec.id_convenio)
                    if convenio_rec:
                        proveedor_id = convenio_rec.id_cliente

                pel = ProductosEnLiquidacion(
                    codigo=codigo,
                    id_producto=db_movimiento.id_producto,
                    cantidad=db_movimiento.cantidad,
                    precio=db_movimiento.precio_venta,
                    id_moneda=db_movimiento.moneda_venta,
                    tipo_compra=tipo_compra,
                    id_factura=db_movimiento.id_factura,
                    id_venta_efectivo=db_movimiento.id_venta_efectivo,
                    id_anexo=db_movimiento.id_anexo,
                    id_cliente=proveedor_id,
                    liquidada=False,
                )
                db.add(pel)

        # Si es movimiento de compra o recepción
        if tipo.tipo in ("compra", "RECEPCION") and db_movimiento.id_anexo and db_movimiento.id_anexo != 1:
            stmt = select(ItemAnexo).where(
                ItemAnexo.id_anexo == db_movimiento.id_anexo,
                ItemAnexo.id_producto == db_movimiento.id_producto,
            )
            item_anexo = (await db.exec(stmt)).first()

            # Crear el item_anexo si no existe para que el producto quede
            # disponible para salidas (MERMA/DONACION/DEVOLUCION)
            if not item_anexo and db_movimiento.moneda_compra is not None:
                anexo_crear = await db.get(Anexo, db_movimiento.id_anexo)
                sec_anexo = 0
                if anexo_crear and anexo_crear.codigo_anexo:
                    try:
                        sec_anexo = int(anexo_crear.codigo_anexo.rsplit(".", 1)[-1])
                    except ValueError:
                        sec_anexo = 0
                codigo_item = generar_codigo_item_anexo(
                    anexo_crear.id_convenio if anexo_crear else 0,
                    sec_anexo,
                    (db_movimiento.producto.codigo if db_movimiento.producto else None),
                    db_movimiento.id_producto or 0,
                )
                item_anexo = ItemAnexo(
                    id_anexo=db_movimiento.id_anexo,
                    id_producto=db_movimiento.id_producto,
                    entrada=Decimal("0.00"),
                    precio_compra=db_movimiento.precio_compra or 0,
                    precio_venta=db_movimiento.precio_venta or 0,
                    id_moneda=db_movimiento.moneda_compra,
                    codigo=codigo_item,
                )
                db.add(item_anexo)
            if item_anexo is not None:
                # El saldo se registra bajo el artículo comercial concreto,
                # no bajo un origen genérico del anexo.
                db_movimiento.id_item_anexo = item_anexo.id_item_anexo
                await db.flush()

                # Determinar si el convenio es COMPRA_VENTA
                es_compra_venta = False
                proveedor_id_compra = None
                anexo = await db.get(Anexo, db_movimiento.id_anexo)
                if anexo and anexo.id_convenio:
                    convenio = await db.get(Convenio, anexo.id_convenio)
                    if convenio:
                        tipo_convenio = await db.get(TipoConvenio, convenio.id_tipo_convenio)
                        es_compra_venta = tipo_convenio and tipo_convenio.nombre == "COMPRA VENTA"
                        proveedor_id_compra = convenio.id_cliente

                # Siempre marcar disponible para vender
                item_anexo.a_vender = True
                db.add(item_anexo)

                if es_compra_venta:
                    # COMPRA_VENTA: también crear productos_en_liquidacion
                    codigo_base = item_anexo.codigo or f"ANX-{db_movimiento.id_anexo}"
                    codigo = codigo_base
                    pel = ProductosEnLiquidacion(
                        codigo=codigo,
                        id_producto=db_movimiento.id_producto,
                        cantidad=db_movimiento.cantidad,
                        precio=item_anexo.precio_compra,
                        id_moneda=item_anexo.id_moneda,
                        tipo_compra=TipoCompra.ANEXO,
                        id_anexo=db_movimiento.id_anexo,
                        id_cliente=proveedor_id_compra,
                        liquidada=False,
                    )
                    db.add(pel)

        # Aplicar el delta al saldo por producto + dependencia + origen.
        await StockService.aplicar_movimiento(db, db_movimiento)
        db_movimiento.stock_aplicado = True

        # Cambiar el estado a confirmado
        db_movimiento.estado = "confirmado"

        # Snapshot de saldos: en la MISMA transacción que el estado, para que
        # nunca exista un movimiento confirmado sin su fila en `saldos`.
        await SaldoService.registrar_confirmacion(
            db, db_movimiento, tipo.factor
        )

        # Guardar cambios
        await db.commit()

        # Recargar con relaciones
        db_movimiento_con_relaciones = await movimiento_repo.get(db, movimiento_id)
        if db_movimiento_con_relaciones is None:
            raise ValueError("No se pudo recargar el movimiento después de confirmar")

        movimiento = MovimientoRead.from_orm(db_movimiento_con_relaciones)
        return (
            await MovimientoService._completar_nombres_clientes(db, [movimiento])
        )[0]

    @staticmethod
    async def cancelar_movimiento(
        db: AsyncSession, movimiento_id: int
    ) -> MovimientoRead:
        """Cancelar un movimiento y revertir sus efectos secundarios.

        Revierte:
        - item_anexo.vendido (para ventas/MERMA/DONACION/DEVOLUCION)
        - ProductosEnLiquidacion creados
        - item_anexo.entrada/vendido (para ajustes)
        - item_anexo.creado (para compras/RECEPCION)

        Args:
            db: Sesión de base de datos
            movimiento_id: ID del movimiento a cancelar

        Returns:
            MovimientoRead: El movimiento cancelado

        Raises:
            ValueError: Si el movimiento no existe o no se puede cancelar
        """
        # El bloqueo serializa cancelaciones con confirmaciones y entre sí.
        stmt_movimiento = (
            select(Movimiento)
            .options(selectinload(Movimiento.tipo_movimiento))
            .where(Movimiento.id_movimiento == movimiento_id)
        )
        if db.get_bind().dialect.name != "sqlite":
            stmt_movimiento = stmt_movimiento.with_for_update()
        db_movimiento = (await db.exec(stmt_movimiento)).first()
        if not db_movimiento:
            raise ValueError("Movimiento no encontrado")

        if db_movimiento.estado == "cancelado":
            movimiento = MovimientoRead.from_orm(db_movimiento)
            return (
                await MovimientoService._completar_nombres_clientes(
                    db, [movimiento]
                )
            )[0]

        if db_movimiento.estado != "confirmado":
            raise ValueError(
                f"Solo se pueden cancelar movimientos confirmados. "
                f"Estado actual: {db_movimiento.estado}"
            )

        tipo = db_movimiento.tipo_movimiento

        # Revertir ProductosEnLiquidacion creados para este movimiento
        if tipo.tipo == "venta":
            stmt_pel = select(ProductosEnLiquidacion).where(
                ProductosEnLiquidacion.id_anexo == db_movimiento.id_anexo,
                ProductosEnLiquidacion.id_producto == db_movimiento.id_producto,
                ProductosEnLiquidacion.cantidad == db_movimiento.cantidad,
            )
            result_pel = await db.exec(stmt_pel)
            for pel in result_pel.all():
                await db.delete(pel)

        # Solo revertir movimientos que ya fueron aplicados al motor nuevo.
        # Los confirmados históricos quedan pendientes de conciliación/backfill.
        if db_movimiento.stock_aplicado:
            await StockService.aplicar_movimiento(
                db, db_movimiento, reverso=True
            )
            db_movimiento.stock_aplicado = False

        # Cambiar el estado a cancelado
        db_movimiento.estado = "cancelado"

        # Los snapshots acumulados hasta la fecha de este movimiento quedan
        # inválidos: reconstruir la cadena del par en la MISMA transacción.
        await SaldoService.recalcular_cadena(
            db, db_movimiento.id_producto, db_movimiento.id_dependencia
        )
        await db.commit()

        db_movimiento_con_relaciones = await movimiento_repo.get(db, movimiento_id)
        if db_movimiento_con_relaciones is None:
            raise ValueError("No se pudo recargar el movimiento después de cancelar")

        movimiento = MovimientoRead.from_orm(db_movimiento_con_relaciones)
        return (
            await MovimientoService._completar_nombres_clientes(db, [movimiento])
        )[0]

    @staticmethod
    async def eliminar_movimiento(
        db: AsyncSession, movimiento_id: int
    ) -> Optional[MovimientoRead]:
        """Eliminar un movimiento de la base de datos.

        Solo permite eliminar movimientos pendientes. Los confirmados deben
        cancelarse primero para revertir sus efectos.

        Args:
            db: Sesión de base de datos
            movimiento_id: ID del movimiento a eliminar

        Returns:
            MovimientoRead: El movimiento eliminado, o None si no existía

        Raises:
            ValueError: Si el movimiento está confirmado
        """
        db_movimiento = await movimiento_repo.get(db, id=movimiento_id)
        if not db_movimiento:
            return None

        if db_movimiento.estado == "confirmado":
            raise ValueError(
                "No se puede eliminar un movimiento confirmado. "
                "Cancele el movimiento primero para revertir sus efectos."
            )

        # Una devolucion pendiente ya habia descontado la `entrada` de su item al
        # crearse, asi que hay que devolverla antes de borrar el movimiento.
        if db_movimiento.estado == "pendiente":
            await MovimientoService._revertir_devolucion_anexo(db, db_movimiento)

        await movimiento_repo.remove(db, id=movimiento_id)
        movimiento = MovimientoRead.from_orm(db_movimiento)
        return (
            await MovimientoService._completar_nombres_clientes(db, [movimiento])
        )[0]

    @staticmethod
    async def get_productos_by_anexo(db: AsyncSession, id_anexo: int) -> List[dict]:
        """Obtener productos únicos disponibles en un anexo específico desde item_anexo.

        Returns lista de productos con su cantidad, precios e info de convenio/anexo.
        """
        from src.models import Anexo

        statement = (
            select(ItemAnexo)
            .options(selectinload(ItemAnexo.producto))
            .where(ItemAnexo.id_anexo == id_anexo)
        )
        results = await db.exec(statement)
        items_anexo = results.all()

        anexo_statement = select(Anexo).where(Anexo.id_anexo == id_anexo)
        anexo_result = await db.exec(anexo_statement)
        anexo = anexo_result.first()
        id_convenio = anexo.id_convenio if anexo else None

        productos_list = []
        for item in items_anexo:
            if item.producto:
                productos_list.append(
                    {
                        "id_producto": item.id_producto,
                        "nombre": item.producto.nombre,
                        "descripcion": item.producto.descripcion,
                        "cantidad": item.cantidad,
                        "codigo": item.producto.codigo,
                        "precio_compra": float(item.precio_compra)
                        if item.precio_compra
                        else None,
                        "precio_venta": float(item.precio_venta)
                        if item.precio_venta
                        else None,
                        "id_anexo": item.id_anexo,
                        "id_convenio": id_convenio,
                    }
                )

        return productos_list

    @staticmethod
    async def get_productos_by_factura(db: AsyncSession, id_factura: int) -> List[dict]:
        """Obtener productos únicos disponibles en una factura específica.

        Returns lista de productos con su cantidad total disponible.
        """
        movimientos = await movimiento_repo.get_by_factura(db, id_factura)

        productos_dict = {}
        for mov in movimientos:
            if mov.id_producto not in productos_dict:
                productos_dict[mov.id_producto] = {
                    "id_producto": mov.id_producto,
                    "nombre": mov.producto.nombre if mov.producto else "",
                    "descripcion": mov.producto.descripcion if mov.producto else None,
                    "cantidad": 0,
                    "codigo": mov.producto.codigo if mov.producto else None,
                }
            productos_dict[mov.id_producto]["cantidad"] += mov.cantidad

        return list(productos_dict.values())

    @staticmethod
    async def get_productos_con_stock(db: AsyncSession) -> List[dict]:
        """Obtener productos que tienen stock disponible (movimientos confirmados).

        Returns lista de productos con su cantidad total disponible e info de anexo/convenio.
        Si el movimiento no tiene id_anexo/id_convenio, busca en item_anexo.
        """
        from src.models import Anexo

        movimientos = await movimiento_repo.get_productos_con_stock(db)

        productos_dict = {}
        for mov in movimientos:
            id_anexo = mov.id_anexo
            id_convenio = mov.id_convenio

            if not id_anexo or not id_convenio:
                item_stmt = (
                    select(ItemAnexo)
                    .where(ItemAnexo.id_producto == mov.id_producto)
                    .limit(1)
                )
                item_result = await db.exec(item_stmt)
                item = item_result.first()
                if item:
                    id_anexo = id_anexo or item.id_anexo
                    if not id_convenio:
                        anexo_stmt = select(Anexo).where(
                            Anexo.id_anexo == item.id_anexo
                        )
                        anexo_result = await db.exec(anexo_stmt)
                        anexo = anexo_result.first()
                        if anexo:
                            id_convenio = anexo.id_convenio

            cantidad_ajustada = mov.cantidad
            if mov.id_producto not in productos_dict:
                productos_dict[mov.id_producto] = {
                    "id_producto": mov.id_producto,
                    "nombre": mov.producto.nombre if mov.producto else "",
                    "descripcion": mov.producto.descripcion if mov.producto else None,
                    "cantidad": cantidad_ajustada,
                    "codigo": mov.producto.codigo if mov.producto else None,
                    "id_anexo": id_anexo,
                    "id_convenio": id_convenio,
                }
            else:
                productos_dict[mov.id_producto]["cantidad"] += cantidad_ajustada

        return [p for p in productos_dict.values() if p["cantidad"] > 0]

    @staticmethod
    @staticmethod
    async def get_productos_con_stock_item_anexo(db: AsyncSession) -> List[dict]:
        """List each positive stock origin as a selectable sale line.

        Quantities come only from unified stock. Commercial item metadata is
        optional; internal-company stock rows have no item_anexo.
        """
        from sqlalchemy import text

        query = text("""
            SELECT
                s.id_item_anexo,
                s.id_producto,
                p.nombre,
                COALESCE(ia.codigo, p.codigo) AS codigo,
                p.descripcion,
                s.cantidad AS stock,
                COALESCE(ia.precio_compra, p.precio_compra) AS precio_compra,
                COALESCE(ia.precio_venta, p.precio_venta) AS precio_venta,
                COALESCE(ia.id_moneda, p.moneda_venta) AS id_moneda,
                m.simbolo AS moneda_simbolo,
                m.denominacion AS moneda_nombre,
                s.id_anexo,
                s.id_dependencia,
                d.nombre AS nombre_dependencia,
                a.nombre_anexo,
                a.id_convenio,
                ia.entrada,
                ia.vendido
            FROM stock s
            JOIN productos p ON p.id_producto = s.id_producto
            JOIN anexo a ON a.id_anexo = s.id_anexo
            JOIN dependencia d ON d.id_dependencia = s.id_dependencia
            LEFT JOIN item_anexo ia
              ON ia.id_item_anexo = s.id_item_anexo
             AND ia.id_producto = s.id_producto
             AND ia.id_anexo = s.id_anexo
            LEFT JOIN moneda m
              ON m.id_moneda = COALESCE(ia.id_moneda, p.moneda_venta)
            WHERE s.cantidad > 0
              AND (s.id_item_anexo IS NULL OR ia.a_vender = TRUE)
            ORDER BY p.nombre, a.id_anexo, s.id_item_anexo
        """)
        result = await db.exec(query)
        rows = result.mappings().all()

        precios_by_item: Dict[int, List[dict]] = {}
        item_ids = [r.id_item_anexo for r in rows if r.id_item_anexo is not None]
        if item_ids:
            precios_query = text("""
                SELECT id_item_anexo, id_moneda, precio_venta, precio_compra
                FROM precio_item_anexo
                WHERE id_item_anexo = ANY(:item_ids)
            """)
            precios_result = await db.exec(
                precios_query, params={"item_ids": item_ids}
            )
            for pr in precios_result.mappings().all():
                precios_by_item.setdefault(pr.id_item_anexo, []).append({
                    "id_moneda": pr.id_moneda,
                    "precio_venta": float(pr.precio_venta) if pr.precio_venta is not None else None,
                    "precio_compra": float(pr.precio_compra) if pr.precio_compra is not None else None,
                })

        return [
            {
                "id_item_anexo": r.id_item_anexo,
                "id_producto": r.id_producto,
                "nombre": r.nombre,
                "codigo": r.codigo,
                "descripcion": r.descripcion,
                "cantidad": float(r.stock),
                "precio_compra": float(r.precio_compra) if r.precio_compra is not None else None,
                "precio_venta": float(r.precio_venta) if r.precio_venta is not None else None,
                "id_moneda": r.id_moneda,
                "moneda_simbolo": r.moneda_simbolo,
                "moneda_nombre": r.moneda_nombre,
                "id_anexo": r.id_anexo,
                "id_dependencia": r.id_dependencia,
                "nombre_dependencia": r.nombre_dependencia,
                "nombre_anexo": r.nombre_anexo,
                "id_convenio": r.id_convenio,
                "precios": precios_by_item.get(r.id_item_anexo, []),
            }
            for r in rows
        ]

    @staticmethod
    async def get_productos_con_stock_por_dependencia(
        db: AsyncSession, id_dependencia: int
    ) -> List[dict]:
        """Obtener productos con movimientos de entrada en una dependencia específica.

        Returns lista de productos con cantidad del último movimiento RECEPCION/compra.
        """
        from src.models import Anexo

        movimientos = await movimiento_repo.get_productos_con_stock_por_dependencia(
            db, id_dependencia
        )

        productos_dict = {}
        for mov in movimientos:
            id_anexo = mov.id_anexo
            id_convenio = mov.id_convenio

            if not id_anexo or not id_convenio:
                item_stmt = (
                    select(ItemAnexo)
                    .where(ItemAnexo.id_producto == mov.id_producto)
                    .limit(1)
                )
                item_result = await db.exec(item_stmt)
                item = item_result.first()
                if item:
                    id_anexo = id_anexo or item.id_anexo
                    if not id_convenio:
                        anexo_stmt = select(Anexo).where(
                            Anexo.id_anexo == item.id_anexo
                        )
                        anexo_result = await db.exec(anexo_stmt)
                        anexo = anexo_result.first()
                        if anexo:
                            id_convenio = anexo.id_convenio

            if mov.id_producto not in productos_dict:
                productos_dict[mov.id_producto] = {
                    "id_producto": mov.id_producto,
                    "nombre": mov.producto.nombre if mov.producto else "",
                    "descripcion": mov.producto.descripcion if mov.producto else None,
                    "cantidad": mov.cantidad,
                    "codigo": mov.producto.codigo if mov.producto else None,
                    "id_anexo": id_anexo,
                    "id_convenio": id_convenio,
                }
            else:
                productos_dict[mov.id_producto]["cantidad"] += mov.cantidad

        return list(productos_dict.values())

    @staticmethod
    async def get_stock_producto_dependencia(
        db: AsyncSession, producto_id: int, dependencia_id: int
    ) -> int:
        """Obtener el stock de un producto en una dependencia específica.

        Calcula usando factor de tipo_movimiento:
        stock = SUM(cantidad * factor) para movimientos confirmados.
        """
        statement = (
            select(func.sum(Movimiento.cantidad * TipoMovimiento.factor))
            .join(TipoMovimiento)
            .where(
                Movimiento.id_producto == producto_id,
                Movimiento.id_dependencia == dependencia_id,
                Movimiento.estado == "confirmado",
            )
        )
        result = await db.exec(statement)
        total = result.one_or_none()
        return int(total) if total else 0

    @staticmethod
    async def get_origen_recepcion(
        db: AsyncSession, id_producto: int
    ) -> Optional[dict]:
        """Obtener información del proveedor/convenio/anexo original de un producto.

        Busca la última recepción confirmada del producto y extrae la información
        del código autogenerado.
        """
        movimiento = await movimiento_repo.get_ultima_recepcion_by_producto(
            db, id_producto
        )

        if not movimiento or not movimiento.codigo:
            return None

        # Parsear el código: año + id_convenio + id_anexo + id_producto + id_movimiento
        # Ejemplo: 202651025100 -> año=2026, convenio=5, anexo=10, producto=25, movimiento=100
        codigo = movimiento.codigo

        nombres = await nombres_completos_por_cliente(
            db, [movimiento.id_cliente] if movimiento.id_cliente else []
        )
        proveedor_nombre = nombres.get(movimiento.id_cliente) or (
            movimiento.cliente.nombre if movimiento.cliente else None
        )

        # Intentar extraer las partes del código
        # El código tiene formato: YYYY + id_convenio + id_anexo + id_producto + id_movimiento
        # Necesitamos determinar dónde termina cada parte
        try:
            # Extraer año (primeros 4 caracteres)
            anio = int(codigo[:4])

            # Las demás partes dependen de los IDs, intentamos extraer la info de las relaciones
            return {
                "codigo": codigo,
                "anio": anio,
                "proveedor": {
                    "id_cliente": movimiento.id_cliente,
                    "nombre": proveedor_nombre,
                }
                if movimiento.cliente
                else None,
                "convenio": {
                    "id_convenio": movimiento.id_convenio,
                    "nombre": movimiento.convenio.nombre_convenio
                    if movimiento.convenio
                    else None,
                }
                if movimiento.convenio
                else None,
                "anexo": {
                    "id_anexo": movimiento.id_anexo,
                    "nombre": movimiento.anexo.nombre_anexo
                    if movimiento.anexo
                    else None,
                    "numero": movimiento.anexo.numero_anexo
                    if movimiento.anexo
                    else None,
                }
                if movimiento.anexo
                else None,
            }
        except (ValueError, IndexError):
            # Si no se puede parsear, devolver la info básica
            return {
                "codigo": codigo,
                "proveedor": {
                    "id_cliente": movimiento.id_cliente,
                    "nombre": proveedor_nombre,
                }
                if movimiento.cliente
                else None,
                "convenio": {
                    "id_convenio": movimiento.id_convenio,
                    "nombre": movimiento.convenio.nombre_convenio
                    if movimiento.convenio
                    else None,
                }
                if movimiento.convenio
                else None,
                "anexo": {
                    "id_anexo": movimiento.id_anexo,
                    "nombre": movimiento.anexo.nombre_anexo
                    if movimiento.anexo
                    else None,
                    "numero": movimiento.anexo.numero_anexo
                    if movimiento.anexo
                    else None,
                }
                if movimiento.anexo
                else None,
            }

    @staticmethod
    async def get_recepciones_stock(db: AsyncSession) -> List[dict]:
        """Obtener movimientos de tipo RECEPCION.

        Returns lista de recepciones con información de producto, cantidad y dependencia.
        """
        from src.models import Convenio, Anexo

        # Primero obtener los movimientos de tipo RECEPCION
        # Buscar el ID del tipo RECEPCION
        tipo_statement = select(TipoMovimiento).where(
            TipoMovimiento.tipo == "RECEPCION"
        )
        tipo_result = await db.exec(tipo_statement)
        tipo_recepcion = tipo_result.first()

        if not tipo_recepcion:
            return []

        # Obtener solo movimientos de tipo RECEPCION confirmados
        statement = (
            select(Movimiento)
            .where(Movimiento.id_tipo_movimiento == tipo_recepcion.id_tipo_movimiento)
            .where(Movimiento.estado == "confirmado")
            .order_by(Movimiento.fecha.desc())
        )
        results = await db.exec(statement)
        movimientos = results.all()

        nombres_clientes = await nombres_completos_por_cliente(
            db, [mov.id_cliente for mov in movimientos if mov.id_cliente]
        )

        recepciones = []
        for mov in movimientos:
            # Obtener producto
            producto = await db.get(Productos, mov.id_producto)
            if not producto:
                continue

            # Obtener dependencia
            dependencia = await db.get(Dependencia, mov.id_dependencia)
            dependencia_nombre = (
                dependencia.nombre if dependencia else "Sin dependencia"
            )

            cliente_nombre = (
                nombres_clientes.get(mov.id_cliente) if mov.id_cliente else None
            )

            # Obtener anexo
            anexo_nombre = None
            anexo_numero = None
            if mov.id_anexo:
                anexo = await db.get(Anexo, mov.id_anexo)
                if anexo:
                    anexo_nombre = anexo.nombre_anexo
                    anexo_numero = anexo.numero_anexo

            # Obtener convenio
            convenio_nombre = None
            if mov.id_convenio:
                convenio = await db.get(Convenio, mov.id_convenio)
                if convenio:
                    convenio_nombre = convenio.nombre_convenio

            recepciones.append(
                {
                    "id_movimiento": mov.id_movimiento,
                    "id_producto": mov.id_producto,
                    "nombre_producto": producto.nombre,
                    "codigo_producto": producto.codigo,
                    "cantidad": mov.cantidad,
                    "id_dependencia": mov.id_dependencia,
                    "nombre_dependencia": dependencia_nombre,
                    "id_proveedor": mov.id_cliente,
                    "proveedor_nombre": cliente_nombre,
                    "id_convenio": mov.id_convenio,
                    "convenio_nombre": convenio_nombre,
                    "id_anexo": mov.id_anexo,
                    "anexo_nombre": anexo_nombre,
                    "anexo_numero": anexo_numero,
                    "fecha": mov.fecha,
                    "codigo": mov.codigo,
                }
            )

        return recepciones

    @staticmethod
    async def crear_ajuste(
        db: AsyncSession, ajuste: AjusteCreate
    ) -> List[MovimientoAjusteRead]:
        """Crear movimientos de ajuste (quitar de origen, agregar a destinos).

        Args:
            db: Sesión de base de datos
            ajuste: Datos del ajuste (id_movimiento_origen O id_producto + id_dependencia_origen)

        Returns:
            Lista de movimientos creados (quitar + agregar)
        """
        cantidad_total_destinos = sum(d.cantidad for d in ajuste.destinos)

        if ajuste.id_movimiento_origen:
            origen = await movimiento_repo.get(db, ajuste.id_movimiento_origen)
            if not origen:
                raise ValueError("Movimiento de origen no encontrado")
            if origen.estado != "confirmado":
                raise ValueError("El movimiento de origen debe estar confirmado")
            if cantidad_total_destinos > origen.cantidad:
                raise ValueError(
                    f"La cantidad total en destinos ({cantidad_total_destinos}) "
                    f"no puede exceder la cantidad en origen ({origen.cantidad})"
                )
        elif ajuste.id_producto and ajuste.id_dependencia_origen:
            stmt = (
                select(Movimiento)
                .where(
                    Movimiento.id_producto == ajuste.id_producto,
                    Movimiento.id_dependencia == ajuste.id_dependencia_origen,
                    Movimiento.estado == "confirmado",
                )
                .order_by(Movimiento.fecha.desc())
                .limit(1)
            )
            result = await db.exec(stmt)
            origen = result.first()
            if not origen:
                stmt2 = (
                    select(Movimiento)
                    .where(
                        Movimiento.id_producto == ajuste.id_producto,
                        Movimiento.estado == "confirmado",
                    )
                    .order_by(Movimiento.fecha.desc())
                    .limit(1)
                )
                result2 = await db.exec(stmt2)
                origen = result2.first()
                if not origen:
                    raise ValueError(
                        "No se encontró movimiento de origen para el producto seleccionado"
                    )
        else:
            raise ValueError(
                "Debe proporcionar id_movimiento_origen o id_producto + id_dependencia_origen"
            )

        # Obtener tipos de movimiento AJUSTE_QUITAR y AJUSTE_AGREGAR
        statement_tipo_quitar = select(TipoMovimiento).where(
            TipoMovimiento.tipo == "AJUSTE_QUITAR"
        )
        result_tipo_quitar = await db.exec(statement_tipo_quitar)
        tipo_quitar = result_tipo_quitar.first()

        if not tipo_quitar:
            raise ValueError("Tipo de movimiento AJUSTE_QUITAR no encontrado")

        statement_tipo_agregar = select(TipoMovimiento).where(
            TipoMovimiento.tipo == "AJUSTE_AGREGAR"
        )
        result_tipo_agregar = await db.exec(statement_tipo_agregar)
        tipo_agregar = result_tipo_agregar.first()

        if not tipo_agregar:
            raise ValueError("Tipo de movimiento AJUSTE_AGREGAR no encontrado")

        movimientos_creados = []
        fecha = (
            datetime.now(timezone.utc).replace(tzinfo=None)
            if not ajuste.fecha
            else datetime.fromisoformat(ajuste.fecha).replace(tzinfo=None)
        )
        codigo_ajuste = ajuste.codigo or ""

        # Crear movimiento de quitar (AJUSTE_QUITAR)
        movimiento_quitar = Movimiento(
            id_tipo_movimiento=tipo_quitar.id_tipo_movimiento,
            id_dependencia=origen.id_dependencia,
            id_anexo=origen.id_anexo,
            id_item_anexo=origen.id_item_anexo,
            id_producto=origen.id_producto,
            cantidad=cantidad_total_destinos,
            fecha=fecha,
            observacion=ajuste.observacion,
            id_cliente=origen.id_cliente,
            precio_compra=origen.precio_compra,
            moneda_compra=origen.moneda_compra,
            precio_venta=origen.precio_venta,
            moneda_venta=origen.moneda_venta,
            id_convenio=origen.id_convenio,
            estado="pendiente",
            codigo=codigo_ajuste,
        )
        db.add(movimiento_quitar)

        # Flush para obtener el ID
        await db.flush()
        id_mov_quitar = movimiento_quitar.id_movimiento
        if not id_mov_quitar:
            raise ValueError("No se pudo obtener ID para movimiento de quitar")

        # Obtener nombre de dependencia origen
        dep_origen = await db.get(Dependencia, origen.id_dependencia)
        nombre_dep_origen = dep_origen.nombre if dep_origen else None

        movimientos_creados.append(
            MovimientoAjusteRead(
                id_movimiento=id_mov_quitar,
                tipo="AJUSTE_QUITAR",
                cantidad=cantidad_total_destinos,
                id_dependencia=origen.id_dependencia,
                dependencia_nombre=nombre_dep_origen,
            )
        )

        # Crear movimientos de agregar (AJUSTE_AGREGAR) para cada destino
        for destino in ajuste.destinos:
            movimiento_agregar = Movimiento(
                id_tipo_movimiento=tipo_agregar.id_tipo_movimiento,
                id_dependencia=destino.id_dependencia,
                id_anexo=origen.id_anexo,
                id_producto=origen.id_producto,
                cantidad=destino.cantidad,
                fecha=fecha,
                observacion=ajuste.observacion,
                id_cliente=origen.id_cliente,
                precio_compra=origen.precio_compra,
                moneda_compra=origen.moneda_compra,
                precio_venta=origen.precio_venta,
                moneda_venta=origen.moneda_venta,
                id_convenio=origen.id_convenio,
                estado="pendiente",
                codigo=codigo_ajuste,
            )
            db.add(movimiento_agregar)

            # Flush para obtener el ID
            await db.flush()
            id_mov_agregar = movimiento_agregar.id_movimiento
            if not id_mov_agregar:
                raise ValueError("No se pudo obtener ID para movimiento de agregar")

            # Obtener nombre de dependencia destino
            dep_destino = await db.get(Dependencia, destino.id_dependencia)
            nombre_dep_destino = dep_destino.nombre if dep_destino else None

            movimientos_creados.append(
                MovimientoAjusteRead(
                    id_movimiento=id_mov_agregar,
                    tipo="AJUSTE_AGREGAR",
                    cantidad=destino.cantidad,
                    id_dependencia=destino.id_dependencia,
                    dependencia_nombre=nombre_dep_destino,
                )
            )

        # Commit de todos los movimientos
        await db.commit()

        return movimientos_creados

    @staticmethod
    def crear_movimiento_en_otra_db(
        nombre_database: str,
        movimiento_data: dict,
    ) -> dict:
        """Crear un movimiento en otra base de datos.

        Args:
            nombre_database: Nombre de la base de datos destino
            movimiento_data: Datos del movimiento a crear

        Returns:
            Dictionary con los datos del movimiento creado
        """
        try:
            conn = psycopg2.connect(
                host=os.getenv("ADMIN_DB_HOST", "localhost"),
                port=int(os.getenv("ADMIN_DB_PORT", 5432)),
                user=os.getenv("ADMIN_DB_USER", "postgres"),
                password=os.getenv("ADMIN_DB_PASSWORD"),
                database=nombre_database,
                client_encoding="utf8",
            )
            conn.autocommit = True
            cur = conn.cursor()

            # Obtener tipo de movimiento AJUSTE_AGREGAR
            cur.execute(
                "SELECT id_tipo_movimiento FROM tipo_movimiento WHERE tipo = 'AJUSTE_AGREGAR' LIMIT 1"
            )
            result = cur.fetchone()
            if not result:
                cur.close()
                conn.close()
                raise ValueError(
                    f"Tipo de movimiento AJUSTE_AGREGAR no encontrado en {nombre_database}"
                )
            id_tipo_movimiento = result[0]

            # Insertar movimiento
            cur.execute(
                """INSERT INTO movimiento (
                    id_tipo_movimiento, id_dependencia, id_producto, cantidad,
                    fecha, observacion, id_cliente, precio_compra, moneda_compra,
                    precio_venta, moneda_venta, id_convenio, estado, codigo
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                ) RETURNING id_movimiento
            """,
                (
                    id_tipo_movimiento,
                    movimiento_data.get("id_dependencia"),
                    movimiento_data.get("id_producto"),
                    movimiento_data.get("cantidad"),
                    datetime.now(timezone.utc).isoformat(),
                    movimiento_data.get("observacion"),
                    movimiento_data.get("id_cliente"),
                    movimiento_data.get("precio_compra"),
                    movimiento_data.get("moneda_compra"),
                    movimiento_data.get("precio_venta"),
                    movimiento_data.get("moneda_venta"),
                    movimiento_data.get("id_convenio"),
                    "pendiente",
                    movimiento_data.get("codigo"),
                ),
            )

            id_movimiento = cur.fetchone()[0] if cur.fetchone() else None
            cur.close()
            conn.close()

            return {
                "id_movimiento": id_movimiento,
                "tipo": "AJUSTE_AGREGAR",
                "cantidad": movimiento_data.get("cantidad"),
                "id_dependencia": movimiento_data.get("id_dependencia"),
                "nombre_database": nombre_database,
            }
        except Exception as e:
            logger.error(f"Error al crear movimiento en {nombre_database}: {e}")
            raise
