from typing import List, Optional
from datetime import datetime, timezone
from decimal import Decimal
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select, func
from sqlalchemy import text
from sqlalchemy.orm import selectinload
from src.repository.base import CRUDBase
from src.repository.contratos_repo import (
    contrato_repo,
    suplemento_repo,
    factura_repo,
    venta_efectivo_repo,
    item_factura_repo,
    item_venta_efectivo_repo,
)
from src.services.existencia_service import ExistenciaService
from src.utils.nombres import nombres_completos_por_cliente
from src.services.saldo_service import SaldoService
from src.services.stock_service import StockService
from src.models import (
    TipoContrato,
    EstadoContrato,
    Contrato,
    Suplemento,
    Factura,
    VentaEfectivo,
    Cliente,
    Dependencia,
    Moneda,
    Movimiento,
    TipoMovimiento,
    Anexo,
    Productos,
    ItemAnexo,
    Convenio,
    ItemVentaEfectivo,
    ProyectoServicio,
    OfertaTienda,
)
from src.dto import (
    TipoContratoCreate,
    TipoContratoUpdate,
    TipoContratoRead,
    EstadoContratoCreate,
    EstadoContratoUpdate,
    EstadoContratoRead,
    ContratoCreate,
    ContratoReadWithDetails,
    ContratoUpdate,
    SuplementoCreate,
    SuplementoReadWithDetails,
    SuplementoUpdate,
    FacturaCreate,
    FacturaReadWithDetails,
    FacturaUpdate,
    VentaEfectivoCreate,
    VentaEfectivoReadWithDetails,
    VentaEfectivoUpdate,
    MonedaRead,
    ClienteSimpleRead,
    DependenciaSimpleRead,
    ItemVentaEfectivoRead,
    ItemFacturaRead,
    ProductoSimpleRead,
    ItemAnexoDisponible,
)
from src.utils import (
    generar_codigo_factura,
    generar_codigo_item_factura,
    generar_codigo_venta_efectivo,
    generar_codigo_contrato,
    generar_codigo_suplemento,
    siguiente_secuencia_anio,
)
from src.core.exceptions import BusinessLogicError


tipo_contrato_repo = CRUDBase[TipoContrato, TipoContratoCreate, TipoContratoUpdate](
    TipoContrato
)
estado_contrato_repo = CRUDBase[
    EstadoContrato, EstadoContratoCreate, EstadoContratoUpdate
](EstadoContrato)


class TipoContratoService:
    @staticmethod
    async def create(db: AsyncSession, data: TipoContratoCreate) -> TipoContratoRead:
        db_obj = await tipo_contrato_repo.create(db, obj_in=data)
        return TipoContratoRead.model_validate(db_obj)

    @staticmethod
    async def get(db: AsyncSession, id: int) -> TipoContratoRead:
        db_obj = await tipo_contrato_repo.get(db, id=id)
        return TipoContratoRead.model_validate(db_obj) if db_obj else None

    @staticmethod
    async def get_all(
        db: AsyncSession, skip: int = 0, limit: int = 100
    ) -> List[TipoContratoRead]:
        db_objs = await tipo_contrato_repo.get_multi(db, skip=skip, limit=limit)
        return [TipoContratoRead.model_validate(obj) for obj in db_objs]

    @staticmethod
    async def update(
        db: AsyncSession, id: int, data: TipoContratoUpdate
    ) -> TipoContratoRead:
        db_obj = await tipo_contrato_repo.get(db, id=id)
        if db_obj:
            updated = await tipo_contrato_repo.update(db, db_obj=db_obj, obj_in=data)
            return TipoContratoRead.model_validate(updated)
        return None

    @staticmethod
    async def delete(db: AsyncSession, id: int) -> bool:
        result = await tipo_contrato_repo.remove(db, id=id)
        return result is not None


class EstadoContratoService:
    @staticmethod
    async def create(
        db: AsyncSession, data: EstadoContratoCreate
    ) -> EstadoContratoRead:
        db_obj = await estado_contrato_repo.create(db, obj_in=data)
        return EstadoContratoRead.model_validate(db_obj)

    @staticmethod
    async def get(db: AsyncSession, id: int) -> EstadoContratoRead:
        db_obj = await estado_contrato_repo.get(db, id=id)
        return EstadoContratoRead.model_validate(db_obj) if db_obj else None

    @staticmethod
    async def get_all(
        db: AsyncSession, skip: int = 0, limit: int = 100
    ) -> List[EstadoContratoRead]:
        db_objs = await estado_contrato_repo.get_multi(db, skip=skip, limit=limit)
        return [EstadoContratoRead.model_validate(obj) for obj in db_objs]

    @staticmethod
    async def update(
        db: AsyncSession, id: int, data: EstadoContratoUpdate
    ) -> EstadoContratoRead:
        db_obj = await estado_contrato_repo.get(db, id=id)
        if db_obj:
            updated = await estado_contrato_repo.update(db, db_obj=db_obj, obj_in=data)
            return EstadoContratoRead.model_validate(updated)
        return None

    @staticmethod
    async def delete(db: AsyncSession, id: int) -> bool:
        result = await estado_contrato_repo.remove(db, id=id)
        return result is not None


async def map_contrato_to_read(
    db: AsyncSession,
    contrato: Contrato,
    nombres: Optional[dict[int, str]] = None,
) -> ContratoReadWithDetails:
    estado = await db.get(EstadoContrato, contrato.id_estado)
    tipo_contrato = await db.get(TipoContrato, contrato.id_tipo_contrato)
    moneda = await db.get(Moneda, contrato.id_moneda)
    cliente = await db.get(Cliente, contrato.id_cliente)
    if nombres is None:
        nombres = await nombres_completos_por_cliente(db, [contrato.id_cliente])

    return ContratoReadWithDetails(
        id_contrato=contrato.id_contrato,
        id_cliente=contrato.id_cliente,
        nombre=contrato.nombre,
        proforma=contrato.proforma,
        id_estado=contrato.id_estado,
        fecha=contrato.fecha,
        vigencia=contrato.vigencia,
        id_tipo_contrato=contrato.id_tipo_contrato,
        id_moneda=contrato.id_moneda,
        monto=contrato.monto,
        documento_final=contrato.documento_final,
        codigo=contrato.codigo,
        estado=EstadoContratoRead(
            id_estado_contrato=estado.id_estado_contrato,
            nombre=estado.nombre,
        )
        if estado
        else None,
        tipo_contrato=TipoContratoRead(
            id_tipo_contrato=tipo_contrato.id_tipo_contrato,
            nombre=tipo_contrato.nombre,
        )
        if tipo_contrato
        else None,
        moneda=MonedaRead(
            id_moneda=moneda.id_moneda,
            nombre=moneda.nombre,
            denominacion=moneda.denominacion,
            simbolo=moneda.simbolo,
        )
        if moneda
        else None,
        cliente=ClienteSimpleRead(
            id_cliente=cliente.id_cliente,
            codigo=cliente.codigo,
            nombre=cliente.nombre,
            nombre_completo=nombres.get(cliente.id_cliente) or cliente.nombre,
        )
        if cliente
        else None,
    )


