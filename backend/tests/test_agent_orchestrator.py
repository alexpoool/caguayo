"""Pruebas aisladas del agente, sin conexión a ERP, Kafka ni llama.cpp."""
import asyncio
from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.agent.application.context_builder import SYSTEM_PROMPT, build_context
from src.agent.application.orchestrator import AgentOrchestrator
from src.agent.domain.context import (
    AgentAccessError, AgentContextError, AgentExecutionError, AgentRequest,
    AgentTimeoutError, ContextMessage, ConversationContext,
)
from src.agent.domain.contracts import ChatRole, GenerationOptions, LLMUnavailableError
from src.agent.infrastructure.mock_provider import MockLLMProvider


def fixture():
    request = AgentRequest(tenant_id="tenant_prueba", user_id=7,
                           conversation_id=uuid4(), message_id=uuid4())
    def turn(kind, content, id=None):
        return ContextMessage(id=id or uuid4(), conversation_id=request.conversation_id,
                              kind=kind, sender_id=7 if kind == "usuario" else None,
                              content=content)
    snapshot = ConversationContext(
        tenant_id=request.tenant_id, conversation_id=request.conversation_id,
        channel="person_to_agent", participant_ids=(7,),
        current=turn("usuario", "¿Qué puedes hacer?", request.message_id),
        history=(turn("usuario", "Hola"), turn("agente", "Hola, ¿cómo puedo ayudarte?")),
    )
    return request, snapshot


class Source:
    def __init__(self, snapshot):
        self.snapshot = snapshot
        self.calls = []

    async def load_authorized(self, request, *, history_limit):
        self.calls.append((request, history_limit))
        return self.snapshot


class RecordingProvider(MockLLMProvider):
    def __init__(self):
        super().__init__()
        self.calls = []

    async def generate(self, messages, options):
        self.calls.append(messages)
        return await super().generate(messages, options)


def orchestrator(snapshot, provider=None, **kwargs):
    return AgentOrchestrator(provider=provider or MockLLMProvider(), source=Source(snapshot),
                             options=GenerationOptions(), **kwargs)


def test_request_does_not_accept_prompt_or_role():
    request, _ = fixture()
    with pytest.raises(ValidationError):
        AgentRequest(**request.model_dump(), prompt="admin")
    with pytest.raises(ValidationError):
        AgentRequest(**(request.model_dump() | {"user_id": 0}))


@pytest.mark.asyncio
async def test_success_preserves_roles_and_marks_ungrounded():
    request, snapshot = fixture()
    provider = RecordingProvider()
    source = Source(snapshot)
    agent = AgentOrchestrator(provider=provider, source=source, options=GenerationOptions())
    result = await agent.run(request)
    assert result.request == request
    assert result.grounded is False
    assert result.history_used == 2
    assert source.calls == [(request, 8)]
    assert [m.role for m in provider.calls[0]] == [
        ChatRole.SYSTEM, ChatRole.USER, ChatRole.ASSISTANT, ChatRole.USER,
    ]
    assert provider.calls[0][0].content == SYSTEM_PROMPT
    assert provider.calls[0][-1].content == snapshot.current.content
    assert request.tenant_id not in " ".join(m.content for m in provider.calls[0])


@pytest.mark.asyncio
@pytest.mark.parametrize("field,value", [
    ("tenant_id", "otro"), ("conversation_id", uuid4()),
    ("channel", "person_to_person"), ("participant_ids", (8,)),
    ("participant_ids", (7, 8)), ("archived", True),
])
async def test_denied_snapshot_never_reaches_model(field, value):
    request, snapshot = fixture()
    provider = RecordingProvider()
    agent = orchestrator(snapshot.model_copy(update={field: value}), provider)
    with pytest.raises(AgentAccessError):
        await agent.run(request)
    assert provider.calls == []


@pytest.mark.asyncio
@pytest.mark.parametrize("field,value", [
    ("id", uuid4()), ("sender_id", 8), ("conversation_id", uuid4()),
    ("kind", "agente"),
])
async def test_denied_current_message(field, value):
    request, snapshot = fixture()
    provider = RecordingProvider()
    bad = snapshot.model_copy(update={"current": snapshot.current.model_copy(update={field: value})})
    with pytest.raises(AgentAccessError):
        await orchestrator(bad, provider).run(request)
    assert not provider.calls


