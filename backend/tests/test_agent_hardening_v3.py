"""Regresión de las opciones experimentales v3; sin BD ni servidor de inferencia."""
import hashlib
import json
from datetime import date
from unittest.mock import AsyncMock

import httpx
import pytest

from scripts.agent_eval_metadata import model_file_metadata, server_metadata
from scripts.validar_agente_real import exact_arguments_match, selection_from_trace
from src.agent.application.grounded_orchestrator import GroundedOrchestrator
from src.agent.application.output_schemas import answer_schema, selection_schema
from src.agent.application.tool_catalog import argument_model
from src.agent.domain.contracts import (
    ChatMessage, GenerationOptions, LLMResponse, LLMResponseError, LLMUnavailableError, TokenUsage,
)
from src.agent.domain.tools import ToolName
from src.agent.infrastructure.llama_cpp_provider import LlamaCppProvider

TODAY = date(2026, 12, 1)
QUESTION = "¿Cuántos clientes activos tenemos?"
PLAN = '{"action":"call","tool":"contar_clientes","arguments":{"estado":"ACTIVO"}}'
ANSWER = '{"action":"answer","answer":"Hay 17 clientes activos.","citations":["E1"]}'


class Source:
    def __init__(self, permissions=("clientes",), facts=None):
        self.permissions = AsyncMock(return_value=frozenset(permissions))
        self.read_authorized = AsyncMock()
        self.search_authorized = AsyncMock()
        self.aggregate_authorized = AsyncMock(return_value=facts if facts is not None else {"cantidad": 17})


def response(content):
    return LLMResponse(content=content, finish_reason="stop", latency_ms=3,
                       usage=TokenUsage(prompt_tokens=20, completion_tokens=10))


def provider(*outputs):
    return AsyncMock(generate=AsyncMock(side_effect=[
        response(item) if isinstance(item, str) else item for item in outputs
    ]))


async def run(llm, source, question=QUESTION, **features):
    return await GroundedOrchestrator(provider=llm, **features).run(
        question, source=source, reference_date=TODAY,
    )


def test_schema_only_contains_effective_tools():
    schema = selection_schema(frozenset({ToolName.CLIENTE, ToolName.CONTAR_CLIENTES}))
    branches = schema["anyOf"]
    assert {b["properties"]["tool"]["const"] for b in branches[1:]} == {
        "consultar_cliente", "contar_clientes",
    }
    assert branches[0]["properties"]["reason"]["enum"] == ["no_tool", "missing_arguments"]
    assert all(b["additionalProperties"] is False for b in branches)
    assert branches[1]["properties"]["arguments"]["required"] == ["id"]
    assert "consultar_producto" not in json.dumps(schema)


def test_all_tool_schemas_fit_budget_and_retain_constraints():
    schema = selection_schema(frozenset(ToolName))
    assert len(schema["anyOf"]) == len(ToolName) + 1
    GenerationOptions(output_schema=schema)
    for branch in schema["anyOf"][1:]:
        tool = ToolName(branch["properties"]["tool"]["const"])
        args = branch["properties"]["arguments"]
        original = argument_model(tool).model_json_schema()
        assert args.get("required", []) == original.get("required", [])
        assert args["additionalProperties"] is False
        assert set(args["properties"]) == set(original["properties"])


@pytest.mark.parametrize("labels", [(), ("E1", "E1"), tuple(f"E{i}" for i in range(11))])
def test_invalid_citation_labels(labels):
    with pytest.raises(ValueError):
        answer_schema(labels)


@pytest.mark.asyncio
async def test_http_structured_payload():
    schema = answer_schema(("E1", "E2"))

    def handler(request):
        payload = json.loads(request.content)
        assert payload["response_format"] == {"type": "json_object", "schema": schema}
        assert "output_schema" not in payload
        assert payload["stream"] is False
        return httpx.Response(200, json={"choices": [{
            "message": {"role": "assistant", "content": ANSWER}, "finish_reason": "stop",
        }]})

    llm = LlamaCppProvider(base_url="http://127.0.0.1:8080/v1", model="local-model",
                           transport=httpx.MockTransport(handler))
    result = await llm.generate([ChatMessage(role="user", content="prueba")],
                                GenerationOptions(output_schema=schema))
    assert result.content == ANSWER


