#!/usr/bin/env bash
set -Eeuo pipefail

# Dominio único para TLS y Nginx. Puede sobrescribirse al ejecutar el instalador.
APP_DOMAIN="${APP_DOMAIN:-caguayo.erp}"
if [[ ! "$APP_DOMAIN" =~ ^[A-Za-z0-9.-]+$ ]]; then
  echo "APP_DOMAIN no es un nombre DNS válido: $APP_DOMAIN" >&2
  exit 1
fi

if [[ $EUID -ne 0 ]]; then
  echo "Ejecuta: sudo ./deploy/scripts/install-production.sh" >&2
  exit 1
fi

# La ubicación se obtiene desde este propio script: no se copia el repositorio.
APP_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)"
DEPLOY_USER="${SUDO_USER:-}"
if [[ "$APP_ROOT" == "/" || "$APP_ROOT" == "/opt" ]]; then
  echo "La raíz detectada no parece ser el repositorio Caguayo: $APP_ROOT" >&2
  exit 1
fi
# systemd no debe recibir comillas literales ni rutas con espacios en estas
# directivas. Evitar también caracteres que alteren las plantillas.
if [[ "$APP_ROOT" =~ [[:space:]] || "$APP_ROOT" == *'"'* || "$APP_ROOT" == *'$'* || "$APP_ROOT" == *$'\n'* ]]; then
  echo "La ruta del repositorio no puede contener espacios, comillas, '$' ni saltos de línea: $APP_ROOT" >&2
  exit 1
fi
REPO_ESCAPED="$(printf '%s' "$APP_ROOT" | sed 's/[\\&|]/\\&/g')"
SYSTEMD_ROOT="${APP_ROOT//%/%%}"
SYSTEMD_ROOT_ESCAPED="$(printf '%s' "$SYSTEMD_ROOT" | sed 's/[\\&|]/\\&/g')"

for file in "$APP_ROOT/.env" "$APP_ROOT/backend/.env"; do
  [[ -s "$file" ]] || { echo "Falta configurar $file a partir de su .env.example." >&2; exit 1; }
done
grep -q '^AUTH_DATABASE=.' "$APP_ROOT/.env" || { echo "Define AUTH_DATABASE en .env"; exit 1; }
grep -q '^CENTRAL_DATABASE=.' "$APP_ROOT/.env" || { echo "Define CENTRAL_DATABASE en .env"; exit 1; }
grep -q '^SECRET_KEY=.' "$APP_ROOT/.env" || { echo "Define SECRET_KEY en .env"; exit 1; }
grep -q '^DATABASE_URL=.' "$APP_ROOT/backend/.env" || { echo "Define DATABASE_URL en backend/.env"; exit 1; }
grep -q '^REDIS_URL=redis://' "$APP_ROOT/backend/.env" || { echo "Define REDIS_URL=redis://127.0.0.1:6379/0 en backend/.env"; exit 1; }
SECRET_VALUE="$(sed -n 's/^SECRET_KEY=//p' "$APP_ROOT/.env" | tail -n 1 | tr -d "\"'")"
if [[ -z "$SECRET_VALUE" || "$SECRET_VALUE" == "change-me-to-a-random-64-char-string" || "$SECRET_VALUE" == "change-me-in-production" ]]; then
  echo "SECRET_KEY no puede conservar el valor de ejemplo." >&2
  exit 1
fi
[[ -x "$APP_ROOT/backend/.venv/bin/uvicorn" ]] || { echo "Falta backend/.venv. Ejecuta deploy/scripts/deploy.sh."; exit 1; }
[[ -s "$APP_ROOT/frontend/dist/index.html" ]] || { echo "Falta frontend/dist. Ejecuta deploy/scripts/deploy.sh."; exit 1; }
command -v nginx >/dev/null || { echo "Nginx no está instalado."; exit 1; }
command -v openssl >/dev/null || { echo "openssl no está instalado."; exit 1; }
command -v setfacl >/dev/null || { echo "Falta setfacl. Instala el paquete Debian 'acl' antes de continuar."; exit 1; }
command -v redis-server >/dev/null || { echo "Redis no está instalado. Instala el paquete Debian 'redis-server'."; exit 1; }
command -v systemd-analyze >/dev/null || { echo "Falta systemd-analyze; se necesita systemd para validar la unidad."; exit 1; }
systemctl cat redis-server.service >/dev/null 2>&1 || { echo "No se encuentra redis-server.service."; exit 1; }
systemctl cat postgresql.service >/dev/null 2>&1 || { echo "No se encuentra postgresql.service."; exit 1; }

