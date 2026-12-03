from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy import String, and_, cast, func, or_
from sqlalchemy.orm import selectinload
from typing import List, Optional
from decimal import Decimal
from src.models.cliente import Cliente
from src.models.cliente_natural import ClienteNatural
from src.models.cliente_tcp import ClienteTCP
from src.models.servicio import (
    Servicio,
    ProyectoServicio,
    Etapa,
    TareaEtapa,
    PersonaEtapa,
    FacturaServicio,
    PagoFacturaServicio,
    PersonaLiquidacion,
    ItemFacturaServicio,
    Oferta,
    ItemOferta,
)
from src.dto.servicio_dto import (
    ServicioCreate,
    ServicioUpdate,
    ProyectoServicioCreate,
    ProyectoServicioUpdate,
    EtapaCreate,
    EtapaUpdate,
    TareaEtapaCreate,
    TareaEtapaUpdate,
    PersonaEtapaCreate,
    PersonaEtapaUpdate,
    FacturaServicioCreate,
    FacturaServicioUpdate,
    PagoFacturaServicioCreate,
    PersonaLiquidacionCreate,
    PersonaLiquidacionUpdate,
    ItemFacturaServicioCreate,
    OfertaCreate,
    OfertaUpdate,
    ItemOfertaCreate,
)
from src.repository.base import CRUDBase
from src.utils.codigos_entidad import siguiente_secuencia_liquidacion


# ==========================================
# SERVICIOS
# ==========================================
servicio_repo = CRUDBase[Servicio, ServicioCreate, ServicioUpdate](Servicio)


# ==========================================
# PROYECTO DE SERVICIO
# ==========================================
def _cliente_ids_por_nombre(search: str):
    """Busca por el nombre visible de clientes jurídicos, naturales y TCP."""
    pattern = f"%{search}%"
    return (
        select(Cliente.id_cliente)
        .outerjoin(ClienteNatural, ClienteNatural.id_cliente == Cliente.id_cliente)
        .outerjoin(ClienteTCP, ClienteTCP.id_cliente == Cliente.id_cliente)
        .where(
            or_(
                and_(
                    ClienteNatural.id_cliente.is_(None),
                    ClienteTCP.id_cliente.is_(None),
                    Cliente.nombre.ilike(pattern),
                ),
                func.concat_ws(
                    " ",
                    ClienteNatural.nombre,
                    ClienteNatural.primer_apellido,
                    ClienteNatural.segundo_apellido,
                ).ilike(pattern),
                func.concat_ws(
                    " ",
                    ClienteTCP.nombre,
                    ClienteTCP.primer_apellido,
                    ClienteTCP.segundo_apellido,
                ).ilike(pattern),
            )
        )
    )


class ProyectoServicioRepository(
    CRUDBase[ProyectoServicio, ProyectoServicioCreate, ProyectoServicioUpdate]
):
    async def get_all_with_details(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        estado: Optional[str] = None,
        search: Optional[str] = None,
        no_confirmadas: bool = False,
        aprobado: Optional[bool] = None,
    ) -> List[ProyectoServicio]:
        # La búsqueda del listado se limita al nombre visible del cliente.
        statement = select(ProyectoServicio)
        if estado:
            statement = statement.where(ProyectoServicio.estado == estado)
        if no_confirmadas:
            statement = statement.where(ProyectoServicio.estado.in_(['PENDIENTE', 'EN NEGOCIACION']))
        if aprobado is not None:
            statement = statement.where(ProyectoServicio.aprobado == aprobado)
        if search:
            statement = statement.where(
                ProyectoServicio.id_cliente.in_(_cliente_ids_por_nombre(search))
            )
        statement = (
            statement.offset(skip)
            .limit(limit)
            .order_by(ProyectoServicio.id_proyecto_servicio.desc())
        )
        results = await db.exec(statement)
        return results.all()

    async def count_all(
        self, db: AsyncSession, estado: Optional[str] = None, search: Optional[str] = None,
        no_confirmadas: bool = False,
        aprobado: Optional[bool] = None,
    ) -> int:
        """Total de proyectos_servicio, con el mismo WHERE que get_all_with_details.
        Sin filtros: total de la tabla completa."""
        statement = select(func.count()).select_from(ProyectoServicio)
        if estado:
            statement = statement.where(ProyectoServicio.estado == estado)
        if no_confirmadas:
            statement = statement.where(ProyectoServicio.estado.in_(['PENDIENTE', 'EN NEGOCIACION']))
        if aprobado is not None:
            statement = statement.where(ProyectoServicio.aprobado == aprobado)
        if search:
            statement = statement.where(
                ProyectoServicio.id_cliente.in_(_cliente_ids_por_nombre(search))
            )
        result = await db.exec(statement)
        return result.one()

    async def get_by_cliente(
        self, db: AsyncSession, id_cliente: int
    ) -> List[ProyectoServicio]:
        statement = (
            select(ProyectoServicio)
            .where(ProyectoServicio.id_cliente == id_cliente)
            .order_by(ProyectoServicio.id_proyecto_servicio.desc())
        )
        results = await db.exec(statement)
        return results.all()

    async def get_by_contrato(
        self, db: AsyncSession, id_contrato: int
    ) -> List[ProyectoServicio]:
        statement = (
            select(ProyectoServicio)
            .where(ProyectoServicio.id_contrato == id_contrato)
            .order_by(ProyectoServicio.id_proyecto_servicio.desc())
        )
        results = await db.exec(statement)
        return results.all()

    async def count_etapas(self, db: AsyncSession, id_proyecto: int) -> int:
        """Cuenta las etapas de una proyecto."""
        stmt = select(func.count()).select_from(Etapa).where(
            Etapa.id_proyecto_servicio == id_proyecto
        )
        result = await db.exec(stmt)
        return result.one() or 0


