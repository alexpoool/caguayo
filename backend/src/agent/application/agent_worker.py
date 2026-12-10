"""Worker explícito, sin token persistido ni dependencia de Kafka."""
import asyncio
from contextlib import suppress

from src.agent.application.grounded_orchestrator import GroundedOrchestrator
from src.agent.domain.tools import ToolDenied
from src.agent.infrastructure.erp_tool_source import ErpToolSource


async def process_one(queue, orchestrator):
    job = await queue.claim()
    if job is None:
        return False
    try:
        identity = await queue.job_identity(job)
        from src.database.connection import _current_db
        context = _current_db.set(queue.tenant)
        try:
            source = ErpToolSource(token=identity.token, tenant_id=queue.tenant,
                                   user_id=identity.user_id)
            result = await orchestrator.run(job["question"], source=source,
                                            reference_date=job["reference_date"])
        finally:
            _current_db.reset(context)
        await queue.finish(job, result=result)
    except asyncio.CancelledError:
        # Si el proceso muere abruptamente, vence el lease; no repetir la inferencia.
        with suppress(Exception):
            await queue.finish(job, error_code="interrupted")
        raise
    except ToolDenied:
        await queue.finish(job, error_code="access_denied")
    except Exception:
        await queue.finish(job, error_code="execution_failed")
    return True


async def run_worker(queue, provider, **orchestrator_options):
    orchestrator = GroundedOrchestrator(provider=provider, **orchestrator_options)
    while True:
        if not await process_one(queue, orchestrator):
            await asyncio.sleep(1)
