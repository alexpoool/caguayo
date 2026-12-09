"""Arranque manual del worker experimental: no crea tablas ni inicia servicios."""
import asyncio

from src.agent.application.agent_worker import run_worker
from src.agent.infrastructure.agent_queue import PostgresAgentQueue, valid_tenant
from src.agent.infrastructure.factory import create_llm_provider
from src.core.config import settings


async def main():
    if not settings.AGENT_ENABLED or not valid_tenant(settings.AGENT_TEST_TENANT):
        raise SystemExit("Habilite únicamente un tenant experimental.")
    queue = PostgresAgentQueue(settings.AGENT_TEST_TENANT)
    try:
        await run_worker(
            queue, create_llm_provider(), structured_output=settings.AGENT_STRUCTURED_OUTPUT,
            retry_invalid=settings.AGENT_RETRY_INVALID,
            hybrid_generation=settings.AGENT_HYBRID_GENERATION,
        )
    finally:
        await queue.engine.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    except Exception:
        raise SystemExit("Worker detenido por error de infraestructura.") from None