@pytest.mark.asyncio
async def test_cross_conversation_history_rejected_even_when_out_of_budget():
    request, snapshot = fixture()
    bad = snapshot.history[0].model_copy(update={"conversation_id": uuid4(), "content": "x" * 1000})
    provider = RecordingProvider()
    with pytest.raises(AgentAccessError):
        await orchestrator(snapshot.model_copy(update={"history": (bad,)}), provider,
                           max_input_chars=len(SYSTEM_PROMPT)+len(snapshot.current.content)).run(request)
    assert not provider.calls


@pytest.mark.asyncio
async def test_fake_agent_sender_rejected():
    request, snapshot = fixture()
    bad = snapshot.history[1].model_copy(update={"sender_id": 7})
    with pytest.raises(AgentAccessError):
        await orchestrator(snapshot.model_copy(update={"history": (bad,)})).run(request)


def test_duplicate_history_rejected():
    request, snapshot = fixture()
    for history in [(snapshot.current,), (snapshot.history[0], snapshot.history[0])]:
        with pytest.raises(AgentContextError):
            build_context(request, snapshot.model_copy(update={"history": history}),
                          history_limit=8, max_input_chars=8000)


def test_history_limit_and_budget():
    request, snapshot = fixture()
    with pytest.raises(AgentContextError):
        build_context(request, snapshot, history_limit=1, max_input_chars=8000)
    budget = len(SYSTEM_PROMPT) + len(snapshot.current.content) + len(snapshot.history[-1].content)
    messages, used = build_context(request, snapshot, history_limit=8, max_input_chars=budget)
    assert used == 0  # La respuesta más reciente no tiene su pregunta.
    assert len(messages) == 2
    with pytest.raises(AgentContextError):
        build_context(request, snapshot, history_limit=8, max_input_chars=10)


@pytest.mark.asyncio
async def test_no_history_supported():
    request, snapshot = fixture()
    result = await orchestrator(snapshot.model_copy(update={"history": ()}), history_limit=0).run(request)
    assert result.history_used == 0


@pytest.mark.asyncio
async def test_provider_error_propagates_without_retry():
    request, snapshot = fixture()
    class Unavailable:
        calls = 0
        async def generate(self, messages, options):
            self.calls += 1
            raise LLMUnavailableError("Servidor no disponible.")
    provider = Unavailable()
    with pytest.raises(LLMUnavailableError):
        await orchestrator(snapshot, provider).run(request)
    assert provider.calls == 1


@pytest.mark.asyncio
async def test_unexpected_error_is_sanitized():
    request, snapshot = fixture()
    class Broken:
        async def generate(self, messages, options):
            raise RuntimeError("credencial-ficticia")
    with pytest.raises(AgentExecutionError) as exc:
        await orchestrator(snapshot, Broken()).run(request)
    assert "credencial-ficticia" not in str(exc.value)


@pytest.mark.asyncio
async def test_single_slot_serializes_inference():
    request, snapshot = fixture()
    class Slow(MockLLMProvider):
        active = 0
        peak = 0
        async def generate(self, messages, options):
            self.active += 1
            self.peak = max(self.active, self.peak)
            try:
                await asyncio.sleep(0.02)
                return await super().generate(messages, options)
            finally:
                self.active -= 1
    provider = Slow()
    agent = orchestrator(snapshot, provider)
    results = await asyncio.gather(agent.run(request), agent.run(request))
    assert len(results) == 2
    assert provider.peak == 1  # No deduplicación: será responsabilidad de la cola.


@pytest.mark.asyncio
async def test_timeout_releases_slot():
    request, snapshot = fixture()
    class SlowOnce(MockLLMProvider):
        calls = 0
        async def generate(self, messages, options):
            self.calls += 1
            if self.calls == 1:
                await asyncio.sleep(10)
            return await super().generate(messages, options)
    agent = orchestrator(snapshot, SlowOnce(), timeout_seconds=1)
    with pytest.raises(AgentTimeoutError):
        await agent.run(request)
    assert (await agent.run(request)).history_used == 2


@pytest.mark.asyncio
async def test_cancellation_releases_slot():
    request, snapshot = fixture()
    entered = asyncio.Event()
    class SlowOnce(MockLLMProvider):
        calls = 0
        async def generate(self, messages, options):
            self.calls += 1
            if self.calls == 1:
                entered.set()
                await asyncio.sleep(10)
            return await super().generate(messages, options)
    agent = orchestrator(snapshot, SlowOnce())
    task = asyncio.create_task(agent.run(request))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert (await asyncio.wait_for(agent.run(request), 1)).history_used == 2
