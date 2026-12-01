"""Adaptador de lectura PostgreSQL para una sesión autenticada de Caguayo.

No se registra ninguna ruta pública. El token y el tenant esperado se obtienen
del contexto autenticado del servidor, no del prompt ni de los argumentos.
"""
from contextlib import aclosing, asynccontextmanager
from datetime import datetime, timezone

from sqlalchemy import text
from sqlmodel import select

from src.agent.application.tool_catalog import tool_spec
from src.agent.domain.tools import ToolDenied, ToolName, ToolSpec, ToolUnavailable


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
        if canonical != tool or type(record_id) is not int or not 0 < record_id <= 2_147_483_647:
            raise ToolDenied("Consulta no autorizada.")
        async with self._authorized_transaction() as (db, permissions):
            if canonical.permission not in permissions:
                raise ToolDenied("Consulta no autorizada.")
            return await self._read(db, canonical.name, record_id)

    @staticmethod
    async def _read(db, tool: ToolName, record_id: int) -> dict | None:
        from src.models import Cliente, Contrato, EstadoContrato, Moneda, Productos

        # Proyecciones explícitas: no recuperar cuentas bancarias, CI, NIT,
        # teléfonos, credenciales, texto contractual ni archivos.
        if tool == ToolName.CLIENTE:
            stmt = select(
                Cliente.codigo, Cliente.nombre, Cliente.tipo_persona,
                Cliente.tipo_relacion, Cliente.estado, Cliente.valido,
            ).where(
                Cliente.id_cliente == record_id,
                Cliente.tipo_relacion.in_(["CLIENTE", "AMBAS"]),
            )
            keys = ("codigo", "nombre", "tipo_persona", "tipo_relacion", "estado", "valido")
        elif tool == ToolName.CONTRATO:
            stmt = (
                select(Contrato.codigo, Contrato.nombre, Contrato.id_cliente,
                       EstadoContrato.nombre, Contrato.fecha, Contrato.vigencia,
                       Contrato.monto, Moneda.denominacion)
                .join(EstadoContrato, EstadoContrato.id_estado_contrato == Contrato.id_estado)
                .join(Moneda, Moneda.id_moneda == Contrato.id_moneda)
                .where(Contrato.id_contrato == record_id)
            )
            keys = ("codigo", "nombre", "id_cliente", "estado", "fecha", "vigencia", "monto", "moneda")
        elif tool == ToolName.PRODUCTO:
            stmt = (
                select(Productos.codigo, Productos.nombre, Productos.id_subcategoria,
                       Productos.precio_venta, Moneda.denominacion)
                .join(Moneda, Moneda.id_moneda == Productos.moneda_venta)
                .where(Productos.id_producto == record_id)
            )
            keys = ("codigo", "nombre", "id_subcategoria", "precio_venta", "moneda")
        else:
            raise ToolDenied("Consulta no autorizada.")
        row = (await db.exec(stmt)).one_or_none()
        if row is None:
            return None
        facts = dict(zip(keys, row, strict=True))
        if tool == ToolName.CONTRATO:
            facts["fecha"] = facts["fecha"].isoformat()
            facts["vigencia"] = facts["vigencia"].isoformat()
            facts["monto"] = str(facts["monto"])
        if tool == ToolName.PRODUCTO:
            facts["precio_venta"] = str(facts["precio_venta"])
        return facts
