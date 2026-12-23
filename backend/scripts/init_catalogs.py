"""Inicializa los catálogos base de forma idempotente y separada de Alembic.

Uso:
    uv run python -m scripts.init_catalogs <db_name>
    uv run python -m scripts.init_catalogs   # usa DATABASE_URL

Requiere que el esquema ya exista (``alembic upgrade head``). No crea tablas,
no marca revisiones y puede ejecutarse varias veces sin duplicar datos.
"""

from __future__ import annotations

import argparse
import os
import re
import sys

import sqlalchemy as sa
from dotenv import load_dotenv
from sqlalchemy import inspect
from sqlalchemy.engine import URL, make_url

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.catalog_seed import TABLAS_CATALOGO, seed_catalog_data

load_dotenv()


def _validar_nombre_bd(db_name: str) -> str:
    if not db_name or len(db_name) > 63 or not re.fullmatch(r"[A-Za-z0-9_]+", db_name):
        raise ValueError(f"Nombre de base de datos inválido: {db_name!r}")
    return db_name


def _database_url(db_name: str | None, db_url: str | None = None) -> URL:
    if db_url:
        return make_url(db_url).set(drivername="postgresql+psycopg2")
    if db_name is None:
        raw_url = os.getenv("DATABASE_URL")
        if not raw_url:
            raise RuntimeError(
                "Indica una base de datos o define DATABASE_URL para init_catalogs."
            )
        return make_url(raw_url).set(drivername="postgresql+psycopg2")

    _validar_nombre_bd(db_name)
    return URL.create(
        "postgresql+psycopg2",
        username=os.getenv("ADMIN_DB_USER", "postgres"),
        password=os.getenv("ADMIN_DB_PASSWORD") or None,
        host=os.getenv("ADMIN_DB_HOST", "localhost"),
        port=int(os.getenv("ADMIN_DB_PORT", "5432")),
        database=db_name,
    )


def init_catalogs(
    db_name: str | None = None, db_url: str | None = None
) -> dict[str, int]:
    """Inserta catálogos base si faltan y devuelve el conteo de tablas clave."""
    engine = sa.create_engine(_database_url(db_name, db_url))
    try:
        tablas = set(inspect(engine).get_table_names())
        faltantes = sorted(set(TABLAS_CATALOGO) - tablas)
        if faltantes:
            raise RuntimeError(
                "El esquema aún no está migrado; faltan tablas de catálogo: "
                + ", ".join(faltantes)
                + ". Ejecuta primero 'alembic upgrade head'."
            )
        with engine.begin() as conn:
            seed_catalog_data(conn)
        with engine.connect() as conn:
            return {
                tabla: conn.execute(sa.text(f"SELECT COUNT(*) FROM {tabla}")).scalar_one()
                for tabla in ("moneda", "provincia", "municipio", "grupo", "funcionalidad")
            }
    finally:
        engine.dispose()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="init_catalogs",
        description="Inicializa catálogos base idempotentes sobre un esquema migrado.",
    )
    parser.add_argument(
        "db_name",
        nargs="?",
        help="Nombre de la base a inicializar (si se omite, usa DATABASE_URL)",
    )
    args = parser.parse_args(argv)

    try:
        counts = init_catalogs(args.db_name)
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    print("Catálogos base inicializados:")
    for tabla, total in counts.items():
        print(f"  - {tabla}: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
