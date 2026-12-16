"""Launcher local de Caguayo. No ejecuta migraciones ni mata procesos ajenos al arrancar."""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
STATE = ROOT / ".dev"
PID_FILE = STATE / "processes.json"
COMPOSE = ROOT / "deploy" / "compose.kafka.tesis.yml"
TABLES = {"conversaciones", "conversacion_participantes", "mensajes", "mensajeria_outbox"}
SERVICES = {"backend": (8000, "/health"), "frontend": (5173, "/")}
HTTP = build_opener(ProxyHandler({}))


def say(message):
    print(message, flush=True)


def require(*commands):
    missing = [c for c in commands if not shutil.which(c)]
    if missing:
        raise RuntimeError("Faltan herramientas: " + ", ".join(missing))


def alembic_heads():
    """Devuelve las revisiones head reales del historial Alembic."""
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    script = ScriptDirectory.from_config(Config(str(BACKEND / "alembic.ini")))
    heads = script.get_heads()
    if not heads:
        raise RuntimeError("No se encontró ninguna revisión Alembic en backend/alembic.")
    return set(heads)


def config():
    from dotenv import dotenv_values
    from sqlalchemy.engine import URL, make_url

    # Las variables del shell prevalecen; la raíz gana sobre backend/.env.
    env = {**dotenv_values(BACKEND / ".env"), **dotenv_values(ROOT / ".env"), **os.environ}
    env = {k: v for k, v in env.items() if v is not None}
    for key in ("AUTH_DATABASE", "CENTRAL_DATABASE", "SECRET_KEY"):
        if not env.get(key):
            raise RuntimeError(f"Define {key} en .env")
    if env["SECRET_KEY"] in {"change-me-to-a-random-64-char-string", "change-me-in-production"}:
        raise RuntimeError("Configura un SECRET_KEY de desarrollo; no uses el ejemplo.")
    if env.get("DATABASE_URL"):
        url = make_url(env["DATABASE_URL"])
    else:
        for key in ("POSTGRES_USER", "POSTGRES_PASSWORD"):
            if not env.get(key):
                raise RuntimeError(f"Define DATABASE_URL o {key} en backend/.env")
        url = URL.create(
            "postgresql+asyncpg", username=env["POSTGRES_USER"],
            password=env["POSTGRES_PASSWORD"], host=env.get("POSTGRES_HOST", "127.0.0.1"),
            port=int(env.get("DB_PORT", "5432")), database=env["AUTH_DATABASE"],
        )
    if url.get_backend_name() != "postgresql" or url.database != env["AUTH_DATABASE"]:
        raise RuntimeError("DATABASE_URL debe apuntar a AUTH_DATABASE en PostgreSQL.")
    url = url.set(drivername="postgresql+asyncpg")
    env["DATABASE_URL"] = url.render_as_string(hide_password=False)
    env.setdefault("SQL_ECHO", "false")
    env.setdefault("KAFKA_ENABLED", "false")
    return env, url


def databases(env):
    return list(dict.fromkeys((env["AUTH_DATABASE"], env["CENTRAL_DATABASE"])))


def inspect_database(url, name):
    import psycopg2

    # El mismo endpoint y rol que el backend; nunca listar datos de usuarios.
    if url.query:
        raise RuntimeError("Doctor/migrate no admite parámetros en DATABASE_URL.")
    with contextlib.closing(psycopg2.connect(
        host=url.host, port=url.port or 5432, user=url.username,
        password=url.password, dbname=name, connect_timeout=5,
    )) as conn:
        conn.set_session(readonly=True)
        with conn.cursor() as cur:
            cur.execute("SELECT current_database(), current_schema()")
            db, schema = cur.fetchone()
            if db != name:
                raise RuntimeError("La conexión no apunta a la base solicitada.")
            cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = %s", (schema,))
            tables = {row[0] for row in cur.fetchall()}
            versions = set()
            if "alembic_version" in tables:
                cur.execute("SELECT version_num FROM alembic_version")
                versions = {row[0] for row in cur.fetchall()}
    return tables, versions


