"""Contratos internos de contexto. No son DTOs de una ruta pública."""
from typing import Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.agent.domain.contracts import ChatMessage, LLMResponse


class AgentRequest(BaseModel):
    """Identidad resuelta por el backend, nunca por el prompt ni por el cliente."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    tenant_id: str = Field(min_length=1, max_length=128)
    user_id: int = Field(gt=0, strict=True)
    conversation_id: UUID
    message_id: UUID

    @field_validator("tenant_id")
    @classmethod
    def nonblank_tenant(cls, value: str) -> str:
        if not value.strip() or value != value.strip():
            raise ValueError("Tenant inválido.")
        return value


class ContextMessage(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    id: UUID
    conversation_id: UUID
    kind: Literal["usuario", "agente"]
    sender_id: int | None = Field(default=None, gt=0, strict=True)
    content: str = Field(min_length=1, max_length=20_000)

    @field_validator("content")
    @classmethod
    def nonblank(cls, value: str) -> str:
        return ChatMessage.nonblank(value)


class ConversationContext(BaseModel):
    """Snapshot leído después de ACL, dentro del tenant solicitado."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    tenant_id: str = Field(min_length=1, max_length=128)
    conversation_id: UUID
    channel: Literal["person_to_person", "person_to_agent"]
    participant_ids: tuple[int, ...] = Field(max_length=2)
    archived: bool = False
    current: ContextMessage
    history: tuple[ContextMessage, ...] = Field(default=(), max_length=20)


class AgentContextSource(Protocol):
    async def load_authorized(
        self, request: AgentRequest, *, history_limit: int,
    ) -> ConversationContext:
        """Implementación de confianza (pendiente).

        Revalidar usuario, tenant y membresía antes de leer contenido.
        Cargar la solicitud por su ID desde la misma conversación y tenant,
        no confiar en payloads de eventos. Devolver solo mensajes anteriores
        a ella, en orden cronológico determinista, hasta history_limit.
        Cerrar la sesión/transacción antes de devolver el snapshot.
        """
        ...


class AgentError(RuntimeError):
    """Errores públicos sin texto de usuario, credenciales ni contexto."""


class AgentAccessError(AgentError):
    pass


class AgentContextError(AgentError):
    pass


class AgentTimeoutError(AgentError):
    pass


class AgentExecutionError(AgentError):
    pass


class AgentResult(BaseModel):
    """Resultado interno; no equivale a mensaje persistido ni hecho del ERP."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    request: AgentRequest
    response: LLMResponse
    history_used: int = Field(ge=0, le=20)
    grounded: Literal[False] = False
