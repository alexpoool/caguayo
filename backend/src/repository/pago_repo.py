from typing import List, Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.pago import Pago, FacturaCobro, DistribucionPago


class PagoRepository:
    async def get(self, db: AsyncSession, id_pago: int, lock: bool = False) -> Optional[Pago]:
        stmt = select(Pago).where(Pago.id_pago == id_pago)
        if lock:
            stmt = stmt.with_for_update()
        return (await db.execute(stmt)).scalar_one_or_none()

    async def list(self, db: AsyncSession, id_cliente: Optional[int] = None) -> List[Pago]:
        stmt = select(Pago).order_by(Pago.fecha.desc(), Pago.id_pago.desc())
        if id_cliente is not None:
            stmt = stmt.where(Pago.id_cliente == id_cliente)
        return list((await db.execute(stmt)).scalars().all())

    async def get_factura_cobro(self, db: AsyncSession, id_factura_cobro: int, lock: bool = False):
        stmt = select(FacturaCobro).where(FacturaCobro.id_factura_cobro == id_factura_cobro)
        if lock:
            stmt = stmt.with_for_update()
        return (await db.execute(stmt)).scalar_one_or_none()

    async def total_distribuido(self, db: AsyncSession, id_pago: int):
        value = await db.scalar(select(func.coalesce(func.sum(DistribucionPago.monto_aplicado), 0)).where(DistribucionPago.id_pago == id_pago))
        return value or 0


pago_repo = PagoRepository()
