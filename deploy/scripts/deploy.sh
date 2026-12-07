#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)"
cd "$ROOT_DIR"

for cmd in uv pnpm node sudo; do
  command -v "$cmd" >/dev/null || { echo "Falta el comando requerido: $cmd" >&2; exit 1; }
done
for cmd in nginx openssl setfacl redis-server; do
  command -v "$cmd" >/dev/null || { echo "Falta el requisito del servidor: $cmd (paquetes nginx, openssl y acl)." >&2; exit 1; }
done
[[ -f uv.lock && -f frontend/pnpm-lock.yaml ]] || { echo "Faltan archivos lock." >&2; exit 1; }
[[ -s .env && -s backend/.env ]] || {
  echo "Configura .env y backend/.env antes del despliegue." >&2
  exit 1
}
grep -q '^REDIS_URL=redis://' backend/.env || {
  echo "Define REDIS_URL=redis://127.0.0.1:6379/0 en backend/.env." >&2
  exit 1
}
sudo -v
sudo systemctl cat redis-server.service >/dev/null 2>&1 || {
  echo "Redis no está instalado o no existe redis-server.service." >&2
  exit 1
}
sudo systemctl cat postgresql.service >/dev/null 2>&1 || {
  echo "PostgreSQL no está instalado o no existe postgresql.service." >&2
  exit 1
}
node -e 'const [a,b]=process.versions.node.split(".").map(Number); if(a<22 || (a===22 && b<12)) process.exit(1)' || {
  echo "Se requiere Node.js 22.12 o superior para compilar el frontend." >&2
  exit 1
}

echo "Iniciando PostgreSQL..."
sudo systemctl enable --now postgresql
sudo systemctl enable --now redis-server

SERVICE_WAS_ACTIVE=0
if sudo systemctl is-active --quiet caguayo-backend 2>/dev/null; then
  SERVICE_WAS_ACTIVE=1
  sudo systemctl stop caguayo-backend
fi

restore_service() {
  if [[ "$SERVICE_WAS_ACTIVE" == "1" ]]; then
    sudo systemctl start caguayo-backend || true
  fi
}
trap restore_service EXIT

echo "[1/5] Instalando dependencias Python desde caché local..."
(cd "$ROOT_DIR/backend" && uv sync --offline --frozen --no-dev)

echo "[2/5] Instalando dependencias frontend desde el almacén local..."
(cd "$ROOT_DIR/frontend" && pnpm install --offline --frozen-lockfile)

echo "[3/5] Compilando React para producción..."
(cd "$ROOT_DIR/frontend" && VITE_API_BASE_URL=/api/v1 pnpm build)

echo "[4/5] Aplicando migraciones e inicializando bases configuradas..."
"$ROOT_DIR/deploy/scripts/bootstrap-databases.sh"

# Los estáticos son públicos; el entorno Python queda accesible mediante las
# ACL específicas que configura install-production.sh para el usuario caguayo.
chmod -R a+rX "$ROOT_DIR/frontend/dist"

echo "[5/5] Instalando y arrancando Nginx, FastAPI y systemd..."
sudo "$ROOT_DIR/deploy/scripts/install-production.sh"

# El instalador ya dejó el backend iniciado y habilitado en systemd.
SERVICE_WAS_ACTIVE=0
trap - EXIT

echo
echo "Despliegue completado."
echo "Caguayo: https://caguayo.home.arpa"
echo "Servicios: sudo systemctl status postgresql redis-server caguayo-backend nginx"
