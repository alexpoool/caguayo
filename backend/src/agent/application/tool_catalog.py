"""Catálogo cerrado de herramientas. No ejecuta código o SQL generado por el LLM."""
from datetime import datetime, timezone
from hashlib import sha256

from pydantic import ValidationError

from src.agent.domain.tools import (
    AggregateEvidence, AuthorizedToolSource, ClientCountArguments, ClientFacts,
    ContractFacts, ContractSearchArguments, ContractTotalArguments, ContractTotalFacts,
    CountFacts, DateRangeArguments, StockArguments, StockFacts,
    DocumentFacts, DocumentSearchArguments,
    Evidence, ExpirySearchArguments, ProductFacts, RecordArguments, TextSearchArguments,
    ToolDenied, ToolError, ToolInvalid, ToolName, ToolResult, ToolSpec, ToolUnavailable,
)

_SPECS = {
    ToolName.CLIENTE: ToolSpec(
        name=ToolName.CLIENTE, permission="clientes", table="clientes",
        description="Consulta datos básicos de un cliente por identificador entero.",
    ),
    ToolName.CONTRATO: ToolSpec(
        name=ToolName.CONTRATO, permission="contratos", table="contrato",
        description="Consulta estado, fechas y monto de un contrato por identificador.",
    ),
    ToolName.PRODUCTO: ToolSpec(
        name=ToolName.PRODUCTO, permission="productos", table="productos",
        description="Consulta datos de catálogo y precio de venta de un producto por identificador. No informa existencias.",
    ),
    ToolName.BUSCAR_CLIENTES: ToolSpec(
        name=ToolName.BUSCAR_CLIENTES, permission="clientes", table="clientes",
        description="Busca clientes por nombre parcial o código exacto, sin distinguir mayúsculas.",
    ),
    ToolName.BUSCAR_CONTRATOS: ToolSpec(
        name=ToolName.BUSCAR_CONTRATOS, permission="contratos", table="contrato",
        description="Busca contratos por nombre parcial, código exacto o ID de cliente.",
    ),
    ToolName.BUSCAR_PRODUCTOS: ToolSpec(
        name=ToolName.BUSCAR_PRODUCTOS, permission="productos", table="productos",
        description="Busca productos por nombre parcial o código exacto. No informa existencias.",
    ),
    ToolName.CONTRATOS_POR_VENCER: ToolSpec(
        name=ToolName.CONTRATOS_POR_VENCER, permission="contratos", table="contrato",
        description="Busca contratos por fecha de vigencia entre desde y hasta, inclusive. No presupone estado activo.",
    ),
    ToolName.CONTAR_CLIENTES: ToolSpec(
        name=ToolName.CONTAR_CLIENTES, permission="clientes", table="clientes",
        description="Cuenta clientes (CLIENTE o AMBAS) según estado registrado; TODOS incluye cualquier estado.",
    ),
    ToolName.CONTAR_VENCIMIENTOS: ToolSpec(
        name=ToolName.CONTAR_VENCIMIENTOS, permission="contratos", table="contrato",
        description="Cuenta contratos cuya fecha de vigencia cae en un intervalo inclusivo; no presupone estado activo.",
    ),
    ToolName.TOTAL_CONTRATOS: ToolSpec(
        name=ToolName.TOTAL_CONTRATOS, permission="contratos", table="contrato",
        description="Suma montos de contratos de una moneda por ID, estado exacto y fecha dentro de su vigencia. No convierte monedas.",
    ),
    ToolName.STOCK_PRODUCTO: ToolSpec(
        name=ToolName.STOCK_PRODUCTO, permission="productos", table="productos",
        additional_permissions=("reporte_existencias",),
        description="Consulta stock físico de un producto en todo el tenant, no disponibilidad para venta ni stock por dependencia.",
    ),
    ToolName.BUSCAR_DOCUMENTOS: ToolSpec(
        name=ToolName.BUSCAR_DOCUMENTOS, permission="agente_documentos",
        table="agent_document_chunks",
        description="Busca fragmentos textuales autorizados de documentos por palabras, no archivos ni rutas.",
    ),
}
_ARGUMENTS = {
    ToolName.CLIENTE: RecordArguments,
    ToolName.CONTRATO: RecordArguments,
    ToolName.PRODUCTO: RecordArguments,
    ToolName.BUSCAR_CLIENTES: TextSearchArguments,
    ToolName.BUSCAR_CONTRATOS: ContractSearchArguments,
    ToolName.BUSCAR_PRODUCTOS: TextSearchArguments,
    ToolName.CONTRATOS_POR_VENCER: ExpirySearchArguments,
    ToolName.CONTAR_CLIENTES: ClientCountArguments,
    ToolName.CONTAR_VENCIMIENTOS: DateRangeArguments,
    ToolName.TOTAL_CONTRATOS: ContractTotalArguments,
    ToolName.STOCK_PRODUCTO: StockArguments,
    ToolName.BUSCAR_DOCUMENTOS: DocumentSearchArguments,
}
_FACTS = {
    ToolName.CLIENTE: ClientFacts,
    ToolName.CONTRATO: ContractFacts,
    ToolName.PRODUCTO: ProductFacts,
    ToolName.BUSCAR_CLIENTES: ClientFacts,
    ToolName.BUSCAR_CONTRATOS: ContractFacts,
    ToolName.BUSCAR_PRODUCTOS: ProductFacts,
    ToolName.CONTRATOS_POR_VENCER: ContractFacts,
    ToolName.BUSCAR_DOCUMENTOS: DocumentFacts,
}


