# Despliegue de producción de Caguayo en Debian (sin contenedores)

Esta configuración instala Caguayo como servicios nativos de Debian:

- Nginx sirve el frontend compilado y actúa como proxy inverso de /api/.
- FastAPI/Uvicorn se ejecuta mediante systemd, solo en 127.0.0.1:8000.
- PostgreSQL es el servicio local de base de datos.
- systemd inicia PostgreSQL, backend y Nginx al encender el servidor.
- El dominio interno predeterminado es `caguayo.erp` (configurable mediante `APP_DOMAIN`).
- HTTPS utiliza una autoridad certificadora local. Los equipos cliente deben confiar en esa CA.
- dnsmasq es opcional para resolver el nombre en toda la LAN. No se configura DHCP.

## Guía independiente de Nginx

La descarga offline de los paquetes de Nginx, su instalación en Debian sin Internet y la configuración del virtual host están detalladas en [README_NGINX.md](README_NGINX.md).

## 1. Requisitos del servidor

Recomendado: Debian 13 (Trixie) x86_64, con:

- Python 3.13 o superior.
- Node.js 22.12 o superior y pnpm compatible con el lockfile v9.
- uv instalado.
- PostgreSQL instalado.
- Redis Server instalado (`redis-server`) y habilitado como servicio local.
- Nginx, OpenSSL y el paquete Debian `acl` (comando `setfacl`).
- curl, sudo, systemd, psql y createdb.
- dnsmasq, solo si este servidor también prestará DNS local.

Debian 12 no incluye Python 3.13 de forma predeterminada. Si se usa Debian 12, debe prepararse Python 3.13 por un medio compatible y probado antes del despliegue.

**Preparación offline:** los paquetes Debian (incluido `redis-server`), Python y Node no se descargan desde estos scripts. En una máquina de preparación con la misma arquitectura y versiones, descarga los paquetes .deb y llena las cachés de uv y pnpm. Transfiere esos paquetes/cachés al servidor por USB, disco local o repositorio LAN. deploy.sh usa explícitamente los modos offline; fallará de forma visible si falta una dependencia en caché.

## 2. Ubicación del proyecto

Mantén el repositorio en su ubicación definitiva; **no es necesario copiarlo a /opt ni duplicarlo**. El instalador detecta automáticamente la raíz a partir de su propia ubicación.

Por ejemplo, puede permanecer en:

    /home/paris/Projects/caguayo

La ruta debe ser absoluta y estable, y el disco debe estar montado antes de iniciar los servicios. Si se prepara desde otra máquina con Git, puede transferirse un bundle o un archivo del repositorio. No es necesario que el servidor tenga acceso a GitHub. En los comandos siguientes, sustituye `/ruta/donde/esta/caguayo` por la ubicación real.

## 3. Configuración de entorno y PostgreSQL

Copia las plantillas:

    cd /ruta/donde/esta/caguayo
    cp .env.example .env
    cp backend/.env.example backend/.env

Edita ambos archivos. En el .env raíz configura como mínimo:

    SECRET_KEY=VALOR_ALEATORIO_LARGO
    AUTH_DATABASE=caguayo
    CENTRAL_DATABASE=caguayo_sa

Genera la clave, por ejemplo:

    openssl rand -hex 32

En backend/.env configura las credenciales reales de PostgreSQL y Redis. Mantén `REDIS_URL=redis://127.0.0.1:6379/0` salvo que Redis esté en otro host; `CACHE_TTL_SECONDS` controla la vigencia de las respuestas cacheadas. El backend sigue funcionando sin Redis si `REDIS_URL` se omite, pero no tendrá caché compartida. La base indicada al final de DATABASE_URL debe ser exactamente la misma que AUTH_DATABASE del .env raíz (por defecto, caguayo), porque esa URL es la conexión inicial del backend. POSTGRES_DB y CENTRAL_DATABASE deben coincidir (por defecto, caguayo_sa). La plantilla usa un rol dedicado llamado caguayo, no el superusuario postgres. Cambia los valores de ejemplo en DATABASE_URL, POSTGRES_PASSWORD, ADMIN_DB_PASSWORD y LECTOR_PASSWORD por contraseñas aleatorias (usa el mismo valor para las cuatro, si así lo define la plantilla).

Crea el rol antes del despliegue, usando exactamente la contraseña que guardaste en backend/.env:

    sudo -u postgres psql -c "CREATE ROLE caguayo LOGIN CREATEDB PASSWORD 'CONTRASENA_ALEATORIA';"

No conserves las contraseñas de ejemplo. El instalador protege ambos .env como root:caguayo, modo 0640, y concede lectura mediante ACL únicamente al usuario que ejecutó el despliegue. Así ese usuario puede ejecutar futuras actualizaciones sin hacer públicos los secretos.

## 4. Preparar las cachés offline

En la máquina de preparación, con el mismo checkout y versiones:

    cd /ruta/donde/esta/caguayo/backend
    uv sync --frozen --no-dev
    uv cache dir

    cd /ruta/donde/esta/caguayo/frontend
    pnpm install --frozen-lockfile
    pnpm store path

Transfiere las cachés de uv y pnpm al usuario que ejecutará el despliegue en el servidor. La caché de pnpm debe ser accesible por ese usuario. Alternativamente, prepara un artefacto de despliegue que ya contenga las dependencias, respetando las versiones de Python/Node y la arquitectura.

## 5. Despliegue completo con un comando

