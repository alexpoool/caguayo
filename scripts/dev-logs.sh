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
# Patrones del formato "Simple". Se usan como expresiones regulares POSIX.
RE_ACTIVITY='error|exception|traceback|fatal|critical|failed|failure|panic|assertionerror|warning|warn'
RE_HTTP='"(GET|POST|PUT|PATCH|DELETE|OPTIONS|HEAD) [^"]* HTTP/[0-9.]+'
RE_STARTUP='hmr update|page reload|vite.*(error|warn)|compiled with|uvicorn running|application startup|application shutdown|vite v[0-9]|local:|ready in|started server process'
RE_CONTINUATION='caused by:|during handling'

# Colores ANSI. Se desactivan al redirigir la salida, con NO_COLOR o TERM=dumb.
COLOR_RESET=''
COLOR_BACKEND=''
COLOR_FRONTEND=''
COLOR_ERROR=''
COLOR_WARNING=''
COLOR_SUCCESS=''
COLOR_INFO=''
COLOR_MUTED=''
if [[ -t 1 && -z "${NO_COLOR:-}" && "${TERM:-}" != dumb ]]; then
  COLOR_RESET=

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
    local file="$1" source="$2" text showing=0
    # Coincidencias sin distinguir mayúsculas, también en bash 3.2 (macOS).
    shopt -s nocasematch
    # Bash procesa la salida de tail línea a línea y la imprime sin búfer.
    # No usamos awk: mawk (Debian 13) acumula la salida aunque se llame a
    # fflush() y el panel se queda vacío mientras tail -F sigue leyendo.
    tail -n 100 -F "$file" 2>/dev/null | while IFS= read -r text; do
      if [[ "$format" != 1 ]]; then
        printf '[%s] %s\n' "$source" "$text"
        continue
      fi
      if [[ "$text" =~ $RE_ACTIVITY || "$text" =~ $RE_HTTP ||
            "$text" =~ $RE_STARTUP || "$text" =~ ^info: || "$text" =~ ^\*\* ]]; then
        printf '[%s] %s\n' "$source" "$text"
        showing=1
      elif [[ "$showing" == 1 && ( "$text" =~ ^[[:space:]] || -z "$text" ||
              "$text" =~ $RE_CONTINUATION ) ]]; then
        printf '[%s] %s\n' "$source" "$text"
      else
        showing=0
      fi
    done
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
\\033[0m'
  COLOR_BACKEND=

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
    local file="$1" source="$2" text showing=0
    # Coincidencias sin distinguir mayúsculas, también en bash 3.2 (macOS).
    shopt -s nocasematch
    # Bash procesa la salida de tail línea a línea y la imprime sin búfer.
    # No usamos awk: mawk (Debian 13) acumula la salida aunque se llame a
    # fflush() y el panel se queda vacío mientras tail -F sigue leyendo.
    tail -n 100 -F "$file" 2>/dev/null | while IFS= read -r text; do
      if [[ "$format" != 1 ]]; then
        printf '[%s] %s\n' "$source" "$text"
        continue
      fi
      if [[ "$text" =~ $RE_ACTIVITY || "$text" =~ $RE_HTTP ||
            "$text" =~ $RE_STARTUP || "$text" =~ ^info: || "$text" =~ ^\*\* ]]; then
        printf '[%s] %s\n' "$source" "$text"
        showing=1
      elif [[ "$showing" == 1 && ( "$text" =~ ^[[:space:]] || -z "$text" ||
              "$text" =~ $RE_CONTINUATION ) ]]; then
        printf '[%s] %s\n' "$source" "$text"
      else
        showing=0
      fi
    done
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
\\033[36m'
  COLOR_FRONTEND=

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
    local file="$1" source="$2" text showing=0
    # Coincidencias sin distinguir mayúsculas, también en bash 3.2 (macOS).
    shopt -s nocasematch
    # Bash procesa la salida de tail línea a línea y la imprime sin búfer.
    # No usamos awk: mawk (Debian 13) acumula la salida aunque se llame a
    # fflush() y el panel se queda vacío mientras tail -F sigue leyendo.
    tail -n 100 -F "$file" 2>/dev/null | while IFS= read -r text; do
      if [[ "$format" != 1 ]]; then
        printf '[%s] %s\n' "$source" "$text"
        continue
      fi
      if [[ "$text" =~ $RE_ACTIVITY || "$text" =~ $RE_HTTP ||
            "$text" =~ $RE_STARTUP || "$text" =~ ^info: || "$text" =~ ^\*\* ]]; then
        printf '[%s] %s\n' "$source" "$text"
        showing=1
      elif [[ "$showing" == 1 && ( "$text" =~ ^[[:space:]] || -z "$text" ||
              "$text" =~ $RE_CONTINUATION ) ]]; then
        printf '[%s] %s\n' "$source" "$text"
      else
        showing=0
      fi
    done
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
\\033[35m'
  COLOR_ERROR=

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
    local file="$1" source="$2" text showing=0
    # Coincidencias sin distinguir mayúsculas, también en bash 3.2 (macOS).
    shopt -s nocasematch
    # Bash procesa la salida de tail línea a línea y la imprime sin búfer.
    # No usamos awk: mawk (Debian 13) acumula la salida aunque se llame a
    # fflush() y el panel se queda vacío mientras tail -F sigue leyendo.
    tail -n 100 -F "$file" 2>/dev/null | while IFS= read -r text; do
      if [[ "$format" != 1 ]]; then
        printf '[%s] %s\n' "$source" "$text"
        continue
      fi
      if [[ "$text" =~ $RE_ACTIVITY || "$text" =~ $RE_HTTP ||
            "$text" =~ $RE_STARTUP || "$text" =~ ^info: || "$text" =~ ^\*\* ]]; then
        printf '[%s] %s\n' "$source" "$text"
        showing=1
      elif [[ "$showing" == 1 && ( "$text" =~ ^[[:space:]] || -z "$text" ||
              "$text" =~ $RE_CONTINUATION ) ]]; then
        printf '[%s] %s\n' "$source" "$text"
      else
        showing=0
      fi
    done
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
\\033[31;1m'
  COLOR_WARNING=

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
    local file="$1" source="$2" text showing=0
    # Coincidencias sin distinguir mayúsculas, también en bash 3.2 (macOS).
    shopt -s nocasematch
    # Bash procesa la salida de tail línea a línea y la imprime sin búfer.
    # No usamos awk: mawk (Debian 13) acumula la salida aunque se llame a
    # fflush() y el panel se queda vacío mientras tail -F sigue leyendo.
    tail -n 100 -F "$file" 2>/dev/null | while IFS= read -r text; do
      if [[ "$format" != 1 ]]; then
        printf '[%s] %s\n' "$source" "$text"
        continue
      fi
      if [[ "$text" =~ $RE_ACTIVITY || "$text" =~ $RE_HTTP ||
            "$text" =~ $RE_STARTUP || "$text" =~ ^info: || "$text" =~ ^\*\* ]]; then
        printf '[%s] %s\n' "$source" "$text"
        showing=1
      elif [[ "$showing" == 1 && ( "$text" =~ ^[[:space:]] || -z "$text" ||
              "$text" =~ $RE_CONTINUATION ) ]]; then
        printf '[%s] %s\n' "$source" "$text"
      else
        showing=0
      fi
    done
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
\\033[33;1m'
  COLOR_SUCCESS=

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
    local file="$1" source="$2" text showing=0
    # Coincidencias sin distinguir mayúsculas, también en bash 3.2 (macOS).
    shopt -s nocasematch
    # Bash procesa la salida de tail línea a línea y la imprime sin búfer.
    # No usamos awk: mawk (Debian 13) acumula la salida aunque se llame a
    # fflush() y el panel se queda vacío mientras tail -F sigue leyendo.
    tail -n 100 -F "$file" 2>/dev/null | while IFS= read -r text; do
      if [[ "$format" != 1 ]]; then
        printf '[%s] %s\n' "$source" "$text"
        continue
      fi
      if [[ "$text" =~ $RE_ACTIVITY || "$text" =~ $RE_HTTP ||
            "$text" =~ $RE_STARTUP || "$text" =~ ^info: || "$text" =~ ^\*\* ]]; then
        printf '[%s] %s\n' "$source" "$text"
        showing=1
      elif [[ "$showing" == 1 && ( "$text" =~ ^[[:space:]] || -z "$text" ||
              "$text" =~ $RE_CONTINUATION ) ]]; then
        printf '[%s] %s\n' "$source" "$text"
      else
        showing=0
      fi
    done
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
\\033[32m'
  COLOR_INFO=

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
    local file="$1" source="$2" text showing=0
    # Coincidencias sin distinguir mayúsculas, también en bash 3.2 (macOS).
    shopt -s nocasematch
    # Bash procesa la salida de tail línea a línea y la imprime sin búfer.
    # No usamos awk: mawk (Debian 13) acumula la salida aunque se llame a
    # fflush() y el panel se queda vacío mientras tail -F sigue leyendo.
    tail -n 100 -F "$file" 2>/dev/null | while IFS= read -r text; do
      if [[ "$format" != 1 ]]; then
        printf '[%s] %s\n' "$source" "$text"
        continue
      fi
      if [[ "$text" =~ $RE_ACTIVITY || "$text" =~ $RE_HTTP ||
            "$text" =~ $RE_STARTUP || "$text" =~ ^info: || "$text" =~ ^\*\* ]]; then
        printf '[%s] %s\n' "$source" "$text"
        showing=1
      elif [[ "$showing" == 1 && ( "$text" =~ ^[[:space:]] || -z "$text" ||
              "$text" =~ $RE_CONTINUATION ) ]]; then
        printf '[%s] %s\n' "$source" "$text"
      else
        showing=0
      fi
    done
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
\\033[34m'
  COLOR_MUTED=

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
    local file="$1" source="$2" text showing=0
    # Coincidencias sin distinguir mayúsculas, también en bash 3.2 (macOS).
    shopt -s nocasematch
    # Bash procesa la salida de tail línea a línea y la imprime sin búfer.
    # No usamos awk: mawk (Debian 13) acumula la salida aunque se llame a
    # fflush() y el panel se queda vacío mientras tail -F sigue leyendo.
    tail -n 100 -F "$file" 2>/dev/null | while IFS= read -r text; do
      if [[ "$format" != 1 ]]; then
        printf '[%s] %s\n' "$source" "$text"
        continue
      fi
      if [[ "$text" =~ $RE_ACTIVITY || "$text" =~ $RE_HTTP ||
            "$text" =~ $RE_STARTUP || "$text" =~ ^info: || "$text" =~ ^\*\* ]]; then
        printf '[%s] %s\n' "$source" "$text"
        showing=1
      elif [[ "$showing" == 1 && ( "$text" =~ ^[[:space:]] || -z "$text" ||
              "$text" =~ $RE_CONTINUATION ) ]]; then
        printf '[%s] %s\n' "$source" "$text"
      else
        showing=0
      fi
    done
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
\\033[90m'
fi

# Imprime cada línea inmediatamente con hora, servicio y color semántico.
print_log() {
  local source="$1" text="$2" source_color="$COLOR_BACKEND"
  local text_color="$COLOR_RESET" timestamp
  [[ "$source" == FRONTEND ]] && source_color="$COLOR_FRONTEND"

  if [[ "$text" =~ error|exception|traceback|fatal|critical|failed|failure|panic|assertionerror ]]; then
    text_color="$COLOR_ERROR"
  elif [[ "$text" =~ warning|warn ]]; then
    text_color="$COLOR_WARNING"
  elif [[ "$text" =~ \"[[:space:]]([1-5][0-9][0-9])([[:space:]]|$) ]]; then
    case "${BASH_REMATCH[1]:0:1}" in
      2) text_color="$COLOR_SUCCESS" ;;
      3) text_color="$COLOR_INFO" ;;
      4) text_color="$COLOR_WARNING" ;;
      5) text_color="$COLOR_ERROR" ;;
    esac
  elif [[ "$text" =~ success|created|updated|completed|ready|started|startup.complete|application.started ]]; then
    text_color="$COLOR_SUCCESS"
  elif [[ "$text" =~ ^info:|^INFO:|^DEBUG: ]]; then
    text_color="$COLOR_INFO"
  else
    text_color="$COLOR_RESET"
  fi

  timestamp="$(date '+%H:%M:%S')"
  printf '%b[%s] [%s]%b %b%s%b\\n' \
    "$source_color" "$timestamp" "$source" "$COLOR_RESET" \
    "$text_color" "$text" "$COLOR_RESET"
}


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
    local file="$1" source="$2" text showing=0
    # Coincidencias sin distinguir mayúsculas, también en bash 3.2 (macOS).
    shopt -s nocasematch
    # Bash procesa la salida de tail línea a línea y la imprime sin búfer.
    # No usamos awk: mawk (Debian 13) acumula la salida aunque se llame a
    # fflush() y el panel se queda vacío mientras tail -F sigue leyendo.
    tail -n 100 -F "$file" 2>/dev/null | while IFS= read -r text; do
      if [[ "$format" != 1 ]]; then
        printf '[%s] %s\n' "$source" "$text"
        continue
      fi
      if [[ "$text" =~ $RE_ACTIVITY || "$text" =~ $RE_HTTP ||
            "$text" =~ $RE_STARTUP || "$text" =~ ^info: || "$text" =~ ^\*\* ]]; then
        printf '[%s] %s\n' "$source" "$text"
        showing=1
      elif [[ "$showing" == 1 && ( "$text" =~ ^[[:space:]] || -z "$text" ||
              "$text" =~ $RE_CONTINUATION ) ]]; then
        printf '[%s] %s\n' "$source" "$text"
      else
        showing=0
      fi
    done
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
