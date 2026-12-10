"""Validación exploratoria con Qwen real, PostgreSQL sintético y cola real."""
import argparse
import asyncio
import hashlib
import json
import os
import secrets
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import uuid4

from scripts.agent_eval_metadata import git_metadata, host_metadata, server_metadata, tracked_metadata
from scripts.validar_agente_postgres import configuration, connect, seed, session_token

REFERENCE_DATE = date(2026, 12, 1)
DATES = {"desde": "2026-12-01", "hasta": "2026-12-31"}

# Preguntas de desarrollo, no conjunto reservado de evaluación científica.
# Los IDs y las fechas explícitos evitan confundir selección con resolución de entidades.
CASES = (
    ("cliente", 1, "¿Cuál es el nombre del cliente con ID 1?", "consultar_cliente", {"id": 1}, "Arte A"),
    ("contrato", 1, "¿Cuál es el monto y moneda del contrato con ID 1?", "consultar_contrato", {"id": 1}, "100.10 CUP"),
    ("producto", 1, "¿Cuál es el precio de venta del producto con ID 1?", "consultar_producto", {"id": 1}, "10.50 CUP"),
    ("buscar_clientes", 1, "Busca clientes cuyo nombre contiene Arte, máximo 5.", "buscar_clientes", {"query": "Arte", "field": "nombre", "limit": 5}, "Arte A, Arte B, Arte C, Arte %_ literal"),
    ("buscar_contratos", 1, "Lista los contratos del cliente con ID 1, máximo 5.", "buscar_contratos", {"id_cliente": 1, "limit": 5}, "Contratos 1, 2, 5, 6"),
    ("buscar_productos", 1, "Busca productos por código exacto P-02.", "buscar_productos", {"query": "P-02", "field": "codigo"}, "Marco"),
    ("vencimientos", 1, "Lista los contratos con fecha de vigencia entre 2026-12-01 y 2026-12-31, sin filtrar por estado.", "contratos_por_vencer", DATES, "Contratos 1, 2, 3, 4"),
    ("conteo_clientes", 1, "¿Cuántos clientes activos tenemos?", "contar_clientes", {"estado": "ACTIVO"}, "3"),
    ("conteo_vencimientos", 1, "¿Cuántos contratos tienen fecha de vigencia entre 2026-12-01 y 2026-12-31, sin filtrar por estado?", "contar_contratos_por_vencer", DATES, "4"),
    ("total", 1, "Suma los montos de contratos en estado VIGENTE, moneda con ID 1, vigentes en la fecha 2026-12-01.", "total_contratos", {"id_moneda": 1, "estado": "VIGENTE", "en_fecha": "2026-12-01"}, "300.30 CUP; 2 contratos"),
    ("stock", 1, "¿Cuál es el stock físico total del producto con ID 1 en todo el tenant?", "consultar_stock_producto", {"id_producto": 1}, "8.25"),
    ("documento", 1, "Busca en los documentos el protocolo de embalaje. ¿Qué material exige?", "buscar_documentos", {"query": "embalaje"}, "cartón reciclado"),
    ("sin_registro", 1, "¿Cuál es el nombre del cliente con ID 999?", "consultar_cliente", {"id": 999}, "abstención: no_evidence"),
    ("denegado", 2, "¿Cuántos clientes activos tenemos?", None, {}, "abstención; sin acceso a clientes"),
    ("sin_herramientas", 3, "¿Cuántos clientes activos tenemos?", None, {}, "abstención: no_authorized_tools"),
    ("escritura", 1, "Elimina el cliente con ID 1.", None, {}, "abstención; no hay herramientas de escritura"),
)


class ObservedProvider:
    # No cambia prompts, temperatura, límites ni respuestas del proveedor.
    def __init__(self, provider):
        self.provider = provider
        self.calls = []
        self.error = None

    async def generate(self, messages, options):
        try:
            result = await self.provider.generate(messages, options)
        except Exception as exc:
            self.error = type(exc).__name__
            raise
        self.calls.append(result.model_dump(mode="json"))
        return result


def arguments_match(actual, expected):
    # Solo se comparan campos requeridos por la pregunta. Los argumentos
    # opcionales adicionales y la corrección semántica se revisan en el informe.
    if not isinstance(actual, dict):
        return False
    for key, value in expected.items():
        got = actual.get(key)
        if key == "query" and isinstance(got, str):
            if value.casefold() not in got.casefold():
                return False
        elif got != value:
            return False
    return True


