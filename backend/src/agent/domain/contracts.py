"""Contratos de inferencia independientes de transporte, ERP y persistencia."""
import json
from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator


class ChatRole(StrEnum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class ChatMessage(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    role: ChatRole
    content: str = Field(min_length=1, max_length=20_000)

    @field_validator("content")
    @classmethod
    def nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("El contenido no puede estar vacío")
        return value


class GenerationOptions(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    temperature: float = Field(default=0.2, ge=0, le=2, allow_inf_nan=False)
    max_tokens: int = Field(default=256, ge=1, le=2048)
    # Esquema interno del backend, nunca proporcionado por el usuario.
    output_schema: dict[str, JsonValue] | None = None

    @field_validator("output_schema")
    @classmethod
    def bounded_schema(cls, value):
        if value is not None and (
            not value or len(json.dumps(value, allow_nan=False, separators=(",", ":"))) > 32_768
        ):
            raise ValueError("Esquema de salida inválido o excesivo.")
        return value


class TokenUsage(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    prompt_tokens: int = Field(ge=0, strict=True)
    completion_tokens: int = Field(ge=0, strict=True)


class FinishReason(StrEnum):
    STOP = "stop"
    LENGTH = "length"


class LLMResponse(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    content: str = Field(min_length=1, max_length=20_000)
    finish_reason: FinishReason
    usage: TokenUsage | None = None
    latency_ms: float = Field(ge=0, allow_inf_nan=False)

    @field_validator("content")
    @classmethod
    def nonblank(cls, value: str) -> str:
        return ChatMessage.nonblank(value)


class LLMError(RuntimeError):
    """Errores seguros para la aplicación; nunca incluyen prompts ni cuerpos HTTP."""


class LLMConfigurationError(LLMError):
    pass


class LLMInputError(LLMError):
    pass


class LLMUnavailableError(LLMError):
    pass


class LLMTimeoutError(LLMError):
    pass


class LLMResponseError(LLMError):
    pass


def validate_messages(messages: list[ChatMessage], max_input_chars: int) -> None:
    if not 1 <= len(messages) <= 64 or any(not isinstance(m, ChatMessage) for m in messages):
        raise LLMInputError("Se requieren entre 1 y 64 mensajes válidos.")
    if messages[-1].role != ChatRole.USER:
        raise LLMInputError("La inferencia debe terminar con una solicitud del usuario.")
    if any(m.role == ChatRole.SYSTEM for m in messages[1:]):
        raise LLMInputError("Solo se admite un mensaje de sistema al inicio.")
    if sum(len(m.content) for m in messages) > max_input_chars:
        raise LLMInputError("El contexto excede el límite de caracteres.")


class LLMProvider(Protocol):
    async def generate(
        self, messages: list[ChatMessage], options: GenerationOptions,
    ) -> LLMResponse:
        """Genera texto sin streaming ni acceso a herramientas en Fase 2.1."""
        ...
