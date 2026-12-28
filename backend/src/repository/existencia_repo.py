"""Consultas de existencias sobre la fuente única `stock`."""
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import text
from sqlmodel.ext.asyncio.session import AsyncSession


class ExistenciaRepository:
    """Consultas compatibles con los endpoints antiguos, respaldadas por stock."""

    async def get_existencias_consignacion(
        self, db: AsyncSession, id_anexo: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        sql = """
            SELECT s.id_producto, s.id_anexo, a.nombre_anexo,
                   SUM(s.cantidad) AS cantidad_entrada,
                   0::numeric AS vendido, SUM(s.cantidad) AS stock
            FROM stock s
            JOIN anexo a ON a.id_anexo = s.id_anexo
            WHERE s.cantidad > 0
              AND (:id_anexo IS NULL OR s.id_anexo = :id_anexo)
            GROUP BY s.id_producto, s.id_anexo, a.nombre_anexo
            ORDER BY s.id_producto, s.id_anexo
        """
        result = await db.exec(text(sql), params={"id_anexo": id_anexo})
        return [
            {
                "id_producto": row.id_producto,
                "id_anexo": row.id_anexo,
                "nombre_anexo": row.nombre_anexo,
                "cantidad_entrada": Decimal(row.cantidad_entrada or 0),
                "vendido": Decimal("0.00"),
                "stock": Decimal(row.stock or 0),
                "tipo": "STOCK",
            }
            for row in result.mappings().all()
        ]

    async def get_existencias_movimientos(
        self, db: AsyncSession, id_dependencia: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        sql = """
            SELECT id_producto, id_dependencia,
                   SUM(cantidad) AS cantidad_entrada,
                   0::numeric AS cantidad_salida,
                   SUM(cantidad) AS stock
            FROM stock
            WHERE cantidad > 0
              AND (:id_dependencia IS NULL OR id_dependencia = :id_dependencia)
            GROUP BY id_producto, id_dependencia
            ORDER BY id_producto, id_dependencia
        """
        result = await db.exec(text(sql), params={"id_dependencia": id_dependencia})
        return [
            {
                "id_producto": row.id_producto,
                "id_dependencia": row.id_dependencia,
                "cantidad_entrada": Decimal(row.cantidad_entrada or 0),
                "cantidad_salida": Decimal("0.00"),
                "stock": Decimal(row.stock or 0),
                "tipo": "STOCK",
            }
            for row in result.mappings().all()
        ]

    async def get_existencia_hibrida(
        self,
        db: AsyncSession,
        id_dependencia: Optional[int] = None,
        id_anexo: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        sql = """
            SELECT p.id_producto, p.nombre AS nombre_producto, p.codigo,
                   SUM(s.cantidad) AS stock
            FROM stock s
            JOIN productos p ON p.id_producto = s.id_producto
            WHERE s.cantidad > 0
              AND (:id_dependencia IS NULL OR s.id_dependencia = :id_dependencia)
              AND (:id_anexo IS NULL OR s.id_anexo = :id_anexo)
            GROUP BY p.id_producto, p.nombre, p.codigo
            HAVING SUM(s.cantidad) > 0
            ORDER BY p.nombre
        """
        result = await db.exec(
            text(sql),
            params={"id_dependencia": id_dependencia, "id_anexo": id_anexo},
        )
        return [
            {
                "id_producto": row.id_producto,
                "nombre_producto": row.nombre_producto,
                "codigo": row.codigo,
                "cantidad_entrada": Decimal(row.stock or 0),
                "cantidad_salida": Decimal("0.00"),
                "stock": Decimal(row.stock or 0),
                "tipo": "STOCK",
            }
            for row in result.mappings().all()
        ]

    async def get_existencia_producto(
        self,
        db: AsyncSession,
        id_producto: int,
        id_dependencia: Optional[int] = None,
        id_anexo: Optional[int] = None,
    ) -> Dict[str, Any]:
        sql = """
            SELECT COALESCE(SUM(cantidad), 0) AS stock
            FROM stock
            WHERE id_producto = :id_producto
              AND (:id_dependencia IS NULL OR id_dependencia = :id_dependencia)
              AND (:id_anexo IS NULL OR id_anexo = :id_anexo)
        """
        result = await db.exec(
            text(sql),
            params={
                "id_producto": id_producto,
                "id_dependencia": id_dependencia,
                "id_anexo": id_anexo,
            },
        )
        stock = Decimal(result.scalar() or 0)
        return {
            "id_producto": id_producto,
            "stock_konsignacion": Decimal("0.00"),
            "stock_movimientos": stock,
            "stock_total": stock,
            "usa_konsignacion": False,
        }

    async def validar_disponibilidad(
        self,
        db: AsyncSession,
        id_producto: int,
        cantidad: Decimal,
        id_dependencia: Optional[int] = None,
        id_anexo: Optional[int] = None,
        movimiento_id: Optional[int] = None,
        id_venta_efectivo: Optional[int] = None,
    ) -> Dict[str, Any]:
        existencia = await self.get_existencia_producto(
            db, id_producto, id_dependencia, id_anexo
        )
        comprometido_sql = """
            SELECT COALESCE(SUM(m.cantidad), 0)
            FROM movimiento m
            JOIN tipo_movimiento tm
              ON tm.id_tipo_movimiento = m.id_tipo_movimiento
            WHERE m.id_producto = :id_producto
              AND m.estado = 'pendiente'
              AND tm.factor < 0
              AND (:id_dependencia IS NULL OR m.id_dependencia = :id_dependencia)
              AND (:id_anexo IS NULL OR COALESCE(m.id_anexo, 1) = :id_anexo)
              AND (:movimiento_id IS NULL OR m.id_movimiento != :movimiento_id)
              AND (:id_venta_efectivo IS NULL
                   OR m.id_venta_efectivo IS DISTINCT FROM :id_venta_efectivo)
        """
        result = await db.exec(
            text(comprometido_sql),
            params={
                "id_producto": id_producto,
                "id_dependencia": id_dependencia,
                "id_anexo": id_anexo,
                "movimiento_id": movimiento_id,
                "id_venta_efectivo": id_venta_efectivo,
            },
        )
        comprometido = Decimal(result.scalar() or 0)
        stock = existencia["stock_total"]
        disponible = stock - comprometido
        solicitado = Decimal(str(cantidad))
        return {
            "id_producto": id_producto,
            "cantidad_solicitada": solicitado,
            "stock": stock,
            "stock_comprometido": comprometido,
            "disponible": disponible >= solicitado,
            "mensaje": "Disponibilidad OK"
            if disponible >= solicitado
            else (
                f"Insuficiente. Disponible: {disponible} "
                f"(físico: {stock}, comprometido: {comprometido})"
            ),
        }


existencia_repo = ExistenciaRepository()
