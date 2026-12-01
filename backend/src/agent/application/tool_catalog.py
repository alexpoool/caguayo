"""Catálogo cerrado de herramientas. No ejecuta código o SQL generado por el LLM."""
from pydantic import ValidationError

from src.agent.domain.tools import (
    AuthorizedToolSource, ClientFacts, ContractFacts, Evidence, ProductFacts,
    RecordArguments, ToolDenied, ToolError, ToolInvalid, ToolName, ToolResult,
    ToolSpec, ToolUnavailable,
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
}
_FACTS = {
    ToolName.CLIENTE: ClientFacts,
    ToolName.CONTRATO: ContractFacts,
    ToolName.PRODUCTO: ProductFacts,
}


def tool_spec(name: ToolName) -> ToolSpec:
    return _SPECS[name]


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
             "parameters": RecordArguments.model_json_schema()}
            for spec in _SPECS.values() if spec.permission in permissions
        ]

    async def invoke(self, name: str, arguments: dict) -> ToolResult:
        try:
            tool = ToolName(name)
            args = RecordArguments.model_validate(arguments)
        except (ValueError, TypeError, ValidationError):
            raise ToolInvalid("Herramienta o argumentos inválidos.") from None
        spec = tool_spec(tool)
        try:
            # Comprobar antes de buscar; la fuente real revalida en la transacción.
            if spec.permission not in await self._source.permissions():
                raise ToolDenied("Consulta no autorizada.")
            row = await self._source.read_authorized(spec, args.id)
            if row is None:
                return ToolResult(tool=tool)
            facts = _FACTS[tool].model_validate(row)
            return ToolResult(tool=tool, evidence=Evidence(
                table=spec.table, record_id=args.id,
                reference=f"{spec.table}:{args.id}", facts=facts,
            ))
        except ToolError:
            raise
        except Exception:
            raise ToolUnavailable("No se pudo recuperar evidencia autorizada.") from None