class ContratoService:
    @staticmethod
    async def create(
        db: AsyncSession, data: ContratoCreate, denominacion: Optional[str] = None
    ) -> ContratoReadWithDetails:
        contrato = await contrato_repo.create(db, data)
        anio = data.fecha.year

        # Secuencia de la serie del año (continúa los códigos migrados)
        secuencia = await siguiente_secuencia_anio(
            db, "contrato", "codigo", anio
        )

        contrato.codigo = generar_codigo_contrato(
            denominacion or "", anio, secuencia
        )
        db.add(contrato)
        await db.commit()
        await db.refresh(contrato)
        return await map_contrato_to_read(db, contrato)

    @staticmethod
    async def get(db: AsyncSession, id: int) -> ContratoReadWithDetails:
        contrato = await contrato_repo.get_by_id_with_details(db, id)
        if not contrato:
            return None
        return await map_contrato_to_read(db, contrato)

    @staticmethod
    async def get_all(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 10000,
        id_cliente: Optional[int] = None,
        search: Optional[str] = None,
    ) -> List[ContratoReadWithDetails]:
        contratos = await contrato_repo.get_all_with_details(
            db, skip, limit, id_cliente, search
        )
        nombres = await nombres_completos_por_cliente(
            db, [c.id_cliente for c in contratos]
        )
        result = []
        for contrato in contratos:
            result.append(await map_contrato_to_read(db, contrato, nombres))
        return result

    @staticmethod
    async def update(
        db: AsyncSession, id: int, data: ContratoUpdate
    ) -> ContratoReadWithDetails:
        contrato = await contrato_repo.update(db, id, data)
        if not contrato:
            return None
        return await map_contrato_to_read(db, contrato)

    @staticmethod
    async def delete(db: AsyncSession, id: int) -> bool:
        """Eliminar un contrato.

        Si tiene facturas, proyectos de servicio, movimientos, ofertas de
        tienda o suplementos con proyectos asociados, se anula (borrado
        lógico) dejando la trazabilidad. Si está limpio, se borra físicamente
        junto con sus suplementos.
        """
        contrato = await contrato_repo.get(db, id)
        if not contrato:
            return False

        facturas = (await db.exec(
            select(func.count()).select_from(Factura).where(Factura.id_contrato == id)
        )).one() or 0
        solicitudes = (await db.exec(
            select(func.count()).select_from(ProyectoServicio).where(
                ProyectoServicio.id_contrato == id
            )
        )).one() or 0
        movimientos = (await db.exec(
            select(func.count()).select_from(Movimiento).where(
                Movimiento.id_contrato == id
            )
        )).one() or 0
        ofertas = (await db.exec(
            select(func.count()).select_from(OfertaTienda).where(
                OfertaTienda.id_contrato == id
            )
        )).one() or 0
        if facturas or solicitudes or movimientos or ofertas:
            contrato_anulado = (
                await db.exec(
                    select(EstadoContrato).where(
                        EstadoContrato.nombre == "ANULADO"
                    )
                )
            ).first()
            if not contrato_anulado:
                raise BusinessLogicError(
                    "No se puede eliminar el contrato: tiene registros asociados"
                )
            contrato.id_estado = contrato_anulado.id_estado_contrato
            db.add(contrato)
            await db.commit()
            return True

        # sin datos asociados: borrado físico con cascada manual de suplementos
        stmt = select(Suplemento).where(Suplemento.id_contrato == id)
        for suplemento in (await db.exec(stmt)).all():
            await db.delete(suplemento)
        await contrato_repo.remove(db, id=id)
        return True

    @staticmethod
    async def get_items_disponibles(
        db: AsyncSession, contrato_id: int
    ) -> List[ItemAnexoDisponible]:
        contrato = await db.get(Contrato, contrato_id)
        if not contrato:
            return []

        moneda_contrato = contrato.id_moneda

        stmt_convenios = select(Convenio).where(
            Convenio.id_cliente == contrato.id_cliente
        )
        result = await db.exec(stmt_convenios)
        convenio_ids = [c.id_convenio for c in result.all()]
        if not convenio_ids:
            return []

        stmt_anexos = (
            select(Anexo)
            .where(Anexo.id_convenio.in_(convenio_ids))
            .options(
                selectinload(Anexo.items_anexo).selectinload(ItemAnexo.precios),
            )
        )
        result = await db.exec(stmt_anexos)
        anexos = result.all()

        items_disponibles = []
        for anexo in anexos:
            for item in anexo.items_anexo:
                producto = await db.get(Productos, item.id_producto)
                if not producto:
                    continue

                if item.id_moneda == moneda_contrato:
                    items_disponibles.append(
                        ItemAnexoDisponible(
                            id_item_anexo=item.id_item_anexo,
                            id_anexo=item.id_anexo,
                            nombre_anexo=anexo.nombre_anexo,
                            id_producto=item.id_producto,
                            entrada=item.entrada,
                            vendido=item.vendido,
                            precio_venta=item.precio_venta,
                            precio_compra=item.precio_compra,
                            id_moneda=item.id_moneda,
                            codigo=item.codigo,
                            producto=ProductoSimpleRead(
                                id_producto=producto.id_producto,
                                codigo=producto.codigo,
                                nombre=producto.nombre,
                                descripcion=producto.descripcion,
                                precio_venta=producto.precio_venta,
                                precio_minimo=producto.precio_minimo,
                                cantidad=0,
                            ),
                        )
                    )
                elif item.precios:
                    precio_alt = next(
                        (p for p in item.precios if p.id_moneda == moneda_contrato),
                        None,
                    )
                    if precio_alt:
                        items_disponibles.append(
                            ItemAnexoDisponible(
                                id_item_anexo=item.id_item_anexo,
                                id_anexo=item.id_anexo,
                                nombre_anexo=anexo.nombre_anexo,
                                id_producto=item.id_producto,
                                entrada=item.entrada,
                                vendido=item.vendido,
                                precio_venta=precio_alt.precio_venta,
                                precio_compra=precio_alt.precio_compra
                                or item.precio_compra,
                                id_moneda=moneda_contrato,
                                codigo=item.codigo,
                                producto=ProductoSimpleRead(
                                    id_producto=producto.id_producto,
                                    codigo=producto.codigo,
                                    nombre=producto.nombre,
                                    descripcion=producto.descripcion,
                                    precio_venta=producto.precio_venta,
                                    precio_minimo=producto.precio_minimo,
                                    cantidad=0,
                                ),
                            )
                        )

        return items_disponibles


