from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import func, text, or_
from typing import List, Optional, Any
from decimal import Decimal
from src.repository.base import CRUDBase
from src.utils.codigos_entidad import (
    generar_codigo_item_factura,
    generar_codigo_item_venta_efectivo,
)
from src.models.contrato import (
    Contrato,
    EstadoContrato,
    Suplemento,
    Factura,
    VentaEfectivo,
)
from src.models.cliente import Cliente
from src.utils.nombres import filtro_nombre_completo
from src.models.item_anexo import ItemAnexo
from src.models.item_factura import ItemFactura
from src.models.item_venta_efectivo import ItemVentaEfectivo
from src.models.producto import Productos
from src.dto.contratos_dto import (
    ContratoCreate,
    ContratoUpdate,
    SuplementoCreate,
    SuplementoUpdate,
    FacturaCreate,
    FacturaUpdate,
    VentaEfectivoCreate,
    VentaEfectivoUpdate,
    ItemFacturaCreate,
    ItemVentaEfectivoCreate,
)
from src.dto.convenios_dto import ItemAnexoCreate


def normalize_id(value: Any) -> Any:
    """Normaliza valores que pueden ser objetos anidados o diccionarios a sus IDs."""
    if value is None:
        return None
    if isinstance(value, dict):
        if "id" in value:
            return value["id"]
        for k, v in value.items():
            if k.endswith("_id"):
                return v
        return value
    if hasattr(value, "id"):
        return getattr(value, "id", value)
    return value


class ContratoRepository(CRUDBase[Contrato, ContratoCreate, ContratoUpdate]):
    async def get_all_with_details(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 10000,
        id_cliente: Optional[int] = None,
        search: Optional[str] = None,
    ) -> List[Contrato]:
        statement = (
            select(Contrato)
            .options(
                selectinload(Contrato.estado),
                selectinload(Contrato.tipo_contrato),
                selectinload(Contrato.moneda),
                selectinload(Contrato.cliente),
            )
        )

        # Los contratos anulados (borrado lógico con datos asociados) no se
        # muestran en el listado.
        estado_anulado = (
            await db.exec(
                select(EstadoContrato.id_estado_contrato).where(
                    EstadoContrato.nombre == "ANULADO"
                )
            )
        ).first()
        if estado_anulado is not None:
            statement = statement.where(Contrato.id_estado != estado_anulado)

        if id_cliente is not None:
            statement = statement.where(Contrato.id_cliente == id_cliente)

        # Búsqueda por texto: código y nombre del contrato, nombre y código del
        # cliente, y estado. Se hace en SQL y no en el cliente porque el
        # listado llega paginado (100 por página): filtrar sólo lo cargado no
        # encontraría un contrato que aún no se ha traído.
        if search and search.strip():
            patron = "%%%s%%" % search.strip()
            statement = (
                statement.join(
                    Cliente, Cliente.id_cliente == Contrato.id_cliente
                ).join(
                    EstadoContrato,
                    EstadoContrato.id_estado_contrato == Contrato.id_estado,
                ).where(
                    or_(
                        Contrato.codigo.ilike(patron),
                        Contrato.nombre.ilike(patron),
                        Cliente.codigo.ilike(patron),
                        Cliente.nombre.ilike(patron),
                        filtro_nombre_completo(search.strip()),
                        EstadoContrato.nombre.ilike(patron),
                    )
                )
            )

        statement = (
            statement.offset(skip).limit(limit).order_by(Contrato.id_contrato.desc())
        )
        results = await db.exec(statement)
        return results.all()

    async def count_all(
        self,
        db: AsyncSession,
        id_cliente: Optional[int] = None,
        search: Optional[str] = None,
    ) -> int:
        """Total con el mismo WHERE que get_all_with_details (header X-Total-Count)."""
        statement = select(func.count()).select_from(Contrato)
        estado_anulado = (
            await db.exec(
                select(EstadoContrato.id_estado_contrato).where(
                    EstadoContrato.nombre == "ANULADO"
                )
            )
        ).first()
        if estado_anulado is not None:
            statement = statement.where(Contrato.id_estado != estado_anulado)
        if id_cliente is not None:
            statement = statement.where(Contrato.id_cliente == id_cliente)
        if search and search.strip():
            patron = "%%%s%%" % search.strip()
            statement = (
                statement.join(
                    Cliente, Cliente.id_cliente == Contrato.id_cliente
                ).join(
                    EstadoContrato,
                    EstadoContrato.id_estado_contrato == Contrato.id_estado,
                ).where(
                    or_(
                        Contrato.codigo.ilike(patron),
                        Contrato.nombre.ilike(patron),
                        Cliente.codigo.ilike(patron),
                        Cliente.nombre.ilike(patron),
                        filtro_nombre_completo(search.strip()),
                        EstadoContrato.nombre.ilike(patron),
                    )
                )
            )
        result = await db.exec(statement)
        return result.one()

    async def get_by_id_with_details(
        self, db: AsyncSession, id_contrato: int
    ) -> Optional[Contrato]:
        return await db.get(Contrato, id_contrato)

    async def create(
        self,
        db: AsyncSession,
        contrato_data: ContratoCreate,
        codigo: Optional[str] = None,
    ) -> Contrato:
        contrato_dict = {
            "id_cliente": normalize_id(contrato_data.id_cliente),
            "nombre": contrato_data.nombre,
            "proforma": contrato_data.proforma,
            "id_estado": normalize_id(contrato_data.id_estado),
            "fecha": contrato_data.fecha,
            "vigencia": contrato_data.vigencia,
            "id_tipo_contrato": normalize_id(contrato_data.id_tipo_contrato),
            "id_moneda": normalize_id(contrato_data.id_moneda),
            "monto": contrato_data.monto or Decimal("0.00"),
            "documento_final": contrato_data.documento_final,
            "codigo": codigo,
        }

        contrato = Contrato(**contrato_dict)
        db.add(contrato)
        await db.commit()
        await db.refresh(contrato)
        return contrato

    async def update(
        self, db: AsyncSession, id_contrato: int, update_data: ContratoUpdate
    ) -> Optional[Contrato]:
        contrato = await db.get(Contrato, id_contrato)
        if not contrato:
            return None

        update_dict = update_data.model_dump(exclude_unset=True, mode="python")

        normalized_dict = {}
        for field, value in update_dict.items():
            normalized_dict[field] = normalize_id(value)

        for field, value in normalized_dict.items():
            setattr(contrato, field, value)

        await db.commit()
        await db.refresh(contrato)
        return contrato


