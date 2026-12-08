#!/usr/bin/env bash
# Caguayo dashboard; scripts/dev.py remains the service manager.
set -Eeuo pipefail
ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
SESSION="caguayo-dev-$(printf '%s' "$ROOT_DIR" | cksum | awk '{print $1}')"
LOG_VIEWER="$ROOT_DIR/scripts/dev-logs.sh"

run_dev() (
  cd "$ROOT_DIR/backend" || exit 1
  if [[ -x .venv/bin/python ]]; then exec .venv/bin/python "$ROOT_DIR/scripts/dev.py" "$@"; fi
  command -v uv >/dev/null 2>&1 || { printf 'Falta uv; ejecuta uv sync en backend.\n'; exit 1; }
  exec uv run --no-sync python "$ROOT_DIR/scripts/dev.py" "$@"
)
run_action() { run_dev "$@" || printf "\n  La operación terminó con errores. Revisa el panel de logs.\n"; }
line() { printf '%s\n' '------------------------------------------------------------'; }
pause() { printf '\n  Pulsa Enter para volver al menú... '; read -r _ || true; }

menu() {
  local choice database
  while true; do
    clear 2>/dev/null || true
    printf '\n  CAGUAYO | ENTORNO DE DESARROLLO\n'
    line
    printf '  Proyecto: %s\n' "$ROOT_DIR"
    line
    printf '\n  SERVICIOS ERP\n    1. Iniciar Backend + Frontend\n    2. Detener servicios\n    3. Reiniciar servicios\n    4. Consultar estado\n'
    printf '\n  HERRAMIENTAS\n    5. Diagnóstico de PostgreSQL\n    6. Kafka: estado\n    7. Kafka: iniciar\n    8. Kafka: detener\n    9. Kafka: logs\n   10. Migrar base de datos\n'
    printf '\n  VISOR\n   11. Enfocar panel de logs\n    0. Salir (los servicios permanecen activos)\n'
    line
    printf '  Selecciona una opción: '
    read -r choice || choice=0
    case "$choice" in
      1) run_action start --allow-unmigrated ;;
      2) run_action stop ;;
      3) run_action restart --allow-unmigrated ;;
      4) run_action status ;;
      5) run_action doctor ;;
      6) run_action kafka status ;;
      7) run_action kafka start ;;
      8) run_action kafka stop ;;
      9) run_action kafka logs ;;
      10)
        printf '  Nombre de la base de datos: '
        read -r database || database=""
        [[ -n "$database" ]] && run_action migrate "$database" || printf '  Operación cancelada.\n'
        ;;
      11)
        # Salir de copy-mode: si el panel quedó congelado al hacer scroll, los
        # logs seguirían sin verse aunque el visor esté activo.
        tmux select-pane -t "$SESSION:dashboard.1" 2>/dev/null || true
        tmux send-keys -t "$SESSION:dashboard.1" -X cancel 2>/dev/null || true
        ;;
      0)
        printf '\n  Dashboard cerrado. Los servicios continúan activos.\n'
        tmux kill-session -t "$SESSION" 2>/dev/null || true
        return 0
        ;;
      *) printf '\n  Opción no válida.\n' ;;
    esac
    pause
  done
}

launch_dashboard() {
  command -v tmux >/dev/null 2>&1 || {
    printf 'No se encontró tmux. Instálalo para usar el dashboard dividido.\n'
    printf 'Ubuntu/Debian: sudo apt install tmux\nFedora: sudo dnf install tmux\nArch: sudo pacman -S tmux\n'
    exit 1
  }
  [[ -z "${TMUX:-}" ]] || { printf 'Ejecuta scripts/dev.sh desde una terminal fuera de tmux.\n'; exit 1; }
  if tmux has-session -t "$SESSION" 2>/dev/null; then exec tmux attach-session -t "$SESSION"; fi

  tmux new-session -d -s "$SESSION" -n dashboard "bash '$ROOT_DIR/scripts/dev.sh' --menu"
  tmux split-window -h -p 60 -t "$SESSION:dashboard" "bash '$LOG_VIEWER' '$ROOT_DIR'"
  tmux set-option -t "$SESSION" mouse on
  tmux set-option -t "$SESSION" status off
  tmux set-window-option -t "$SESSION:dashboard" pane-border-status top
  tmux set-window-option -t "$SESSION:dashboard" pane-border-format ' #{pane_title} '
  tmux set-window-option -t "$SESSION:dashboard" mode-keys vi
  tmux set-window-option -t "$SESSION:dashboard" pane-border-style default
  tmux set-window-option -t "$SESSION:dashboard" pane-active-border-style default

  local clipboard=""
  if command -v wl-copy >/dev/null 2>&1; then clipboard="wl-copy"
  elif command -v xclip >/dev/null 2>&1; then clipboard="xclip -selection clipboard"
  elif command -v xsel >/dev/null 2>&1; then clipboard="xsel --clipboard --input"
  elif command -v pbcopy >/dev/null 2>&1; then clipboard="pbcopy"
  fi
  if [[ -n "$clipboard" ]]; then
    tmux set-option -t "$SESSION" set-clipboard on
    tmux bind-key -T copy-mode-vi y send-keys -X copy-pipe-and-cancel "$clipboard"
    tmux bind-key -T copy-mode-vi MouseDragEnd1Pane send-keys -X copy-pipe-and-cancel "$clipboard"
  fi
  tmux select-pane -t "$SESSION:dashboard.0" -T 'CAGUAYO | CONTROL'
  tmux select-pane -t "$SESSION:dashboard.1" -T 'CAGUAYO | LOGS'
  tmux select-pane -t "$SESSION:dashboard.0"
  exec tmux attach-session -t "$SESSION"
}

if [[ $# -gt 0 && "$1" != "--menu" ]]; then run_dev "$@"; exit $?; fi
if [[ "${1:-}" == "--menu" ]]; then menu; exit $?; fi
if [[ ! -t 0 ]]; then run_dev --help; exit 2; fi
launch_dashboard
