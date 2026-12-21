#!/usr/bin/env bash
# Lanzador compatible con Termux, bash y fish (invocándolo mediante bash).
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
SCRIPT_DIR="$ROOT/tests a realizar"
PYTHON_SCRIPT="$SCRIPT_DIR/diagnostico_facturacion_documental.py"

if [[ -x "$ROOT/backend/.venv/bin/python" ]]; then
  PYTHON="$ROOT/backend/.venv/bin/python"
elif [[ -x "$ROOT/.venv/bin/python" ]]; then
  PYTHON="$ROOT/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON="$(command -v python3)"
else
  echo "ERROR: no se encontró Python 3 ni un entorno virtual del proyecto." >&2
  exit 2
fi

exec "$PYTHON" "$PYTHON_SCRIPT" "$@"