_AGGREGATES = {
    ToolName.CONTAR_CLIENTES: (CountFacts, ("clientes",)),
    ToolName.CONTAR_VENCIMIENTOS: (CountFacts, ("contrato",)),
    ToolName.TOTAL_CONTRATOS: (ContractTotalFacts, ("contrato", "estado_contrato", "moneda")),
    ToolName.STOCK_PRODUCTO: (StockFacts, ("productos", "item_anexo", "movimiento", "tipo_movimiento")),
}


def is_aggregate(name: ToolName) -> bool:
    return name in _AGGREGATES


def _aggregate_evidence(tool, args, row) -> AggregateEvidence:
    model, tables = _AGGREGATES[tool]
    facts = model.model_validate(row)
    if isinstance(args, ContractTotalArguments) and facts.id_moneda != args.id_moneda:
        raise ToolUnavailable("Moneda de evidencia inválida.")
    if isinstance(args, StockArguments) and facts.id_producto != args.id_producto:
        raise ToolUnavailable("Producto de evidencia inválido.")
    if isinstance(facts, ContractTotalFacts) and facts.cantidad == 0:
        from decimal import Decimal
        if Decimal(facts.monto_total) != 0:
            raise ToolUnavailable("Total sin registros inválido.")
    evidence = AggregateEvidence(
        reference="", tool=tool, source_tables=tables, filters=args,
        facts=facts, observed_at=datetime.now(timezone.utc),
    )
    # Identificador de la evidencia observada, no ID de tabla ni prueba criptográfica de su veracidad.
    digest = sha256(evidence.model_dump_json().encode("utf-8")).hexdigest()
    return evidence.model_copy(update={"reference": f"aggregate:{digest}"})


def tool_spec(name: ToolName) -> ToolSpec:
    return _SPECS[name]


def argument_model(name: ToolName):
    return _ARGUMENTS[name]


def _evidence(spec: ToolSpec, record_id: int, row: dict) -> Evidence:
    if type(record_id) is not int or not 0 < record_id <= 2_147_483_647:
        raise ToolUnavailable("Identificador de evidencia inválido.")
    facts = _FACTS[spec.name].model_validate(row)
    return Evidence(table=spec.table, record_id=record_id,
                    reference=f"{spec.table}:{record_id}", facts=facts)


class ToolCatalog:
    def __init__(self, source: AuthorizedToolSource) -> None:
        self._source = source

    async def available(self) -> list[dict]:
        """Solo anuncia herramientas autorizadas; nunca incluye identidad o token."""
        try:
            permissions = await self._source.permissions()
        except ToolError:
            raise
        except Exception:
            raise ToolUnavailable("No se pudieron verificar los permisos.") from None
        return [
            {"name": spec.name.value, "description": spec.description,
             "parameters": argument_model(spec.name).model_json_schema()}
            for spec in _SPECS.values() if spec.allowed_by(permissions)
        ]

    async def invoke(self, name: str, arguments: dict) -> ToolResult:
        try:
            tool = ToolName(name)
            args = argument_model(tool).model_validate(arguments)
        except (ValueError, TypeError, ValidationError):
            raise ToolInvalid("Herramienta o argumentos inválidos.") from None
        spec = tool_spec(tool)
        try:
            # Comprobar antes de buscar; la fuente real revalida en la transacción.
            if not spec.allowed_by(await self._source.permissions()):
                raise ToolDenied("Consulta no autorizada.")
            if is_aggregate(tool):
                row = await self._source.aggregate_authorized(spec, args)
                if row is None:
                    if tool in (ToolName.CONTAR_CLIENTES, ToolName.CONTAR_VENCIMIENTOS):
                        raise ToolUnavailable("Conteo sin resultado.")
                    return ToolResult(tool=tool)
                return ToolResult(tool=tool, aggregate=_aggregate_evidence(tool, args, row))
            if isinstance(args, RecordArguments):
                row = await self._source.read_authorized(spec, args.id)
                if row is None:
                    return ToolResult(tool=tool)
                return ToolResult(tool=tool, evidence=_evidence(spec, args.id, row))
            rows = await self._source.search_authorized(spec, args)
            if len(rows) > args.limit + 1:
                raise ToolUnavailable("La fuente excedió el límite de búsqueda.")
            seen = set()
            matches = []
            for record_id, row in rows:
                if record_id in seen:
                    raise ToolUnavailable("La fuente devolvió evidencia duplicada.")
                seen.add(record_id)
                matches.append(_evidence(spec, record_id, row))
            return ToolResult(tool=tool, matches=tuple(matches[:args.limit]),
                              truncated=len(matches) > args.limit)
        except ToolError:
            raise
        except Exception:
            raise ToolUnavailable("No se pudo recuperar evidencia autorizada.") from None