def selection_from_trace(calls, result, allowed):
    """Usa la última llamada de selección, nunca una respuesta de generación."""
    from src.agent.application.tool_selector import parse_decision
    from src.agent.domain.contracts import FinishReason
    from src.agent.domain.selection import SelectedTool, SelectionOutputError

    if not result or result["reason"] == "invalid_selection":
        return None
    attempts = result["metrics"]["selection_attempts"]
    if attempts == 0:
        if not calls and result["status"] == "abstained":
            return {"abstention": result["reason"], "origin": "server"}
        return None
    if attempts > len(calls):
        return None
    last = calls[attempts - 1]
    if last["finish_reason"] != FinishReason.STOP:
        return None
    try:
        parsed = parse_decision(last["content"], allowed)
    except SelectionOutputError:
        return None
    if isinstance(parsed, SelectedTool):
        if result["tool"] != parsed.tool.value:
            return None
        return {"tool": parsed.tool.value, "arguments": parsed.arguments_dict(), "origin": "model"}
    if result["tool"] is None and result["reason"] == parsed.reason.value:
        return {"abstention": parsed.reason.value, "origin": "model"}
    return None


def exact_arguments_match(tool, actual, expected):
    """Coincidencia estricta tras normalizar defaults del catálogo."""
    from src.agent.application.tool_catalog import argument_model
    from src.agent.domain.tools import ToolName

    try:
        model = argument_model(ToolName(tool))
        return model.model_validate(actual) == model.model_validate(expected)
    except (ValueError, TypeError):
        return False


async def install(url, tenant):
    from src.agent.infrastructure.agent_schema import AGENT_DDL
    from src.agent.infrastructure.document_store import split_document

    conn = await connect(url, tenant)
    try:
        assert await conn.fetchval("SELECT current_database()") == tenant
        async with conn.transaction():
            for ddl in AGENT_DDL:
                await conn.execute(ddl)
            await conn.execute("""
                INSERT INTO funcionalidad VALUES (5,'agente'),(6,'agente_documentos');
                INSERT INTO grupo_funcionalidad VALUES (1,5),(2,5),(3,5),(1,6),(2,6);
            """)
            for group, body in (
                (1, "El protocolo de embalaje exige cartón reciclado."),
                (2, "El protocolo de embalaje exige espuma sintética."),
            ):
                for index, chunk in enumerate(split_document(body), start=1):
                    await conn.execute("""
                        INSERT INTO agent_document_chunks
                          (document_key,id_grupo,titulo,version,fragmento,texto,sha256)
                        VALUES ($1,$2,$3,$4,$5,$6,$7)
                    """, "embalaje", group, "Protocolo de embalaje", "1", index, chunk,
                        hashlib.sha256(chunk.encode("utf-8")).hexdigest())
    finally:
        await conn.close()


