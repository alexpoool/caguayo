"""Esquemas de decodificación derivados de contratos internos.

La gramática es una ayuda al modelo; los parsers y Pydantic siguen siendo
la autoridad, especialmente para restricciones cruzadas y semánticas.
"""
from src.agent.application.tool_catalog import argument_model
from src.agent.domain.selection import AbstentionReason
from src.agent.domain.tools import ToolName


def _object(properties: dict, required: list[str] | None = None) -> dict:
    return {"type": "object", "properties": properties,
            "required": list(properties) if required is None else required,
            "additionalProperties": False}


def _constant(value: str) -> dict:
    return {"type": "string", "const": value}


def _compact(value):
    # Los títulos/defaults son documentación, no restricciones de la gramática.
    if isinstance(value, dict):
        return {k: _compact(v) for k, v in value.items() if k not in ("title", "default")}
    if isinstance(value, list):
        return [_compact(v) for v in value]
    return value


def selection_schema(allowed: frozenset[ToolName]) -> dict:
    branches = [_object({
        "action": _constant("abstain"),
        "reason": {"type": "string", "enum": [
            AbstentionReason.NO_TOOL.value, AbstentionReason.MISSING_ARGUMENTS.value,
        ]},
    })]
    for tool in ToolName:
        if tool in allowed:
            args = _compact(argument_model(tool).model_json_schema())
            branches.append(_object({
                "action": _constant("call"),
                "tool": _constant(tool.value),
                "arguments": args,
            }))
    return {"anyOf": branches}


def answer_schema(labels: tuple[str, ...]) -> dict:
    if not labels or len(set(labels)) != len(labels) or len(labels) > 10:
        raise ValueError("Etiquetas de evidencia inválidas.")
    return {"anyOf": [
        _object({"action": _constant("abstain")}),
        _object({
            "action": _constant("answer"),
            "answer": {"type": "string", "minLength": 1, "maxLength": 2000},
            "citations": {"type": "array", "items": {"type": "string", "enum": list(labels)},
                          "minItems": 1, "maxItems": len(labels)},
        }),
    ]}