proyecto_servicio_repo = ProyectoServicioRepository(ProyectoServicio)


# ==========================================
# ETAPAS
# ==========================================
class EtapaRepository(CRUDBase[Etapa, EtapaCreate, EtapaUpdate]):
    async def get(self, db: AsyncSession, id: int) -> Optional[Etapa]:
        statement = (
            select(Etapa)
            .options(selectinload(Etapa.proyecto))
            .where(Etapa.id_etapa == id)
        )
        result = await db.exec(statement)
        return result.first()

    async def get_by_proyecto(
        self, db: AsyncSession, id_proyecto: int, skip: int = 0,
        limit: int = 10000, search: Optional[str] = None,
    ) -> List[Etapa]:
        statement = select(Etapa).where(Etapa.id_proyecto_servicio == id_proyecto)
        if search:
            pattern = f"%{search}%"
            statement = statement.where(or_(Etapa.nombre_etapa.ilike(pattern), Etapa.descripcion.ilike(pattern), cast(Etapa.numero_etapa, String).ilike(pattern)))
        statement = statement.order_by(Etapa.numero_etapa).offset(skip).limit(limit)
        results = await db.exec(statement)
        return results.all()

    async def count_by_proyecto(self, db: AsyncSession, id_proyecto: int, search: Optional[str] = None) -> int:
        statement = select(func.count()).select_from(Etapa).where(Etapa.id_proyecto_servicio == id_proyecto)
        if search:
            pattern = f"%{search}%"
            statement = statement.where(or_(Etapa.nombre_etapa.ilike(pattern), Etapa.descripcion.ilike(pattern), cast(Etapa.numero_etapa, String).ilike(pattern)))
        result = await db.exec(statement)
        return result.one()


etapa_repo = EtapaRepository(Etapa)


# ==========================================
# TAREAS ETAPA
# ==========================================
class TareaEtapaRepository(CRUDBase[TareaEtapa, TareaEtapaCreate, TareaEtapaUpdate]):
    async def get_by_etapa(self, db: AsyncSession, id_etapa: int) -> List[TareaEtapa]:
        statement = (
            select(TareaEtapa)
            .where(TareaEtapa.id_etapa == id_etapa)
            .order_by(TareaEtapa.id_tarea_etapa)
        )
        results = await db.exec(statement)
        return results.all()


tarea_etapa_repo = TareaEtapaRepository(TareaEtapa)


# ==========================================
# PERSONA ETAPA
# ==========================================
class PersonaEtapaRepository(
    CRUDBase[PersonaEtapa, PersonaEtapaCreate, PersonaEtapaUpdate]
):
    async def get_by_etapa(self, db: AsyncSession, id_etapa: int) -> List[PersonaEtapa]:
        statement = select(PersonaEtapa).where(PersonaEtapa.id_etapa == id_etapa)
        results = await db.exec(statement)
        return results.all()


persona_etapa_repo = PersonaEtapaRepository(PersonaEtapa)