class SuplementoRepository(CRUDBase[Suplemento, SuplementoCreate, SuplementoUpdate]):
    async def get_all(
        self, db: AsyncSession, load_options: Optional[List[Any]] = None
    ) -> List[Suplemento]:
        statement = select(Suplemento).order_by(Suplemento.id_suplemento.desc())
        results = await db.exec(statement)
        return list(results.all())

    async def get_all_by_contrato(
        self, db: AsyncSession, id_contrato: int
    ) -> List[Suplemento]:
        statement = (
            select(Suplemento)
            .where(Suplemento.id_contrato == id_contrato)
            .order_by(Suplemento.id_suplemento.desc())
        )
        results = await db.exec(statement)
        return results.all()

    async def get_by_id_with_details(
        self, db: AsyncSession, id_suplemento: int
    ) -> Optional[Suplemento]:
        return await db.get(Suplemento, id_suplemento)

    async def create(
        self,
        db: AsyncSession,
        suplemento_data: SuplementoCreate,
        codigo: Optional[str] = None,
    ) -> Suplemento:
        suplemento_dict = {
            "id_contrato": normalize_id(suplemento_data.id_contrato),
            "nombre": suplemento_data.nombre,
            "id_estado": getattr(suplemento_data, "id_estado", None) or 1,
            "fecha": suplemento_data.fecha,
            "fecha_vigencia": suplemento_data.fecha_vigencia,
            "monto": getattr(suplemento_data, "monto", None) or Decimal("0.00"),
            "documento": suplemento_data.documento,
            "codigo": codigo,
        }

        suplemento = Suplemento(**suplemento_dict)
        db.add(suplemento)
        await db.commit()
        await db.refresh(suplemento)
        return suplemento

    async def update(
        self, db: AsyncSession, id_suplemento: int, update_data: SuplementoUpdate
    ) -> Optional[Suplemento]:
        suplemento = await db.get(Suplemento, id_suplemento)
        if not suplemento:
            return None

        update_dict = update_data.model_dump(exclude_unset=True, mode="python")

        normalized_dict = {}
        for field, value in update_dict.items():
            normalized_dict[field] = normalize_id(value)

        for field, value in normalized_dict.items():
            setattr(suplemento, field, value)

        await db.commit()
        await db.refresh(suplemento)
        return suplemento


