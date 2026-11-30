#!/usr/bin/env bash
# Preparación no destructiva. Las bases existentes se migran por separado.
set -euo pipefail
umask 077
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
case "${1:-}" in
  -h|--help) printf '%s\n' "Uso: scripts/setup.sh [--bootstrap]" "Sin argumentos: configura entorno, instala dependencias bloqueadas y diagnostica." "--bootstrap: crea/inicializa únicamente bases vacías locales, con confirmación."; exit 0 ;;
  ""|--bootstrap) ;;
  *) echo "Opción desconocida: $1" >&2; exit 2 ;;
esac
if (( $# > 1 )); then exit 2; fi
for cmd in uv pnpm python3; do
  command -v "$cmd" >/dev/null || { echo "Falta $cmd" >&2; exit 1; }
done
cd "$ROOT"
python3 - <<'PY'
from pathlib import Path
import secrets
for name in (".env", "backend/.env", "frontend/.env"):
    dest = Path(name)
    if dest.exists():
        print(f"Conservado: {name}")
        continue
    example = Path(name + ".example").read_text()
    if name == ".env":
        example = example.replace("change-me-to-a-random-64-char-string", secrets.token_hex(32))
    if name == "frontend/.env":
        example = example.replace("VITE_API_BASE_URL=http://localhost:8000/api/v1", "VITE_API_BASE_URL=/api/v1")
    with dest.open("x") as file:
        file.write(example)
    print(f"Creado: {name}")
    if name == "backend/.env":
        print("Configura el rol, contraseña y DATABASE_URL de PostgreSQL antes de continuar.")
PY
(cd backend && uv sync --frozen)
(cd frontend && pnpm install --frozen-lockfile)
if [[ "${1:-}" == "--bootstrap" ]]; then
  exec "$ROOT/backend/.venv/bin/python" "$ROOT/scripts/maintenance.py" bootstrap
fi
exec "$ROOT/scripts/dev.sh" doctor
