"""Servicio de consultas de existencia respaldadas por el stock unificado."""
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.models import ItemAnexo, Stock
from src.repository.existencia_repo import existencia_repo


class ExistenciaService:
    """Compatibilidad de la API de existencias sobre la tabla única stock."""

    @staticmethod
    async def get_existencias_por_anexo(
        db: AsyncSession, id_anexo: int
    ) -> List[Dict[str, Any]]:
        return await existencia_repo.get_existencias_consignacion(db, id_anexo)

    @staticmethod
    async def get_existencias_por_dependencia(
        db: AsyncSession, id_dependencia: int
    ) -> List[Dict[str, Any]]:
        return await existencia_repo.get_existencias_movimientos(db, id_dependencia)

    @staticmethod
    async def get_existencias_hibridas(
        db: AsyncSession,
        id_dependencia: Optional[int] = None,
        id_anexo: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        return await existencia_repo.get_existencia_hibrida(
            db, id_dependencia, id_anexo
        )

    @staticmethod
    async def get_existencia_producto(
        db: AsyncSession,
        id_producto: int,
        id_dependencia: Optional[int] = None,
        id_anexo: Optional[int] = None,
    ) -> Dict[str, Any]:
        return await existencia_repo.get_existencia_producto(
            db, id_producto, id_dependencia, id_anexo
        )

    @staticmethod
    async def validar_disponibilidad(
        db: AsyncSession,
        id_producto: int,
        cantidad: Decimal,
        id_dependencia: Optional[int] = None,
        id_anexo: Optional[int] = None,
        id_venta_efectivo: Optional[int] = None,
    ) -> Dict[str, Any]:
        return await existencia_repo.validar_disponibilidad(
            db,
            id_producto,
            cantidad,
            id_dependencia,
            id_anexo,
            id_venta_efectivo=id_venta_efectivo,
        )

    @staticmethod
    async def validar_multiple(
        db: AsyncSession,
        productos: List[Dict[str, Any]],
        id_dependencia: Optional[int] = None,
        id_anexo: Optional[int] = None,
        id_venta_efectivo: Optional[int] = None,
    ) -> Dict[str, Any]:
        errores = []
        for producto in productos:
            resultado = await existencia_repo.validar_disponibilidad(
                db,
                producto["id_producto"],
                producto["cantidad"],
                id_dependencia,
                id_anexo,
                id_venta_efectivo=id_venta_efectivo,
            )
            if not resultado["disponible"]:
                errores.append(
                    {
                        "id_producto": producto["id_producto"],
                        "cantidad_solicitada": producto["cantidad"],
                        "stock": resultado["stock"],
                        "mensaje": resultado["mensaje"],
                    }
                )
        return {
            "valido": not errores,
            "errores": errores,
            "mensaje": "Todos los productos disponibles"
            if not errores
            else f"{len(errores)} producto(s) sin stock suficiente",
        }

    @staticmethod
    async def get_resumen_existencias(
        db: AsyncSession, id_dependencia: Optional[int] = None
    ) -> Dict[str, Any]:
        existencias = await existencia_repo.get_existencias_movimientos(
            db, id_dependencia
        )
        total = sum((item["stock"] for item in existencias), Decimal("0.00"))
        return {
            "total_konsignacion": Decimal("0.00"),
            "total_movimientos": total,
            "total_hibrido": total,
            "productos_konsignacion": 0,
            "productos_movimientos": len(existencias),
            "productos_hibridos": len(existencias),
        }

    @staticmethod
    async def calcular_stock_producto(
        db: AsyncSession, id_producto: int
    ) -> Decimal:
        result = await db.exec(
            select(func.coalesce(func.sum(Stock.cantidad), 0)).where(
                Stock.id_producto == id_producto
            )
        )
        return Decimal(result.one() or 0)

    @staticmethod
    async def recalcular_existencia(
        db: AsyncSession, id_producto: int
    ) -> Decimal:
        return await ExistenciaService.calcular_stock_producto(db, id_producto)

    @staticmethod
    async def obtener_item_anexo_para_venta(
        db: AsyncSession, id_producto: int, cantidad: Decimal
    ) -> Optional[Dict[str, Any]]:
        """Solo devuelve un origen comercial si existe una única opción inequívoca."""
        statement = (
            select(Stock, ItemAnexo)
            .join(
                ItemAnexo,
                (ItemAnexo.id_item_anexo == Stock.id_item_anexo)
                & (ItemAnexo.id_producto == Stock.id_producto)
                & (ItemAnexo.id_anexo == Stock.id_anexo),
            )
            .where(
                Stock.id_producto == id_producto,
                Stock.cantidad >= Decimal(str(cantidad)),
                Stock.id_item_anexo.is_not(None),
            )
        )
        rows = (await db.exec(statement)).all()
        if len(rows) != 1:
            return None
        stock, item = rows[0]
        return {
            "id_item_anexo": item.id_item_anexo,
            "id_anexo": stock.id_anexo,
            "id_producto": stock.id_producto,
            "disponible": stock.cantidad,
        }

    @staticmethod
    async def registrar_venta_en_anexo(
        db: AsyncSession, id_producto: int, cantidad: Decimal, commit: bool = True
    ) -> List[Dict[str, Any]]:
        raise ValueError(
            "La asignación automática/FIFO está deshabilitada. "
            "La venta debe indicar id_dependencia, id_anexo e id_item_anexo "
            "y registrarse mediante un movimiento."
        )

    @staticmethod
    async def ajustar_existencia_item_anexo(
        db: AsyncSession,
        id_anexo: int,
        id_producto: int,
        cantidad: Decimal,
        signo: int,
        commit: bool = True,
    ) -> Optional[Dict[str, Any]]:
        raise ValueError(
            "No se modifica el saldo en item_anexo. Registre un movimiento "
            "AJUSTE_AGREGAR o AJUSTE_QUITAR con su origen exacto."
        )

    @staticmethod
    async def get_disponible_por_anexo(
        db: AsyncSession, id_producto: int, id_anexo: int
    ) -> Decimal:
        result = await db.exec(
            select(func.coalesce(func.sum(Stock.cantidad), 0)).where(
                Stock.id_producto == id_producto,
                Stock.id_anexo == id_anexo,
            )
        )
        return Decimal(result.one() or 0)


existencia_service = ExistenciaService()