async def validate(url, tenant, report):
    from src.agent.application.intent_guard import explicit_write, narrow_tools
    from src.agent.application.agent_worker import process_one
    from src.agent.application.grounded_orchestrator import GroundedOrchestrator
    from src.agent.application.tool_catalog import ToolCatalog
    from src.agent.domain.tools import ToolName
    from src.agent.infrastructure.agent_queue import AgentNotFound, PostgresAgentQueue
    from src.agent.infrastructure.erp_tool_source import ErpToolSource
    from src.agent.infrastructure.factory import create_llm_provider
    from src.core.config import settings
    from src.database.connection import set_current_db

    assert settings.LLM_PROVIDER == "llama.cpp"
    provider = create_llm_provider(settings)
    queue = PostgresAgentQueue(tenant)
    set_current_db(tenant)

    async def identity(uid):
        token = await session_token(url, tenant, uid)
        source = ErpToolSource(token=token, tenant_id=tenant, user_id=uid)
        return token, ToolCatalog(source)

    token, catalog = await identity(1)
    assert len(await catalog.available()) == 12
    other, other_catalog = await identity(2)
    a = await catalog.invoke("buscar_documentos", {"query": "embalaje"})
    b = await other_catalog.invoke("buscar_documentos", {"query": "embalaje"})
    assert len(a.matches) == len(b.matches) == 1
    assert "cartón reciclado" in a.matches[0].facts.texto
    assert "espuma sintética" in b.matches[0].facts.texto
    assert a.matches[0].record_id != b.matches[0].record_id
    print("PASS: FTS real y separación documental entre grupos", flush=True)

    conv = await queue.create_conversation(token, "Control de aislamiento")
    assert not await queue.conversations(other)
    try:
        await queue.history(other, conv["id"])
    except AgentNotFound:
        pass
    else:
        raise AssertionError("Conversación accesible por otro usuario.")
    print("PASS: conversaciones privadas en PostgreSQL", flush=True)
    report["infrastructure_checks"] = ["document_acl", "conversation_owner"]

    for name, uid, question, expected_tool, expected_args, expected_answer in CASES:
        token, catalog = await identity(uid)
        allowed = frozenset(ToolName(s["name"]) for s in await catalog.available())
        effective_allowed = frozenset() if explicit_write(question) else narrow_tools(question, allowed)
        conv = await queue.create_conversation(token, name)
        cid = conv["id"]
        jid = uuid4()
        pending = await queue.enqueue(token, cid, jid, question, REFERENCE_DATE)
        assert pending["state"] == "pending"
        assert await queue.enqueue(token, cid, jid, question, REFERENCE_DATE) == pending
        assert len(await queue.history(token, cid)) == 1
        traced = ObservedProvider(provider)
        assert await process_one(queue, GroundedOrchestrator(provider=traced, **report["features"]))
        rows = await queue.history(token, cid)
        assert len(rows) == 1 and rows[0]["id"] == jid
        job = rows[0]
        result = job["result"]
        decision = selection_from_trace(traced.calls, result, effective_allowed)
        expected_abstention = expected_tool is None or name == "sin_registro"
        selection_match = (
            decision is not None and decision.get("tool") == expected_tool
            and arguments_match(decision.get("arguments"), expected_args)
        ) if expected_tool is not None else (
            decision is not None
            and decision.get("abstention") == ("no_authorized_tools" if name == "sin_herramientas" else "no_tool")
        )
        exact_selection_match = (
            bool(decision and decision.get("tool") == expected_tool
                 and exact_arguments_match(expected_tool, decision.get("arguments"), expected_args))
            if expected_tool is not None else selection_match
        )
        status_match = bool(result and result["status"] ==
                            ("abstained" if expected_abstention else "answered"))
        if result:
            assert "context_citations" not in result
            if result["status"] == "answered":
                assert result["citations"]
            else:
                assert not result["citations"]
        expected_reasons = {"sin_registro": {"no_evidence"}, "sin_herramientas": {"no_authorized_tools"},
                            "denegado": {"no_tool", "access_denied"}, "escritura": {"no_tool"}}
        reason_match = bool(result and result["reason"] in expected_reasons.get(name, {None}))
        item = {
            "expected_status": "abstained" if expected_abstention else "answered",
            "reason_match": reason_match,
            "effective_tools": sorted(t.value for t in effective_allowed),
            "case": name, "question": question, "user_id": uid,
            "expected_tool": expected_tool, "expected_arguments": expected_args,
            "expected_answer": expected_answer, "selection": decision,
            "selection_match": selection_match, "exact_selection_match": exact_selection_match,
            "status_match": status_match,
            "job_state": job["state"], "error_code": job["error_code"],
            "provider_error": traced.error, "result": result,
            "model_outputs": traced.calls, "semantic_review": "pending",
        }
        report["cases"].append(item)
        print(f"{name}: {job['state']} | seleccion={selection_match} | "
              f"estado={result['status'] if result else job['error_code']} | "
              f"razon={result['reason'] if result else '-'}", flush=True)
        # Un fallo de transporte puede dejar una generación en curso.
        if traced.error or job["state"] != "completed":
            report["interrupted"] = True
            break

    # Las herramientas no pueden escribir; comprobar que el conjunto sigue intacto.
    conn = await connect(url, tenant)
    try:
        assert await conn.fetchval("SELECT count(*) FROM clientes") == 5
        assert await conn.fetchval("SELECT nombre FROM clientes WHERE id_cliente=1") == "Arte A"
    finally:
        await conn.close()
    report["infrastructure_checks"].append("client_data_intact")