async def map_suplemento_to_read(
    db: AsyncSession, suplemento: Suplemento
) -> SuplementoReadWithDetails:
    estado = await db.get(EstadoContrato, suplemento.id_estado)

    return SuplementoReadWithDetails(
        id_suplemento=suplemento.id_suplemento,
        id_contrato=suplemento.id_contrato,
        nombre=suplemento.nombre,
        id_estado=suplemento.id_estado,
        fecha=suplemento.fecha,
        fecha_vigencia=suplemento.fecha_vigencia,
        monto=suplemento.monto,
        documento=suplemento.documento,
        codigo=suplemento.codigo,
        estado=EstadoContratoRead(
            id_estado_contrato=estado.id_estado_contrato,
            nombre=estado.nombre,
        )
        if estado
        else None,
    )


class SuplementoService:
    @staticmethod
    async def create(
        db: AsyncSession, data: SuplementoCreate, denominacion: Optional[str] = None
    ) -> SuplementoReadWithDetails:
        suplemento = await suplemento_repo.create(db, data)
        anio = data.fecha.year

        # Secuencia del suplemento dentro de su contrato (orden por fecha, id)
        stmt_sec = text(
            "SELECT rn FROM ("
            "  SELECT id_suplemento, "
            "         ROW_NUMBER() OVER ("
            "             PARTITION BY id_contrato ORDER BY fecha, id_suplemento"
            "         ) AS rn"
            "  FROM suplemento"
            ") t WHERE id_suplemento = :id_suplemento"
        )
        result_sec = await db.exec(
            stmt_sec, params={"id_suplemento": suplemento.id_suplemento}
        )
        secuencia = result_sec.one()[0]

        suplemento.codigo = generar_codigo_suplemento(
            denominacion or "", anio, suplemento.id_contrato, secuencia
        )
        db.add(suplemento)
        await db.commit()
        await db.refresh(suplemento)
        return await map_suplemento_to_read(db, suplemento)

    @staticmethod
    async def get(db: AsyncSession, id: int) -> SuplementoReadWithDetails:
        suplemento = await suplemento_repo.get_by_id_with_details(db, id)
        if not suplemento:
            return None
        return await map_suplemento_to_read(db, suplemento)

    @staticmethod
    async def get_all_by_contrato(
        db: AsyncSession, id_contrato: int
    ) -> List[SuplementoReadWithDetails]:
        suplementos = await suplemento_repo.get_all_by_contrato(db, id_contrato)
        result = []
        for suplemento in suplementos:
            result.append(await map_suplemento_to_read(db, suplemento))
        return result

    @staticmethod
    async def get_all(
        db: AsyncSession, skip: int = 0, limit: int = 100
    ) -> List[SuplementoReadWithDetails]:
        suplementos = await suplemento_repo.get_all(db)
        result = []
        for suplemento in suplementos:
            result.append(await map_suplemento_to_read(db, suplemento))
        return result

    @staticmethod
    async def update(
        db: AsyncSession, id: int, data: SuplementoUpdate
    ) -> SuplementoReadWithDetails:
        suplemento = await suplemento_repo.update(db, id, data)
        if not suplemento:
            return None
        return await map_suplemento_to_read(db, suplemento)

    @staticmethod
    async def delete(db: AsyncSession, id: int) -> bool:
        suplemento = await suplemento_repo.get(db, id)
        if not suplemento:
            return False

        # Sólo bloquea si ESTE suplemento está referenciado; el guard anterior
        # miraba todas las facturas del contrato y bloqueaba de más. Las
        # facturas van al contrato, no al suplemento, así que no bloquean aquí.
        solicitudes = (await db.exec(
            select(func.count()).select_from(ProyectoServicio).where(
                ProyectoServicio.id_suplemento == id
            )
        )).one() or 0
        if solicitudes:
            raise BusinessLogicError(
                f"No se puede eliminar el suplemento: tiene "
                f"{solicitudes} solicitud(es) de servicio asociada(s). "
                "Elimine primero esos proyectos."
            )

        await suplemento_repo.remove(db, id=id)
        return True


async def map_factura_to_read(
    db: AsyncSession, factura: Factura
) -> FacturaReadWithDetails:
    # Mapear items con los datos del producto
    items_con_producto = []
    if factura.items_factura:
        for item in factura.items_factura:
            producto = await db.get(Productos, item.id_producto) if item.id_producto else None
            item_read = ItemFacturaRead(
                id_item_factura=item.id_item_factura,
                id_factura=item.id_factura,
                id_producto=item.id_producto,
                cantidad=item.cantidad,
                precio_venta=item.precio_venta,
                precio_compra=item.precio_compra,
                id_moneda=item.id_moneda,
                codigo=item.codigo,
                id_anexo=item.id_anexo,
                id_item_anexo=item.id_item_anexo,
                producto=ProductoSimpleRead(
                    id_producto=producto.id_producto,
                    codigo=producto.codigo,
                    nombre=producto.nombre,
                    descripcion=producto.descripcion,
                    precio_venta=producto.precio_venta,
                    precio_minimo=producto.precio_minimo,
                    cantidad=0,
                )
                if producto
                else None,
            )
            items_con_producto.append(item_read)

    return FacturaReadWithDetails(
        id_factura=factura.id_factura,
        id_contrato=factura.id_contrato,
        codigo_factura=factura.codigo_factura,
        descripcion=factura.descripcion,
        observaciones=factura.observaciones,
        fecha=factura.fecha,
        monto=factura.monto,
        pago_actual=factura.pago_actual,
        estado=getattr(factura, "estado", None) or "ACTIVA",
        tipo=getattr(factura, "tipo", None) or "FACTURA",
        items=items_con_producto,
    )


