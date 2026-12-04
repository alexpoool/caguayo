"""Benchmark de inferencia local. Solo preguntas sintéticas, sin ERP ni base de datos."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import statistics
import time
from datetime import datetime, timezone
from uuid import uuid4

from src.agent.domain.contracts import ChatMessage, GenerationOptions, LLMError, LLMProvider
from src.agent.infrastructure.factory import create_llm_provider
from src.core.config import Settings

CASES = (
    ("saludo", "Responde con un saludo breve en español."),
    ("calculo", "Si hay 12 cajas y cada caja tiene 5 productos, ¿cuántos productos hay?"),
    ("resumen", "Resume en una oración: Una empresa ficticia organiza sus productos y contratos en un sistema de gestión."),
)
SYSTEM = "Responde en español, de manera breve. No inventes datos externos."


def messages(prompt: str) -> list[ChatMessage]:
    return [ChatMessage(role="system", content=SYSTEM), ChatMessage(role="user", content=prompt)]


def sha256_file(path: Path) -> str:
    with path.open("rb") as file:
        if file.read(4) != b"GGUF":
            raise ValueError("El archivo no es GGUF.")
        file.seek(0)
        digest = hashlib.file_digest(file, "sha256")
    return digest.hexdigest()


def proc_sample(pid: int) -> dict:
    """Métricas Linux de un proceso, no de todo el árbol ni de todo el sistema."""
    proc = Path("/proc") / str(pid)
    raw = (proc / "stat").read_text()
    fields = raw[raw.rindex(")") + 2:].split()
    status = (proc / "status").read_text().splitlines()
    rss = next(int(line.split()[1]) for line in status if line.startswith("VmRSS:"))
    mem = Path("/proc/meminfo").read_text().splitlines()
    available = next(int(line.split()[1]) for line in mem if line.startswith("MemAvailable:"))
    return {
        "start": fields[19],
        "cpu_seconds": (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK"),
        "rss_mib": rss / 1024,
        "available_mib": available / 1024,
    }


async def measure(provider: LLMProvider, prompt: str, options: GenerationOptions,
                  pid: int | None = None, identity: str | None = None) -> dict:
    samples: list[dict] = []
    sample_error = False

    def sample():
        nonlocal sample_error
        if pid is None or sample_error:
            return
        try:
            item = proc_sample(pid)
            if item["start"] != identity:
                raise ValueError("PID reutilizado")
            samples.append(item)
        except (OSError, ValueError, IndexError, StopIteration):
            sample_error = True

    async def monitor():
        while True:
            await asyncio.sleep(0.25)
            sample()

    sample()
    start = time.perf_counter()
    task = asyncio.create_task(monitor()) if pid is not None else None
    try:
        response = await provider.generate(messages(prompt), options)
        elapsed = time.perf_counter() - start
        tokens = response.usage.completion_tokens if response.usage else None
        result = {
            "ok": True,
            "latency_ms": round(response.latency_ms, 3),
            "wall_ms": round(elapsed * 1000, 3),
            "prompt_tokens": response.usage.prompt_tokens if response.usage else None,
            "completion_tokens": tokens,
            "end_to_end_tokens_per_s": round(tokens / elapsed, 3) if tokens is not None and elapsed > 0 else None,
            "finish_reason": response.finish_reason.value,
        }
    except LLMError as exc:
        elapsed = time.perf_counter() - start
        result = {"ok": False, "error": type(exc).__name__, "wall_ms": round(elapsed * 1000, 3)}
    finally:
        sample()
        if task is not None:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    if pid is not None:
        valid = not sample_error and len(samples) >= 2
        result.update({
            "resource_samples": len(samples),
            "resource_sampling_ok": valid,
            "server_peak_sampled_rss_mib": round(max(s["rss_mib"] for s in samples), 2) if valid else None,
            "system_min_sampled_available_mib": round(min(s["available_mib"] for s in samples), 2) if valid else None,
            "server_mean_cpu_percent_one_core": round(
                (samples[-1]["cpu_seconds"] - samples[0]["cpu_seconds"]) / elapsed * 100, 2
            ) if valid and elapsed > 0 else None,
        })
    return result


def summarize(rows: list[dict]) -> dict:
    ok = [r for r in rows if r["ok"]]
    latencies = sorted(r["latency_ms"] for r in ok)
    rates = [r["end_to_end_tokens_per_s"] for r in ok if r["end_to_end_tokens_per_s"] is not None]
    rss = [r["server_peak_sampled_rss_mib"] for r in rows if r.get("server_peak_sampled_rss_mib") is not None]
    cpu = [r["server_mean_cpu_percent_one_core"] for r in ok if r.get("server_mean_cpu_percent_one_core") is not None]
    mem = [r["system_min_sampled_available_mib"] for r in rows if r.get("system_min_sampled_available_mib") is not None]
    return {
        "requests": len(rows),
        "successful": len(ok),
        "failed": len(rows) - len(ok),
        "usage_reported": len(rates),
        "p50_latency_ms": round(statistics.median(latencies), 3) if latencies else None,
        "p95_nearest_rank_ms": latencies[math.ceil(0.95 * len(latencies)) - 1] if latencies else None,
        "mean_end_to_end_tokens_per_s": round(statistics.mean(rates), 3) if rates else None,
        "server_peak_sampled_rss_mib": max(rss) if rss else None,
        "server_mean_cpu_percent_one_core": round(statistics.mean(cpu), 2) if cpu else None,
        "system_min_sampled_available_mib": min(mem) if mem else None,
    }


async def benchmark(provider: LLMProvider, options: GenerationOptions, repetitions: int,
                    pid: int | None = None) -> dict:
    if not 1 <= repetitions <= 10:
        raise ValueError("Repeticiones: 1 a 10.")
    identity = proc_sample(pid)["start"] if pid is not None else None
    warmup = await measure(provider, "Di hola.", options, pid, identity)
    rows = []
    if warmup["ok"]:
        for repetition in range(1, repetitions + 1):
            for name, prompt in CASES:
                result = await measure(provider, prompt, options, pid, identity)
                rows.append({"case": name, "repetition": repetition, **result})
                if not result["ok"] or (pid is not None and not result["resource_sampling_ok"]):
                    # No repetir automáticamente una operación que puede seguir en el servidor.
                    return {"warmup": warmup, "samples": rows, "summary": summarize(rows), "completed": False}
    complete = warmup["ok"] and (pid is None or warmup["resource_sampling_ok"])
    return {"warmup": warmup, "samples": rows, "summary": summarize(rows), "completed": complete}


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model-file", type=Path, required=True, help="GGUF declarado por el operador")
    p.add_argument("--server-pid", type=int, required=True, help="PID impreso por scripts/llm.sh")
    p.add_argument("--repetitions", type=int, choices=range(1, 11), default=2)
    p.add_argument("--max-tokens", type=int, choices=range(1, 257), default=64)
    p.add_argument("--profile", choices=["isolated", "erp"], default="isolated")
    p.add_argument("--server-version", required=True, help="Versión/commit del binario de llama.cpp")
    p.add_argument("--threads", type=int, choices=range(1, 5), default=2)
    p.add_argument("--context-size", type=int, choices=[1024, 2048, 4096], default=2048)
    return p


def main() -> int:
    args = parser().parse_args()
    try:
        config = Settings()
        if config.LLM_PROVIDER != "llama.cpp":
            raise ValueError("El benchmark requiere LLM_PROVIDER=llama.cpp, no mock.")
        if args.server_pid <= 1:
            raise ValueError("PID inválido.")
        # Comprobar identidad básica; la asociación PID/modelo es declarada por el operador.
        comm = (Path("/proc") / str(args.server_pid) / "comm").read_text().strip()
        if comm != "llama-server":
            raise ValueError("El PID no pertenece a llama-server.")
        model_sha = sha256_file(args.model_file)
        options = GenerationOptions(temperature=0, max_tokens=args.max_tokens)
        provider = create_llm_provider(config)
        report = asyncio.run(benchmark(provider, options, args.repetitions, args.server_pid))
        report.update({
            "schema_version": 1, "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "suite": "synthetic-es-v1", "profile": args.profile,
            "model": config.LLM_MODEL, "declared_gguf": args.model_file.name,
            "declared_gguf_sha256": model_sha, "declared_server_version": args.server_version,
            "declared_threads": args.threads, "declared_context_size": args.context_size,
            "options": options.model_dump(), "repetitions": args.repetitions,
            "timeout_seconds": config.LLM_TIMEOUT_SECONDS,
            "host": {"architecture": platform.machine(), "kernel": platform.release(),
                     "logical_cpus": os.cpu_count(), "python": platform.python_version()},
        })
        os.umask(0o077)
        folder = Path(__file__).resolve().parents[2] / ".dev" / "llm"
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        output = folder / f"benchmark-{uuid4().hex}.json"
        with output.open("x", encoding="utf-8") as file:
            json.dump(report, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.write("\n")
        print(json.dumps(report["summary"], indent=2, ensure_ascii=False))
        print(f"Informe: {output}")
        if not report["completed"]:
            print("Benchmark incompleto: revisa warmup/samples en el informe.")
            return 1
        return 0
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        print(f"Benchmark no ejecutado: {type(exc).__name__}. Revisa PID, modelo y configuración.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