def doctor(env, url):
    say(f"PostgreSQL: {url.host}:{url.port or 5432} (sin mostrar credenciales)")
    expected = alembic_heads()
    ready = True
    for name in databases(env):
        tables, versions = inspect_database(url, name)
        missing = TABLES - tables
        if missing or versions != expected:
            ready = False
            say(f"[!] {name}: revisiones {', '.join(sorted(versions)) or 'ninguna'}")
            if missing:
                say("    Faltan: " + ", ".join(sorted(missing)))
            say(f"    Revisa y ejecuta scripts/dev.sh migrate {name}")
        else:
            say(f"[OK] {name}: esquema de mensajería preparado")
    return ready


def read_state():
    if not PID_FILE.exists():
        return {}
    value = json.loads(PID_FILE.read_text())
    if not isinstance(value, dict):
        raise RuntimeError("Estado de procesos inválido; revisar .dev/processes.json.")
    return value


def write_state(state):
    tmp = PID_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2))
    tmp.replace(PID_FILE)


def proc_identity(pid):
    """Identidad Linux: PID, grupo, instante de inicio y estado (no reutilizar PIDs)."""
    try:
        raw = Path(f"/proc/{pid}/stat").read_text()
        fields = raw[raw.rindex(")") + 2:].split()
        return {"pid": pid, "group": int(fields[2]), "start": fields[19], "state": fields[0]}
    except (OSError, ValueError, IndexError):
        return None


def owned(entry):
    if not isinstance(entry, dict) or not isinstance(entry.get("pid"), int) or entry["pid"] <= 1:
        return False
    now = proc_identity(entry["pid"])
    return bool(now and now["state"] != "Z" and
                now["group"] == entry["pid"] == entry.get("group") and
                now["start"] == entry.get("start"))


def port_busy(port):
    for host in ("127.0.0.1", "::1"):
        try:
            with socket.create_connection((host, port), timeout=0.3):
                return True
        except OSError:
            pass
    return False


def healthy(name):
    port, path = SERVICES[name]
    try:
        with HTTP.open(f"http://127.0.0.1:{port}{path}", timeout=2) as response:
            if response.status != 200:
                return False
            if name == "backend":
                return json.load(response).get("status") == "healthy"
            return True
    except (OSError, ValueError):
        return False


def stop():
    state = read_state()
    # No pkill, no kill por puerto, no parar PostgreSQL ni contenedores.
    for name in ("frontend", "backend"):
        entry = state.get(name)
        if not owned(entry):
            state.pop(name, None)
            continue
        os.killpg(entry["pid"], signal.SIGTERM)
        deadline = time.monotonic() + 8
        while owned(entry) and time.monotonic() < deadline:
            time.sleep(0.2)
        if owned(entry):
            say(f"[!] {name}: no terminó; conserva el PID y revisa sus logs.")
        else:
            state.pop(name, None)
            say(f"[OK] {name} detenido")
    write_state(state)
    return not state


def launch(name, args, cwd, env):
    state = read_state()
    with (STATE / f"{name}.log").open("a") as log:
        log.write(f"\n--- {datetime.now(timezone.utc).isoformat()} ---\n")
        log.flush()
        proc = subprocess.Popen(
            args, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=log,
            stderr=subprocess.STDOUT, start_new_session=True,
        )
        identity = proc_identity(proc.pid)
        if not identity or proc.poll() is not None:
            raise RuntimeError(f"{name} terminó al arrancar; revisa .dev/{name}.log")
        state[name] = identity
        write_state(state)
    deadline = time.monotonic() + int(env.get("CAGUAYO_START_TIMEOUT", "60"))
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            break
        if healthy(name):
            say(f"[OK] {name}: http://localhost:{SERVICES[name][0]}")
            return
        time.sleep(0.5)
    raise RuntimeError(f"{name} no respondió correctamente; revisa .dev/{name}.log")


