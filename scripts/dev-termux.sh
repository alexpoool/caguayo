#!/data/data/com.termux/files/usr/bin/bash
# Adaptador Termux: comparte el launcher y evita watchers de Uvicorn.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export CAGUAYO_NO_RELOAD=1
export CAGUAYO_START_TIMEOUT="${CAGUAYO_START_TIMEOUT:-90}"
DEV="$ROOT/scripts/dev.sh"
case "${1:-}" in
  start|restart|run)
    action="$1"; shift
    if [[ "${1:-}" == "--no-watch" ]]; then shift; fi
    # No arrancar un cluster diferente al definido en .env.
    "$ROOT/scripts/watchdog_reset.sh" --timeout 5 || {
      echo "PostgreSQL no está accesible. Comprueba el cluster con pg_ctl status y arráncalo explícitamente si corresponde." >&2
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
  stop|status|doctor) exec "$DEV" "$@" ;;
  logs)
    shift
    case "${1:-}" in
      ""|both) exec "$DEV" logs all ;;
      errors) grep -nE 'Traceback|Error|ERROR|Exception|FATAL|CRITICAL' "$ROOT/.dev/backend.log" | tail -40 || true ;;
      *) exec "$DEV" logs "$@" ;;
    esac
    ;;
  watchdog)
    echo "El watchdog de escritura automática fue retirado. Diagnóstico:"
    exec "$ROOT/scripts/watchdog_reset.sh" "${@:2}"
    ;;
  ""|help|-h|--help)
    printf '%s\n' "Uso: dev-termux.sh start|stop|restart|status|doctor|run|logs" "PostgreSQL debe iniciarse explícitamente. Sin recarga automática ni reinicios infinitos." ;;
  *) echo "Comando no admitido: $1" >&2; exit 2 ;;
esac