Con las dependencias del sistema instaladas, las cachés offline preparadas y ambos archivos .env configurados, ejecuta:

    cd /ruta/donde/esta/caguayo
    ./deploy/scripts/deploy.sh

El script solicita sudo cuando lo necesita y realiza el proceso completo:

1. Comprueba las dependencias del servidor, versiones y archivos de configuración.
2. Habilita e inicia PostgreSQL.
3. Sincroniza el entorno Python desde la caché offline.
4. Instala las dependencias frontend desde el store offline.
5. Compila React con VITE_API_BASE_URL=/api/v1.
6. Crea las bases configuradas si no existen.
7. Ejecuta alembic upgrade heads e inicializa los datos de oficina de cada base.
8. Instala/configura el servicio FastAPI de systemd y el sitio Nginx.
9. Genera la CA local y el certificado HTTPS para el dominio configurado (por defecto, `caguayo.erp`).
10. Habilita y arranca PostgreSQL, backend y Nginx.

El usuario PostgreSQL indicado en backend/.env debe poder crear bases de datos y aplicar migraciones. Haz un respaldo antes de actualizar una instalación que ya contenga información real.

El comando no instala paquetes Debian, Node, Python, uv ni pnpm, no crea el rol PostgreSQL y no configura las cachés offline: esos requisitos deben estar preparados previamente. Tampoco configura DNS ni el firewall de la LAN.

## 6. Resolución del dominio en el servidor y en la LAN

El instalador configura Nginx y el certificado, pero **no crea automáticamente el registro DNS**. Para el dominio predeterminado usa `caguayo.erp`. Si desplegaste con otro valor de `APP_DOMAIN`, sustituye ese nombre en todos los ejemplos de esta sección.

### En el mismo servidor donde está instalado Caguayo

Si también abres Firefox en el propio servidor, añade una entrada local en `/etc/hosts` que apunte al loopback:

    echo "127.0.0.1 caguayo.erp" | sudo tee -a /etc/hosts

Comprueba la resolución:

    getent hosts caguayo.erp

La salida debe mostrar `127.0.0.1`. Después podrás abrir `https://caguayo.erp` desde ese mismo equipo.

### Desde otros equipos de la red local

1. Asigna al servidor una IP fija o una reserva DHCP. En este ejemplo se usa `192.168.1.100`; reemplázala por la IP real del servidor.
2. Elige una de estas alternativas para que los demás equipos resuelvan el nombre:

**Opción A: DNS local para toda la LAN (recomendado).** Si instalaste dnsmasq en el servidor, ejecuta:

    sudo ./deploy/scripts/configure-dnsmasq.sh 192.168.1.100

En el router configura el DHCP para entregar `192.168.1.100` como servidor DNS a los equipos de la LAN. El script configura dnsmasq, pero no modifica ni habilita el servicio DHCP del router. Los clientes deben renovar su concesión DHCP o reconectar a la red para recibir el DNS nuevo.

**Opción B: entrada manual en cada equipo.** Si no puedes configurar el DNS del router, añade esta línea al archivo `hosts` de cada dispositivo:

    192.168.1.100 caguayo.erp

En Linux, edita `/etc/hosts` o ejecuta:

    echo "192.168.1.100 caguayo.erp" | sudo tee -a /etc/hosts

En Windows, edita como administrador:

    C:\Windows\System32\drivers\etc\hosts

En macOS, edita `/etc/hosts` con permisos de administrador.

Verifica desde cada cliente:

    getent hosts caguayo.erp

En Windows puedes usar:

    nslookup caguayo.erp

La resolución debe devolver la IP LAN del servidor, no `127.0.0.1`.

No uses `.local`, porque está reservado para mDNS. Usa el dominio configurado en el instalador y mantén el mismo nombre en DNS/hosts, Nginx y el certificado.

## 7. Confiar en el certificado HTTPS

Copia el certificado público generado en:

    /usr/local/share/ca-certificates/caguayo-local-ca.crt

En Debian/Ubuntu cliente:

    sudo cp caguayo-local-ca.crt /usr/local/share/ca-certificates/
    sudo update-ca-certificates

En Windows, importa el certificado en Equipo local → Entidades de certificación raíz de confianza. En otros sistemas, instálalo en el almacén de autoridades raíz de confianza del sistema/navegador.

No distribuyas la clave privada de la CA: /etc/caguayo/ca/caguayo-local-ca.key.

## 8. Operación y diagnóstico

Acceso de usuario:

    https://caguayo.erp

Comandos:

    sudo systemctl status postgresql caguayo-backend nginx
    sudo systemctl restart caguayo-backend
    sudo journalctl -u caguayo-backend -f
    sudo nginx -t
    ./deploy/scripts/status.sh

Para que los clientes accedan, permite en el firewall solo desde la LAN:

- TCP 443 (HTTPS).
- TCP 80 (solo redirección a HTTPS).
- UDP y TCP 53 si dnsmasq presta DNS.

No abras a la LAN los puertos 8000 (FastAPI) ni 5432 (PostgreSQL).

## 9. Consideraciones offline

El funcionamiento normal de la aplicación no requiere Internet si todos sus recursos y servicios están en la LAN. Esta configuración no instala ni configura actualizaciones del sistema operativo, sincronización externa, correo, servicios de terceros ni respaldos fuera del servidor. Revisa las funcionalidades que dependan de servicios externos antes de declarar el entorno completamente aislado.

Haz respaldos periódicos de PostgreSQL y de los archivos de configuración/empresa. El dominio solo será resoluble desde equipos que usen el DNS local o tengan la entrada correspondiente en hosts.