class FacturaRepository(CRUDBase[Factura, FacturaCreate, FacturaUpdate]):
    async def get_all_with_details(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        tipo: str = "FACTURA",
    ) -> List[Factura]:
        statement = (
            select(Factura)
            .options(
                selectinload(Factura.items_factura).selectinload(ItemFactura.producto)
            )
            .where(Factura.tipo == tipo)
            .offset(skip)
            .limit(limit)
            .order_by(Factura.id_factura.desc())
        )
        # Las facturas anuladas (borrado lógico) no se muestran en el listado.
        statement = statement.where(Factura.estado != "ANULADA")
        results = await db.exec(statement)
        return results.all()

    async def get_by_id_with_details(
        self, db: AsyncSession, id_factura: int
    ) -> Optional[Factura]:
        statement = (
            select(Factura)
            .options(
                selectinload(Factura.items_factura).selectinload(ItemFactura.producto)
            )
            .where(Factura.id_factura == id_factura)
        )
        results = await db.exec(statement)
        return results.first()

    async def get_by_contrato(
        self, db: AsyncSession, id_contrato: int, tipo: str = "FACTURA"
    ) -> List[Factura]:
        statement = (
            select(Factura)
            .options(
                selectinload(Factura.items_factura).selectinload(ItemFactura.producto)
            )
            .where(
                Factura.id_contrato == id_contrato,
                Factura.tipo == tipo,
            )
            .order_by(Factura.id_factura.desc())
        )
        results = await db.exec(statement)
        return results.all()

    async def create(self, db: AsyncSession, factura_data: FacturaCreate) -> Factura:
        from time import monotonic_ns
        factura_dict = {
            "id_contrato": normalize_id(factura_data.id_contrato),
            "codigo_factura": factura_data.codigo_factura or f"TMP_{monotonic_ns()}",
            "descripcion": factura_data.descripcion,
            "observaciones": factura_data.observaciones,
            "fecha": factura_data.fecha,
            "monto": factura_data.monto or Decimal("0.00"),
            "pago_actual": factura_data.pago_actual or Decimal("0.00"),
            "tipo": (factura_data.tipo or "FACTURA").strip().upper(),
        }

        factura = Factura(**factura_dict)
        db.add(factura)
        # Solo flush: el servicio dueño de la transacción decide el commit.
        # Así, si la validación de stock o los items fallan, no queda una
        # factura huérfana con código TMP_.
        await db.flush()
        await db.refresh(factura)
        return factura

    async def update(
        self, db: AsyncSession, id_factura: int, update_data: FacturaUpdate
    ) -> Optional[Factura]:
        factura = await db.get(Factura, id_factura)
        if not factura:
            return None

        update_dict = update_data.model_dump(exclude_unset=True, mode="python")

        normalized_dict = {}
        for field, value in update_dict.items():
            normalized_dict[field] = normalize_id(value)

        for field, value in normalized_dict.items():
            setattr(factura, field, value)

        await db.commit()
        await db.refresh(factura)
        return factura


