# Instalación y configuración de Nginx para Caguayo (Debian offline)

Esta guía está separada del procedimiento general de despliegue. Contiene los pasos para **descargar Nginx y sus dependencias en una máquina con Internet**, trasladarlos al servidor Debian sin Internet e instalarlo y configurarlo para Caguayo.

La configuración final se mantiene versionada en:

- `deploy/nginx/caguayo.conf`: virtual host HTTPS, frontend y proxy de API.
- `deploy/scripts/install-production.sh`: instala el virtual host, activa el sitio y valida Nginx.
- `deploy/scripts/generate-local-tls.sh`: genera la CA local y el certificado HTTPS.

> Importante: prepara los paquetes para la misma versión de Debian y arquitectura del servidor de producción. No mezcles paquetes de Debian 12 y Debian 13, ni paquetes amd64 y arm64.

## 1. Identificar la versión y arquitectura del servidor

En el servidor de producción (o antes de instalar Debian), registra:

```bash
cat /etc/os-release
dpkg --print-architecture
```

Anota el nombre/codename de Debian y la arquitectura. La máquina de preparación debe utilizar la misma versión.

## 2. Descargar Nginx y dependencias en una máquina con Internet

Realiza este paso en una máquina Debian con Internet, preferiblemente una instalación limpia de la misma versión y arquitectura que el servidor destino. Así se evita omitir dependencias que ya estuvieran instaladas en la máquina de preparación.

Crea el directorio de paquetes:

```bash
mkdir -p ~/caguayo-offline/nginx-debs
sudo apt-get update
sudo apt-get install --download-only --reinstall -y nginx openssl ca-certificates acl
```

Copia los paquetes descargados por APT:

```bash
sudo cp /var/cache/apt/archives/*.deb ~/caguayo-offline/nginx-debs/
sudo chown -R "$USER":"$USER" ~/caguayo-offline
```

Comprueba que se descargaron paquetes:

```bash
find ~/caguayo-offline/nginx-debs -maxdepth 1 -name '*.deb' -printf '%f\n' | sort
du -sh ~/caguayo-offline/nginx-debs
```

Si también se utilizará DNS local con dnsmasq, descárgalo en la máquina de preparación:

```bash
sudo apt-get install --download-only --reinstall -y dnsmasq
sudo cp /var/cache/apt/archives/*.deb ~/caguayo-offline/nginx-debs/
```

Empaqueta el conjunto para transportarlo:

```bash
cd ~/caguayo-offline
tar -czf nginx-debian-offline.tar.gz nginx-debs
```

Copia `nginx-debian-offline.tar.gz` al servidor mediante USB, disco externo o un recurso compartido de la LAN.

### Nota sobre dependencias

APT descarga los paquetes que necesita según el estado de la máquina de preparación. Por eso se recomienda una VM o instalación limpia que coincida con el servidor destino. Si se usa una máquina que ya tiene Nginx y sus bibliotecas instaladas, puede que no descargue todos los paquetes necesarios para un servidor recién instalado.

## 3. Instalar Nginx en el servidor sin Internet

Copia el archivo al servidor y extrae los paquetes:

```bash
mkdir -p ~/caguayo-offline
tar -xzf nginx-debian-offline.tar.gz -C ~/caguayo-offline
```

Instala todos los paquetes locales sin permitir que APT intente conectarse a Internet:

```bash
sudo apt install --no-download ~/caguayo-offline/nginx-debs/*.deb
```

Comprueba la instalación:

```bash
nginx -v
openssl version
systemctl status nginx --no-pager
```

Si APT informa que falta algún paquete, no continúes con la configuración: vuelve a la máquina de preparación, descarga esa dependencia para la misma versión/arquitectura de Debian y transfiérela al servidor.

## 4. Configurar Nginx para Caguayo

Asegúrate de que el repositorio permanece en su ubicación definitiva (no hace falta copiarlo a `/opt`), que el frontend ya fue compilado y que existen los dos archivos de entorno. En los comandos, sustituye `/ruta/donde/esta/caguayo` por la ruta absoluta real:

```bash
cd /ruta/donde/esta/caguayo
test -s frontend/dist/index.html
test -s .env
test -s backend/.env
```

Ejecuta el instalador de producción:

```bash
sudo ./deploy/scripts/install-production.sh
```

El instalador requiere el paquete Debian `acl` (`setfacl`) y realiza estas operaciones relacionadas con Nginx:

1. Genera la CA local y el certificado TLS de `caguayo.home.arpa`.
2. Sustituye `@APP_ROOT@` por la ruta real detectada del repositorio en `deploy/nginx/caguayo.conf`.
3. Instala el sitio como `/etc/nginx/sites-available/caguayo`.
4. Crea el enlace en `/etc/nginx/sites-enabled/caguayo`.
5. Deshabilita el sitio predeterminado de Debian.
6. Ejecuta `nginx -t` antes de reiniciar Nginx.
7. Habilita Nginx para que arranque automáticamente con Debian.

No copies manualmente el archivo de configuración sin sustituir `@APP_ROOT@`: el instalador realiza la sustitución con la ruta detectada y conserva una única fuente de configuración dentro del repositorio. También configura ACL para que `www-data` pueda atravesar los directorios padres y leer los estáticos, y para que `caguayo` pueda leer/ejecutar el backend. No concede permisos de escritura a esos servicios sobre el código.

## 5. Qué configura el virtual host

El archivo `deploy/nginx/caguayo.conf` deja configurado:

- HTTP (puerto 80) redirigido a HTTPS.
- HTTPS (puerto 443) para `caguayo.home.arpa`.
- Archivos estáticos del frontend desde `frontend/dist` en la ubicación real del repositorio.
- Proxy de `/api/` hacia FastAPI en `127.0.0.1:8000`.
- Excepción para `/api/v1/logs/stream` con buffering desactivado, necesaria para Server-Sent Events.
- Ruta `/health` hacia el backend.
- Caché de siete días para recursos estáticos y revalidación del documento principal.
- Límites y cabeceras HTTP básicas de seguridad.

El backend no debe exponerse directamente a la LAN. Uvicorn escucha en loopback; los clientes acceden a través de Nginx.

## 6. Validar y administrar Nginx

Valida la sintaxis y consulta el estado:

```bash
sudo nginx -t
sudo systemctl status nginx --no-pager
```

Recargar después de un cambio de configuración:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

Reiniciar:

```bash
sudo systemctl restart nginx
```

Consultar errores:

```bash
sudo journalctl -u nginx -n 100 --no-pager
sudo tail -n 100 /var/log/nginx/error.log
```

Probar desde el propio servidor:

```bash
curl -kI https://127.0.0.1/
curl -k https://127.0.0.1/health
```

La URL para los clientes será:

```text
https://caguayo.home.arpa
```

## 7. Certificado para los equipos de la LAN

El instalador deja la CA pública en:

```text
/usr/local/share/ca-certificates/caguayo-local-ca.crt
```

Copia **solo ese certificado público** a los equipos clientes e instálalo en el almacén de autoridades raíz de confianza. En Debian/Ubuntu:

```bash
sudo cp caguayo-local-ca.crt /usr/local/share/ca-certificates/
sudo update-ca-certificates
```

No distribuyas la clave privada de la CA:

```text
/etc/caguayo/ca/caguayo-local-ca.key
```

## 8. Puertos de red

Permite desde la LAN únicamente lo necesario:

| Puerto | Protocolo | Uso |
|---|---|---|
| 80 | TCP | Redirección a HTTPS |
| 443 | TCP | Acceso web a Caguayo |
| 53 | UDP/TCP | Solo si dnsmasq presta DNS local |

No abras los puertos 8000 (FastAPI) ni 5432 (PostgreSQL) a la LAN.

## 9. Relación con la guía general

El flujo completo de despliegue —backend, PostgreSQL, frontend, systemd y operación— está documentado en [README.md](README.md). Esta guía cubre únicamente la preparación offline e instalación/configuración de Nginx y sus componentes TLS.