ESTADOS_CONTRATO_NO_OPERABLES = {"ANULADO", "CANCELADO"}
ESTADOS_CLIENTE_NO_OPERABLES = {"BAJA", "INACTIVO"}


async def validar_contrato_para_venta(
    db: AsyncSession, id_contrato: int
) -> Contrato:
    """Valida que el contrato y su cliente admitan operaciones de venta.

    Se usa al crear/editar ofertas de tienda, al convertirlas en factura y al
    crear facturas directas. Bloquea contratos ANULADO/CANCELADO y clientes
    dados de baja. Se permite operar sobre contratos PENDIENTE y FINALIZADO:
    se puede cotizar antes de la aprobación y emitir la factura final.

    Devuelve el contrato con `estado` y `cliente` cargados para que el
    llamador no tenga que volver a consultarlos.
    """
    contrato = await db.get(
        Contrato,
        id_contrato,
        options=[selectinload(Contrato.estado), selectinload(Contrato.cliente)],
    )
    if not contrato:
        raise BusinessLogicError(f"El contrato con ID {id_contrato} no existe.")

    estado = (contrato.estado.nombre if contrato.estado else "").strip().upper()
    if estado in ESTADOS_CONTRATO_NO_OPERABLES:
        raise BusinessLogicError(
            f"El contrato con ID {id_contrato} está {estado.lower()} "
            "y no admite ventas."
        )

    estado_cliente = (
        (contrato.cliente.estado if contrato.cliente else "") or ""
    ).strip().upper()
    if estado_cliente in ESTADOS_CLIENTE_NO_OPERABLES:
        raise BusinessLogicError(
            f"El cliente del contrato con ID {id_contrato} está dado de baja "
            "y no admite ventas."
        )

    return contrato


async def crear_movimientos_venta_factura(
    db: AsyncSession,
    factura: Factura,
    contrato: Optional[Contrato],
    items_data: list,
    id_dependencia: Optional[int],
    denominacion: Optional[str],
) -> None:
    """Create one pending sale movement per invoice line and validate its exact source."""
    stmt_tipo_mov = select(TipoMovimiento).where(TipoMovimiento.tipo == "venta")
    tipo_mov = (await db.exec(stmt_tipo_mov)).first()
    if not items_data:
        return
    if not tipo_mov:
        raise BusinessLogicError("No está configurado el tipo de movimiento venta.")
    if id_dependencia is None:
        raise BusinessLogicError(
            "Debe seleccionar la dependencia física antes de emitir la factura."
        )

    for item in items_data:
        producto = await db.get(Productos, item["id_producto"])
        if not producto:
            raise BusinessLogicError(
                f"El producto {item['id_producto']} no existe."
            )

        id_item_anexo = item.get("id_item_anexo")
        id_anexo = item.get("id_anexo") or 1
        if id_item_anexo is not None:
            item_anexo = await db.get(ItemAnexo, id_item_anexo)
            if (
                item_anexo is None
                or item_anexo.id_producto != item["id_producto"]
                or (item.get("id_anexo") is not None and item_anexo.id_anexo != id_anexo)
            ):
                raise BusinessLogicError(
                    "El artículo de origen seleccionado no corresponde al producto y anexo."
                )
            id_anexo = item_anexo.id_anexo

        db_movimiento = Movimiento(
            id_tipo_movimiento=tipo_mov.id_tipo_movimiento,
            tipo_movimiento=tipo_mov,
            id_dependencia=id_dependencia,
            id_factura=factura.id_factura,
            id_contrato=factura.id_contrato,
            id_cliente=contrato.id_cliente if contrato else None,
            id_producto=item["id_producto"],
            cantidad=item["cantidad"],
            fecha=datetime.now(timezone.utc).replace(tzinfo=None),
            precio_compra=producto.precio_compra,
            moneda_compra=producto.moneda_compra,
            precio_venta=item["precio_venta"],
            moneda_venta=item["id_moneda"],
            id_anexo=id_anexo,
            id_item_anexo=id_item_anexo,
            estado="pendiente",
        )
        db.add(db_movimiento)
        await db.flush()

        disponible = await StockService.validar_salida(db, db_movimiento)
        if disponible < Decimal(db_movimiento.cantidad):
            raise BusinessLogicError(
                f"Stock insuficiente para el producto {item['id_producto']} "
                f"en la dependencia {id_dependencia}, anexo {id_anexo}. "
                f"Disponible: {disponible}; solicitado: {db_movimiento.cantidad}."
            )

        if db_movimiento.id_movimiento:
            anio = datetime.now(timezone.utc).year
            codigo = f"{denominacion}.{str(anio)[-2:]}.FAC{factura.id_factura}.{item['id_producto']}"
            db_movimiento.codigo = codigo


async def crear_items_y_movimientos_venta(
    db: AsyncSession,
    factura: Factura,
    contrato: Optional[Contrato],
    items_data: list,
    id_dependencia: Optional[int],
    denominacion: Optional[str],
) -> None:
    """Crea los ItemFactura y los Movimientos de venta pendientes de una factura.

    Lógica compartida por `FacturaService.create` y
    `OfertaTiendaService.convertir` (conversión oferta → factura): una vez
    validado el stock, se materializan los items y los movimientos de venta
    pendientes que descontarán stock al confirmarse.
    """
    if items_data:
        await item_factura_repo.create_items(db, factura.id_factura, items_data)

    await crear_movimientos_venta_factura(
        db, factura, contrato, items_data, id_dependencia, denominacion
    )


