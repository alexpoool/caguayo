"""Caché compartida de respuestas HTTP mediante Redis.

Las claves incluyen tenant, sesión, ruta, query y una versión de caché por
base de datos. Las escrituras incrementan esa versión para invalidar datos
sin mezclar empresas ni depender de borrar claves individuales.
"""

from __future__ import annotations

import hashlib
import json
import logging
from typing import Optional

from redis.asyncio import Redis
from redis.exceptions import RedisError

from src.core.config import settings
from src.database.connection import get_current_db

logger = logging.getLogger(__name__)

CACHEABLE_ROUTE_SEGMENTS = frozenset(
    {
        "clientes",
        "proveedores",
        "facturas",
        "facturas-servicio",
        "contratos",
        "suplementos",
        "liquidaciones",
        "liquidaciones-servicio",
        "realizadores",
        "persona-etapa",
        "persona-liquidacion",
        "convenios",
        "anexos",
        "suplentes",
        "proyectos-servicio",
        "proyecto",
        "servicios",
        "pagos-factura-servicio",
        "ofertas",
        "ventas-efectivo",
        "ofertas-tienda",
        "etapas",
        "tareas-etapa",
        "solicitudes",
        "monedas",
        "productos",
    }
)

_redis_client: Optional[Redis] = None


def _client() -> Optional[Redis]:
    global _redis_client
    if not settings.REDIS_URL:
        return None
    if _redis_client is None:
        try:
            _redis_client = Redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=0.5,
                socket_timeout=0.5,
                health_check_interval=30,
            )
        except (RedisError, OSError, ValueError) as exc:
            logger.warning("REDIS_URL inválida; se desactiva la caché: %s", exc)
            return None
    return _redis_client


def is_cacheable_path(path: str) -> bool:
    """Solo cachea recursos de negocio conocidos; excluye auth y endpoints dinámicos."""
    segments = {segment for segment in path.strip("/").split("/") if segment}
    return bool(segments.intersection(CACHEABLE_ROUTE_SEGMENTS))


def build_cache_key(
    database: str,
    authorization: str,
    path: str,
    query: str,
    version: str,
) -> str:
    """Construye una clave opaca y aislada por empresa y sesión autenticada."""
    session_hash = hashlib.sha256(authorization.encode("utf-8")).hexdigest()
    request_hash = hashlib.sha256(
        f"{path}?{query}".encode("utf-8")
    ).hexdigest()
    return f"caguayo:http:v1:{database}:{version}:{session_hash}:{request_hash}"


async def get_response_cache_key(
    authorization: str, path: str, query: str
) -> Optional[str]:
    if not authorization.startswith("Bearer "):
        return None
    database = get_current_db()
    client = _client()
    if not database or client is None:
        return None
    try:
        version = await client.get(f"caguayo:cache:version:{database}") or "0"
        return build_cache_key(database, authorization, path, query, version)
    except (RedisError, OSError) as exc:
        logger.debug("Redis no disponible; se omite la caché: %s", exc)
        return None


async def get_cached_response(key: str):
    client = _client()
    if client is None:
        return None
    try:
        payload = await client.get(key)
        if payload is None:
            return None
        decoded = json.loads(payload)
        return decoded["body"], decoded.get("headers", {})
    except (RedisError, OSError, ValueError, KeyError, TypeError) as exc:
        logger.debug("No se pudo leer la caché Redis: %s", exc)
        return None


async def store_cached_response(key: str, body: str, headers: dict[str, str]) -> None:
    client = _client()
    if client is None:
        return
    try:
        payload = json.dumps(
            {"body": body, "headers": headers},
            ensure_ascii=False,
            separators=(",", ":"),
        )
        await client.set(key, payload, ex=settings.CACHE_TTL_SECONDS)
    except (RedisError, OSError, TypeError, ValueError) as exc:
        logger.debug("No se pudo guardar la caché Redis: %s", exc)


async def invalidate_current_database_cache() -> None:
    database = get_current_db()
    client = _client()
    if not database or client is None:
        return
    try:
        await client.incr(f"caguayo:cache:version:{database}")
    except (RedisError, OSError) as exc:
        logger.debug("No se pudo invalidar la caché Redis: %s", exc)


async def close_redis_client() -> None:
    global _redis_client
    client = _redis_client
    _redis_client = None
    if client is not None:
        try:
            await client.aclose()
        except (RedisError, OSError) as exc:
            logger.debug("No se pudo cerrar Redis limpiamente: %s", exc)
