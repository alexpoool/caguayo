"""API experimental del asistente. No se habilita en bases de negocio."""
from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.agent.domain.tools import ToolDenied
from src.agent.infrastructure.agent_queue import (
    AgentBusy, AgentNotFound, PostgresAgentQueue, valid_tenant,
)
from src.core.config import settings

router = APIRouter(prefix="/agente", tags=["agente"])


class ConversationInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=100)


class QuestionInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: UUID
    question: str = Field(min_length=1, max_length=1200)

    @field_validator("question")
    @classmethod
    def no_control(cls, value):
        if any(ord(ch) < 32 and ch not in "\r\n\t" for ch in value):
            raise ValueError("Pregunta inválida.")
        return value


async def access(authorization: str | None = Header(default=None)):
    from src.database.connection import get_current_db

    tenant = settings.AGENT_TEST_TENANT
    if not settings.AGENT_ENABLED or not valid_tenant(tenant):
        raise HTTPException(404, "Asistente no habilitado.")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Sesión requerida.")
    if get_current_db() != tenant:
        raise HTTPException(404, "Asistente no habilitado.")
    return tenant, authorization[7:]


async def call(scope, method, *args):
    tenant, token = scope
    try:
        queue = PostgresAgentQueue(tenant)
        return await getattr(queue, method)(token, *args)
    except ToolDenied:
        raise HTTPException(403, "Acceso al asistente no autorizado.") from None
    except AgentNotFound:
        raise HTTPException(404, "Recurso no encontrado.") from None
    except AgentBusy:
        raise HTTPException(429, "Hay consultas pendientes.") from None
    except Exception:
        raise HTTPException(503, "Asistente temporalmente no disponible.") from None


@router.get("/estado")
async def status(scope=Depends(access)):
    await call(scope, "authenticate")
    return {"enabled": True}


@router.get("/conversaciones")
async def conversations(scope=Depends(access)):
    return await call(scope, "conversations")


@router.post("/conversaciones", status_code=201)
async def create(data: ConversationInput, scope=Depends(access)):
    return await call(scope, "create_conversation", data.title)


@router.get("/conversaciones/{conversation_id}/consultas")
async def history(conversation_id: UUID, scope=Depends(access)):
    return await call(scope, "history", conversation_id)


@router.post("/conversaciones/{conversation_id}/consultas", status_code=202)
async def enqueue(conversation_id: UUID, data: QuestionInput, scope=Depends(access)):
    return await call(scope, "enqueue", conversation_id, data.id, data.question, date.today())