if ! id caguayo >/dev/null 2>&1; then
  useradd --system --user-group --home-dir /nonexistent --shell /usr/sbin/nologin caguayo
fi
id www-data >/dev/null 2>&1 || { echo "No se encuentra el usuario www-data de Nginx."; exit 1; }

install -d -o caguayo -g caguayo -m 0750 /var/backups/postgresql /var/log/caguayo
chown root:caguayo "$APP_ROOT/.env" "$APP_ROOT/backend/.env"
chmod 0640 "$APP_ROOT/.env" "$APP_ROOT/backend/.env"
# El usuario que lanza deploy.sh necesita leer la configuración en futuras
# actualizaciones; conserva los archivos root-owned y concede solo lectura.
if [[ -n "$DEPLOY_USER" ]] && id "$DEPLOY_USER" >/dev/null 2>&1; then
  setfacl -m "u:${DEPLOY_USER}:r" "$APP_ROOT/.env" "$APP_ROOT/backend/.env"
fi

# Permitir atravesar únicamente los directorios padres. No se concede listado
# de los directorios personales ni permisos de escritura sobre el repositorio.
parent="$(dirname "$APP_ROOT")"
while [[ "$parent" != "/" ]]; do
  setfacl -m u:caguayo:--x,u:www-data:--x "$parent"
  parent="$(dirname "$parent")"
done
setfacl -m u:caguayo:--x,u:www-data:--x "$APP_ROOT"
setfacl -m u:www-data:--x "$APP_ROOT/frontend"

# FastAPI necesita leer/ejecutar backend y su entorno virtual.
setfacl -R -m u:caguayo:rX "$APP_ROOT/backend"
while IFS= read -r -d '' directory; do
  setfacl -m d:u:caguayo:rX "$directory"
done < <(find "$APP_ROOT/backend" -type d -print0)

# Nginx solo necesita leer los archivos compilados. deploy.sh también mantiene
# frontend/dist legible tras cada compilación.
chmod -R a+rX "$APP_ROOT/frontend/dist"

APP_DOMAIN="$APP_DOMAIN" "$APP_ROOT/deploy/scripts/generate-local-tls.sh"

# Detener cualquier unidad previa antes de sustituirla. Evita que una unidad
# antigua (por ejemplo, instalada cuando el proyecto vivía en /opt/caguayo)
# siga intentando reiniciarse durante la actualización.
systemctl stop caguayo-backend.service 2>/dev/null || true

sed "s|@APP_ROOT@|$SYSTEMD_ROOT_ESCAPED|g" \
  "$APP_ROOT/deploy/systemd/caguayo-backend.service" \
  > /etc/systemd/system/caguayo-backend.service
chmod 0644 /etc/systemd/system/caguayo-backend.service

echo "Validando unidad systemd generada..."
systemd-analyze verify /etc/systemd/system/caguayo-backend.service

sed \
  -e "s|@APP_ROOT@|$REPO_ESCAPED|g" \
  -e "s|@APP_DOMAIN@|$APP_DOMAIN|g" \
  "$APP_ROOT/deploy/nginx/caguayo.conf" \
  > /etc/nginx/sites-available/caguayo
ln -sfn /etc/nginx/sites-available/caguayo /etc/nginx/sites-enabled/caguayo
rm -f /etc/nginx/sites-enabled/default

nginx -t
systemctl daemon-reload
systemctl reset-failed caguayo-backend.service 2>/dev/null || true
systemctl enable postgresql
systemctl enable redis-server
systemctl enable nginx
systemctl enable caguayo-backend
systemctl start postgresql
systemctl start redis-server
systemctl restart caguayo-backend
systemctl restart nginx

echo
echo "Caguayo quedó configurado para iniciar con Debian."
echo "Repositorio: $APP_ROOT"
echo "URL: https://$APP_DOMAIN"
echo "Comprueba: systemctl status caguayo-backend nginx postgresql redis-server"
echo "CA pública para clientes: /usr/local/share/ca-certificates/caguayo-local-ca.crt"
echo "No distribuyas la clave privada: /etc/caguayo/ca/caguayo-local-ca.key"