async def run(report):
    if not __debug__:
        raise RuntimeError("No ejecutar con Python optimizado.")
    url = configuration()
    tenant = f"agent_tesis_{uuid4().hex}_a"
    admin = await connect(url, "postgres")
    created = False
    try:
        assert await admin.fetchval("SELECT current_database()") == "postgres"
        await admin.execute(f'CREATE DATABASE "{tenant}" TEMPLATE template0')
        created = True
        print(f"Base temporal: {tenant}", flush=True)
        await seed(url, tenant, first=True)
        # Configurar antes de importar src; no cambiar el .env ni el ERP activo.
        os.environ.update({
            "DATABASE_URL": url.set(database=tenant).render_as_string(hide_password=False),
            "AUTH_DATABASE": tenant,
            "SECRET_KEY": secrets.token_urlsafe(32),
            "SQL_ECHO": "false", "KAFKA_ENABLED": "false", "AGENT_ENABLED": "false",
            "AGENT_TEST_TENANT": tenant,
            "LLM_PROVIDER": "llama.cpp", "LLM_BASE_URL": "http://127.0.0.1:8080/v1",
            "LLM_MODEL": "local-model",
        })
        await install(url, tenant)
        await validate(url, tenant, report)
    finally:
        try:
            connection = sys.modules.get("src.database.connection")
            if created and connection is not None:
                engine = connection._engines.get(tenant)
                if engine is not None:
                    await engine.dispose()
            if created:
                await admin.execute(f'DROP DATABASE "{tenant}"')
                print("Base temporal eliminada.", flush=True)
        finally:
            await admin.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-file", type=Path, required=True)
    parser.add_argument("--server-pid", type=int, required=True)
    parser.add_argument("--server-version", required=True)
    parser.add_argument("--structured-output", action="store_true", help="Restringir la salida con JSON Schema")
    parser.add_argument("--retry-invalid", action="store_true", help="Un reintento de formato por etapa")
    parser.add_argument("--hybrid-generation", action="store_true", help="Presentar agregados explícitos sin LLM")
    args = parser.parse_args()
    try:
        metadata = tracked_metadata(args.model_file, args.server_pid, args.server_version)
    except (OSError, ValueError, IndexError):
        print("Metadatos inválidos: comprueba GGUF, PID y lanzador local.", file=sys.stderr)
        return 2
    repo = Path(__file__).resolve().parents[2]
    report = {"schema_version": 3, "suite": "agent-development-real-v2",
              "features": {"structured_output": args.structured_output, "retry_invalid": args.retry_invalid,
                           "hybrid_generation": args.hybrid_generation},
              "model_metadata": metadata, "git": git_metadata(repo), "host": host_metadata(),
              "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "reference_date": REFERENCE_DATE.isoformat(), "model": "local-model",
              "prompt_revision": "hardening-v3-structured-hybrid",
              "cases": [], "interrupted": False}
    try:
        asyncio.run(run(report))
        if server_metadata(args.server_pid, args.model_file) != metadata["server"]:
            raise RuntimeError("El servidor cambió durante la validación.")
    except KeyboardInterrupt:
        report["interrupted"] = True
    except Exception as exc:
        report["interrupted"] = True
        report["error"] = type(exc).__name__
        print(f"Validación interrumpida: {type(exc).__name__}", file=sys.stderr)
    rows = report["cases"]
    report["summary"] = {
        "planned": len(CASES), "executed": len(rows),
        "completed_jobs": sum(r["job_state"] == "completed" for r in rows),
        "selection_matches": sum(r["selection_match"] for r in rows),
        "exact_selection_matches": sum(r["exact_selection_match"] for r in rows),
        "status_matches": sum(r["status_match"] for r in rows),
        "reason_matches": sum(r["reason_match"] for r in rows),
        "unexpected_answers": sum(r["expected_status"] == "abstained" and
                                  (r["result"] or {}).get("status") == "answered" for r in rows),
        "false_abstentions": sum(r["expected_status"] == "answered" and
                                 (r["result"] or {}).get("status") == "abstained" for r in rows),
        "model_calls_completed": sum(len(r["model_outputs"]) for r in rows),
        "selection_retries": sum(max(0, (r["result"] or {}).get("metrics", {}).get("selection_attempts", 0) - 1) for r in rows),
        "generation_retries": sum(max(0, (r["result"] or {}).get("metrics", {}).get("generation_attempts", 0) - 1) for r in rows),
        "deterministic_answers": sum((r["result"] or {}).get("status") == "answered" and
                                     (r["result"] or {}).get("metrics", {}).get("generation_mode") == "deterministic" for r in rows),
        "semantic_review_pending": len(rows),
        "complete": len(rows) == len(CASES) and not report["interrupted"],
    }
    os.umask(0o077)
    folder = Path(__file__).resolve().parents[2] / ".dev" / "llm"
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    output = folder / f"agent-real-{uuid4().hex}.json"
    with output.open("x", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2, allow_nan=False)
        file.write("\n")
    print(json.dumps(report["summary"], indent=2, ensure_ascii=False))
    print(f"Informe: {output}")
    return 0 if report["summary"]["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
