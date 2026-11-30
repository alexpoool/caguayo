#!/usr/bin/env bash
# Espera acotada; nunca borra postmaster.pid ni relanza operaciones de escritura.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/backend"
exec .venv/bin/python "$ROOT/scripts/maintenance.py" wait-db "$@"
