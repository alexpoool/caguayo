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
    assert not is_cacheable_path("/health")
    assert not is_cacheable_path("/auth/login")