TIPOS_FACTURA = {"FACTURA", "PREFACTURA"}


async def siguiente_secuencia_factura(
    db: AsyncSession, id_contrato: int, tipo: str
) -> int:
    """Siguiente secuencial de factura/pre-factura dentro de un contrato.

    Se calcula desde la parte 4 de `codigo_factura` de la misma serie, no con
    ROW_NUMBER: al anular no se reutilizan números y al aprobar una
    pre-factura se continúa la serie FT real del contrato.
    """
    stmt = text(
        "SELECT COALESCE(MAX(CAST(split_part(codigo_factura, '.', 4) AS INTEGER)), 0) + 1 "
        "FROM factura "
        "WHERE id_contrato = :id_contrato AND tipo = :tipo "
        "AND split_part(codigo_factura, '.', 4) ~ '^[0-9]+$'"
    )
    result = await db.exec(
        stmt, params={"id_contrato": id_contrato, "tipo": tipo}
    )
    return result.one()[0]


class FacturaService:
    @staticmethod
    async def create(
        db: AsyncSession, data: FacturaCreate, denominacion: Optional[str] = None, id_dependencia_usuario: Optional[int] = None
    ) -> FacturaReadWithDetails:
        tipo = (data.tipo or "FACTURA").strip().upper()
        if tipo not in TIPOS_FACTURA:
            raise BusinessLogicError(
                "El tipo de factura debe ser FACTURA o PREFACTURA."
            )
        data.tipo = tipo

        data_dict = data.model_dump(exclude_none=True)
        items_data = data_dict.pop("items", [])

        data.monto = _calcular_monto_items(items_data)

        # Validar que el contrato exista y admita ventas
        contrato = await validar_contrato_para_venta(db, data.id_contrato)

        factura = await factura_repo.create(db, data)

        secuencia = await siguiente_secuencia_factura(
            db, factura.id_contrato, tipo
        )
        factura.codigo_factura = generar_codigo_factura(
            denominacion or "", data.fecha.year, factura.id_contrato, secuencia, tipo
        )
        db.add(factura)
        await db.flush()

        id_dependencia = data.id_dependencia or id_dependencia_usuario

        if tipo == "PREFACTURA":
            # La pre-factura no toca stock: solo guarda sus items. El stock se
            # valida y se reserva recién al aprobarla como factura.
            if items_data:
                await item_factura_repo.create_items(
                    db, factura.id_factura, items_data
                )
        else:
            await crear_items_y_movimientos_venta(
                db, factura, contrato, items_data, id_dependencia, denominacion
            )

        await db.commit()
        await db.refresh(factura)

        factura_con_detalles = await factura_repo.get_by_id_with_details(
            db, factura.id_factura
        )
        return await map_factura_to_read(db, factura_con_detalles)

    @staticmethod
    async def aprobar(
        db: AsyncSession,
        id: int,
        denominacion: Optional[str] = None,
        id_dependencia_usuario: Optional[int] = None,
    ) -> FacturaReadWithDetails:
        """Aprobar una pre-factura y convertirla en factura.

        Valida stock, renumera la factura y sus items a la serie FT y crea los
        movimientos de venta pendientes con la dependencia del usuario que
        aprueba. La fila, sus items y sus pagos se conservan.
        """
        stmt_factura = select(Factura).where(Factura.id_factura == id)
        if db.get_bind().dialect.name != "sqlite":
            stmt_factura = stmt_factura.with_for_update()
        factura = (await db.exec(stmt_factura)).first()
        if not factura:
            return None
        if factura.estado == "ANULADA":
            raise BusinessLogicError("No se puede aprobar una pre-factura anulada.")
        if (factura.tipo or "FACTURA").upper() != "PREFACTURA":
            raise BusinessLogicError("La factura ya está aprobada.")

        contrato = await validar_contrato_para_venta(db, factura.id_contrato)

        items_db = await item_factura_repo.get_by_factura(db, id)
        items_data = [
            {
                "id_producto": it.id_producto,
                "cantidad": it.cantidad,
                "precio_venta": it.precio_venta,
                "id_moneda": it.id_moneda,
                "id_anexo": it.id_anexo,
                "id_item_anexo": it.id_item_anexo,
            }
            for it in items_db
        ]

        # Renumerar a la serie de facturas (FT) conservando la fila y los pagos
        secuencia = await siguiente_secuencia_factura(
            db, factura.id_contrato, "FACTURA"
        )
        factura.codigo_factura = generar_codigo_factura(
            denominacion or "",
            factura.fecha.year,
            factura.id_contrato,
            secuencia,
            "FACTURA",
        )
        factura.tipo = "FACTURA"
        db.add(factura)
        await db.flush()

        for it in items_db:
            producto = await db.get(Productos, it.id_producto)
            it.codigo = generar_codigo_item_factura(
                factura.id_contrato,
                secuencia,
                producto.codigo if producto else None,
                it.id_producto,
            )
            db.add(it)
        await db.flush()

        await crear_movimientos_venta_factura(
            db, factura, contrato, items_data, id_dependencia_usuario, denominacion
        )

        await db.commit()
        await db.refresh(factura)

        factura_con_detalles = await factura_repo.get_by_id_with_details(db, id)
        return await map_factura_to_read(db, factura_con_detalles)

    @staticmethod
    async def get(db: AsyncSession, id: int) -> FacturaReadWithDetails:
        factura = await factura_repo.get_by_id_with_details(db, id)
        if not factura:
            return None
        return await map_factura_to_read(db, factura)

    @staticmethod
    async def get_all(
        db: AsyncSession, skip: int = 0, limit: int = 100, tipo: str = "FACTURA"
    ) -> List[FacturaReadWithDetails]:
        facturas = await factura_repo.get_all_with_details(db, skip, limit, tipo)
        result = []
        for factura in facturas:
            result.append(await map_factura_to_read(db, factura))
        return result

    @staticmethod
    async def get_by_contrato(
        db: AsyncSession, id_contrato: int, tipo: str = "FACTURA"
    ) -> List[FacturaReadWithDetails]:
        facturas = await factura_repo.get_by_contrato(db, id_contrato, tipo)
        result = []
        for factura in facturas:
            result.append(await map_factura_to_read(db, factura))
        return result

    @staticmethod
    async def update(
        db: AsyncSession, id: int, data: FacturaUpdate
    ) -> FacturaReadWithDetails:
        data_dict = data.model_dump(exclude_none=True)
        stmt_factura = select(Factura).where(Factura.id_factura == id)
        if db.get_bind().dialect.name != "sqlite":
            stmt_factura = stmt_factura.with_for_update()
        factura = (await db.exec(stmt_factura)).first()
        if not factura:
            return None

        try:
            if "items" in data_dict:
                items_data = data_dict.pop("items") or []
                stmt_movs = select(Movimiento).where(Movimiento.id_factura == id)
                if db.get_bind().dialect.name != "sqlite":
                    stmt_movs = stmt_movs.with_for_update()
                movimientos = (await db.exec(stmt_movs)).all()
                if (factura.tipo or "FACTURA").upper() != "PREFACTURA":
                    if any(m.estado == "confirmado" for m in movimientos):
                        raise BusinessLogicError(
                            "No se pueden modificar las líneas: la factura ya tiene "
                            "movimientos confirmados. Anule la factura y emita otra."
                        )
                    for mov in movimientos:
                        if mov.estado == "pendiente":
                            mov.estado = "cancelado"
                            db.add(mov)

                existing_items = await item_factura_repo.get_by_factura(db, id)
                for old_item in existing_items:
                    await db.delete(old_item)
                await db.flush()

                if items_data:
                    await item_factura_repo.create_items(db, id, items_data)

                data_dict["monto"] = sum(
                    (
                        Decimal(str(item["cantidad"]))
                        * Decimal(str(item["precio_venta"]))
                        for item in items_data
                    ),
                    Decimal("0.00"),
                )

                if (
                    items_data
                    and (factura.tipo or "FACTURA").upper() != "PREFACTURA"
                ):
                    contrato = await validar_contrato_para_venta(
                        db, data_dict.get("id_contrato", factura.id_contrato)
                    )
                    await crear_movimientos_venta_factura(
                        db,
                        factura,
                        contrato,
                        items_data,
                        data_dict.get("id_dependencia")
                        or next(
                            (mov.id_dependencia for mov in movimientos if mov.id_dependencia),
                            None,
                        ),
                        None,
                    )

            # La dependencia pertenece a los movimientos, no a la cabecera Factura.
            data_dict.pop("id_dependencia", None)
            factura = await factura_repo.update(
                db, id, FacturaUpdate(**data_dict)
            )
            if not factura:
                return None
            factura_con_detalles = await factura_repo.get_by_id_with_details(db, id)
            return await map_factura_to_read(db, factura_con_detalles)
        except Exception:
            await db.rollback()
            raise

    @staticmethod
    async def delete(db: AsyncSession, id: int) -> bool:
        """Anular una factura (borrado lógico).

        Se mantiene la trazabilidad: la factura queda en estado ANULADA con
        sus items y pagos. Los efectos sobre stock/anexos/movimientos sí se
        revierten (igual que el borrado físico anterior) para que no queden
        vendidos productos de una factura eliminada.
        """
        stmt_factura = select(Factura).where(Factura.id_factura == id)
        if db.get_bind().dialect.name != "sqlite":
            stmt_factura = stmt_factura.with_for_update()
        factura = (await db.exec(stmt_factura)).first()
        if not factura:
            return False
        from src.models import ProductosEnLiquidacion

        # 2) Desvincular productos_en_liquidacion (columna nullable)
        stmt_liq = select(ProductosEnLiquidacion).where(
            ProductosEnLiquidacion.id_factura == id
        )
        for liq in (await db.exec(stmt_liq)).all():
            liq.id_factura = None
            db.add(liq)

        # 3) Cancelar movimientos asociados. Si alguno estaba confirmado, sus
        #    snapshots de `saldos` quedan inválidos: se reconstruyen abajo.
        stmt = select(Movimiento).where(Movimiento.id_factura == id)
        result = await db.exec(stmt)
        pares_saldo: set[tuple[int, int]] = set()
        for mov in result.all():
            if mov.estado == "confirmado":
                if mov.stock_aplicado:
                    tipo_mov = await db.get(TipoMovimiento, mov.id_tipo_movimiento)
                    mov.tipo_movimiento = tipo_mov
                    await StockService.aplicar_movimiento(db, mov, reverso=True)
                    mov.stock_aplicado = False
                pares_saldo.add((mov.id_producto, mov.id_dependencia))
            if mov.estado != "cancelado":
                mov.estado = "cancelado"
            mov.id_factura = None
            db.add(mov)
        for id_producto, id_dep in pares_saldo:
            await SaldoService.recalcular_cadena(db, id_producto, id_dep)

        # 4) Anular la factura: quedan items y pagos como historial.
        factura.estado = "ANULADA"
        db.add(factura)
        await db.commit()
        return True


