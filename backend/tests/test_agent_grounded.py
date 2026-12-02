"""Flujo completo con proveedor y fuente sintéticos; sin servicios externos."""
import asyncio
import json
from datetime import date
from unittest.mock import AsyncMock

import pytest

from src.agent.application.grounded_orchestrator import GroundedOrchestrator
from src.agent.domain.context import AgentTimeoutError
from src.agent.domain.contracts import LLMResponse, LLMUnavailableError, TokenUsage
from src.agent.domain.grounded import GroundedReason, GroundedStatus
from src.agent.domain.tools import ToolDenied, ToolUnavailable

TODAY = date(2026, 12, 1)
QUESTION = "¿Cuántos clientes activos tenemos?"
PLAN = '{"action":"call","tool":"contar_clientes","arguments":{"estado":"ACTIVO"}}'
ANSWER = '{"action":"answer","answer":"Hay 17 clientes activos.","citations":["E1"]}'
CLIENT = {
    "codigo": "C-001", "nombre": "Cliente ficticio", "tipo_persona": "JURIDICA",
    "tipo_relacion": "CLIENTE", "estado": "ACTIVO", "valido": True,
}


def response(text, finish="stop"):
    return LLMResponse(content=text, finish_reason=finish, latency_ms=3,
                       usage=TokenUsage(prompt_tokens=20, completion_tokens=10))


class Source:
    def __init__(self, grants=("clientes",)):
        self.permissions = AsyncMock(return_value=frozenset(grants))
        self.read_authorized = AsyncMock(return_value=CLIENT)
        self.search_authorized = AsyncMock(return_value=[])
        self.aggregate_authorized = AsyncMock(return_value={"cantidad": 17})


def provider(*texts):
    return AsyncMock(generate=AsyncMock(side_effect=[
        response(text) if isinstance(text, str) else text for text in texts
    ]))


async def run(llm, source, question=QUESTION, **kwargs):
    return await GroundedOrchestrator(provider=llm, **kwargs).run(
        question, source=source, reference_date=TODAY,
    )


@pytest.mark.asyncio
async def test_complete_flow_aggregate_and_metrics():
    source = Source()
    llm = provider(PLAN, ANSWER)
    result = await run(llm, source)
    assert result.status == GroundedStatus.ANSWERED and result.reason is None
    assert result.answer == "Hay 17 clientes activos."
    assert result.citations[0].evidence.facts.cantidad == 17
    assert result.citations[0].evidence.reference.startswith("aggregate:")
    assert result.metrics.evidence_count == result.metrics.context_count == 1
    assert result.metrics.selection_usage.completion_tokens == 10
    assert result.metrics.generation_usage.prompt_tokens == 20
    assert result.metrics.total_ms >= result.metrics.generation_ms
    assert source.permissions.await_count == 3
    source.aggregate_authorized.assert_awaited_once()
    source.read_authorized.assert_not_awaited()
    assert llm.generate.await_count == 2
    messages, options = llm.generate.await_args.args
    payload = json.loads(messages[1].content)
    assert payload["cantidad_evidencias"] == 1
    assert payload["evidencias"][0]["data"]["facts"] == {"cantidad": 17}
    assert "reference" not in payload["evidencias"][0]["data"]
    assert options.temperature == 0


@pytest.mark.asyncio
async def test_zero_count_is_evidence_not_missing():
    source = Source()
    source.aggregate_authorized.return_value = {"cantidad": 0}
    result = await run(provider(PLAN, '{"action":"answer","answer":"Hay cero.","citations":["E1"]}'), source)
    assert result.status == GroundedStatus.ANSWERED
    assert result.citations[0].evidence.facts.cantidad == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("plan,reason", [
    ('{"action":"abstain","reason":"no_tool"}', GroundedReason.NO_TOOL),
    ('{"action":"abstain","reason":"missing_arguments"}', GroundedReason.MISSING_ARGUMENTS),
    ('{"action":"call","tool":"sql","arguments":{}}', GroundedReason.INVALID_SELECTION),
    ('{"action":"call","tool":"consultar_contrato","arguments":{"id":1}}', GroundedReason.INVALID_SELECTION),
])
async def test_no_execution_after_abstention_or_invalid_selection(plan, reason):
    source = Source()
    llm = provider(plan)
    result = await run(llm, source)
    assert result.status == GroundedStatus.ABSTAINED and result.reason == reason
    assert result.citations == ()
    source.aggregate_authorized.assert_not_awaited()
    source.read_authorized.assert_not_awaited()
    source.search_authorized.assert_not_awaited()
    assert llm.generate.await_count == 1


@pytest.mark.asyncio
async def test_no_permissions_no_model():
    source = Source(())
    llm = provider()
    result = await run(llm, source)
    assert result.reason == GroundedReason.NO_AUTHORIZED_TOOLS
    llm.generate.assert_not_awaited()


@pytest.mark.asyncio
async def test_missing_record_no_second_inference():
    source = Source()
    source.read_authorized.return_value = None
    llm = provider('{"action":"call","tool":"consultar_cliente","arguments":{"id":3}}')
    result = await run(llm, source)
    assert result.reason == GroundedReason.NO_EVIDENCE
    assert result.metrics.evidence_count == 0
    assert llm.generate.await_count == 1


@pytest.mark.asyncio
async def test_permission_revoked_before_retrieval():
    source = Source()
    source.permissions.side_effect = [frozenset(["clientes"]), frozenset()]
    llm = provider(PLAN)
    result = await run(llm, source)
    assert result.reason == GroundedReason.ACCESS_DENIED
    source.aggregate_authorized.assert_not_awaited()
    assert llm.generate.await_count == 1


