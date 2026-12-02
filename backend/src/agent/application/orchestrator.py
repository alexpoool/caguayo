"""Orquestador conversacional básico, independiente de Kafka y PostgreSQL."""
import asyncio

from src.agent.application.context_builder import build_context
from src.agent.domain.context import (
    AgentContextError, AgentContextSource, AgentError, AgentExecutionError,
    AgentRequest, AgentResult, AgentTimeoutError, ConversationContext,
)
from src.agent.domain.contracts import GenerationOptions, LLMError, LLMProvider, LLMResponse


class AgentOrchestrator:
    def __init__(
        self, *, provider: LLMProvider, source: AgentContextSource,
        options: GenerationOptions, history_limit: int = 8,
        max_input_chars: int = 8000, timeout_seconds: float = 130,
    ) -> None:
        if not 0 <= history_limit <= 20 or not 1 <= max_input_chars <= 80_000:
            raise AgentContextError("Límites de contexto inválidos.")
        if not 1 <= timeout_seconds <= 660:
            raise AgentContextError("Tiempo máximo de ejecución inválido.")
        self._provider = provider
        self._source = source
        self._options = options
        self._history_limit = history_limit
        self._max_input_chars = max_input_chars
        self._timeout = timeout_seconds
        # Compartir una instancia por proceso; no es un lock entre workers.
        self._slot = asyncio.Semaphore(1)

    async def run(self, request: AgentRequest) -> AgentResult:
        if not isinstance(request, AgentRequest):
            raise AgentContextError("Solicitud interna inválida.")
        try:
            # Incluye cola, lectura de contexto e inferencia en el mismo plazo.
            async with asyncio.timeout(self._timeout):
                async with self._slot:
                    snapshot = await self._source.load_authorized(
                        request, history_limit=self._history_limit,
                    )
                    if not isinstance(snapshot, ConversationContext):
                        raise AgentContextError("La fuente devolvió un contexto inválido.")
                    messages, used = build_context(
                        request, snapshot, history_limit=self._history_limit,
                        max_input_chars=self._max_input_chars,
                    )
                    response = await self._provider.generate(messages, self._options)
                    if not isinstance(response, LLMResponse):
                        raise AgentExecutionError("El proveedor devolvió una respuesta inválida.")
                    return AgentResult(request=request, response=response, history_used=used)
        except TimeoutError:
            raise AgentTimeoutError("Tiempo máximo de ejecución del agente agotado.") from None
        except (AgentError, LLMError):
            raise
        except Exception:
            raise AgentExecutionError("No se pudo completar la solicitud del agente.") from None
        # CancelledError se propaga; el contexto async libera el slot.