class VentaEfectivoRepository(
    CRUDBase[VentaEfectivo, VentaEfectivoCreate, VentaEfectivoUpdate]
):
    async def get_all_with_details(
        self, db: AsyncSession, skip: int = 0, limit: int = 100
    ) -> List[VentaEfectivo]:
        statement = (
            select(VentaEfectivo)
            .options(selectinload(VentaEfectivo.items_venta_efectivo))
            .offset(skip)
            .limit(limit)
            .order_by(VentaEfectivo.id_venta_efectivo.desc())
        )
        results = await db.exec(statement)
        return results.all()

    async def get_by_id_with_details(
        self, db: AsyncSession, id_venta_efectivo: int
    ) -> Optional[VentaEfectivo]:
        statement = (
            select(VentaEfectivo)
            .options(selectinload(VentaEfectivo.items_venta_efectivo))
            .where(VentaEfectivo.id_venta_efectivo == id_venta_efectivo)
        )
        results = await db.exec(statement)
        return results.first()

    async def create(
        self,
        db: AsyncSession,
        venta_data: VentaEfectivoCreate,
        codigo: Optional[str] = None,
    ) -> VentaEfectivo:
        venta_dict = {
            "slip": venta_data.slip,
            "fecha": venta_data.fecha,
            "id_dependencia": normalize_id(venta_data.id_dependencia),
            "cajero": venta_data.cajero,
            "monto": venta_data.monto or Decimal("0.00"),
            "codigo": codigo,
        }

        venta = VentaEfectivo(**venta_dict)
        db.add(venta)
        # El servicio crea items y movimientos dentro de esta misma transacción.
        await db.flush()
        await db.refresh(venta)
        return venta

    async def update(
        self, db: AsyncSession, id_venta_efectivo: int, update_data: VentaEfectivoUpdate
    ) -> Optional[VentaEfectivo]:
        venta = await db.get(VentaEfectivo, id_venta_efectivo)
        if not venta:
            return None

        update_dict = update_data.model_dump(exclude_unset=True, mode="python")

        normalized_dict = {}
        for field, value in update_dict.items():
            normalized_dict[field] = normalize_id(value)

        for field, value in normalized_dict.items():
            setattr(venta, field, value)

        await db.commit()
        await db.refresh(venta)
        return venta


contrato_repo = ContratoRepository(Contrato)
suplemento_repo = SuplementoRepository(Suplemento)
factura_repo = FacturaRepository(Factura)
venta_efectivo_repo = VentaEfectivoRepository(VentaEfectivo)


class ItemAnexoRepository(CRUDBase[ItemAnexo, ItemAnexoCreate, dict]):
    async def get_by_anexo(self, db: AsyncSession, id_anexo: int) -> List[ItemAnexo]:
        statement = select(ItemAnexo).where(ItemAnexo.id_anexo == id_anexo)
        results = await db.exec(statement)
        return results.all()

    async def create_items(
        self, db: AsyncSession, id_anexo: int, items_data: List[ItemAnexoCreate]
    ) -> List[ItemAnexo]:
        created_items = []
        for item in items_data:
            producto = await db.get(Productos, item["id_producto"])
            if producto:
                item_dict = {
                    "id_anexo": id_anexo,
                    "id_producto": item["id_producto"],
                    "entrada": item["entrada"],
                    "precio_compra": producto.precio_compra,
                    "precio_venta": item["precio_venta"],
                    "id_moneda": item["id_moneda"],
                }
                db_item = ItemAnexo(**item_dict)
                db.add(db_item)
                created_items.append(db_item)
        await db.flush()
        return created_items