@pytest.mark.asyncio
async def test_permission_revoked_during_read():
    source = Source()
    source.aggregate_authorized.side_effect = ToolDenied("Consulta no autorizada.")
    result = await run(provider(PLAN), source)
    assert result.reason == GroundedReason.ACCESS_DENIED


@pytest.mark.asyncio
async def test_permission_revoked_after_generation_discards_answer_and_citations():
    source = Source()
    source.permissions.side_effect = [
        frozenset(["clientes"]), frozenset(["clientes"]), frozenset(),
    ]
    result = await run(provider(PLAN, ANSWER), source)
    assert result.reason == GroundedReason.ACCESS_DENIED
    assert result.citations == () and "17" not in result.answer
    assert result.metrics.recheck_ms is not None


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", [
    '{"action":"answer","answer":"Dato inventado","citations":["E99"]}',
    '{"action":"answer","answer":"Dato","citations":[]}',
    '{"action":"answer","answer":"Dato sin citas"}',
    '{"action":"answer","answer":"Primera línea\nSegunda línea","citations":["E1"]}',
    '{"action":"answer","answer":"Dato","citations":["E1","E1"]}',
    '{"action":"answer","answer":"Dato","citations":[1]}',
    '{"action":"answer","answer":" ","citations":["E1"]}',
    '{"action":"answer","answer":"Dato","citations":["E1"],"extra":1}',
    '{"action":"answer","answer":"Dato","citations":["E1"],"citations":["E1"]}',
    'respuesta libre',
    response(ANSWER, "length"),
])
async def test_invalid_answer_never_released(answer):
    result = await run(provider(PLAN, answer), Source())
    assert result.reason == GroundedReason.INVALID_ANSWER
    assert result.citations == () and "Dato" not in result.answer


@pytest.mark.asyncio
async def test_model_abstention():
    result = await run(provider(PLAN, '{"action":"abstain"}'), Source())
    assert result.reason == GroundedReason.MODEL_ABSTAINED
    assert result.citations == ()


@pytest.mark.asyncio
async def test_search_citations_are_mapped_to_actual_rows_and_partial_flag():
    source = Source()
    source.search_authorized.return_value = [(3, CLIENT), (9, CLIENT), (10, CLIENT)]
    plan = '{"action":"call","tool":"buscar_clientes","arguments":{"query":"Arte","limit":2}}'
    answer = '{"action":"answer","answer":"Coincidencias parciales.","citations":["E2"]}'
    llm = provider(plan, answer)
    result = await run(llm, source, "Busca Arte")
    assert result.partial_evidence
    assert result.citations[0].evidence.reference == "clientes:9"
    assert result.metrics.evidence_count == 2
    messages, _ = llm.generate.await_args.args
    data = json.loads(messages[1].content)
    assert data["evidencia_parcial"] is True
    assert [row["data"]["record_id"] for row in data["evidencias"]] == [3, 9]


@pytest.mark.asyncio
async def test_budget_removes_whole_records_only():
    source = Source()
    source.search_authorized.return_value = [
        (i, {**CLIENT, "nombre": "x" * 200}) for i in range(1, 11)
    ]
    plan = '{"action":"call","tool":"buscar_clientes","arguments":{"query":"Arte","limit":10}}'
    llm = provider(plan, '{"action":"answer","answer":"Coincidencias parciales.","citations":["E1"]}')
    result = await run(llm, source, "Busca Arte", max_input_chars=2200)
    assert result.status == GroundedStatus.ANSWERED and result.partial_evidence
    assert 1 <= result.metrics.context_count < result.metrics.evidence_count == 10
    messages, _ = llm.generate.await_args.args
    assert sum(len(m.content) for m in messages) <= 2200
    payload = json.loads(messages[1].content)
    assert all(len(row["data"]["facts"]["nombre"]) == 200 for row in payload["evidencias"])


@pytest.mark.asyncio
async def test_retrieval_error_not_treated_as_zero():
    source = Source()
    source.aggregate_authorized.side_effect = ToolUnavailable("No se pudo recuperar evidencia.")
    llm = provider(PLAN)
    with pytest.raises(ToolUnavailable):
        await run(llm, source)
    assert llm.generate.await_count == 1


@pytest.mark.asyncio
async def test_model_failure_not_retried():
    llm = provider(PLAN, LLMUnavailableError("Modelo no disponible."))
    with pytest.raises(LLMUnavailableError):
        await run(llm, Source())
    assert llm.generate.await_count == 2


@pytest.mark.asyncio
async def test_timeout_and_slot_release():
    llm = AsyncMock()

    async def slow(*args):
        await asyncio.sleep(5)

    llm.generate.side_effect = slow
    agent = GroundedOrchestrator(provider=llm, timeout_seconds=1)
    with pytest.raises(AgentTimeoutError):
        await agent.run(QUESTION, source=Source(), reference_date=TODAY)
    llm.generate.side_effect = [response(PLAN), response(ANSWER)]
    result = await agent.run(QUESTION, source=Source(), reference_date=TODAY)
    assert result.status == GroundedStatus.ANSWERED


@pytest.mark.asyncio
async def test_cancelled_request_releases_slot():
    llm = AsyncMock()
    entered = asyncio.Event()

    async def slow(*args):
        entered.set()
        await asyncio.Event().wait()

    llm.generate.side_effect = slow
    agent = GroundedOrchestrator(provider=llm)
    task = asyncio.create_task(agent.run(QUESTION, source=Source(), reference_date=TODAY))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    llm.generate.side_effect = [response(PLAN), response(ANSWER)]
    result = await agent.run(QUESTION, source=Source(), reference_date=TODAY)
    assert result.status == GroundedStatus.ANSWERED
