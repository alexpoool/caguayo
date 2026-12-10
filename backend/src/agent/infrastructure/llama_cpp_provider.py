"""Adaptador HTTP local de chat completions, sin SDK externo del proveedor."""
import asyncio
import json
from time import perf_counter
from urllib.parse import urlsplit

import httpx
from pydantic import ValidationError

from src.agent.domain.contracts import (
    ChatMessage, GenerationOptions, LLMConfigurationError, LLMResponse,
    LLMResponseError, LLMTimeoutError, LLMUnavailableError, TokenUsage,
    validate_messages,
)

MAX_RESPONSE_BYTES = 256 * 1024


class LlamaCppProvider:
    def __init__(
        self, *, base_url: str, model: str, timeout_seconds: float = 120,
        max_input_chars: int = 8000, transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        try:
            url = urlsplit(base_url)
            port = url.port
            valid = (url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}
                     and url.username is None and url.password is None
                     and not url.query and not url.fragment and url.path.rstrip("/") == "/v1"
                     and port != 0)
        except ValueError:
            valid = False
        if not valid or not model.strip() or len(model) > 200:
            raise LLMConfigurationError("Se requiere un endpoint HTTP local /v1 y un modelo válido.")
        if not 1 <= timeout_seconds <= 600 or not 1 <= max_input_chars <= 80_000:
            raise LLMConfigurationError("Límites de inferencia inválidos.")
        self.endpoint = base_url.rstrip("/") + "/chat/completions"
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_input_chars = max_input_chars
        self._transport = transport  # Transporte inyectable para pruebas sin red.

    async def generate(self, messages: list[ChatMessage], options: GenerationOptions) -> LLMResponse:
        validate_messages(messages, self.max_input_chars)
        payload = {
            "model": self.model,
            "messages": [m.model_dump(mode="json") for m in messages],
            **options.model_dump(exclude={"output_schema"}),
            "stream": False,
        }
        if options.output_schema is not None:
            payload["response_format"] = {"type": "json_object", "schema": options.output_schema}
        started = perf_counter()
        try:
            async with asyncio.timeout(self.timeout_seconds):
                async with httpx.AsyncClient(
                    timeout=httpx.Timeout(self.timeout_seconds, connect=min(5, self.timeout_seconds)),
                    trust_env=False, follow_redirects=False, transport=self._transport,
                ) as client:
                    async with client.stream("POST", self.endpoint, json=payload) as response:
                        if response.status_code in (408, 504):
                            raise LLMTimeoutError("El servidor local agotó el tiempo de inferencia.")
                        if response.status_code == 429 or response.status_code >= 500:
                            raise LLMUnavailableError("El servidor local no está disponible.")
                        if response.status_code != 200:
                            raise LLMResponseError("El servidor local rechazó la solicitud.")
                        body = bytearray()
                        async for chunk in response.aiter_bytes():
                            if len(body) + len(chunk) > MAX_RESPONSE_BYTES:
                                raise LLMResponseError("La respuesta excede el tamaño permitido.")
                            body.extend(chunk)
        except (TimeoutError, httpx.TimeoutException):
            raise LLMTimeoutError("Tiempo máximo de inferencia agotado.") from None
        except httpx.RequestError:
            raise LLMUnavailableError("No se pudo comunicar con el servidor local.") from None
        try:
            data = json.loads(body)
            choice = data["choices"][0]
            message = choice["message"]
            if message["role"] != "assistant" or message.get("tool_calls"):
                raise ValueError("Respuesta no textual")
            usage = TokenUsage.model_validate(data["usage"]) if data.get("usage") is not None else None
            return LLMResponse(content=message["content"], finish_reason=choice["finish_reason"],
                               usage=usage, latency_ms=(perf_counter() - started) * 1000)
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, ValidationError):
            raise LLMResponseError("Respuesta de inferencia inválida o no soportada.") from None
