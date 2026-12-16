#!/data/data/com.termux/files/usr/bin/bash
# Adaptador Termux: comparte el launcher, evita watchers de Uvicorn,
# arranca el cluster PostgreSQL local y mantiene un watchdog de auto-relanzado.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
SELF="$ROOT/scripts/$(basename -- "${BASH_SOURCE[0]}")"
export CAGUAYO_NO_RELOAD=1
export CAGUAYO_START_TIMEOUT="${CAGUAYO_START_TIMEOUT:-90}"
export WATCHDOG_INTERVAL="${WATCHDOG_INTERVAL:-15}"
DEV="$ROOT/scripts/dev.sh"
WATCHDOG_PID="$ROOT/.dev/watchdog.pid"
WATCHDOG_LOG="$ROOT/.dev/watchdog.log"
SUPERVISOR_PID="$ROOT/.dev/supervisor.pid"

postgres_ready() {
  pg_isready -h 127.0.0.1 -p "${DB_PORT:-5432}" >/dev/null 2>&1
}

ensure_postgres() {
  if postgres_ready; then return 0; fi
  if ! command -v pg_ctl >/dev/null 2>&1 || ! command -v pg_isready >/dev/null 2>&1; then
    echo "Faltan pg_ctl/pg_isready; instala PostgreSQL en Termux." >&2
    return 1
  fi
  # No arrancar un cluster local si .env apunta a otro host.
  local url
  url="$(grep -hE '^DATABASE_URL=' "$ROOT/backend/.env" "$ROOT/.env" 2>/dev/null | tail -n1 | cut -d= -f2- || true)"
  if [[ -n "$url" && ! "$url" =~ @(localhost|127\.0\.0\.1|\[::1\])([:/]|$) ]]; then
    echo "DATABASE_URL no apunta a localhost; inicia el PostgreSQL configurado manualmente." >&2
    return 1
  fi
  local pgdata="${PGDATA:-$PREFIX/var/lib/postgresql}"
  local pglog="${PGLOG:-$PREFIX/var/log/postgres.log}"
  if [[ ! -f "$pgdata/PG_VERSION" ]]; then
    echo "No se encontró cluster PostgreSQL en $pgdata; ejecuta initdb o define PGDATA." >&2
    return 1
  fi
  # Un postmaster.pid huérfano tras un cierre brusco impide iniciar el cluster.
  if [[ -f "$pgdata/postmaster.pid" ]]; then
    local pid
    pid="$(head -n 1 "$pgdata/postmaster.pid" 2>/dev/null || true)"
    if [[ -n "$pid" ]] && ! kill -0 "$pid" 2>/dev/null; then
      rm -f "$pgdata/postmaster.pid"
      echo "PID huérfano de PostgreSQL eliminado ($pid)."
    fi
  fi
  if ! pg_ctl -D "$pgdata" status >/dev/null 2>&1; then
    mkdir -p "$(dirname "$pglog")"
    echo "Iniciando PostgreSQL..."
    if ! pg_ctl -D "$pgdata" -l "$pglog" -w start >/dev/null; then
      echo "No se pudo iniciar PostgreSQL; revisa $pglog" >&2
      return 1
    fi
  fi
  if ! postgres_ready; then
    echo "PostgreSQL no responde en 127.0.0.1:${DB_PORT:-5432}; revisa $pglog" >&2
    return 1
  fi
  echo "PostgreSQL listo."
}

watchdog_pid() {
  cat "$WATCHDOG_PID" 2>/dev/null || true
}

watchdog_alive() {
  local pid cmdline
  pid="$(watchdog_pid)"
  [[ "$pid" =~ ^[0-9]+$ ]] || return 1
  kill -0 "$pid" 2>/dev/null || return 1
  cmdline="$(tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null || true)"
  [[ "$cmdline" == *"dev-termux.sh"* && "$cmdline" == *"__watchdog"* ]]
}

stop_watchdog() {
  local pid
  pid="$(watchdog_pid)"
  if watchdog_alive; then
    kill -TERM -- "-$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true
    for _ in $(seq 1 20); do
      kill -0 "$pid" 2>/dev/null || break
      sleep 0.1
    done
    if kill -0 "$pid" 2>/dev/null; then
      kill -KILL -- "-$pid" 2>/dev/null || kill -KILL "$pid" 2>/dev/null || true
    fi
  fi
  rm -f "$WATCHDOG_PID"
}

supervisor_pid() {
  cat "$SUPERVISOR_PID" 2>/dev/null || true
}

supervisor_alive() {
  local pid cmdline
  pid="$(supervisor_pid)"
  [[ "$pid" =~ ^[0-9]+$ ]] || return 1
  kill -0 "$pid" 2>/dev/null || return 1
  cmdline="$(tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null || true)"
  [[ "$cmdline" == *"__caguayo_supervisor"* ]]
}