def start(allow_unmigrated=False):
    require("node")
    vite = FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"
    if not vite.is_file():
        raise RuntimeError("Ejecuta pnpm install en frontend antes de arrancar.")
    env, url = config()
    state = read_state()
    if any(owned(entry) for entry in state.values()):
        raise RuntimeError("Ya hay servicios de este checkout; usa status o restart.")
    for name, (port, _) in SERVICES.items():
        if port_busy(port):
            raise RuntimeError(f"Puerto {port} ocupado ({name}); no se detendrá ningún proceso ajeno.")
    if not doctor(env, url) and not allow_unmigrated:
        raise RuntimeError("Hay migraciones pendientes. Usa migrate o start --allow-unmigrated.")
    # No exponer los servicios fuera de localhost por defecto. Vite usa 8000 fijo.
    env["BACKEND_HOST"] = "127.0.0.1"
    env["BACKEND_PORT"] = "8000"
    front_env = {k: v for k, v in os.environ.items() if not k.startswith(("POSTGRES_", "ADMIN_DB_"))}
    front_env["VITE_API_BASE_URL"] = "/api/v1"
    front_env["CAGUAYO_START_TIMEOUT"] = env.get("CAGUAYO_START_TIMEOUT", "60")
    try:
        reload_args = [] if os.getenv("CAGUAYO_NO_RELOAD") == "1" else ["--reload"]
        launch("backend", [sys.executable, "-m", "uvicorn", "main:app", *reload_args,
                           "--host", "127.0.0.1", "--port", "8000"], BACKEND, env)
        launch("frontend", ["node", str(vite), "--host", "127.0.0.1",
                            "--port", "5173", "--strictPort"], FRONTEND, front_env)
    except (Exception, KeyboardInterrupt):
        stop()
        raise
    say("Caguayo: http://localhost:5173 | API: http://localhost:8000/docs")
    say("Los servicios continúan en segundo plano. Usa logs o stop.")


def status():
    state = read_state()
    for name, (port, _) in SERVICES.items():
        if owned(state.get(name)):
            state_text = "listo" if healthy(name) else "activo, sin respuesta HTTP correcta"
        elif port_busy(port):
            state_text = "puerto ocupado por otro proceso"
        else:
            state_text = "detenido"
        say(f"{name:9} {port}: {state_text}")


def backup_database(url, name):
    require("pg_dump", "pg_restore")
    if url.host not in ("localhost", "127.0.0.1", "::1") or url.query:
        raise RuntimeError("Respaldo automático limitado a PostgreSQL local.")
    folder = STATE / "backups"
    folder.mkdir(mode=0o700, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    dump = folder / f"{name}-{stamp}.dump"
    pg_env = dict(os.environ, PGPASSWORD=url.password or "")
    # Evitar PGSERVICE/PGOPTIONS heredados que puedan cambiar el destino.
    for key in ("PGSERVICE", "PGSERVICEFILE", "PGOPTIONS"):
        pg_env.pop(key, None)
    with dump.open("xb") as output:
        subprocess.run(["pg_dump", "--format=custom", "--no-password", "--host", url.host,
                        "--port", str(url.port or 5432), "--username", url.username,
                        "--dbname", name], env=pg_env, stdout=output, check=True)
    subprocess.run(["pg_restore", "--list", str(dump)], stdout=subprocess.DEVNULL, check=True)
    say(f"Respaldo creado y catálogo legible: {dump}")
    return dump


def migrate(name, yes=False):
    require("pg_dump", "pg_restore")
    env, url = config()
    if name not in databases(env):
        raise RuntimeError("Solo se migran AUTH_DATABASE o CENTRAL_DATABASE configuradas.")
    if url.host not in ("localhost", "127.0.0.1", "::1") or url.query:
        raise RuntimeError("Migración permitida únicamente en PostgreSQL local sin parámetros URL.")
    if any(owned(entry) for entry in read_state().values()) or port_busy(8000):
        raise RuntimeError("Detén primero el backend y otras escrituras en la base.")
    expected = alembic_heads()
    tables, versions = inspect_database(url, name)
    if TABLES <= tables and versions == expected:
        say(f"[OK] {name} ya está al día")
        return
    if not versions or tables & {"conversation", "conversation_participant", "message"}:
        raise RuntimeError("Esquema no reconocido o legacy: requiere revisión manual, no stamp.")
    if not yes:
        if not sys.stdin.isatty() or input(f"Escribe {name} para respaldar y migrar: ") != name:
            raise RuntimeError("Migración cancelada.")
    backup_database(url, name)
    mig_env = dict(env, AUTH_DATABASE=name, KAFKA_ENABLED="false",
                   DATABASE_URL=url.set(database=name).render_as_string(hide_password=False))
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"],
                   cwd=BACKEND, env=mig_env, check=True)
    tables, versions = inspect_database(url, name)
    if not TABLES <= tables or versions != expected:
        raise RuntimeError("La verificación posterior a la migración falló.")
    say(f"[OK] {name}: migración verificada")


