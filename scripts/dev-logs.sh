#!/usr/bin/env bash
# Live log selector for scripts/dev.py output.
set -u
ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
[[ -n "${1:-}" ]] && ROOT_DIR="$1"
STATE_DIR="$ROOT_DIR/.dev"
BACKEND_LOG="$STATE_DIR/backend.log"
FRONTEND_LOG="$STATE_DIR/frontend.log"
mkdir -p "$STATE_DIR"
touch "$BACKEND_LOG" "$FRONTEND_LOG"
line() { printf '%s\n' '------------------------------------------------------------'; }

while true; do
  clear 2>/dev/null || true
  printf '\n  CAGUAYO | VISOR DE LOGS\n'
  line
  printf '\n  SERVICIOS\n    1. Todos los servicios\n    2. Solo Backend\n    3. Solo Frontend\n'
  printf '\n  FORMATO\n    1. Simple: errores y actividad importante\n    2. Crudo: salida completa del proceso\n'
  line
  printf '\n  Selecciona servicio [1-3]: '
  read -r service || exit 0
  case "$service" in
    1) files=("$BACKEND_LOG" "$FRONTEND_LOG");;
    2) files=("$BACKEND_LOG");;
    3) files=("$FRONTEND_LOG");;
    *) continue;;
  esac
  printf '  Selecciona formato [1-2]: '
  read -r format || exit 0
  [[ "$format" == 1 || "$format" == 2 ]] || continue

  clear 2>/dev/null || true
  printf '\n  CAGUAYO | LOGS EN TIEMPO REAL\n  Servicios: '
  case "$service" in 1) printf 'Todos';; 2) printf 'Backend';; 3) printf 'Frontend';; esac
  printf ' | Formato: '
  [[ "$format" == 1 ]] && printf 'Simple\n' || printf 'Crudo\n'
  line
  printf '  Logs: %s y %s\n' "$BACKEND_LOG" "$FRONTEND_LOG"
  printf '  Esperando actividad... (Ctrl+C vuelve a los filtros)\n'
  printf '  En tmux: Ctrl+B y ] abre el buffer de copia.\n\n'

  follow_log() {
    local file="$1" source="$2"
    if [[ "$format" == 1 ]]; then
      tail -n 100 -F "$file" 2>/dev/null | awk -v source="$source" '
        {
          low=tolower($0)
          if (low ~ /(error|exception|traceback|fatal|critical|failed|failure|panic|assertionerror|warning|warn)/ ||
              $0 ~ /"(GET|POST|PUT|PATCH|DELETE|OPTIONS|HEAD) [^"]* HTTP\/[0-9.]+"/ ||
              low ~ /(hmr update|page reload|vite.*(error|warn)|compiled with|uvicorn running|application startup|application shutdown|vite v[0-9]|local:|ready in|started server process)/ ||
              low ~ /^info:/ || low ~ /^\*\*/) {
            print "[" source "] " $0
            fflush()
            showing=1
          } else if (showing && ($0 ~ /^[[:space:]]/ || $0 == "" || low ~ /(caused by:|during handling)/)) {
            print "[" source "] " $0
            fflush()
          } else {
            showing=0
          }
        }'
    else
      tail -n 100 -F "$file" 2>/dev/null | awk -v source="$source" \
        '{ print "[" source "] " $0; fflush() }'
    fi
  }

  # Cada archivo tiene su propio seguidor: no dependemos de las cabeceras
  # específicas de GNU tail para distinguir Backend y Frontend.
  for file in "${files[@]}"; do
    if [[ "$file" == "$BACKEND_LOG" ]]; then source="BACKEND"; else source="FRONTEND"; fi
    follow_log "$file" "$source" &
  done
  stop_followers() {
    local pids
    pids="$(jobs -pr)"
    [[ -z "$pids" ]] || kill $pids 2>/dev/null || true
    wait 2>/dev/null || true
  }
  trap 'stop_followers' INT TERM
  wait
  trap - INT TERM
  stop_followers
  printf '\n  Seguimiento detenido.\n'
done
