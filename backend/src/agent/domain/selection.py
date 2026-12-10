"""Decisiones de planificación: no constituyen autorización ni ejecución."""
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel

from src.agent.domain.contracts import TokenUsage
from src.agent.domain.tools import ToolError, ToolName


class SelectionError(ToolError):
    """Error seguro de planificación."""


class SelectionInputError(SelectionError):
    pass


class SelectionOutputError(SelectionError):
    def __init__(self, message: str, *, attempts: int = 0, usage: TokenUsage | None = None):
        super().__init__(message)
        self.attempts = attempts
        self.usage = usage


class AbstentionReason(StrEnum):
    NO_TOOL = "no_tool"
    MISSING_ARGUMENTS = "missing_arguments"
    NO_AUTHORIZED_TOOLS = "no_authorized_tools"


@dataclass(frozen=True, slots=True)
class SelectedTool:
    tool: ToolName
    arguments: BaseModel

    def arguments_dict(self) -> dict:
        return self.arguments.model_dump(mode="json")


@dataclass(frozen=True, slots=True)
class Abstention:
    reason: AbstentionReason


@dataclass(frozen=True, slots=True)
class SelectionResult:
    decision: SelectedTool | Abstention
    usage: TokenUsage | None = None
    latency_ms: float | None = None
    attempts: int = 0
