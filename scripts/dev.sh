#!/usr/bin/env bash
# =============================================================================
#  🌴 Caguayo — Script de Desarrollo
#  Menú clásico: ERP + Kafka opcional
# =============================================================================

# ── Colores y formato ──────────────────────────────────────────────────────
R='\033[1;31m'    # Rojo bold
G='\033[1;32m'    # Verde bold
Y='\033[1;33m'    # Amarillo bold
B='\033[1;34m'    # Azul bold
M='\033[1;35m'    # Magenta bold
C='\033[1;36m'    # Cian bold
W='\033[1;37m'    # Blanco bold
D='\033[0m'       # Reset
DIM='\033[2m'     # Dim
UL='\033[4m'      # Underline
BG_R='\033[41m'   # Background rojo
BG_G='\033[42m'   # Background verde
BG_B='\033[44m'   # Background azul
BG_M='\033[45m'   # Background magenta
BG_C='\033[46m'   # Background cian

# El menú clásico delega operaciones al gestor seguro de este checkout.
ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"

print_banner() {
  echo ""
  echo -e "${BG_M}${W}                                                                    ${D}"
  echo -e "${BG_M}${W}   🌴  C A G U A Y O   —   SISTEMA DE GESTIÓN  🌴               ${D}"
  echo -e "${BG_M}${W}                                                                    ${D}"
  echo ""
}

section() {
  echo ""
  echo -e "${B}   ┌─────────────────────────────────────────────────────────┐${D}"
  echo -e "${B}   │${D}  $1"
  echo -e "${B}   └─────────────────────────────────────────────────────────┘${D}"
  echo ""
}

ok() {
  echo -e "   ${BG_G}${W} ✔ ${D} ${G}$1${D}"
}

warn() {
  echo -e "   ${Y}⚠ ${D} ${Y}$1${D}"
}

fail() {
  echo -e "   ${BG_R}${W} ✘ ${D} ${R}$1${D}"
}

info() {
  echo -e "   ${C}ℹ ${D} ${DIM}$1${D}"
}

step() {
  echo -e "   ${M}▸${D} ${W}$1${D} ${DIM}...${D}"
}

run_dev() (
  cd "$ROOT_DIR/backend" || exit 1
  if [[ -x .venv/bin/python ]]; then
    exec .venv/bin/python "$ROOT_DIR/scripts/dev.py" "$@"
  fi
  if ! command -v uv >/dev/null 2>&1; then
    fail "Instala uv y ejecuta uv sync desde backend."
    exit 1
  fi
  exec uv run --no-sync python "$ROOT_DIR/scripts/dev.py" "$@"
)

do_start() {
  section "🚀 ${W}Iniciando Backend + Frontend${D}"
  # Como en el lanzador clásico, no bloquear el ERP por migraciones de mensajería.
  # El gestor sigue comprobando PostgreSQL y muestra las migraciones pendientes.
  if run_dev start --allow-unmigrated "$@"; then
    ok "Sistema activo"
    info "Frontend: http://localhost:5173"
    info "Backend:  http://localhost:8000"
    info "API Docs: http://localhost:8000/docs"
    info "Kafka es opcional; no se inicia con el ERP."
    return 0
  fi
  fail "No se pudo iniciar el ERP. Consulta logs."
  return 1
}

do_stop() {
  section "🛑 ${W}Deteniendo servicios${D}"
  run_dev stop
}

do_restart() {
  section "🔄 ${W}Reiniciando servicios${D}"
  run_dev restart --allow-unmigrated "$@"
}

do_status() {
  section "📊 ${W}Estado de servicios${D}"
  run_dev status
}

do_kafka() {
  section "Kafka · $1"
  run_dev kafka "$@"
}

cleanup() {
  trap - INT TERM
  echo ""
  do_stop || { fail "No se pudieron detener todos los servicios del ERP."; exit 1; }
  echo -e "${M}   🌴 ¡Hasta luego!${D}"
  info "Kafka conserva su estado; usa Kafka stop para detenerlo."
  exit 0
}

# Los comandos directos mantienen la compatibilidad con setup.sh y Termux.
if (( $# > 0 )); then
  case "$1" in
    start) shift; run_dev start --allow-unmigrated "$@" ;;
    restart) shift; run_dev restart --allow-unmigrated "$@" ;;
    *) run_dev "$@" ;;
  esac
  exit $?
fi

# No abrir el menú si no hay terminal interactiva.
if [[ ! -t 0 ]]; then
  run_dev --help
  exit 2
fi

print_banner

show_menu() {
  echo -e "   ${C}╔═══════════════════════════════════════════════════════╗${D}"
  echo -e "   ${C}║${D}  ${W}1)${D}  ${G}▶ Start${D}    Iniciar servicios                      ${C}║${D}"
  echo -e "   ${C}║${D}  ${W}2)${D}  ${R}■ Stop${D}     Detener servicios                     ${C}║${D}"
  echo -e "   ${C}║${D}  ${W}3)${D}  ${Y}↻ Restart${D}  Reiniciar servicios                   ${C}║${D}"
  echo -e "   ${C}║${D}  ${W}4)${D}  ${B}📊 Status${D}  Ver estado de servicios                ${C}║${D}"
  echo -e "   ${C}║${D}  ${W}5)${D}  ${M}✕ Exit${D}     Salir y detener el ERP                 ${C}║${D}"
  echo -e "   ${C}╠════════════ Kafka (opcional) ═════════════════════════╣${D}"
  echo -e "   ${C}║${D}  ${W}6)${D}  ${G}▶ Kafka Start${D}   Iniciar broker                   ${C}║${D}"
  echo -e "   ${C}║${D}  ${W}7)${D}  ${R}■ Kafka Stop${D}    Detener broker                   ${C}║${D}"
  echo -e "   ${C}║${D}  ${W}8)${D}  ${B}Kafka Status${D}    Estado del broker                ${C}║${D}"
  echo -e "   ${C}║${D}  ${W}9)${D}  ${B}Kafka Logs${D}      Registros del broker             ${C}║${D}"
  echo -e "   ${C}╠═══════════════════════════════════════════════════════╣${D}"
  echo -e "   ${C}║${D}  ${W}10)${D} Logs    Registros del ERP                         ${C}║${D}"
  echo -e "   ${C}║${D}  ${W}11)${D} Doctor  Diagnosticar PostgreSQL                    ${C}║${D}"
  echo -e "   ${C}╚═══════════════════════════════════════════════════════╝${D}"
  echo -ne "   ${DIM}Selecciona una opción:${D} "
}

trap cleanup INT TERM
while true; do
  show_menu
  read -r choice || cleanup
  case "$choice" in
    1|start|Start) do_start ;;
    2|stop|Stop) do_stop ;;
    3|restart|Restart) do_restart ;;
    4|status|Status) do_status ;;
    0|5|exit|Exit|quit|Quit) cleanup ;;
    6) do_kafka start ;;
    7) do_kafka stop ;;
    8) do_kafka status ;;
    9) do_kafka logs ;;
    10|logs) run_dev logs all ;;
    11|doctor) run_dev doctor ;;
    *) warn "Opción no válida" ;;
  esac
  echo ""
done
