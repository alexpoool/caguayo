"""La cadena completa de Alembic debe aplicarse sobre una base vacía real.

Crea una base temporal desechable, ejecuta ``alembic upgrade head`` sin atajos
de bootstrap, comprueba que la cadena real llegó a la única cabeza y que los
catálogos se inicializan después de forma explícita e idempotente.

También comprueba que una base preexistente sin ``alembic_version`` se rechaza
y nunca se trata como vacía ni se marca con stamp automático.
"""
from __future__ import annotations

import os
import subprocess
import sys
import uuid
from pathlib import Path

import psycopg2
from alembic.config import Config
from alembic.script import ScriptDirectory
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

BACKEND = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND / ".env")

TABLAS_LEGADAS = {
    "certificacion",
    "cuenta",
    "especialidades_artisticas",
    "movimiento",
    "productos_en_liquidacion",
    "tipo_movimiento",
    "ventas",
}


def _admin_params():
    url = make_url(os.environ.get("DATABASE_URL") or os.environ["ADMIN_DATABASE_URL"])
    return {
        "host": os.environ.get("ADMIN_DB_HOST") or url.host or "127.0.0.1",
        "port": int(os.environ.get("ADMIN_DB_PORT") or url.port or 5432),
        "user": os.environ.get("ADMIN_DB_USER") or url.username or "postgres",
        "password": os.environ.get("ADMIN_DB_PASSWORD")
        if os.environ.get("ADMIN_DB_PASSWORD") is not None
        else (url.password or ""),
    }, url


def _crear_base(params) -> str:
    db_name = f"caguayo_migracion_test_{uuid.uuid4().hex[:8]}"
    admin = psycopg2.connect(dbname="postgres", **params)
    admin.autocommit = True
    try:
        with admin.cursor() as cur:
            cur.execute(f'CREATE DATABASE "{db_name}"')
    finally:
        admin.close()
    return db_name


def _eliminar_base(params, db_name: str) -> None:
    admin = psycopg2.connect(dbname="postgres", **params)
    admin.autocommit = True
    try:
        with admin.cursor() as cur:
            cur.execute(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE datname = %s AND pid <> pg_backend_pid()",
                (db_name,),
            )
            cur.execute(f'DROP DATABASE IF EXISTS "{db_name}"')
    finally:
        admin.close()


def _env_alembic(params, url, db_name: str) -> dict[str, str]:
    env = dict(os.environ)
    env.update(
        {
            "DATABASE_URL": url.set(database=db_name).render_as_string(
                hide_password=False
            ),
            "AUTH_DATABASE": db_name,
            "SECRET_KEY": env.get("SECRET_KEY", "test-secret"),
            "KAFKA_ENABLED": "false",
            "SQL_ECHO": "false",
            "ADMIN_DB_HOST": str(params["host"]),
            "ADMIN_DB_PORT": str(params["port"]),
            "ADMIN_DB_USER": str(params["user"]),
            "ADMIN_DB_PASSWORD": str(params["password"] or ""),
        }
    )
    return env


def _query(params, db_name: str, sql: str, args=()):
    conn = psycopg2.connect(dbname=db_name, **params)
    try:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchall()
    finally:
        conn.close()


def test_cadena_alembic_y_catalogos_desde_base_vacia():
    params, url = _admin_params()
    db_name = _crear_base(params)

    try:
        env = _env_alembic(params, url, db_name)
        result = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=BACKEND,
            env=env,
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert result.returncode == 0, result.stdout + result.stderr

        script = ScriptDirectory.from_config(Config(str(BACKEND / "alembic.ini")))
        expected_head = script.get_heads()[0]
        versiones = _query(params, db_name, "SELECT version_num FROM alembic_version")
        assert [row[0] for row in versiones] == [expected_head]

        tablas = {
            row[0]
            for row in _query(
                params,
                db_name,
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'public'",
            )
        }
        assert TABLAS_LEGADAS <= tablas, TABLAS_LEGADAS - tablas

        # La migración genérica es no-op: los catálogos base no se siembran
        # durante la cadena de migraciones.
        assert _query(params, db_name, "SELECT COUNT(*) FROM provincia")[0][0] == 0

        catalogs = subprocess.run(
            [sys.executable, "-m", "scripts.init_catalogs", db_name],
            cwd=BACKEND,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert catalogs.returncode == 0, catalogs.stdout + catalogs.stderr

        counts = {
            tabla: _query(params, db_name, f"SELECT COUNT(*) FROM {tabla}")[0][0]
            for tabla in ("moneda", "provincia", "municipio", "grupo", "funcionalidad")
        }
        assert counts["moneda"] >= 3
        assert counts["provincia"] == 16
        assert counts["municipio"] > 150
        assert counts["grupo"] >= 2
        assert counts["funcionalidad"] > 0

        repeated = subprocess.run(
            [sys.executable, "-m", "scripts.init_catalogs", db_name],
            cwd=BACKEND,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert repeated.returncode == 0, repeated.stdout + repeated.stderr
        counts_repeated = {
            tabla: _query(params, db_name, f"SELECT COUNT(*) FROM {tabla}")[0][0]
            for tabla in ("moneda", "provincia", "municipio", "grupo", "funcionalidad")
        }
        assert counts_repeated == counts
    finally:
        _eliminar_base(params, db_name)


def test_base_preexistente_sin_alembic_version_se_rechaza():
    params, url = _admin_params()
    db_name = _crear_base(params)

    try:
        conn = psycopg2.connect(dbname=db_name, **params)
        conn.autocommit = True
        try:
            with conn.cursor() as cur:
                cur.execute("CREATE TABLE legacy_sin_version (id INTEGER PRIMARY KEY)")
        finally:
            conn.close()

        env = _env_alembic(params, url, db_name)
        result = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=BACKEND,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert result.returncode != 0
        salida = result.stdout + result.stderr
        assert "alembic_version" in salida
        assert "preexistente" in salida.lower()

        tablas = {
            row[0]
            for row in _query(
                params,
                db_name,
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'public'",
            )
        }
        assert "legacy_sin_version" in tablas
        assert "alembic_version" not in tablas
    finally:
        _eliminar_base(params, db_name)
