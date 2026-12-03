#!/usr/bin/env bash
# Caguayo: launcher de desarrollo (Linux).
set -euo pipefail
ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR/backend"
if [[ -x .venv/bin/python ]]; then
  exec .venv/bin/python "$ROOT_DIR/scripts/dev.py" "$@"
fi
if ! command -v uv >/dev/null 2>&1; then
  echo "Instala uv y ejecuta uv sync desde backend." >&2
  exit 1
fi
exec uv run --no-sync python "$ROOT_DIR/scripts/dev.py" "$@"
