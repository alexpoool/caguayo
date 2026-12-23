"""Operaciones explícitas de mantenimiento local. No borra bases ni ejecuta ETL al arrancar."""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import os
import re
import secrets
import subprocess
import sys
import time

import dev


def local_config():
    env, url = dev.config()
    if url.host not in ("localhost", "127.0.0.1", "::1") or url.query:
        raise RuntimeError("Mantenimiento permitido únicamente en PostgreSQL local.")
    return env, url


def safe_name(name):
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}", name):
        raise RuntimeError("Nombre de base no admitido.")
    if name in {"postgres", "template0", "template1"}:
        raise RuntimeError("No se permite modificar bases del sistema.")
    return name


def ensure_stopped():
    if dev.port_busy(8000) or any(dev.owned(e) for e in dev.read_state().values()):
        raise RuntimeError("Detén los servidores y otras escrituras antes del mantenimiento.")


def confirm(message, expected):
    if not sys.stdin.isatty() or input(f"{message}\nEscribe {expected}: ") != expected:
        raise RuntimeError("Operación cancelada.")


def migration_env(env, url, name):
    return dict(env, AUTH_DATABASE=name, KAFKA_ENABLED="false", SQL_ECHO="false",
                DATABASE_URL=url.set(database=name).render_as_string(hide_password=False))


def bootstrap(env, url):
    """Sólo inicializa bases nuevas o realmente vacías; no siembra bases existentes."""
    import bcrypt
    import psycopg2
    from psycopg2 import sql

    ensure_stopped()
    names = [safe_name(n) for n in dev.databases(env)]
    confirm("Se crearán las bases que falten y se inicializarán las vacías.", "CREAR")
    for name in names:
        with contextlib.closing(psycopg2.connect(
            host=url.host, port=url.port or 5432, user=url.username,
            password=url.password, dbname="postgres", connect_timeout=5,
        )) as conn:
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM pg_database WHERE datname=%s", (name,))
                if not cur.fetchone():
                    cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        with contextlib.closing(psycopg2.connect(
            host=url.host, port=url.port or 5432, user=url.username,
            password=url.password, dbname=name, connect_timeout=5,
        )) as conn:
            with conn.cursor() as cur:
                cur.execute("""SELECT EXISTS (
                    SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                    WHERE n.nspname NOT IN ('pg_catalog','information_schema')
                    AND n.nspname NOT LIKE 'pg_%'
                    AND c.relkind IN ('r','p','v','m','S','f')
                )""")
                occupied = cur.fetchone()[0]
        if occupied:
            dev.say(f"[!] {name}: existente; se conserva sin cambios. Usa doctor/migrate.")
            continue
        child = migration_env(env, url, name)
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"],
                       cwd=dev.BACKEND, env=child, check=True)
        tables, versions = dev.inspect_database(url, name)
        if not dev.TABLES <= tables or versions != dev.alembic_heads():
            raise RuntimeError(f"Esquema no verificado en {name}")
        password = secrets.token_urlsafe(18)
        password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        child.update(ADMIN_DB_HOST=url.host, ADMIN_DB_PORT=str(url.port or 5432),
                     ADMIN_DB_USER=url.username, ADMIN_DB_PASSWORD=url.password or "",
                     ADMIN_DEFAULT_PASSWORD_HASH=password_hash)
        # Guardar la contraseña generada privadamente antes de sembrar, sin imprimirla.
        credential = dev.STATE / f"bootstrap-{name}-{secrets.token_hex(6)}.txt"
        with credential.open("x") as output:
            output.write("alias: admin\npassword: " + password + "\n")
        subprocess.run([sys.executable, "-m", "scripts.init_catalogs", name],
                       cwd=dev.BACKEND, env=child, check=True)
        subprocess.run([sys.executable, "-m", "scripts.init_office", name],
                       cwd=dev.BACKEND, env=child, check=True)
        dev.say(f"[OK] {name}: credenciales iniciales en {credential} (archivo privado)")
    return 0 if dev.doctor(env, url) else 1


def etl(env, url, name, commit):
    safe_name(name)
    if name != env["CENTRAL_DATABASE"]:
        raise RuntimeError("ETL limitado a CENTRAL_DATABASE configurada.")
    tables, versions = dev.inspect_database(url, name)
    if not dev.TABLES <= tables or versions != dev.alembic_heads():
        raise RuntimeError("Aplica y verifica primero las migraciones del esquema.")
    child = dict(env, PG_HOST=url.host, PG_USER=url.username,
                 PG_PASSWORD=url.password or "", PG_DB=name, DB_PORT=str(url.port or 5432),
                 PG_PORT=str(url.port or 5432))
    if commit:
        ensure_stopped()
        confirm("ETL escribe por lotes; un fallo puede dejar cambios parciales. "
                "Ejecuta primero etl en simulación y revisa sus resultados.", name)
        dev.backup_database(url, name)
    args = [sys.executable, "main.py"] + (["--commit"] if commit else [])
    subprocess.run(args, cwd=dev.ROOT / "etl", env=child, check=True)
    return 0


def wait_database(env, url, timeout):
    """Espera el servicio; no arranca PostgreSQL ni reintenta escrituras."""
    deadline = time.monotonic() + timeout
    while True:
        try:
            dev.inspect_database(url, env["AUTH_DATABASE"])
            dev.say("[OK] PostgreSQL accesible")
            return 0
        except Exception:
            if time.monotonic() >= deadline:
                raise RuntimeError("PostgreSQL no disponible en el plazo indicado.") from None
            time.sleep(2)


def main():
    os.umask(0o077)
    dev.STATE.mkdir(mode=0o700, exist_ok=True)
    parser = argparse.ArgumentParser(description="Mantenimiento local seguro")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("bootstrap")
    mig = sub.add_parser("migrate")
    mig.add_argument("database")
    et = sub.add_parser("etl")
    et.add_argument("database")
    et.add_argument("--commit", action="store_true")
    wait = sub.add_parser("wait-db")
    wait.add_argument("--timeout", type=int, default=60)
    args = parser.parse_args()
    try:
        env, url = local_config()
        if args.action == "wait-db":
            if not 1 <= args.timeout <= 600:
                raise RuntimeError("Timeout permitido: 1-600 segundos.")
            return wait_database(env, url, args.timeout)
        with (dev.STATE / "lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if args.action == "bootstrap":
                return bootstrap(env, url)
            if args.action == "migrate":
                dev.migrate(safe_name(args.database))
                return 0
            return etl(env, url, args.database, args.commit)
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        dev.say(f"[ERROR] {exc}" if isinstance(exc, RuntimeError) else
                f"[ERROR] {type(exc).__name__}: revisa la configuración y los mensajes anteriores.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