stop_supervisor() {
  local pid
  pid="$(supervisor_pid)"
  if supervisor_alive; then
    kill -TERM "$pid" 2>/dev/null || true
    for _ in $(seq 1 150); do
      kill -0 "$pid" 2>/dev/null || break
      sleep 0.1
    done
    if kill -0 "$pid" 2>/dev/null; then
      kill -KILL "$pid" 2>/dev/null || true
    fi
  fi
  rm -f "$SUPERVISOR_PID"
}

services_healthy() {
  curl -sf -m 2 http://127.0.0.1:8000/health >/dev/null 2>&1 &&
    curl -sf -m 2 http://127.0.0.1:5173/ >/dev/null 2>&1
}

ensure_services() {
  local py="$ROOT/backend/.venv/bin/python"
  if [[ ! -x "$py" ]]; then
    echo "$(date '+%F %T') watchdog: falta $py"
    return 1
  fi
  "$py" - "$ROOT" <<'PY'
import os
import sys
from pathlib import Path

root = Path(sys.argv[1])
sys.path.insert(0, str(root / "scripts"))
import dev


def log(msg):
    print(msg, flush=True)


try:
    env, _ = dev.config()
    state = dev.read_state()
except Exception as exc:
    log(f"[watchdog] no se pudo leer configuración/estado: {exc}")
    raise SystemExit(0)

for name in ("backend", "frontend"):
    if dev.owned(state.get(name)):
        continue
    if state.pop(name, None) is not None:
        dev.write_state(state)
    port, _ = dev.SERVICES[name]
    if dev.port_busy(port):
        continue
    if name == "backend":
        run_env = dict(env)
        run_env["BACKEND_HOST"] = "127.0.0.1"
        run_env["BACKEND_PORT"] = "8000"
        run_env["CAGUAYO_NO_RELOAD"] = "1"
        args = [sys.executable, "-m", "uvicorn", "main:app",
                "--host", "127.0.0.1", "--port", "8000"]
        cwd = dev.BACKEND
    else:
        vite = dev.FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"
        if not vite.is_file():
            log("[watchdog] frontend: falta node_modules/vite; ejecuta pnpm install")
            continue
        run_env = {k: v for k, v in os.environ.items()
                   if not k.startswith(("POSTGRES_", "ADMIN_DB_"))}
        run_env["VITE_API_BASE_URL"] = "/api/v1"
        run_env["CAGUAYO_START_TIMEOUT"] = env.get("CAGUAYO_START_TIMEOUT", "60")
        args = ["node", str(vite), "--host", "127.0.0.1",
                "--port", "5173", "--strictPort"]
        cwd = dev.FRONTEND
    log(f"[watchdog] {name} caído; relanzando")
    try:
        dev.launch(name, args, cwd, run_env)
        state = dev.read_state()
    except Exception as exc:
        log(f"[watchdog] no se pudo relanzar {name}: {exc}")
PY
}

start_watchdog() {
  if watchdog_alive; then
    echo "Watchdog ya activo cada ${WATCHDOG_INTERVAL}s (PID $(watchdog_pid))."
    return 0
  fi
  mkdir -p "$ROOT/.dev"
  rm -f "$WATCHDOG_PID"
  if command -v setsid >/dev/null 2>&1; then
    setsid nohup "$SELF" __watchdog >> "$WATCHDOG_LOG" 2>&1 < /dev/null &
  else
    nohup "$SELF" __watchdog >> "$WATCHDOG_LOG" 2>&1 < /dev/null &
  fi
  for _ in $(seq 1 20); do
    watchdog_alive && break
    sleep 0.1
  done
  if watchdog_alive; then
    echo "Watchdog activo cada ${WATCHDOG_INTERVAL}s (PID $(watchdog_pid))."
  else
    echo "El watchdog no arrancó; revisa $WATCHDOG_LOG." >&2
    return 1
  fi
}

run_watchdog() {
  mkdir -p "$ROOT/.dev"
  echo "$$" > "$WATCHDOG_PID"
  trap 'cur="$(cat "$WATCHDOG_PID" 2>/dev/null || true)"; if [[ "$cur" == "$$" ]]; then rm -f "$WATCHDOG_PID"; fi' EXIT
  trap 'exit 0' INT TERM
  echo "$(date '+%F %T') watchdog iniciado (PID $$), intervalo ${WATCHDOG_INTERVAL}s"
  while true; do
    if ! postgres_ready; then
      echo "$(date '+%F %T') PostgreSQL caído; relanzando"
      ensure_postgres || echo "$(date '+%F %T') no se pudo relanzar PostgreSQL"
    fi
    if ! services_healthy; then
      ensure_services || true
    fi
    sleep "$WATCHDOG_INTERVAL"
  done
}

