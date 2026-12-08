import pytest

from src.core import redis_cache
from src.core.redis_cache import build_cache_key, is_cacheable_path


def test_cache_key_isolated_by_database_and_session():
    key = build_cache_key("empresa_a", "Bearer token-a", "/api/v1/clientes", "limit=100", "3")
    assert "empresa_a" in key
    assert "token-a" not in key
    assert key != build_cache_key("empresa_b", "Bearer token-a", "/api/v1/clientes", "limit=100", "3")
    assert key != build_cache_key("empresa_a", "Bearer token-b", "/api/v1/clientes", "limit=100", "3")


def test_cache_key_changes_with_query_and_version():
    base = build_cache_key("empresa", "Bearer token", "/api/v1/clientes", "limit=100", "1")
    assert base != build_cache_key("empresa", "Bearer token", "/api/v1/clientes", "limit=200", "1")
    assert base != build_cache_key("empresa", "Bearer token", "/api/v1/clientes", "limit=100", "2")


def test_only_business_catalog_and_list_routes_are_cacheable():
    assert is_cacheable_path("/api/v1/clientes")
    assert is_cacheable_path("/api/v1/proyectos/realizadores")
    assert is_cacheable_path("/api/v1/persona-etapa")
    assert is_cacheable_path("/api/v1/proyecto")
    assert not is_cacheable_path("/health")
    assert not is_cacheable_path("/auth/login")

class FakeRedis:
    def __init__(self):
        self.values = {}
        self.expirations = {}

    async def get(self, key):
        return self.values.get(key)

    async def set(self, key, value, ex=None):
        self.values[key] = value
        self.expirations[key] = ex

    async def incr(self, key):
        value = int(self.values.get(key, "0")) + 1
        self.values[key] = str(value)
        return value


@pytest.mark.asyncio
async def test_cache_roundtrip_preserves_headers_and_ttl(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(redis_cache, "_client", lambda: fake)

    await redis_cache.store_cached_response("cache-key", '{"items":[]}', {"X-Total-Count": "0"})

    assert await redis_cache.get_cached_response("cache-key") == (
        '{"items":[]}',
        {"X-Total-Count": "0"},
    )
    assert fake.expirations["cache-key"] == redis_cache.settings.CACHE_TTL_SECONDS


@pytest.mark.asyncio
async def test_write_invalidates_only_current_tenant_version(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(redis_cache, "_client", lambda: fake)
    monkeypatch.setattr(redis_cache, "get_current_db", lambda: "tenant_a")

    await redis_cache.invalidate_current_database_cache()

    assert fake.values["caguayo:cache:version:tenant_a"] == "1"