# ==========================================
# FACTURA SERVICIO
# ==========================================
class FacturaServicioRepository(
    CRUDBase[FacturaServicio, FacturaServicioCreate, FacturaServicioUpdate]
):
    async def get_all_with_details(
        self, db: AsyncSession, skip: int = 0, limit: int = 100
    ) -> List[FacturaServicio]:
        statement = (
            select(FacturaServicio)
            .offset(skip)
            .limit(limit)
            .order_by(FacturaServicio.id_factura_servicio.desc())
        )
        # Las facturas anuladas por pagos (borrado lógico) no se listan.
        statement = statement.where(FacturaServicio.estado != "CANCELADA")
        results = await db.exec(statement)
        return results.all()

    async def count(self, db: AsyncSession) -> int:
        """Total con el mismo WHERE que get_all_with_details (X-Total-Count)."""
        statement = (
            select(func.count())
            .select_from(FacturaServicio)
            .where(FacturaServicio.estado != "CANCELADA")
        )
        result = await db.exec(statement)
        return result.one()

    async def get_by_etapa(
        self, db: AsyncSession, id_etapa: int
    ) -> List[FacturaServicio]:
        statement = (
            select(FacturaServicio)
            .where(FacturaServicio.id_etapa == id_etapa)
            .order_by(FacturaServicio.id_factura_servicio.desc())
        )
        results = await db.exec(statement)
        return results.all()

    async def get_last_by_year(
        self, db: AsyncSession, year: int
    ) -> Optional[FacturaServicio]:
        statement = (
            select(FacturaServicio)
            .where(FacturaServicio.codigo_factura.like(f"%.{year}.%"))
            .order_by(FacturaServicio.codigo_factura.desc())
            .limit(1)
        )
        results = await db.exec(statement)
        return results.one_or_none()

    async def get_by_codigo(
        self, db: AsyncSession, codigo: str
    ) -> Optional[FacturaServicio]:
        statement = select(FacturaServicio).where(
            FacturaServicio.codigo_factura == codigo
        )
        results = await db.exec(statement)
        return results.one_or_none()

    async def get_with_pagos(
        self, db: AsyncSession, id_factura: int
    ) -> Optional[FacturaServicio]:
        statement = (
            select(FacturaServicio)
            .options(selectinload(FacturaServicio.pagos))
            .where(FacturaServicio.id_factura_servicio == id_factura)
        )
        results = await db.exec(statement)
        return results.one_or_none()

    async def get_by_etapa_with_pagos(
        self, db: AsyncSession, id_etapa: int
    ) -> Optional[FacturaServicio]:
        statement = (
            select(FacturaServicio)
            .options(selectinload(FacturaServicio.pagos))
            .where(FacturaServicio.id_etapa == id_etapa)
            .where(FacturaServicio.estado == "APROBADA")
            .order_by(FacturaServicio.id_factura_servicio.desc())
            .limit(1)
        )
        results = await db.exec(statement)
        return results.one_or_none()

    async def actualizar_pagado(
        self, db: AsyncSession, id_factura: int, monto: Decimal
    ) -> Optional[FacturaServicio]:
        factura = await self.get(db, id_factura)
        if factura:
            factura.pagado = (factura.pagado or Decimal("0")) + monto
            await db.commit()
            await db.refresh(factura)
        return factura

    async def get_total_importe_by_etapa(
        self, db: AsyncSession, id_etapa: int, exclude_id: Optional[int] = None
    ) -> Decimal:
        """Suma de importes de todas las facturas aprobadas de una etapa, opcionalmente excluyendo una."""
        stmt = select(
            func.coalesce(func.sum(FacturaServicio.importe), Decimal("0"))
        ).where(
            FacturaServicio.id_etapa == id_etapa,
            FacturaServicio.estado != "CANCELADA",
        )
        if exclude_id is not None:
            stmt = stmt.where(FacturaServicio.id_factura_servicio != exclude_id)
        result = await db.exec(stmt)
        return result.one() or Decimal("0")


factura_servicio_repo = FacturaServicioRepository(FacturaServicio)


