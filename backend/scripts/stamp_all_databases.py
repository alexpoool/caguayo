"""Detecta bases sin ``alembic_version`` sin marcar revisiones automáticamente.

Este script ya NO ejecuta ``alembic stamp``: una base con tablas y sin historia
Alembic requiere conciliación manual, y una base vacía debe migrarse con
``alembic upgrade head``.

Uso:
    uv run python -m scripts.stamp_all_databases [--dry-run]

Se conserva el nombre del comando por compatibilidad, pero su conducta es de
diagnóstico y no modifica ninguna base.
"""

from __future__ import annotations

import argparse
import os
import sys

import psycopg2
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

load_dotenv()


def _connect_admin():
    return psycopg2.connect(
        host=os.getenv("ADMIN_DB_HOST", "localhost"),
        port=int(os.getenv("ADMIN_DB_PORT", 5432)),
        user=os.getenv("ADMIN_DB_USER", "postgres"),
        password=os.getenv("ADMIN_DB_PASSWORD"),
        dbname=os.getenv("ADMIN_DB_NAME", "postgres"),
        client_encoding="utf8",
    )


def _connect(db_name: str):
    return psycopg2.connect(
        host=os.getenv("ADMIN_DB_HOST", "localhost"),
        port=int(os.getenv("ADMIN_DB_PORT", 5432)),
        user=os.getenv("ADMIN_DB_USER", "postgres"),
        password=os.getenv("ADMIN_DB_PASSWORD"),
        dbname=db_name,
        client_encoding="utf8",
    )


def get_all_databases() -> list[str]:
    """Obtiene todas las bases de datos excepto las del sistema."""
    excluded = {"postgres", "template0", "template1"}
    with _connect_admin() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT datname FROM pg_database "
            "WHERE datistemplate = false AND datname NOT IN %s "
            "ORDER BY datname",
            (tuple(excluded),),
        )
        dbs = [row[0] for row in cur.fetchall()]
        cur.close()
    return dbs


def has_alembic_version(db_name: str) -> bool:
    """Verifica si una BD tiene la tabla alembic_version."""
    try:
        with _connect(db_name) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT 1 FROM information_schema.tables "
                "WHERE table_schema = 'public' AND table_name = 'alembic_version'"
            )
            exists = cur.fetchone() is not None
            cur.close()
        return exists
    except Exception:
        return False


def get_alembic_version(db_name: str) -> str | None:
    """Obtiene la versión actual de alembic en una BD."""
    try:
        with _connect(db_name) as conn:
            cur = conn.cursor()
            cur.execute("SELECT version_num FROM alembic_version")
            row = cur.fetchone()
            cur.close()
        return row[0] if row else None
    except Exception:
        return None


def _has_public_tables(db_name: str) -> bool:
    try:
        with _connect(db_name) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT 1 FROM information_schema.tables "
                "WHERE table_schema = 'public' LIMIT 1"
            )
            exists = cur.fetchone() is not None
            cur.close()
        return exists
    except Exception:
        return False


def stamp_database(db_name: str, dry_run: bool = False) -> dict:
    """Diagnostica una base; nunca ejecuta stamp ni modifica el esquema."""
    result = {"db": db_name, "status": "unknown", "version": None, "error": None}

    if has_alembic_version(db_name):
        result["status"] = "already_stamped"
        result["version"] = get_alembic_version(db_name)
        return result

    if _has_public_tables(db_name):
        result["status"] = "manual_required"
        result["error"] = (
            "Base preexistente sin alembic_version; requiere conciliación manual "
            "(no se hace stamp automático)."
        )
        return result

    result["status"] = "empty_not_stamped"
    result["error"] = "Base vacía; aplica 'alembic upgrade head'."
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="stamp_all_databases",
        description="Detecta bases sin alembic_version; no ejecuta stamp automático.",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Modo de solo diagnóstico (el comando ya no modifica bases)",
    )
    parser.parse_args(argv)

    print("=" * 60)
    print("==> Buscando bases de datos...")
    print("=" * 60)

    databases = get_all_databases()
    print(f"Encontradas {len(databases)} bases de datos: {', '.join(databases)}")
    print()

    results = []
    for db in databases:
        result = stamp_database(db)
        results.append(result)

        icon = {
            "already_stamped": "✓",
            "manual_required": "!",
            "empty_not_stamped": "~",
            "error": "✗",
            "unknown": "?",
        }.get(result["status"], "?")

        version_str = f" (v{result['version']})" if result["version"] else ""
        error_str = f" ERROR: {result['error']}" if result["error"] else ""

        print(f"  {icon} {result['db']}: {result['status']}{version_str}{error_str}")

    print()
    print("=" * 60)
    summary = {}
    for r in results:
        summary[r["status"]] = summary.get(r["status"], 0) + 1

    parts = [f"{count} {status}" for status, count in summary.items()]
    print(f"Resumen: {', '.join(parts)}")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
