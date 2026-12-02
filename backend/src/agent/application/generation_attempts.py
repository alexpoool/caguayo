"""Reintentos de formato sin reciclar salidas no confiables ni ampliar permisos."""
from dataclasses import dataclass

from src.agent.domain.contracts import ChatMessage, ChatRole, LLMResponse, TokenUsage


@dataclass
class AttemptStats:
    attempts: int = 0
    latency_ms: float = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    complete_usage: bool = True

    def add(self, response):
        self.attempts += 1
        if not isinstance(response, LLMResponse):
            self.complete_usage = False
            return
        self.latency_ms += response.latency_ms
        if response.usage is None:
            self.complete_usage = False
        else:
            self.prompt_tokens += response.usage.prompt_tokens
            self.completion_tokens += response.usage.completion_tokens

    @property
    def usage(self):
        if not self.attempts or not self.complete_usage:
            return None
        return TokenUsage(prompt_tokens=self.prompt_tokens, completion_tokens=self.completion_tokens)


def retry_messages(messages: list[ChatMessage], budget: int) -> list[ChatMessage]:
    """No incorporar el texto inválido del modelo al nuevo prompt."""
    suffix = "\nEl formato anterior fue inválido. Devuelve únicamente el JSON exigido."
    first = messages[0]
    if first.role != ChatRole.SYSTEM or sum(len(m.content) for m in messages) + len(suffix) > budget:
        return messages
    return [ChatMessage(role=ChatRole.SYSTEM, content=first.content + suffix), *messages[1:]]
