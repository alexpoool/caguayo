"""Pruebas del harness, sin servidor, modelo ni PostgreSQL."""
import pytest

from scripts.benchmark_llm import benchmark, sha256_file, summarize, CASES
from src.agent.domain.contracts import GenerationOptions, LLMUnavailableError
from src.agent.infrastructure.mock_provider import MockLLMProvider


def test_sha256_validates_gguf(tmp_path):
    path = tmp_path / "fixture.gguf"
    path.write_bytes(b"GGUFfake")
    assert len(sha256_file(path)) == 64
    path.write_bytes(b"wrong")
    with pytest.raises(ValueError):
        sha256_file(path)


def test_summary_excludes_failed_latency_and_missing_usage():
    rows = [
        {"ok": True, "latency_ms": 10, "end_to_end_tokens_per_s": 2},
        {"ok": True, "latency_ms": 30, "end_to_end_tokens_per_s": None},
        {"ok": False, "wall_ms": 999},
    ]
    result = summarize(rows)
    assert result["successful"] == 2
    assert result["failed"] == 1
    assert result["p50_latency_ms"] == 20
    assert result["p95_nearest_rank_ms"] == 30
    assert result["mean_end_to_end_tokens_per_s"] == 2
    assert result["usage_reported"] == 1
    assert result["server_peak_sampled_rss_mib"] is None


def test_empty_summary():
    assert summarize([])["p95_nearest_rank_ms"] is None


@pytest.mark.asyncio
async def test_warmup_excluded_and_sequential():
    report = await benchmark(MockLLMProvider(), GenerationOptions(), 2)
    assert report["completed"]
    assert report["warmup"]["ok"]
    assert len(report["samples"]) == 2 * len(CASES)
    assert report["summary"]["requests"] == 6
    assert report["summary"]["usage_reported"] == 0
    assert all("content" not in r and "prompt" not in r for r in report["samples"])


@pytest.mark.asyncio
async def test_warmup_failure_aborts():
    class Failure:
        async def generate(self, messages, options):
            raise LLMUnavailableError("secret")
    report = await benchmark(Failure(), GenerationOptions(), 2)
    assert not report["completed"]
    assert report["warmup"]["error"] == "LLMUnavailableError"
    assert report["samples"] == []


@pytest.mark.asyncio
async def test_measured_failure_stops_without_retry():
    class FailureAfterWarmup:
        calls = 0
        async def generate(self, messages, options):
            self.calls += 1
            if self.calls > 1:
                raise LLMUnavailableError("secret")
            return await MockLLMProvider().generate(messages, options)
    provider = FailureAfterWarmup()
    report = await benchmark(provider, GenerationOptions(), 2)
    assert not report["completed"]
    assert provider.calls == 2
    assert report["summary"]["failed"] == 1
