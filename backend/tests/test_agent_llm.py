import asyncio
import json

import httpx
import pytest
from pydantic import ValidationError

from src.agent.domain.contracts import (
    ChatMessage, ChatRole, FinishReason, GenerationOptions, LLMConfigurationError,
    LLMInputError, LLMResponseError, LLMTimeoutError, LLMUnavailableError,
)
from src.agent.infrastructure.factory import create_llm_provider, generation_options
from src.agent.infrastructure.llama_cpp_provider import LlamaCppProvider, MAX_RESPONSE_BYTES
from src.agent.infrastructure.mock_provider import MockLLMProvider
from src.core.config import Settings


MESSAGES = [ChatMessage(role=ChatRole.SYSTEM, content="Responde en español"),
            ChatMessage(role=ChatRole.USER, content="Hola")]
OPTIONS = GenerationOptions()


def provider(handler, **kwargs):
    return LlamaCppProvider(base_url="http://127.0.0.1:8080/v1", model="test-model",
                            transport=httpx.MockTransport(handler), **kwargs)


def completion(**changes):
    return {"choices": [{"message": {"role": "assistant", "content": "Hola"},
                         "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 8, "completion_tokens": 2}, **changes}


@pytest.mark.asyncio
async def test_serialization_and_usage():
    def handler(request):
        assert str(request.url) == "http://127.0.0.1:8080/v1/chat/completions"
        assert request.method == "POST"
        assert json.loads(request.content) == {
            "model": "test-model", "messages": [m.model_dump(mode="json") for m in MESSAGES],
            "temperature": 0.2, "max_tokens": 256, "stream": False,
        }
        return httpx.Response(200, json=completion())
    result = await provider(handler).generate(MESSAGES, OPTIONS)
    assert result.content == "Hola"
    assert result.finish_reason == FinishReason.STOP
    assert result.usage.completion_tokens == 2
    assert result.latency_ms >= 0


@pytest.mark.asyncio
async def test_length_and_optional_usage():
    data = completion(usage=None)
    data["choices"][0]["finish_reason"] = "length"
    response = await provider(lambda _: httpx.Response(200, json=data)).generate(MESSAGES, OPTIONS)
    assert response.finish_reason == FinishReason.LENGTH
    assert response.usage is None


@pytest.mark.parametrize("url", ["https://example.com/v1", "http://192.168.1.2/v1",
                                  "http://user:pass@localhost/v1", "http://localhost/v1?q=1",
                                  "http://localhost/v2", "http://localhost:abc/v1"])
def test_reject_nonlocal_or_invalid_endpoint(url):
    with pytest.raises(LLMConfigurationError):
        LlamaCppProvider(base_url=url, model="test")


@pytest.mark.parametrize("options", [{"temperature": -1}, {"temperature": float("nan")},
                                      {"max_tokens": 0}, {"max_tokens": 2049}])
def test_invalid_options(options):
    with pytest.raises(ValidationError):
        GenerationOptions(**options)


def test_invalid_message():
    with pytest.raises(ValidationError):
        ChatMessage(role="user", content="   ")
    with pytest.raises(ValidationError):
        ChatMessage(role="tool", content="Hola")


@pytest.mark.asyncio
@pytest.mark.parametrize("messages", [[], MESSAGES[:1], MESSAGES[::-1],
                                      [MESSAGES[-1], MESSAGES[0], MESSAGES[-1]]])
async def test_invalid_context_never_calls_http(messages):
    def handler(_):
        pytest.fail("No debe realizarse ninguna petición")
    with pytest.raises(LLMInputError):
        await provider(handler).generate(messages, OPTIONS)


@pytest.mark.asyncio
async def test_input_budget():
    with pytest.raises(LLMInputError):
        await MockLLMProvider(max_input_chars=2).generate(MESSAGES, OPTIONS)


@pytest.mark.asyncio
@pytest.mark.parametrize("status,error", [(400, LLMResponseError), (302, LLMResponseError),
                                           (429, LLMUnavailableError), (503, LLMUnavailableError),
                                           (504, LLMTimeoutError)])
async def test_safe_http_errors(status, error):
    with pytest.raises(error) as exc:
        await provider(lambda _: httpx.Response(status, text="secreto")).generate(MESSAGES, OPTIONS)
    assert "secreto" not in str(exc.value)


@pytest.mark.asyncio
@pytest.mark.parametrize("body", [b"not json", b"{}", b'{"choices": []}',
                                  json.dumps(completion(choices=[{"message": {"role": "assistant", "content": "x", "tool_calls": [{}]}, "finish_reason": "stop"}])).encode(),
                                  json.dumps(completion(choices=[{"message": {"role": "assistant", "content": " "}, "finish_reason": "stop"}])).encode()])
async def test_invalid_response(body):
    with pytest.raises(LLMResponseError):
        await provider(lambda _: httpx.Response(200, content=body)).generate(MESSAGES, OPTIONS)


@pytest.mark.asyncio
async def test_response_budget():
    with pytest.raises(LLMResponseError):
        await provider(lambda _: httpx.Response(200, content=b"x" * (MAX_RESPONSE_BYTES + 1))).generate(MESSAGES, OPTIONS)


@pytest.mark.asyncio
@pytest.mark.parametrize("exception,error", [(httpx.ConnectError, LLMUnavailableError),
                                               (httpx.ReadTimeout, LLMTimeoutError)])
async def test_transport_error(exception, error):
    def handler(request):
        raise exception("secreto", request=request)
    with pytest.raises(error) as exc:
        await provider(handler).generate(MESSAGES, OPTIONS)
    assert "secreto" not in str(exc.value)


@pytest.mark.asyncio
async def test_total_timeout():
    async def handler(_):
        await asyncio.sleep(5)
        return httpx.Response(200, json=completion())
    with pytest.raises(LLMTimeoutError):
        await provider(handler, timeout_seconds=1).generate(MESSAGES, OPTIONS)


@pytest.mark.asyncio
async def test_cancellation_propagates():
    entered = asyncio.Event()
    async def handler(_):
        entered.set()
        await asyncio.sleep(10)
    task = asyncio.create_task(provider(handler).generate(MESSAGES, OPTIONS))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


@pytest.mark.asyncio
async def test_mock_and_factory():
    config = Settings(LLM_PROVIDER="mock", LLM_MAX_TOKENS=128)
    mock = create_llm_provider(config)
    assert isinstance(mock, MockLLMProvider)
    assert "simulada" in (await mock.generate(MESSAGES, generation_options(config))).content
    assert generation_options(config).max_tokens == 128
    assert isinstance(create_llm_provider(Settings(LLM_PROVIDER="llama.cpp")), LlamaCppProvider)
    with pytest.raises(LLMConfigurationError):
        create_llm_provider(Settings(LLM_PROVIDER="unsupported"))
