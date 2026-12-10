"""Adaptador de lectura PostgreSQL para una sesión autenticada de Caguayo.

No se registra ninguna ruta pública. El token y el tenant esperado se obtienen
del contexto autenticado del servidor, no del prompt ni de los argumentos.
"""
from contextlib import aclosing, asynccontextmanager
from datetime import date, datetime, timezone

from sqlalchemy import func, text
from sqlmodel import select

from src.agent.application.tool_catalog import argument_model, is_aggregate, tool_spec
from src.agent.domain.tools import (
    AggregateArguments, ClientCountArguments, ContractSearchArguments, ContractTotalArguments,
    DateRangeArguments, DocumentSearchArguments, ExpirySearchArguments, RecordArguments, SearchArguments,
    StockArguments, TextSearchArguments, ToolDenied, ToolName, ToolSpec, ToolUnavailable,
    decimal_text,
)


class ErpToolSource:
    def __init__(self, *, token: str, tenant_id: str, user_id: int) -> None:
        # Contexto de confianza, proporcionado por el futuro adaptador HTTP.
        self._token = token
        self._tenant = tenant_id
        self._user_id = user_id

    @asynccontextmanager
    async def _authorized_transaction(self):
        # Imports diferidos: el catálogo aislado no exige configurar el ERP.
        from src.database.connection import get_current_db, get_session
        from src.models import Funcionalidad, GrupoFuncionalidad, Sesion, Usuario
        from src.services.auth_service import decode_token

        payload = decode_token(self._token) if self._token else None
        if (
            not payload or payload.get("exp") is None
            or payload.get("base_datos") != self._tenant
            or payload.get("sub") != str(self._user_id)
            or not self._tenant or type(self._user_id) is not int or self._user_id <= 0
            or get_current_db() != self._tenant
        ):
            raise ToolDenied("Consulta no autorizada.")
        async with aclosing(get_session()) as sessions:
            async for db in sessions:
                # El ERP puede habilitar SQL_ECHO en desarrollo; no permitir
                # consultas de sesión que puedan imprimir el token.
                if db.bind is None or db.bind.dialect.name != "postgresql" or db.bind.echo:
                    raise ToolUnavailable("Se requiere PostgreSQL sin SQL_ECHO.")
                async with db.begin():
                    await db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
                    await db.execute(text("SET LOCAL statement_timeout = '3000ms'"))
                    actual = (await db.execute(text("SELECT current_database()"))).scalar_one()
                    if actual != self._tenant:
                        raise ToolDenied("Consulta no autorizada.")
                    now = datetime.now(timezone.utc).replace(tzinfo=None)
                    stmt = (
                        select(Funcionalidad.nombre)
                        .select_from(Sesion)
                        .join(Usuario, Usuario.id_usuario == Sesion.id_usuario)
                        .join(GrupoFuncionalidad, GrupoFuncionalidad.id_grupo == Usuario.id_grupo)
                        .join(Funcionalidad, Funcionalidad.id_funcionalidad == GrupoFuncionalidad.id_funcionalidad)
                        .where(
                            Sesion.token == self._token,
                            Sesion.id_usuario == self._user_id,
                            Sesion.base_datos == self._tenant,
                            Sesion.fecha_expiracion > now,
                        )
                    )
                    permissions = frozenset((await db.exec(stmt)).all())
                    # Sin sesión válida o sin permisos: no hay herramientas.
                    yield db, permissions
                    return
        raise ToolUnavailable("No hay una sesión de lectura disponible.")

    async def permissions(self) -> frozenset[str]:
        async with self._authorized_transaction() as (_, permissions):
            return permissions

    async def read_authorized(self, tool: ToolSpec, record_id: int) -> dict | None:
        # La especificación no puede ampliar permisos ni elegir tablas.
        canonical = tool_spec(tool.name)
        if (canonical != tool or argument_model(tool.name) is not RecordArguments
                or type(record_id) is not int or not 0 < record_id <= 2_147_483_647):
            raise ToolDenied("Consulta no autorizada.")
        async with self._authorized_transaction() as (db, permissions):
            if not canonical.allowed_by(permissions):
                raise ToolDenied("Consulta no autorizada.")
            return await self._read(db, canonical.name, record_id)

    async def search_authorized(
        self, tool: ToolSpec, arguments: SearchArguments,
    ) -> list[tuple[int, dict]]:
        canonical = tool_spec(tool.name)
        model = argument_model(tool.name)
        if (canonical != tool or model is RecordArguments or is_aggregate(tool.name)
                or type(arguments) is not model):
            raise ToolDenied("Consulta no autorizada.")
        # Revalidar incluso si un llamador interno usó model_construct/model_copy.
        arguments = model.model_validate(arguments.model_dump())
        async with self._authorized_transaction() as (db, permissions):
            if not canonical.allowed_by(permissions):
                raise ToolDenied("Consulta no autorizada.")
            if canonical.name == ToolName.BUSCAR_DOCUMENTOS:
                from src.agent.infrastructure.document_store import search_documents
                return await search_documents(db, self._user_id, arguments)
            return await self._search(db, canonical.name, arguments)

    async def aggregate_authorized(
        self, tool: ToolSpec, arguments: AggregateArguments,
    ) -> dict | None:
        canonical = tool_spec(tool.name)
        model = argument_model(tool.name)
        if canonical != tool or not is_aggregate(tool.name) or type(arguments) is not model:
            raise ToolDenied("Consulta no autorizada.")
        arguments = model.model_validate(arguments.model_dump())
        async with self._authorized_transaction() as (db, permissions):
            if not canonical.allowed_by(permissions):
                raise ToolDenied("Consulta no autorizada.")
            return await self._aggregate(db, canonical.name, arguments)

    @staticmethod
    def _projection(tool: ToolName):
        from src.models import Cliente, Contrato, EstadoContrato, Moneda, Productos

        # Columnas mínimas, idénticas para consulta puntual y búsqueda.
        if tool in (ToolName.CLIENTE, ToolName.BUSCAR_CLIENTES):
            pk, nombre, codigo = Cliente.id_cliente, Cliente.nombre, Cliente.codigo
            stmt = select(
                pk, codigo, nombre, Cliente.tipo_persona, Cliente.tipo_relacion,
                Cliente.estado, Cliente.valido,
            ).where(Cliente.tipo_relacion.in_(["CLIENTE", "AMBAS"]))
            keys = ("codigo", "nombre", "tipo_persona", "tipo_relacion", "estado", "valido")
        elif tool in (ToolName.CONTRATO, ToolName.BUSCAR_CONTRATOS, ToolName.CONTRATOS_POR_VENCER):
            pk, nombre, codigo = Contrato.id_contrato, Contrato.nombre, Contrato.codigo
            stmt = (
                select(pk, codigo, nombre, Contrato.id_cliente,
                       EstadoContrato.nombre, Contrato.fecha, Contrato.vigencia,
                       Contrato.monto, Moneda.denominacion)
                .join(EstadoContrato, EstadoContrato.id_estado_contrato == Contrato.id_estado)
                .join(Moneda, Moneda.id_moneda == Contrato.id_moneda)
            )
            keys = ("codigo", "nombre", "id_cliente", "estado", "fecha", "vigencia", "monto", "moneda")
        elif tool in (ToolName.PRODUCTO, ToolName.BUSCAR_PRODUCTOS):
            pk, nombre, codigo = Productos.id_producto, Productos.nombre, Productos.codigo
            stmt = (
                select(pk, codigo, nombre, Productos.id_subcategoria,
                       Productos.precio_venta, Moneda.denominacion)
                .join(Moneda, Moneda.id_moneda == Productos.moneda_venta)
            )
            keys = ("codigo", "nombre", "id_subcategoria", "precio_venta", "moneda")
        else:
            raise ToolDenied("Consulta no autorizada.")
        return stmt, pk, nombre, codigo, keys

    @staticmethod
    def _facts(keys, row) -> dict:
        facts = dict(zip(keys, row[1:], strict=True))
        if "monto" in facts:
            facts["fecha"] = facts["fecha"].isoformat()
            facts["vigencia"] = facts["vigencia"].isoformat()
            facts["monto"] = str(facts["monto"])
        if "precio_venta" in facts:
            facts["precio_venta"] = str(facts["precio_venta"])
        return facts

    @classmethod
    async def _read(cls, db, tool: ToolName, record_id: int) -> dict | None:
        stmt, pk, _, _, keys = cls._projection(tool)
        row = (await db.exec(stmt.where(pk == record_id))).one_or_none()
        return None if row is None else cls._facts(keys, row)

    @staticmethod
    def _text_filter(nombre, codigo, query: str, field: str):
        # Parámetros ligados; %, _ y el carácter de escape se tratan literalmente.
        if field == "codigo":
            return func.lower(codigo) == query.lower()
        return func.lower(nombre).contains(query.lower(), autoescape=True)

    @classmethod
    async def _search(cls, db, tool: ToolName, args: SearchArguments) -> list[tuple[int, dict]]:
        from src.models import Contrato

        stmt, pk, nombre, codigo, keys = cls._projection(tool)
        if isinstance(args, ExpirySearchArguments):
            stmt = stmt.where(
                Contrato.vigencia >= date.fromisoformat(args.desde),
                Contrato.vigencia <= date.fromisoformat(args.hasta),
            ).order_by(Contrato.vigencia, pk)
        else:
            if isinstance(args, ContractSearchArguments) and args.id_cliente is not None:
                stmt = stmt.where(Contrato.id_cliente == args.id_cliente)
            if args.query is not None:
                stmt = stmt.where(cls._text_filter(nombre, codigo, args.query, args.field))
            stmt = stmt.order_by(pk)
        rows = (await db.exec(stmt.limit(args.limit + 1))).all()
        return [(row[0], cls._facts(keys, row)) for row in rows]

    @staticmethod
    async def _aggregate(db, tool: ToolName, args: AggregateArguments) -> dict | None:
        from src.models import Cliente, Contrato, EstadoContrato, Moneda, Productos

        if tool == ToolName.CONTAR_CLIENTES:
            stmt = select(func.count(Cliente.id_cliente)).where(
                Cliente.tipo_relacion.in_(["CLIENTE", "AMBAS"]),
            )
            if args.estado != "TODOS":
                stmt = stmt.where(func.upper(Cliente.estado) == args.estado)
            return {"cantidad": (await db.exec(stmt)).one()}
        if tool == ToolName.CONTAR_VENCIMIENTOS:
            stmt = select(func.count(Contrato.id_contrato)).where(
                Contrato.vigencia >= date.fromisoformat(args.desde),
                Contrato.vigencia <= date.fromisoformat(args.hasta),
            )
            return {"cantidad": (await db.exec(stmt)).one()}
        if tool == ToolName.TOTAL_CONTRATOS:
            # Identidad de moneda, no texto ambiguo ni suma entre monedas.
            moneda = (await db.exec(select(Moneda.denominacion).where(
                Moneda.id_moneda == args.id_moneda,
            ))).one_or_none()
            if moneda is None:
                return None
            fecha = date.fromisoformat(args.en_fecha)
            stmt = (
                select(func.count(Contrato.id_contrato), func.coalesce(func.sum(Contrato.monto), 0))
                .join(EstadoContrato, EstadoContrato.id_estado_contrato == Contrato.id_estado)
                .where(
                    Contrato.id_moneda == args.id_moneda,
                    func.lower(EstadoContrato.nombre) == args.estado.lower(),
                    Contrato.fecha <= fecha, Contrato.vigencia >= fecha,
                )
            )
            cantidad, monto = (await db.exec(stmt)).one()
            return {"cantidad": cantidad, "id_moneda": args.id_moneda,
                    "moneda": moneda, "monto_total": decimal_text(monto)}
        if tool == ToolName.STOCK_PRODUCTO:
            from src.services.existencia_service import ExistenciaService

            producto = (await db.exec(select(Productos.id_producto).where(
                Productos.id_producto == args.id_producto,
            ))).one_or_none()
            if producto is None:
                return None
            stock = await ExistenciaService.calcular_stock_producto(db, producto)
            return {"id_producto": producto, "stock_fisico": decimal_text(stock)}
        raise ToolDenied("Consulta no autorizada.")
