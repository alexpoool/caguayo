"""Motor transaccional del inventario unificado.

La cantidad disponible vive exclusivamente en `stock`. Cada saldo se
identifica por producto, dependencia física y origen (anexo/item comercial).
Este servicio nunca hace commit: el caso de uso propietario controla la
transacción junto con el movimiento que la origina.
"""
from decimal import Decimal

from sqlalchemy import select, text
from sqlmodel.ext.asyncio.session import AsyncSession

from src.models import Movimiento, Stock


class StockService:
    """Aplica y consulta existencias respetando el origen y la dependencia."""

    @staticmethod
    def _origen(movimiento: Movimiento) -> tuple[int, int | None]:
        # El anexo interno de la empresa es el origen predeterminado.
        return movimiento.id_anexo or 1, movimiento.id_item_anexo

    @staticmethod
    async def obtener_cantidad(
        db: AsyncSession,
        *,
        id_producto: int,
        id_dependencia: int,
        id_anexo: int,
        id_item_anexo: int | None = None,
        bloquear: bool = False,
    ) -> Decimal:
        stmt = select(Stock).where(
            Stock.id_producto == id_producto,
            Stock.id_dependencia == id_dependencia,
            Stock.id_anexo == id_anexo,
            Stock.id_item_anexo == id_item_anexo,
        )
        if bloquear and db.get_bind().dialect.name != "sqlite":
            stmt = stmt.with_for_update()
        row = (await db.exec(stmt)).first()
        return Decimal(row.cantidad if row else 0)

    @staticmethod
    async def validar_salida(
        db: AsyncSession, movimiento: Movimiento
    ) -> Decimal:
        """Devuelve la cantidad disponible neta de otras salidas pendientes."""
        id_anexo, id_item_anexo = StockService._origen(movimiento)
        fisico = await StockService.obtener_cantidad(
            db,
            id_producto=movimiento.id_producto,
            id_dependencia=movimiento.id_dependencia,
            id_anexo=id_anexo,
            id_item_anexo=id_item_anexo,
        )
        pendiente_stmt = (
            select(Stock)  # La consulta agregada se ejecuta abajo con SQL.
        )
        del pendiente_stmt
        params = {
            "producto": movimiento.id_producto,
            "dependencia": movimiento.id_dependencia,
            "anexo": id_anexo,
            "item": id_item_anexo,
            "movimiento": movimiento.id_movimiento,
        }
        comprometido = await db.exec(
            text(
                """
                SELECT COALESCE(SUM(m.cantidad), 0)
                FROM movimiento m
                JOIN tipo_movimiento tm
                  ON tm.id_tipo_movimiento = m.id_tipo_movimiento
                WHERE m.id_producto = :producto
                  AND m.id_dependencia = :dependencia
                  AND COALESCE(m.id_anexo, 1) = :anexo
                  AND m.id_item_anexo IS NOT DISTINCT FROM :item
                  AND m.estado = 'pendiente'
                  AND tm.factor < 0
                  AND m.id_movimiento != :movimiento
                """
            ),
            params=params,
        )
        return fisico - Decimal(comprometido.scalar() or 0)

    @staticmethod
    async def aplicar_movimiento(
        db: AsyncSession, movimiento: Movimiento, *, reverso: bool = False
    ) -> Decimal:
        """Aplica el delta del movimiento a stock sin confirmar la transacción.

        Bloquea la clave lógica en PostgreSQL incluso cuando todavía no existe
        una fila, evitando que dos primeras entradas creen saldos duplicados.
        """
        id_anexo, id_item_anexo = StockService._origen(movimiento)
        factor = Decimal(movimiento.tipo_movimiento.factor)
        delta = Decimal(movimiento.cantidad) * factor
        if reverso:
            delta = -delta

        if db.get_bind().dialect.name == "postgresql":
            clave = (
                f"{movimiento.id_producto}:{movimiento.id_dependencia}:"
                f"{id_anexo}:{id_item_anexo if id_item_anexo is not None else 'null'}"
            )
            await db.execute(
                text("SELECT pg_advisory_xact_lock(hashtextextended(:clave, 0))"),
                {"clave": clave},
            )

        stmt = select(Stock).where(
            Stock.id_producto == movimiento.id_producto,
            Stock.id_dependencia == movimiento.id_dependencia,
            Stock.id_anexo == id_anexo,
            Stock.id_item_anexo == id_item_anexo,
        )
        if db.get_bind().dialect.name != "sqlite":
            stmt = stmt.with_for_update()
        row = (await db.exec(stmt)).first()

        actual = Decimal(row.cantidad if row else 0)
        nuevo = actual + delta
        if nuevo < 0:
            raise ValueError(
                f"Stock insuficiente para producto {movimiento.id_producto}, "
                f"dependencia {movimiento.id_dependencia}, origen {id_anexo}. "
                f"Disponible: {actual}; solicitado: {abs(delta)}"
            )

        if row is None:
            if delta == 0:
                return Decimal("0.00")
            row = Stock(
                id_producto=movimiento.id_producto,
                id_dependencia=movimiento.id_dependencia,
                id_anexo=id_anexo,
                id_item_anexo=id_item_anexo,
                cantidad=nuevo,
            )
            db.add(row)
        else:
            row.cantidad = nuevo
            db.add(row)

        await db.flush()
        return nuevo
