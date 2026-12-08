#!/usr/bin/env bash
# Caguayo development dashboard. Requires tmux, setsid, uv and pnpm.
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
DEV_DIR="$ROOT_DIR/.dev"
LOG_DIR="$DEV_DIR/logs"
PID_DIR="$DEV_DIR/pids"
mkdir -p "$LOG_DIR" "$PID_DIR"
BACKEND_LOG="$LOG_DIR/backend.log"
FRONTEND_LOG="$LOG_DIR/frontend.log"
BACKEND_PID_FILE="$PID_DIR/backend.pid"
FRONTEND_PID_FILE="$PID_DIR/frontend.pid"
SESSION="caguayo-dev-$(printf '%s' "$ROOT_DIR" | cksum | awk '{print $1}')"

line() { printf '%s\n' '----------------------------------------------------------------'; }
header() {
  clear 2>/dev/null || true
  printf '\n  CAGUAYO / ENTORNO DE DESARROLLO\n'
  line
  printf '  Proyecto: %s\n  Panel izquierdo: control de servicios\n  Panel derecho: visor de logs\n' "$ROOT_DIR"
  line
}

load_env() {
  if [[ -f "$ROOT_DIR/backend/.env" ]]; then set -a; source "$ROOT_DIR/backend/.env"; set +a; fi
  if [[ -f "$ROOT_DIR/.env" ]]; then set -a; source "$ROOT_DIR/.env"; set +a; fi
  : "${AUTH_DATABASE:?Falta AUTH_DATABASE en backend/.env o .env}"
  local host="${POSTGRES_HOST:-localhost}" port="${DB_PORT:-5432}"
  local user="${POSTGRES_USER:-postgres}" pass="${POSTGRES_PASSWORD:-postgres}"
  DATABASE_URL="postgresql+asyncpg://$user:$pass@$host:$port/$AUTH_DATABASE"
}

read_pid() { [[ -f "$1" ]] && cat "$1" || true; }
valid_owned_group() {
  local pid="$1" expected="$2" pgid cmdline
  [[ "$pid" =~ ^[0-9]+$ ]] || return 1
  kill -0 "$pid" 2>/dev/null || return 1
  pgid="$(ps -o pgid= -p "$pid" 2>/dev/null | tr -d ' ')"
  [[ "$pgid" == "$pid" ]] || return 1
  cmdline="$(tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null || true)"
  [[ "$cmdline" == *"$expected"* ]]
}
service_status() { valid_owned_group "$(read_pid "$1")" "$2"; }

start_backend() {
  if service_status "$BACKEND_PID_FILE" uvicorn; then
    printf '  Backend ya está iniciado (PID %s).\n' "$(read_pid "$BACKEND_PID_FILE")"; return
  fi
  load_env
  : > "$BACKEND_LOG"
  (cd "$ROOT_DIR/backend" && exec setsid env DATABASE_URL="$DATABASE_URL" uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000) >> "$BACKEND_LOG" 2>&1 &
  local pid=$!
  printf '%s\n' "$pid" > "$BACKEND_PID_FILE"
  printf '  Backend iniciado (PID %s). Log: .dev/logs/backend.log\n' "$pid"
}
start_frontend() {
  if service_status "$FRONTEND_PID_FILE" pnpm; then
    printf '  Frontend ya está iniciado (PID %s).\n' "$(read_pid "$FRONTEND_PID_FILE")"; return
  fi
  : > "$FRONTEND_LOG"
  (cd "$ROOT_DIR/frontend" && exec setsid pnpm dev --host 127.0.0.1) >> "$FRONTEND_LOG" 2>&1 &
  local pid=$!
  printf '%s\n' "$pid" > "$FRONTEND_PID_FILE"
  printf '  Frontend iniciado (PID %s). Log: .dev/logs/frontend.log\n' "$pid"
}
stop_service() {
  local label="$1" pidfile="$2" expected="$3" pid i
  pid="$(read_pid "$pidfile")"
  if ! valid_owned_group "$pid" "$expected"; then
    rm -f "$pidfile"; printf '  %s: no estaba activo.\n' "$label"; return
  fi
  kill -TERM -- "-$pid" 2>/dev/null || true
  for i in {1..5}; do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
  if kill -0 "$pid" 2>/dev/null; then kill -KILL -- "-$pid" 2>/dev/null || true; fi
  rm -f "$pidfile"
  printf '  %s detenido.\n' "$label"
}
start_all() { start_backend; start_frontend; }
stop_all() {
  stop_service Backend "$BACKEND_PID_FILE" uvicorn
  stop_service Frontend "$FRONTEND_PID_FILE" pnpm
}
show_status() {
  if service_status "$BACKEND_PID_FILE" uvicorn; then printf '  Backend   ACTIVO   http://localhost:8000\n'; else printf '  Backend   INACTIVO\n'; fi
  if service_status "$FRONTEND_PID_FILE" pnpm; then printf '  Frontend  ACTIVO   http://localhost:5173\n'; else printf '  Frontend  INACTIVO\n'; fi
}

