"""Catálogo cerrado de herramientas. No ejecuta código o SQL generado por el LLM."""
from pydantic import ValidationError

from src.agent.domain.tools import (
    AuthorizedToolSource, ClientFacts, ContractFacts, ContractSearchArguments,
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
}
_ARGUMENTS = {
    ToolName.CLIENTE: RecordArguments,
    ToolName.CONTRATO: RecordArguments,
    ToolName.PRODUCTO: RecordArguments,
    ToolName.BUSCAR_CLIENTES: TextSearchArguments,
    ToolName.BUSCAR_CONTRATOS: ContractSearchArguments,
    ToolName.BUSCAR_PRODUCTOS: TextSearchArguments,
    ToolName.CONTRATOS_POR_VENCER: ExpirySearchArguments,
}
_FACTS = {
    ToolName.CLIENTE: ClientFacts,
    ToolName.CONTRATO: ContractFacts,
    ToolName.PRODUCTO: ProductFacts,
    ToolName.BUSCAR_CLIENTES: ClientFacts,
    ToolName.BUSCAR_CONTRATOS: ContractFacts,
    ToolName.BUSCAR_PRODUCTOS: ProductFacts,
    ToolName.CONTRATOS_POR_VENCER: ContractFacts,
}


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
            for spec in _SPECS.values() if spec.permission in permissions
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
            if spec.permission not in await self._source.permissions():
                raise ToolDenied("Consulta no autorizada.")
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