@pytest.mark.asyncio
async def test_http_rejection_does_not_silently_downgrade():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(400, text="no compatible")

    llm = LlamaCppProvider(base_url="http://127.0.0.1:8080/v1", model="local-model",
                           transport=httpx.MockTransport(handler))
    with pytest.raises(LLMResponseError):
        await llm.generate([ChatMessage(role="user", content="prueba")],
                           GenerationOptions(output_schema=answer_schema(("E1",))))
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_structured_schema_is_per_stage_and_does_not_bypass_parser():
    source = Source(("clientes", "productos"))
    llm = provider(PLAN, '{"action":"answer","answer":"Dato","citations":["E99"]}')
    result = await run(llm, source, structured_output=True)
    selection, generation = [c.args[1].output_schema for c in llm.generate.await_args_list]
    assert "consultar_producto" not in json.dumps(selection)
    assert generation["anyOf"][1]["properties"]["citations"]["items"]["enum"] == ["E1"]
    assert result.reason == "invalid_answer" and not result.citations


@pytest.mark.asyncio
async def test_both_stages_retry_once_and_count_tokens():
    source = Source()
    llm = provider("salida inválida", PLAN, '{"action":"answer","answer":"17"}', ANSWER)
    result = await run(llm, source, structured_output=True, retry_invalid=True)
    assert result.status == "answered"
    assert result.metrics.selection_attempts == result.metrics.generation_attempts == 2
    assert result.metrics.selection_usage.completion_tokens == 20
    assert result.metrics.generation_usage.prompt_tokens == 40
    assert llm.generate.await_count == 4
    source.aggregate_authorized.assert_awaited_once()
    assert "salida inválida" not in llm.generate.await_args_list[1].args[0][0].content


@pytest.mark.asyncio
async def test_unauthorized_plan_never_retried():
    source = Source()
    llm = provider('{"action":"call","tool":"consultar_producto","arguments":{"id":1}}')
    result = await run(llm, source, retry_invalid=True)
    assert result.reason == "invalid_selection"
    assert result.metrics.selection_attempts == 1
    source.read_authorized.assert_not_awaited()
    llm.generate.assert_awaited_once()


@pytest.mark.asyncio
async def test_exhausted_selection_never_executes():
    source = Source()
    llm = provider("invalid", "still invalid")
    result = await run(llm, source, retry_invalid=True)
    assert result.reason == "invalid_selection"
    assert result.metrics.selection_attempts == 2
    source.aggregate_authorized.assert_not_awaited()


@pytest.mark.asyncio
async def test_exhausted_generation_discards_citations():
    source = Source()
    llm = provider(PLAN, "invalid", "still invalid")
    result = await run(llm, source, retry_invalid=True)
    assert result.reason == "invalid_answer"
    assert result.metrics.generation_attempts == 2
    assert not result.citations
    source.aggregate_authorized.assert_awaited_once()


@pytest.mark.asyncio
async def test_revocation_before_generation_retry():
    source = Source()
    source.permissions.side_effect = [frozenset({"clientes"}), frozenset({"clientes"}), frozenset()]
    llm = provider(PLAN, "invalid")
    result = await run(llm, source, retry_invalid=True)
    assert result.reason == "access_denied" and not result.citations
    assert llm.generate.await_count == 2