menu() {
  while true; do
    header
    show_status
    line
    printf '\n  1. Iniciar todos los servicios\n  2. Iniciar solo Backend\n  3. Iniciar solo Frontend\n'
    printf '  4. Detener todos los servicios\n  5. Reiniciar todos los servicios\n  6. Ver estado\n'
    printf '  7. Enfocar visor de logs (panel derecho)\n  8. Salir del dashboard (no detiene servicios)\n\n'
    printf '  Selecciona una opción: '
    read -r choice || choice=8
    case "$choice" in
      1) start_all ;;
      2) start_backend ;;
      3) start_frontend ;;
      4) stop_all ;;
      5) stop_all; start_all ;;
      6) show_status ;;
      7) tmux select-pane -t "$SESSION:dashboard.1" 2>/dev/null || true ;;
      8) printf '\n  Dashboard cerrado. Los servicios continúan activos.\n'; tmux kill-session -t "$SESSION" 2>/dev/null || true; exit 0 ;;
      *) printf '\n  Opción no válida.\n' ;;
    esac
    printf '\n  Pulsa Enter para continuar... '
    read -r _ || true
  done
}

launch_dashboard() {
  if ! command -v tmux >/dev/null 2>&1; then
    printf 'No se encontró tmux. Instálalo para usar el dashboard dividido.\n'
    printf 'Ubuntu/Debian: sudo apt install tmux\nFedora: sudo dnf install tmux\nArch: sudo pacman -S tmux\n'
    exit 1
  fi
  if [[ -n "${TMUX:-}" ]]; then
    printf 'Ya estás dentro de tmux. Ejecuta este script desde una terminal normal.\n'; exit 1
  fi
  if tmux has-session -t "$SESSION" 2>/dev/null; then exec tmux attach-session -t "$SESSION"; fi
  tmux new-session -d -s "$SESSION" -n dashboard "bash '$ROOT_DIR/scripts/dev.sh' --menu '$SESSION'"
  tmux split-window -h -p 60 -t "$SESSION:dashboard" "bash '$ROOT_DIR/scripts/dev-logs.sh' '$ROOT_DIR'"
  tmux set-option -t "$SESSION" mouse on
  tmux set-option -t "$SESSION" status off
  tmux set-window-option -t "$SESSION:dashboard" pane-border-status top
  tmux set-window-option -t "$SESSION:dashboard" pane-border-format ' #{pane_title} '
  tmux set-window-option -t "$SESSION:dashboard" mode-keys vi
  tmux set-window-option -t "$SESSION:dashboard" pane-border-style default
  tmux set-window-option -t "$SESSION:dashboard" pane-active-border-style default
  if command -v wl-copy >/dev/null 2>&1; then
    tmux bind-key -T copy-mode-vi y send-keys -X copy-pipe-and-cancel 'wl-copy'
    tmux bind-key -T copy-mode-vi MouseDragEnd1Pane send-keys -X copy-pipe-and-cancel 'wl-copy'
  elif command -v xclip >/dev/null 2>&1; then
    tmux bind-key -T copy-mode-vi y send-keys -X copy-pipe-and-cancel 'xclip -selection clipboard'
    tmux bind-key -T copy-mode-vi MouseDragEnd1Pane send-keys -X copy-pipe-and-cancel 'xclip -selection clipboard'
  elif command -v xsel >/dev/null 2>&1; then
    tmux bind-key -T copy-mode-vi y send-keys -X copy-pipe-and-cancel 'xsel --clipboard --input'
    tmux bind-key -T copy-mode-vi MouseDragEnd1Pane send-keys -X copy-pipe-and-cancel 'xsel --clipboard --input'
  elif command -v pbcopy >/dev/null 2>&1; then
    tmux bind-key -T copy-mode-vi y send-keys -X copy-pipe-and-cancel 'pbcopy'
    tmux bind-key -T copy-mode-vi MouseDragEnd1Pane send-keys -X copy-pipe-and-cancel 'pbcopy'
  fi
  tmux select-pane -t "$SESSION:dashboard.0" -T 'CAGUAYO / CONTROL'
  tmux select-pane -t "$SESSION:dashboard.1" -T 'CAGUAYO / LOGS'
  tmux select-pane -t "$SESSION:dashboard.0"
  exec tmux attach-session -t "$SESSION"
}

if [[ "${1:-}" == "--menu" ]]; then SESSION="${2:-$SESSION}"; menu; else launch_dashboard; fi