def kafka(action):
    require("podman", "podman-compose")
    # Mismo proyecto/nombre que el compose original. No usar Docker Compose.
    args = ["podman-compose", "-p", "deploy", "-f", str(COMPOSE)]
    commands = {"start": ["up", "-d"], "stop": ["stop"],
                "status": ["ps"], "logs": ["logs", "--tail=50", "kafka"]}
    subprocess.run(args + commands[action], cwd=ROOT, check=True)
    if action == "start":
        say("Broker iniciado; comprueba readiness con kafka status/logs o kafka-topics.")
        say("El worker outbox es independiente y no se inicia automáticamente.")


def logs(service, follow=False):
    require("tail")
    files = [STATE / f"{s}.log" for s in (SERVICES if service == "all" else [service])]
    files = [str(p) for p in files if p.exists()]
    if not files:
        say("No hay logs todavía.")
        return
    subprocess.run(["tail", "-n", "60"] + (["-F"] if follow else []) + files, check=True)


def parser():
    p = argparse.ArgumentParser(description="Caguayo | desarrollo local")
    sub = p.add_subparsers(dest="command")
    for name in ("start", "restart"):
        sub.add_parser(name).add_argument("--allow-unmigrated", action="store_true")
    for name in ("stop", "status", "doctor"):
        sub.add_parser(name)
    log = sub.add_parser("logs")
    log.add_argument("service", choices=["all", *SERVICES], nargs="?", default="all")
    log.add_argument("-f", "--follow", action="store_true")
    mig = sub.add_parser("migrate")
    mig.add_argument("database")
    mig.add_argument("--yes", action="store_true", help="Confirmación explícita no interactiva")
    sub.add_parser("kafka").add_argument("action", choices=["start", "stop", "status", "logs"])
    return p


def dispatch(args):
    if args.command == "logs":
        logs(args.service, args.follow)
        return 0
    with (STATE / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.command in ("start", "restart"):
            if args.command == "restart" and not stop():
                raise RuntimeError("No se pudieron detener todos los servicios propios.")
            start(args.allow_unmigrated)
        elif args.command == "stop":
            return 0 if stop() else 1
        elif args.command == "status":
            status()
        elif args.command == "doctor":
            return 0 if doctor(*config()) else 1
        elif args.command == "migrate":
            migrate(args.database, args.yes)
        elif args.command == "kafka":
            kafka(args.action)
    return 0


def run(args):
    try:
        return dispatch(args)
    except KeyboardInterrupt:
        say("\nOperación interrumpida.")
        return 130
    except Exception as exc:
        # Errores de configuración/proceso propios son accionables; no volcar
        # excepciones de drivers que puedan contener credenciales.
        say(f"[ERROR] {exc}" if isinstance(exc, RuntimeError) else
            f"[ERROR] {type(exc).__name__}: revisa configuración y logs locales.")
        return 1


def main():
    os.umask(0o077)
    STATE.mkdir(mode=0o700, exist_ok=True)
    p = parser()
    args = p.parse_args()
    if args.command:
        return run(args)
    if not sys.stdin.isatty():
        p.print_help()
        return 2
    options = {"1": ["start"], "2": ["stop"], "3": ["restart"], "4": ["status"],
               "5": ["doctor"], "6": ["logs"], "7": ["kafka", "status"],
               "8": ["kafka", "start"], "9": ["kafka", "stop"]}
    while True:
        say("\nCAGUAYO | Desarrollo\n1 Start   2 Stop   3 Restart   4 Status\n"
            "5 Doctor  6 Logs   7 Kafka status  8 Kafka start  9 Kafka stop\n"
            "0 Salir (deja servicios activos)")
        try:
            choice = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            return 0
        if choice == "0":
            return 0
        if choice in options:
            run(p.parse_args(options[choice]))
        else:
            say("Opción no válida. Para migrar: scripts/dev.sh migrate BASE")


if __name__ == "__main__":
    raise SystemExit(main())