@pytest.mark.asyncio
async def test_transport_and_valid_abstention_not_retried():
    source = Source()
    llm = provider(PLAN, LLMUnavailableError("servidor no disponible"))
    with pytest.raises(LLMUnavailableError):
        await run(llm, source, retry_invalid=True)
    assert llm.generate.await_count == 2
    llm = provider(PLAN, '{"action":"abstain"}')
    result = await run(llm, Source(), retry_invalid=True)
    assert result.reason == "model_abstained" and llm.generate.await_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("question,tool,args,permissions,facts,expected", [
    (QUESTION, "contar_clientes", {"estado": "ACTIVO"}, ("clientes",), {"cantidad": 0}, "0"),
    ("¿Cuántos contratos tienen fecha de vigencia entre 2026-12-01 y 2026-12-31, sin filtrar por estado?",
     "contar_contratos_por_vencer", {"desde": "2026-12-01", "hasta": "2026-12-31"},
     ("contratos",), {"cantidad": 4}, "4"),
    ("Suma los montos de contratos en estado VIGENTE, moneda con ID 1, vigentes en la fecha 2026-12-01.",
     "total_contratos", {"id_moneda": 1, "estado": "VIGENTE", "en_fecha": "2026-12-01"},
     ("contratos",), {"id_moneda": 1, "moneda": "CUP", "monto_total": "300.30", "cantidad": 2}, "300.30 CUP"),
    ("¿Cuál es el stock físico total del producto con ID 1 en todo el tenant?",
     "consultar_stock_producto", {"id_producto": 1}, ("productos", "reporte_existencias"),
     {"id_producto": 1, "stock_fisico": "8.25"}, "8.25"),
])
async def test_hybrid_aggregates_do_not_use_second_inference(question, tool, args, permissions, facts, expected):
    llm = provider(json.dumps({"action": "call", "tool": tool, "arguments": args}))
    source = Source(permissions, facts)
    result = await run(llm, source, question, hybrid_generation=True)
    assert result.status == "answered"
    assert expected in result.answer
    assert result.metrics.generation_mode == "deterministic"
    assert result.metrics.generation_attempts == 0 and result.metrics.generation_usage is None
    assert result.citations[0].label == "E1"
    llm.generate.assert_awaited_once()
    source.aggregate_authorized.assert_awaited_once()


@pytest.mark.asyncio
async def test_hybrid_keeps_final_permission_check():
    source = Source()
    source.permissions.side_effect = [frozenset({"clientes"}), frozenset({"clientes"}), frozenset()]
    llm = provider(PLAN)
    result = await run(llm, source, hybrid_generation=True)
    assert result.reason == "access_denied" and not result.citations
    assert "17" not in result.answer


def test_evaluator_uses_last_selection_not_answer():
    calls = [response("invalid"), response(PLAN), response(ANSWER)]
    result = {"reason": None, "status": "answered", "tool": "contar_clientes",
              "metrics": {"selection_attempts": 2}}
    selected = selection_from_trace([c.model_dump(mode="json") for c in calls], result,
                                    frozenset({ToolName.CONTAR_CLIENTES}))
    assert selected == {"tool": "contar_clientes", "arguments": {"estado": "ACTIVO"}, "origin": "model"}
    assert exact_arguments_match("contar_clientes", {"estado": "ACTIVO"}, {})
    assert not exact_arguments_match("buscar_documentos", {"query": "material embalaje"}, {"query": "embalaje"})


def test_gguf_hash_and_process_metadata(tmp_path):
    gguf = tmp_path / "test.gguf"
    content = b"GGUF" + b"synthetic"
    gguf.write_bytes(content)
    assert model_file_metadata(gguf)["sha256"] == hashlib.sha256(content).hexdigest()
    proc = tmp_path / "proc"
    entry = proc / "1234"
    entry.mkdir(parents=True)
    (entry / "comm").write_text("llama-server\n")
    (entry / "stat").write_text("1234 (llama-server) " + " ".join(["S"] + ["0"] * 18 + ["123"]))
    args = ["llama-server", "--model", str(gguf), "--alias", "local-model", "--host", "127.0.0.1",
            "--port", "8080", "--parallel", "1", "--n-gpu-layers", "0", "--threads", "4", "--ctx-size", "4096"]
    (entry / "cmdline").write_bytes(("\0".join(args) + "\0").encode())
    meta = server_metadata(1234, gguf, proc_root=proc)
    assert meta["start_ticks"] == 123 and meta["threads"] == 4 and meta["context_size"] == 4096
    wrong = tmp_path / "wrong.gguf"
    wrong.write_bytes(content)
    with pytest.raises(ValueError):
        server_metadata(1234, wrong, proc_root=proc)
