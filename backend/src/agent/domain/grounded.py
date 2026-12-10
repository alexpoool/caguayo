"""Resultado interno del flujo fundamentado, sin mensajería ni HTTP."""
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from src.agent.domain.contracts import TokenUsage
from src.agent.domain.tools import AggregateEvidence, Evidence, ToolName


class GroundedStatus(StrEnum):
    ANSWERED = "answered"
    ABSTAINED = "abstained"


class GroundedReason(StrEnum):
    NO_TOOL = "no_tool"
    MISSING_ARGUMENTS = "missing_arguments"
    NO_AUTHORIZED_TOOLS = "no_authorized_tools"
    INVALID_SELECTION = "invalid_selection"
    ACCESS_DENIED = "access_denied"
    NO_EVIDENCE = "no_evidence"
    CONTEXT_LIMIT = "context_limit"
    MODEL_ABSTAINED = "model_abstained"
    INVALID_ANSWER = "invalid_answer"


class Citation(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    label: str
    evidence: Evidence | AggregateEvidence


class GroundedMetrics(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    total_ms: float = Field(ge=0, allow_inf_nan=False)
    queue_ms: float = Field(ge=0, allow_inf_nan=False)
    selection_ms: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    retrieval_ms: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    generation_ms: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    recheck_ms: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    selection_usage: TokenUsage | None = None
    generation_usage: TokenUsage | None = None
    selection_attempts: int = Field(default=0, ge=0, le=2)
    generation_attempts: int = Field(default=0, ge=0, le=2)
    generation_mode: Literal["llm", "deterministic"] | None = None
    evidence_count: int = Field(default=0, ge=0, le=10)
    context_count: int = Field(default=0, ge=0, le=10)


class GroundedResult(BaseModel):
    """Citas verificadas por pertenencia, no por respaldo semántico de cada frase."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    status: GroundedStatus
    reason: GroundedReason | None = None
    answer: str = Field(min_length=1, max_length=2000)
    tool: ToolName | None = None
    citations: tuple[Citation, ...] = Field(default=(), max_length=10)
    # Snapshot de todo el contexto para revalidar ACL documental; no exponer por HTTP.
    context_citations: tuple[Citation, ...] = Field(default=(), max_length=10)
    partial_evidence: bool = False
    metrics: GroundedMetrics