case "${1:-}" in
  start|restart|run)
    action="$1"; shift
    watch=1
    args=()
    for arg in "$@"; do
      if [[ "$arg" == "--no-watch" ]]; then
        watch=0
      else
        args+=("$arg")
      fi
    done
    if [[ "$action" != "run" ]]; then
      ensure_postgres || {
        echo "PostgreSQL no está accesible. Comprueba el cluster con pg_ctl status y revisa $PREFIX/var/log/postgres.log." >&2
        exit 1
      }
    fi
    if command -v termux-wake-lock >/dev/null 2>&1; then
      termux-wake-lock || true
    fi
    if [[ "$action" == "run" ]]; then
      stop_watchdog
      stop_supervisor
      "$DEV" stop >/dev/null 2>&1 || true
      py="$ROOT/backend/.venv/bin/python"
      if [[ ! -x "$py" ]]; then
        echo "Falta $py; instala dependencias del backend." >&2
        exit 1
      fi
      status=0
      "$py" - "$ROOT" "__caguayo_supervisor" <<'PY' || status=$?
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

root = Path(sys.argv[1])
sys.path.insert(0, str(root / "scripts"))
import dev

stop = False


def log(msg):
    print(f"{time.strftime('%F %T')} {msg}", flush=True)


def on_signal(_signum, _frame):
    global stop
    stop = True


signal.signal(signal.SIGTERM, on_signal)
signal.signal(signal.SIGINT, on_signal)

state_dir = root / ".dev"
state_dir.mkdir(mode=0o700, exist_ok=True)
pid_file = state_dir / "supervisor.pid"
pid_file.write_text(str(os.getpid()))
prefix = os.environ.get("PREFIX", "/data/data/com.termux/files/usr")
pgdata = Path(os.environ.get("PGDATA", f"{prefix}/var/lib/postgresql"))
pglog = Path(os.environ.get("PGLOG", f"{prefix}/var/log/postgres.log"))
pg_proc = None


def postgres_ready():
    return subprocess.run(
        ["pg_isready", "-h", "127.0.0.1", "-p", os.environ.get("DB_PORT", "5432")],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    ).returncode == 0


def start_postgres_child():
    global pg_proc
    if postgres_ready():
        return True
    pidfile = pgdata / "postmaster.pid"
    if pidfile.exists():
        try:
            old = int(pidfile.read_text().splitlines()[0])
        except (ValueError, IndexError):
            old = None
        if old and not Path(f"/proc/{old}").exists():
            pidfile.unlink(missing_ok=True)
    postgres = shutil.which("postgres") or f"{prefix}/bin/postgres"
    pglog.parent.mkdir(parents=True, exist_ok=True)
    with pglog.open("a") as logfile:
        proc = subprocess.Popen(
            [postgres, "-D", str(pgdata)], cwd=str(root),
            stdin=subprocess.DEVNULL, stdout=logfile,
            stderr=subprocess.STDOUT, start_new_session=True,
        )
    pg_proc = proc
    for _ in range(300):
        if stop:
            return False
        if proc.poll() is not None:
            break
        if postgres_ready():
            return True
        time.sleep(0.1)
    return postgres_ready()


def service_env_and_args(name, env):
    if name == "backend":
        run_env = dict(env)
        run_env["BACKEND_HOST"] = "127.0.0.1"
        run_env["BACKEND_PORT"] = "8000"
        run_env["CAGUAYO_NO_RELOAD"] = "1"
        args = [sys.executable, "-m", "uvicorn", "main:app",
                "--host", "127.0.0.1", "--port", "8000"]
        return args, dev.BACKEND, run_env
    vite = dev.FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"
    if not vite.is_file():
        raise RuntimeError("Ejecuta pnpm install en frontend antes de arrancar.")
    run_env = {k: v for k, v in os.environ.items()
               if not k.startswith(("POSTGRES_", "ADMIN_DB_"))}
    run_env["VITE_API_BASE_URL"] = "/api/v1"
    run_env["CAGUAYO_START_TIMEOUT"] = env.get("CAGUAYO_START_TIMEOUT", "60")
    args = ["node", str(vite), "--host", "127.0.0.1",
            "--port", "5173", "--strictPort"]
    return args, dev.FRONTEND, run_env