# ==========================================
# PAGO FACTURA SERVICIO
# ==========================================
class PagoFacturaServicioRepository(
    CRUDBase[PagoFacturaServicio, PagoFacturaServicioCreate, PagoFacturaServicio]
):
    async def get_by_factura(
        self, db: AsyncSession, id_factura: int
    ) -> List[PagoFacturaServicio]:
        statement = (
            select(PagoFacturaServicio)
            .where(PagoFacturaServicio.id_factura_servicio == id_factura)
            .order_by(PagoFacturaServicio.fecha.desc())
        )
        results = await db.exec(statement)
        return results.all()

    async def get_by_etapa(
        self, db: AsyncSession, id_etapa: int
    ) -> List[PagoFacturaServicio]:
        statement = (
            select(PagoFacturaServicio)
            .join(
                FacturaServicio,
                FacturaServicio.id_factura_servicio
                == PagoFacturaServicio.id_factura_servicio,
            )
            .where(FacturaServicio.id_etapa == id_etapa)
            .options(selectinload(PagoFacturaServicio.factura))
            .order_by(PagoFacturaServicio.fecha.desc())
        )
        results = await db.exec(statement)
        return results.all()


pago_factura_servicio_repo = PagoFacturaServicioRepository(PagoFacturaServicio)


# ==========================================
# PERSONA LIQUIDACION
# ==========================================
class PersonaLiquidacionRepository(
    CRUDBase[PersonaLiquidacion, PersonaLiquidacionCreate, PersonaLiquidacionUpdate]
):
    async def siguiente_secuencia(self, db: AsyncSession, anio: int) -> int:
        """Siguiente número visible del año, continuando la serie del legacy."""
        return await siguiente_secuencia_liquidacion(
            db, "persona_liquidacion", "numero", anio
        )

    async def get_all_with_details(
        self, db: AsyncSession, skip: int = 0, limit: int = 100
    ) -> List[PersonaLiquidacion]:
        statement = (
            select(PersonaLiquidacion)
            .offset(skip)
            .limit(limit)
            .order_by(PersonaLiquidacion.id_liquidacion.desc())
        )
        results = await db.exec(statement)
        return results.all()

    async def get_by_persona(
        self, db: AsyncSession, id_persona: int
    ) -> List[PersonaLiquidacion]:
        statement = (
            select(PersonaLiquidacion)
            .where(PersonaLiquidacion.id_persona == id_persona)
            .order_by(PersonaLiquidacion.id_liquidacion.desc())
        )
        results = await db.exec(statement)
        return results.all()

    async def get_last_by_year(
        self, db: AsyncSession, year: int
    ) -> Optional[PersonaLiquidacion]:
        statement = (
            select(PersonaLiquidacion)
            .where(PersonaLiquidacion.numero.like(f"%.{year}.%"))
            .order_by(PersonaLiquidacion.numero.desc())
            .limit(1)
        )
        results = await db.exec(statement)
        return results.one_or_none()

    async def get_by_etapa_persona(
        self, db: AsyncSession, id_etapa: int, id_persona: int
    ) -> List[PersonaLiquidacion]:
        statement = (
            select(PersonaLiquidacion)
            .where(
                PersonaLiquidacion.id_etapa == id_etapa,
                PersonaLiquidacion.id_persona == id_persona,
            )
            .order_by(PersonaLiquidacion.id_liquidacion.desc())
        )
        results = await db.exec(statement)
        return results.all()

    async def get_total_liquidado_by_persona_etapa(
        self,
        db: AsyncSession,
        id_etapa: int,
        id_persona: int,
        id_moneda: Optional[int] = None,
    ) -> Decimal:
        from sqlalchemy import func

        # `importe` es bruto; el saldo pendiente se reduce por el neto realmente pagado.
        statement = select(
            func.coalesce(func.sum(PersonaLiquidacion.neto_pagar), Decimal("0"))
        ).where(
            PersonaLiquidacion.id_etapa == id_etapa,
            PersonaLiquidacion.id_persona == id_persona,
            PersonaLiquidacion.confirmado,
        )
        # Un artista puede cobrar la misma etapa en CUC y en CUP: sin la moneda
        # se sumarían las dos y el por cobrar saldría descuadrado.
        if id_moneda is not None:
            statement = statement.where(PersonaLiquidacion.id_moneda == id_moneda)
        result = await db.exec(statement)
        return result.one() or Decimal("0")


persona_liquidacion_repo = PersonaLiquidacionRepository(PersonaLiquidacion)


