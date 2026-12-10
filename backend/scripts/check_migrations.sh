#!/usr/bin/env bash
# Verifica que el historial Alembic tenga exactamente un head.
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(cd -- "${SCRIPT_DIR}/.." && pwd)"
cd "$BACKEND_DIR"

if ! command -v uv >/dev/null 2>&1; then
    echo "ERROR: no se encontró 'uv' en PATH." >&2
    exit 2
fi

echo "Comprobando heads de Alembic..."
if ! HEADS_OUTPUT="$(uv run alembic heads)"; then
    echo "ERROR: Alembic no pudo consultar las revisiones." >&2
    exit 2
fi

printf '%s\n' "$HEADS_OUTPUT"

HEAD_COUNT="$(printf '%s\n' "$HEADS_OUTPUT" | grep -cE '\(head\)' || true)"

if [[ "$HEAD_COUNT" -ne 1 ]]; then
    echo "ERROR: se esperaba exactamente un head y se encontraron $HEAD_COUNT." >&2
    echo "Actualiza la rama desde dev y resuelve las ramas de migración antes de continuar." >&2
    exit 1
fi

echo "OK: el historial Alembic tiene un único head."
