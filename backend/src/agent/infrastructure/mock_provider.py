"""Proveedor determinista para pruebas; no ejecuta inferencia ni consulta datos."""
from src.agent.domain.contracts import (
    ChatMessage, FinishReason, GenerationOptions, LLMResponse, validate_messages,
)


class MockLLMProvider:
    def __init__(self, *, content: str = "Respuesta simulada (sin inferencia real).",
                 max_input_chars: int = 8000) -> None:
        self.response = LLMResponse(content=content, finish_reason=FinishReason.STOP, latency_ms=0)
        self.max_input_chars = max_input_chars

    async def generate(self, messages: list[ChatMessage], options: GenerationOptions) -> LLMResponse:
        validate_messages(messages, self.max_input_chars)
        return self.response