# ==========================================
# ITEM FACTURA SERVICIO
# ==========================================
class ItemFacturaServicioRepository(
    CRUDBase[ItemFacturaServicio, ItemFacturaServicioCreate, ItemFacturaServicio]
):
    async def get_by_factura(
        self, db: AsyncSession, id_factura: int
    ) -> List[ItemFacturaServicio]:
        statement = (
            select(ItemFacturaServicio)
            .where(ItemFacturaServicio.id_factura_servicio == id_factura)
            .order_by(ItemFacturaServicio.id_item_factura_servicio)
        )
        results = await db.exec(statement)
        return results.all()

    async def get_by_tarea(
        self, db: AsyncSession, id_tarea_etapa: int
    ) -> Optional[ItemFacturaServicio]:
        statement = select(ItemFacturaServicio).where(
            ItemFacturaServicio.id_tarea_etapa == id_tarea_etapa
        )
        results = await db.exec(statement)
        return results.one_or_none()

    async def count_other_references_by_tarea(
        self, db: AsyncSession, id_tarea_etapa: int, exclude_factura_id: int
    ) -> int:
        """Cuenta cuántas facturas (distintas de exclude_factura_id) referencian una tarea."""
        stmt = select(func.count()).select_from(ItemFacturaServicio).where(
            ItemFacturaServicio.id_tarea_etapa == id_tarea_etapa,
            ItemFacturaServicio.id_factura_servicio != exclude_factura_id,
        )
        result = await db.exec(stmt)
        return result.one() or 0

    async def delete_by_factura(self, db: AsyncSession, id_factura: int) -> bool:
        statement = select(ItemFacturaServicio).where(
            ItemFacturaServicio.id_factura_servicio == id_factura
        )
        results = await db.exec(statement)
        items = results.all()
        for item in items:
            await db.delete(item)
        await db.commit()
        return True


item_factura_servicio_repo = ItemFacturaServicioRepository(ItemFacturaServicio)


# ==========================================
# OFERTA SERVICIO
# ==========================================
class OfertaRepository(
    CRUDBase[Oferta, OfertaCreate, OfertaUpdate]
):
    async def get_all_with_details(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        estado: Optional[str] = None,
    ) -> List[Oferta]:
        statement = select(Oferta)
        if estado:
            statement = statement.where(Oferta.estado == estado)
        statement = (
            statement.offset(skip)
            .limit(limit)
            .order_by(Oferta.id_oferta.desc())
        )
        results = await db.exec(statement)
        return results.all()

    async def count_all(self, db: AsyncSession, estado: Optional[str] = None) -> int:
        """Total con el mismo WHERE que get_all_with_details (header X-Total-Count)."""
        statement = select(func.count()).select_from(Oferta)
        if estado:
            statement = statement.where(Oferta.estado == estado)
        result = await db.exec(statement)
        return result.one()

    async def get_by_etapa(self, db: AsyncSession, id_etapa: int) -> List[Oferta]:
        statement = (
            select(Oferta)
            .where(Oferta.id_etapa == id_etapa)
            .order_by(Oferta.id_oferta.desc())
        )
        results = await db.exec(statement)
        return results.all()

    async def get_total_importe_by_etapa(
        self, db: AsyncSession, id_etapa: int, exclude_id: Optional[int] = None
    ) -> Decimal:
        """Suma de importes de todas las ofertas de una etapa, opcionalmente excluyendo una."""
        stmt = select(
            func.coalesce(func.sum(Oferta.importe), Decimal("0"))
        ).where(
            Oferta.id_etapa == id_etapa,
            Oferta.estado != "RECHAZADA",
        )
        if exclude_id is not None:
            stmt = stmt.where(Oferta.id_oferta != exclude_id)
        result = await db.exec(stmt)
        return result.one() or Decimal("0")

    async def get_by_codigo(self, db: AsyncSession, codigo: str) -> Optional[Oferta]:
        statement = select(Oferta).where(Oferta.codigo_oferta == codigo)
        results = await db.exec(statement)
        return results.one_or_none()


oferta_repo = OfertaRepository(Oferta)


class ItemOfertaRepository(CRUDBase[ItemOferta, ItemOfertaCreate, ItemOferta]):
    async def get_by_oferta(self, db: AsyncSession, id_oferta: int) -> List[ItemOferta]:
        statement = (
            select(ItemOferta)
            .where(ItemOferta.id_oferta == id_oferta)
            .order_by(ItemOferta.id_item_oferta)
        )
        results = await db.exec(statement)
        return results.all()

    async def delete_by_oferta(self, db: AsyncSession, id_oferta: int) -> bool:
        statement = select(ItemOferta).where(ItemOferta.id_oferta == id_oferta)
        results = await db.exec(statement)
        items = results.all()
        for item in items:
            await db.delete(item)
        await db.commit()
        return True


item_oferta_repo = ItemOfertaRepository(ItemOferta)
