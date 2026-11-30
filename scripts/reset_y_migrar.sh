#!/usr/bin/env bash
# Compatibilidad con el antiguo reset: no elimina datos ni usa marcas antiguas.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
case "${1:-}" in
  migrate|etl) ;;
  *) printf '%s\n' "Uso: scripts/reset_y_migrar.sh migrate BASE" "     scripts/reset_y_migrar.sh etl BASE [--commit]" "No hay reset automático. El ETL sin --commit es simulación."; exit 0 ;;
esac
cd "$ROOT/backend"
exec .venv/bin/python "$ROOT/scripts/maintenance.py" "$@"