class ItemFacturaRepository(CRUDBase[ItemFactura, ItemFacturaCreate, dict]):
    async def get_by_factura(
        self, db: AsyncSession, id_factura: int
    ) -> List[ItemFactura]:
        statement = select(ItemFactura).where(ItemFactura.id_factura == id_factura)
        results = await db.exec(statement)
        return results.all()

    async def create_items(
        self,
        db: AsyncSession,
        id_factura: int,
        items_data: List[ItemFacturaCreate],
    ) -> List[ItemFactura]:
        created_items = []
        for item in items_data:
            producto = await db.get(Productos, item["id_producto"])
            if producto:
                item_dict = {
                    "id_factura": id_factura,
                    "id_producto": item["id_producto"],
                    "cantidad": item["cantidad"],
                    "precio_compra": producto.precio_compra,
                    "precio_venta": item["precio_venta"],
                    "id_moneda": item["id_moneda"],
                    "id_anexo": item.get("id_anexo"),
                    "id_item_anexo": item.get("id_item_anexo"),
                }
                db_item = ItemFactura(**item_dict)
                db.add(db_item)
                created_items.append(db_item)
        await db.flush()

        factura = await db.get(Factura, id_factura)
        if factura and created_items:
            # El secuencial del item sigue la serie de su factura (FT/PFT).
            # Se toma del código ya asignado al padre para no mezclar series.
            partes = (factura.codigo_factura or "").split(".")
            sec_factura = (
                int(partes[3]) if len(partes) >= 4 and partes[3].isdigit() else 1
            )

            for db_item in created_items:
                producto = await db.get(Productos, db_item.id_producto)
                db_item.codigo = generar_codigo_item_factura(
                    factura.id_contrato,
                    sec_factura,
                    producto.codigo if producto else None,
                    db_item.id_producto,
                )
                db.add(db_item)
            await db.flush()
        return created_items


class ItemVentaEfectivoRepository(
    CRUDBase[ItemVentaEfectivo, ItemVentaEfectivoCreate, dict]
):
    async def get_by_venta(
        self, db: AsyncSession, id_venta_efectivo: int
    ) -> List[ItemVentaEfectivo]:
        statement = (
            select(ItemVentaEfectivo)
            .where(ItemVentaEfectivo.id_venta_efectivo == id_venta_efectivo)
            .options(selectinload(ItemVentaEfectivo.producto))
        )
        results = await db.exec(statement)
        return results.all()

    async def create_items(
        self,
        db: AsyncSession,
        id_venta_efectivo: int,
        items_data: List[ItemVentaEfectivoCreate],
    ) -> List[ItemVentaEfectivo]:
        created_items = []
        for item in items_data:
            producto = await db.get(Productos, item["id_producto"])
            if producto:
                id_anexo = item.get("id_anexo")
                id_item_anexo = item.get("id_item_anexo")
                if id_anexo is None and id_item_anexo is not None:
                    item_anexo = await db.get(ItemAnexo, id_item_anexo)
                    if item_anexo:
                        id_anexo = item_anexo.id_anexo

                item_dict = {
                    "id_venta_efectivo": id_venta_efectivo,
                    "id_producto": item["id_producto"],
                    "cantidad": item["cantidad"],
                    "precio_compra": producto.precio_compra,
                    "precio_venta": item["precio_venta"],
                    "id_moneda": item["id_moneda"],
                    "id_anexo": id_anexo,
                    "id_item_anexo": id_item_anexo,
                }
                db_item = ItemVentaEfectivo(**item_dict)
                db.add(db_item)
                created_items.append(db_item)
        await db.flush()

        venta = await db.get(VentaEfectivo, id_venta_efectivo)
        if venta and created_items:
            stmt_sec = text(
                "SELECT rn FROM ("
                "  SELECT id_venta_efectivo, "
                "         ROW_NUMBER() OVER ("
                "             ORDER BY fecha, id_venta_efectivo"
                "         ) AS rn"
                "  FROM venta_efectivo"
                ") t WHERE id_venta_efectivo = :id_venta"
            )
            result_sec = await db.exec(
                stmt_sec, params={"id_venta": id_venta_efectivo}
            )
            sec_venta = result_sec.one()[0]

            for db_item in created_items:
                producto = await db.get(Productos, db_item.id_producto)
                db_item.codigo = generar_codigo_item_venta_efectivo(
                    sec_venta,
                    producto.codigo if producto else None,
                    db_item.id_producto,
                )
                db.add(db_item)
            await db.flush()
        return created_items


item_anexo_repo = ItemAnexoRepository(ItemAnexo)
item_factura_repo = ItemFacturaRepository(ItemFactura)
item_venta_efectivo_repo = ItemVentaEfectivoRepository(ItemVentaEfectivo)