async def map_venta_efectivo_to_read(
    db: AsyncSession, venta: VentaEfectivo
) -> VentaEfectivoReadWithDetails:
    from src.models import Dependencia

    dependencia = await db.get(Dependencia, venta.id_dependencia)

    items_db = await item_venta_efectivo_repo.get_by_venta(db, venta.id_venta_efectivo)
    items_read = (
        [
            ItemVentaEfectivoRead(
                id_item_venta_efectivo=item.id_item_venta_efectivo,
                id_venta_efectivo=item.id_venta_efectivo,
                id_producto=item.id_producto,
                cantidad=item.cantidad,
                precio_venta=item.precio_venta,
                precio_compra=item.precio_compra,
                id_moneda=item.id_moneda,
                codigo=item.codigo,
                id_anexo=item.id_anexo,
                id_item_anexo=item.id_item_anexo,
                producto=ProductoSimpleRead(
                    id_producto=item.producto.id_producto,
                    codigo=item.producto.codigo,
                    nombre=item.producto.nombre,
                    precio_venta=item.producto.precio_venta,
                ) if item.producto else None,
            )
            for item in items_db
        ]
        if items_db
        else []
    )

    return VentaEfectivoReadWithDetails(
        id_venta_efectivo=venta.id_venta_efectivo,
        slip=venta.slip,
        fecha=venta.fecha,
        id_dependencia=venta.id_dependencia,
        cajero=venta.cajero,
        monto=venta.monto,
        codigo=venta.codigo,
        dependencia=DependenciaSimpleRead(
            id_dependencia=dependencia.id_dependencia,
            nombre=dependencia.nombre,
        )
        if dependencia
        else None,
        items=items_read,
    )