def ensure_service(name, env):
    state = dev.read_state()
    if dev.owned(state.get(name)):
        return
    if state.pop(name, None) is not None:
        dev.write_state(state)
    port, _ = dev.SERVICES[name]
    if dev.port_busy(port):
        return
    args, cwd, run_env = service_env_and_args(name, env)
    log(f"{name} caído; relanzando")
    try:
        dev.launch(name, args, cwd, run_env)
    except Exception as exc:
        log(f"no se pudo relanzar {name}: {exc}")


try:
    env, url = dev.config()
    if url.host not in ("localhost", "127.0.0.1", "::1", "::"):
        raise RuntimeError("run solo controla PostgreSQL local; usa start con la BD remota.")
    interval = int(os.environ.get("WATCHDOG_INTERVAL", "15"))
    log(f"supervisor iniciado (PID {os.getpid()}), intervalo {interval}s")
    if not start_postgres_child():
        if not stop:
            raise RuntimeError("PostgreSQL no respondió; revisa " + str(pglog))
    else:
        log("PostgreSQL listo")
    while not stop:
        if pg_proc is not None and pg_proc.poll() is not None:
            pg_proc = None
        if not postgres_ready():
            log("PostgreSQL caído; relanzando")
            if not start_postgres_child():
                log("no se pudo relanzar PostgreSQL")
        for service in ("backend", "frontend"):
            if stop:
                break
            try:
                ensure_service(service, env)
            except Exception as exc:
                log(f"error con {service}: {exc}")
        deadline = time.monotonic() + interval
        while not stop and time.monotonic() < deadline:
            time.sleep(0.2)
    log("deteniendo supervisor")
finally:
    try:
        dev.stop()
    except Exception as exc:
        log(f"error deteniendo servicios: {exc}")
    if pg_proc is not None and pg_proc.poll() is None:
        pg_proc.terminate()
        try:
            pg_proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            pg_proc.kill()
            pg_proc.wait()
    try:
        if pid_file.read_text().strip() == str(os.getpid()):
            pid_file.unlink(missing_ok=True)
    except OSError:
        pass
PY
      stop_supervisor
      stop_watchdog
      "$DEV" stop >/dev/null 2>&1 || true
      if command -v termux-wake-unlock >/dev/null 2>&1; then
        termux-wake-unlock || true
      fi
      exit "$status"
    else
      if [[ "$action" == "restart" ]]; then stop_watchdog; stop_supervisor; fi
      status=0
      "$DEV" "$action" "${args[@]}" || status=$?
      if [[ "$status" -ne 0 ]]; then exit "$status"; fi
      if [[ "$watch" == 1 ]]; then
        start_watchdog || true
      else
        stop_watchdog
      fi
    fi
    ;;
  stop)
    stop_supervisor
    stop_watchdog
    status=0
    "$DEV" stop || status=$?
    if command -v termux-wake-unlock >/dev/null 2>&1; then
      termux-wake-unlock || true
    fi
    exit "$status"
    ;;
  status)
    "$DEV" status || true
    if postgres_ready; then
      echo "postgres  5432: listo"
    else
      echo "postgres  5432: detenido"
    fi
    if supervisor_alive; then
      echo "supervisor   : activo (PID $(supervisor_pid))"
    fi
    if watchdog_alive; then
      echo "watchdog     : activo (PID $(watchdog_pid))"
    elif ! supervisor_alive; then
      echo "watchdog     : detenido"
    fi
    ;;
  doctor) exec "$DEV" "$@" ;;
  logs)
    shift
    case "${1:-}" in
      "") exec "$DEV" logs all ;;
      both)
        shift
        exec "$DEV" logs all "$@"
        ;;
      errors)
        if [[ ! -f "$ROOT/.dev/backend.log" ]]; then
          echo "No hay .dev/backend.log todavía."
          exit 0
        fi
        grep -nE 'Traceback|Error|ERROR|Exception|FATAL|CRITICAL' "$ROOT/.dev/backend.log" | tail -40 || true
        ;;
      *) exec "$DEV" logs "$@" ;;
    esac
    ;;
  watchdog)
    if watchdog_alive; then
      echo "Watchdog ya activo (PID $(watchdog_pid))."
    else
      run_watchdog
    fi
    ;;
  __watchdog)
    run_watchdog
    ;;
  ""|help|-h|--help)
    printf '%s\n' \
      "Uso: dev-termux.sh start [--no-watch]|stop|restart|status|doctor|run|logs|watchdog" \
      "start: servicios en segundo plano con watchdog (requiere Termux activo)." \
      "run:   supervisor en primer plano; todos los procesos son sus hijos." \
      "       Para segundo plano usa: ./scripts/dev-termux.sh run &" \
      "       (así siguen colgados de la sesión de Termux y sobreviven al navegador)." ;;
  *) echo "Comando no admitido: $1" >&2; exit 2 ;;
esac
