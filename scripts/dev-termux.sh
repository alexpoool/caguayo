#!/data/data/com.termux/files/usr/bin/bash
# Adaptador Termux: comparte el launcher, evita watchers de Uvicorn y
# arranca el cluster PostgreSQL local si está detenido.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export CAGUAYO_NO_RELOAD=1
export CAGUAYO_START_TIMEOUT="${CAGUAYO_START_TIMEOUT:-90}"
DEV="$ROOT/scripts/dev.sh"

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

case "${1:-}" in
  start|restart|run)
    action="$1"; shift
    if [[ "${1:-}" == "--no-watch" ]]; then shift; fi
    ensure_postgres || {
      echo "PostgreSQL no está accesible. Comprueba el cluster con pg_ctl status y revisa $PREFIX/var/log/postgres.log." >&2
      exit 1
    }
    if command -v termux-wake-lock >/dev/null 2>&1; then
      termux-wake-lock || true
    fi
    if [[ "$action" == "run" ]]; then
      "$DEV" start "$@"
      trap '"$DEV" stop; exit 0' INT TERM
      "$DEV" logs all -f || true
      "$DEV" stop
    else
      exec "$DEV" "$action" "$@"
    fi
    ;;
  stop)
    status=0
    "$DEV" stop || status=$?
    if command -v termux-wake-unlock >/dev/null 2>&1; then
      termux-wake-unlock || true
    fi
    exit "$status"
    ;;
  status|doctor) exec "$DEV" "$@" ;;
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
    echo "El watchdog de escritura automática fue retirado. Diagnóstico:"
    exec "$ROOT/scripts/watchdog_reset.sh" "${@:2}"
    ;;
  ""|help|-h|--help)
    printf '%s\n' "Uso: dev-termux.sh start|stop|restart|status|doctor|run|logs" "Inicia PostgreSQL local si está detenido. Sin recarga automática ni reinicios infinitos." ;;
  *) echo "Comando no admitido: $1" >&2; exit 2 ;;
esac