def _calcular_monto_items(items_data: list) -> Decimal:
    """Monto total de una venta: Σ cantidad × precio de venta."""
    return sum(
        (
            Decimal(str(item["cantidad"])) * Decimal(str(item["precio_venta"]))
            for item in items_data
        ),
        Decimal("0.00"),
    )


class VentaEfectivoService:
    @staticmethod
    async def create(
        db: AsyncSession, data: VentaEfectivoCreate, denominacion: Optional[str] = None
    ) -> VentaEfectivoReadWithDetails:
        data_dict = data.model_dump(exclude_none=True)
        items_data = data_dict.pop("items", [])

        # El monto se calcula siempre desde los items (mismo criterio que FacturaService)
        data.monto = _calcular_monto_items(items_data)

        # Validar que la dependencia exista
        if data.id_dependencia:
            dep = await db.get(Dependencia, data.id_dependencia)
            if not dep:
                raise BusinessLogicError(f"La dependencia con ID {data.id_dependencia} no existe.")

        venta = await venta_efectivo_repo.create(db, data)

        anio = data.fecha.year

        # Secuencia global de la venta (orden por fecha, id)
        stmt_sec = text(
            "SELECT rn FROM ("
            "  SELECT id_venta_efectivo, "
            "         ROW_NUMBER() OVER ("
            "             ORDER BY fecha, id_venta_efectivo"
            "         ) AS rn"
            "  FROM venta_efectivo"
            ") t WHERE id_venta_efectivo = :id_venta"
        )
        result_sec = await db.exec(stmt_sec, params={"id_venta": venta.id_venta_efectivo})
        secuencia = result_sec.one()[0]

        venta.codigo = generar_codigo_venta_efectivo(
            denominacion or "", anio, secuencia
        )
        db.add(venta)
        await db.flush()

        stmt_tipo_mov = select(TipoMovimiento).where(TipoMovimiento.tipo == "venta")
        result_tipo = await db.exec(stmt_tipo_mov)
        tipo_mov = result_tipo.first()

        if items_data:
            from src.models.item_anexo import ItemAnexo
            for item in items_data:
                id_item_anexo = item.get("id_item_anexo")
                id_anexo = item.get("id_anexo")
                if id_item_anexo is not None:
                    item_anexo = await db.get(ItemAnexo, id_item_anexo)
                    if (
                        item_anexo is None
                        or item_anexo.id_producto != item["id_producto"]
                        or (id_anexo is not None and item_anexo.id_anexo != id_anexo)
                    ):
                        raise BusinessLogicError(
                            "El artículo de origen seleccionado no corresponde al producto y anexo."
                        )
                    item["id_anexo"] = item_anexo.id_anexo
                else:
                    item["id_anexo"] = id_anexo or 1

            if not tipo_mov:
                raise BusinessLogicError("No está configurado el tipo de movimiento venta.")

            await item_venta_efectivo_repo.create_items(
                db, venta.id_venta_efectivo, items_data
            )

            for item in items_data:
                producto = await db.get(Productos, item["id_producto"])
                if not producto:
                    raise BusinessLogicError(
                        f"El producto {item['id_producto']} no existe."
                    )

                db_movimiento = Movimiento(
                    id_tipo_movimiento=tipo_mov.id_tipo_movimiento,
                    tipo_movimiento=tipo_mov,
                    id_dependencia=venta.id_dependencia,
                    id_venta_efectivo=venta.id_venta_efectivo,
                    id_producto=item["id_producto"],
                    cantidad=item["cantidad"],
                    fecha=datetime.now(timezone.utc).replace(tzinfo=None),
                    precio_compra=producto.precio_compra,
                    moneda_compra=producto.moneda_compra,
                    precio_venta=item["precio_venta"],
                    moneda_venta=item["id_moneda"],
                    id_anexo=item["id_anexo"],
                    id_item_anexo=item.get("id_item_anexo"),
                    estado="pendiente",
                )
                db.add(db_movimiento)
                await db.flush()

                disponible = await StockService.validar_salida(db, db_movimiento)
                if disponible < Decimal(db_movimiento.cantidad):
                    raise BusinessLogicError(
                        f"Stock insuficiente para el producto {item['id_producto']} "
                        f"en la dependencia {venta.id_dependencia}, "
                        f"anexo {item['id_anexo']}. Disponible: {disponible}; "
                        f"solicitado: {db_movimiento.cantidad}."
                    )

                if db_movimiento.id_movimiento:
                    anio = datetime.now(timezone.utc).year
                    codigo = f"{denominacion}.{str(anio)[-2:]}.VE{venta.id_venta_efectivo}.{item['id_producto']}"
                    db_movimiento.codigo = codigo

        await db.commit()
        await db.refresh(venta)

        return await map_venta_efectivo_to_read(db, venta)

    @staticmethod
    async def get(db: AsyncSession, id: int) -> VentaEfectivoReadWithDetails:
        venta = await venta_efectivo_repo.get_by_id_with_details(db, id)
        if not venta:
            return None
        return await map_venta_efectivo_to_read(db, venta)

    @staticmethod
    async def get_all(
        db: AsyncSession, skip: int = 0, limit: int = 100
    ) -> List[VentaEfectivoReadWithDetails]:
        ventas = await venta_efectivo_repo.get_all_with_details(db, skip, limit)
        result = []
        for venta in ventas:
            result.append(await map_venta_efectivo_to_read(db, venta))
        return result

    @staticmethod
    async def update(
        db: AsyncSession,
        id: int,
        data: VentaEfectivoUpdate,
        denominacion: Optional[str] = None,
    ) -> VentaEfectivoReadWithDetails:
        data_dict = data.model_dump(exclude_none=True)
        items_data = data_dict.pop("items", None)

        statement = select(VentaEfectivo).where(
            VentaEfectivo.id_venta_efectivo == id
        )
        if db.get_bind().dialect.name != "sqlite":
            statement = statement.with_for_update()
        venta = (await db.exec(statement)).first()
        if not venta:
            return None

        try:
            if items_data is not None:
                stmt_movs = select(Movimiento).where(
                    Movimiento.id_venta_efectivo == id
                )
                if db.get_bind().dialect.name != "sqlite":
                    stmt_movs = stmt_movs.with_for_update()
                movs = (await db.exec(stmt_movs)).all()
                if any(m.estado == "confirmado" for m in movs):
                    raise BusinessLogicError(
                        "No se pueden modificar los productos: la venta tiene "
                        "movimientos confirmados. Anule la venta para rectificarla."
                    )

                for mov in movs:
                    if mov.estado == "pendiente":
                        mov.estado = "cancelado"
                        db.add(mov)

                dependencia_mov = data_dict.get("id_dependencia", venta.id_dependencia)
                from src.models.item_anexo import ItemAnexo

                for item in items_data or []:
                    id_item_anexo = item.get("id_item_anexo")
                    id_anexo = item.get("id_anexo")
                    if id_item_anexo is not None:
                        item_anexo = await db.get(ItemAnexo, id_item_anexo)
                        if (
                            item_anexo is None
                            or item_anexo.id_producto != item["id_producto"]
                            or (
                                id_anexo is not None
                                and item_anexo.id_anexo != id_anexo
                            )
                        ):
                            raise BusinessLogicError(
                                "El artículo de origen seleccionado no corresponde "
                                "al producto y anexo."
                            )
                        item["id_anexo"] = item_anexo.id_anexo
                    else:
                        item["id_anexo"] = id_anexo or 1

                existing_items = await item_venta_efectivo_repo.get_by_venta(db, id)
                for old_item in existing_items:
                    await db.delete(old_item)
                await db.flush()

                created_items = []
                if items_data:
                    created_items = await item_venta_efectivo_repo.create_items(
                        db, id, items_data
                    )

                data_dict["monto"] = _calcular_monto_items(items_data or [])

                if created_items:
                    stmt_tipo_mov = select(TipoMovimiento).where(
                        TipoMovimiento.tipo == "venta"
                    )
                    tipo_mov = (await db.exec(stmt_tipo_mov)).first()
                    if not tipo_mov:
                        raise BusinessLogicError(
                            "No está configurado el tipo de movimiento venta."
                        )

                    for db_item in created_items:
                        producto = await db.get(Productos, db_item.id_producto)
                        if not producto:
                            raise BusinessLogicError(
                                f"El producto {db_item.id_producto} no existe."
                            )
                        db_movimiento = Movimiento(
                            id_tipo_movimiento=tipo_mov.id_tipo_movimiento,
                            tipo_movimiento=tipo_mov,
                            id_dependencia=dependencia_mov,
                            id_venta_efectivo=id,
                            id_producto=db_item.id_producto,
                            cantidad=db_item.cantidad,
                            fecha=datetime.now(timezone.utc).replace(tzinfo=None),
                            precio_compra=producto.precio_compra,
                            moneda_compra=producto.moneda_compra,
                            precio_venta=db_item.precio_venta,
                            moneda_venta=db_item.id_moneda,
                            id_anexo=db_item.id_anexo,
                            id_item_anexo=db_item.id_item_anexo,
                            estado="pendiente",
                        )
                        db.add(db_movimiento)
                        await db.flush()

                        disponible = await StockService.validar_salida(
                            db, db_movimiento
                        )
                        if disponible < Decimal(db_movimiento.cantidad):
                            raise BusinessLogicError(
                                f"Stock insuficiente para el producto {db_item.id_producto} "
                                f"en la dependencia {dependencia_mov}, "
                                f"anexo {db_item.id_anexo}. Disponible: {disponible}; "
                                f"solicitado: {db_movimiento.cantidad}."
                            )

                        if db_movimiento.id_movimiento:
                            anio = datetime.now(timezone.utc).year
                            db_movimiento.codigo = (
                                f"{denominacion or ''}.{str(anio)[-2:]}"
                                f".VE{id}.{db_item.id_producto}"
                            )

            venta = await venta_efectivo_repo.update(
                db, id, VentaEfectivoUpdate(**data_dict)
            )
            if not venta:
                return None
            return await map_venta_efectivo_to_read(db, venta)
        except Exception:
            await db.rollback()
            raise

    @staticmethod
    async def delete(db: AsyncSession, id: int) -> bool:
        stmt_venta = select(VentaEfectivo).where(
            VentaEfectivo.id_venta_efectivo == id
        )
        if db.get_bind().dialect.name != "sqlite":
            stmt_venta = stmt_venta.with_for_update()
        venta = (await db.exec(stmt_venta)).first()
        if not venta:
            return False

        stmt_items = select(ItemVentaEfectivo).where(
            ItemVentaEfectivo.id_venta_efectivo == id
        )
        items_venta = (await db.exec(stmt_items)).all()

        stmt = select(Movimiento).where(Movimiento.id_venta_efectivo == id)
        if db.get_bind().dialect.name != "sqlite":
            stmt = stmt.with_for_update()
        movimientos = (await db.exec(stmt)).all()
        pares_saldo: set[tuple[int, int]] = set()
        for mov in movimientos:
            if mov.estado == "confirmado":
                if mov.stock_aplicado:
                    tipo_mov = await db.get(TipoMovimiento, mov.id_tipo_movimiento)
                    mov.tipo_movimiento = tipo_mov
                    await StockService.aplicar_movimiento(db, mov, reverso=True)
                    mov.stock_aplicado = False
                pares_saldo.add((mov.id_producto, mov.id_dependencia))
            if mov.estado != "cancelado":
                mov.estado = "cancelado"
            mov.id_venta_efectivo = None
            db.add(mov)

        for item in items_venta:
            await db.delete(item)

        for id_producto, id_dep in pares_saldo:
            await SaldoService.recalcular_cadena(db, id_producto, id_dep)

        await venta_efectivo_repo.remove(db, id=id)
        return True
