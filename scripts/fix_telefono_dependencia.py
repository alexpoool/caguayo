"""Corrige el doble prefijo ``53+...`` en ``dependencia.telefono``.

Uso:
    backend/.venv/bin/python scripts/fix_telefono_dependencia.py
    backend/.venv/bin/python scripts/fix_telefono_dependencia.py --commit

Sin ``--commit`` solo muestra las filas afectadas (simulación).
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


def connection_url() -> str:
    load_dotenv(ROOT / "backend" / ".env")
    url = os.environ["DATABASE_URL"]
    for prefix in ("postgresql+asyncpg://", "postgresql+psycopg://"):
        url = url.replace(prefix, "postgresql://", 1)
    return url


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", action="store_true", help="Aplica el cambio")
    args = parser.parse_args()

    conn = psycopg2.connect(connection_url())
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id_dependencia, nombre, telefono "
                    "FROM dependencia WHERE telefono LIKE '53+%' "
                    "ORDER BY id_dependencia"
                )
                filas = cur.fetchall()
                if not filas:
                    print("Sin teléfonos con doble prefijo.")
                    return 0

                for id_dependencia, nombre, telefono in filas:
                    print(f"id={id_dependencia} nombre={nombre!r} telefono={telefono!r}")

                if not args.commit:
                    print("Simulación. Usa --commit para aplicar.")
                    return 0

                cur.execute(
                    "UPDATE dependencia "
                    "SET telefono = substring(telefono from 3) "
                    "WHERE telefono LIKE '53+%'"
                )
                print(f"Filas actualizadas: {cur.rowcount}")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
