#!/usr/bin/env bash
# Interactive log viewer for the right-hand Caguayo dashboard pane.
set -u
ROOT_DIR="$(cd "${1:-$(dirname "${BASH_SOURCE[0]}")/..}" && pwd)"
LOG_DIR="$ROOT_DIR/.dev/logs"
BACKEND_LOG="$LOG_DIR/backend.log"
FRONTEND_LOG="$LOG_DIR/frontend.log"
mkdir -p "$LOG_DIR"
touch "$BACKEND_LOG" "$FRONTEND_LOG"

line() { printf '%s\n' '----------------------------------------------------------------'; }

while true; do
  clear 2>/dev/null || true
  printf '\n  CAGUAYO / VISOR DE LOGS\n'
  line
  printf '\n  SERVICIOS\n    1. Todos los servicios\n    2. Solo Backend\n    3. Solo Frontend\n'
  printf '\n  FORMATO\n    1. Simple  - solo errores y trazas relevantes\n    2. Crudo   - salida completa de los procesos\n'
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
  printf '\n  CAGUAYO / LOGS EN TIEMPO REAL\n  Servicios: '
  case "$service" in 1) printf 'Todos';; 2) printf 'Backend';; 3) printf 'Frontend';; esac
  printf '    |    Formato: '
  [[ "$format" == 1 ]] && printf 'Simple\n' || printf 'Crudo\n'
  line
  if [[ "$format" == 1 ]]; then
    printf '  Solo errores, excepciones, fallos y trazas. Ctrl+C: cambiar filtros.\n'
    printf '  Selecciona con el ratón para copiar; Ctrl+B y ] pega desde el buffer tmux.\n\n'
    tail -v -n 100 -F "${files[@]}" 2>/dev/null | awk '
      /^==> .*backend\.log <==$/ { source="BACKEND"; next }
      /^==> .*frontend\.log <==$/ { source="FRONTEND"; next }
      {
        low=tolower($0)
        if (low ~ /(error|exception|traceback|fatal|critical|failed|failure|panic|assertionerror)/) {
          show=1; print "[" source "] " $0; fflush()
        } else if (show && ($0 ~ /^[[:space:]]/ || $0 == "")) {
          print "[" source "] " $0; fflush()
        } else { show=0 }
      }
    '
  else
    printf '  Salida original completa. Ctrl+C: cambiar filtros.\n'
    printf '  Selecciona con el ratón para copiar; Ctrl+B y ] pega desde el buffer tmux.\n\n'
    tail -v -n 100 -F "${files[@]}" 2>/dev/null | awk '
      /^==> .*backend\.log <==$/ { source="BACKEND"; next }
      /^==> .*frontend\.log <==$/ { source="FRONTEND"; next }
      { print "[" source "] " $0; fflush() }
    '
  fi
  printf '\n  Visor detenido.\n'
done
