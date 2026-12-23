# ITEMLI — ERP white-label (instalación de origen: Caguayo)

This repository contains **ITEMLI**, a comprehensive inventory and management system built with FastAPI (Python backend) and React (frontend).

## Modelo white-label: cómo vender la app a otros clientes

El software es **ITEMLI** (marca del producto, fija). Cada instalación pertenece a
**una empresa responsable** (el cliente) con su propia marca. Dos capas:

| | Marca del producto (ITEMLI) | Marca del cliente |
|---|---|---|
| Configuración | Fija accets en `frontend/public/producto/` | `.env` del despliegue del cliente |
| Aparece en | Login, Register, favicon, title | Sidebar, Home, Facturas, PDFs |

### Variables por cliente

**Backend** (`backend/.env`):

```env
EMPRESA_NOMBRE=MiCliente          # nombre corto: sidebar / / / saludos
EMPRESA_RAZON_SOCIAL=MiCliente S.C.  # razón social: facturas y PDFs
DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/micliente_erp
AUTH_DATABASE=micliente_erp       # igual a DATABASE_URL
```

**Frontend** (`frontend/.env`): el nombre se obtiene del backend
(`GET /api/v1/config/branding`); los `VITE_EMPRESA_NOMBRE` /
`VITE_EMPRESA_RAZON_SOCIAL` son solo fallback. El default de fábrica es el cliente de origen (*Caguayo*); cada despliegue nuevo pone su propio nombre.

### Assets por cliente

- `frontend/public/empresa/` — logos del cliente (`logo-black.png` para
  facturas, favicon opcional). Es pisable: sobreescribir por cliente.
- `frontend/public/producto/` — assets del producto; NO cambiarlos
  (`itemli-logo.png`, `favicon.ico`).

### Paleta

La paleta base (azul eléctrico del logo ITEMLI con acentos violeta)
vive en `frontend/tailwind.config.js` (`brand.*` y `panel.*`). Un
cliente puede pisarla editando solo eso.

### Checklist para vender a un cliente nuevo

1. Clonar repo (sin cachés/dumps: ver `.gitignore`).
2. Crear BD del cliente: `CREATE DATABASE micliente_erp;` (y las
   bases adicionales si el cliente usa varias dependencias).
3. `backend/.env` con `EMPRESA_NOMBRE`, `EMPRESA_RAZON_SOCIAL`, `DATABASE_URL`,
   `AUTH_DATABASE` (y credenciales admin si usará respaldos).
4. `frontend/.env` con `VITE_API_BASE_URL`.
5. `frontend/public/empresa/` con los logos del cliente.
6. `cd backend && uv run alembic upgrade head` (crea el esquema mediante la
   cadena real de migraciones).
7. `cd backend && uv run python -m scripts.init_catalogs micliente_erp`
   (inicializa catálogos base: monedas, provincias, municipios, grupos y
   funcionalidades; es idempotente).
8. `cd backend && uv run python -m scripts.init_office micliente_erp`
   (datos de oficina: dependencia, usuario admin y convenio base).
9. Crear el grupo administrador + usuarios del cliente.
10. Arrancar: `scripts/dev.sh` (start).
11. El módulo `etl/` es migration de datos desde el legacy de una
    instalación concreta: ignorarlo para nuevos clientes.

Los nombres de BD como `caguayo_sa` que aparecen más abajo son los de
la instalación de Caguayo (el primer cliente); cada cliente usa los suyos.

## Project Structure

- `backend/` - Python backend application
- `frontend/` - React frontend application
- `backend/scripts/` - Database management scripts
- `.env.example` - Plantilla de variables de entorno
- `scripts/setup.sh` - Script de setup para nueva PC (ver sección Setup)
- `scripts/dev.sh` - Script de desarrollo (menú start / stop / restart / status)

## Tecnologías

### Backend
- **FastAPI**: Framework web moderno y rápido para construir APIs con Python.
- **SQLModel**: ORM híbrido que combina SQLAlchemy y Pydantic.
- **PostgreSQL**: Base de datos relacional robusta.
- **Alembic**: Herramienta de migración de base de datos.
- **AsyncPG**: Driver asíncrono para PostgreSQL.
- **UV**: Gestor de paquetes y proyectos de Python ultra rápido.

### Frontend
- **React**: Biblioteca para construir interfaces de usuario.
- **TypeScript**: Superset de JavaScript con tipado estático.
- **Vite**: Herramienta de construcción frontend de próxima generación.
- **Tailwind CSS**: Framework CSS de utilidad primero.
- **React Query**: Gestión de estado del servidor en aplicaciones React.
- **pnPM**: Gestor de paquetes eficiente.

Verificación del frontend:

```bash
cd frontend
pnpm check          # tipos, lint, arquitectura, paleta, UI, tests, build y tamaño
pnpm test:coverage  # cobertura con umbrales por capa
pnpm e2e            # Playwright + axe (requiere Chromium instalado)
```

Guías: [`docs/presupuesto-bundle.md`](frontend/docs/presupuesto-bundle.md),
[`docs/checklist-responsive.md`](frontend/docs/checklist-responsive.md) y
[`docs/acciones-modulos.md`](frontend/docs/acciones-modulos.md).

## Prerrequisitos

- Python 3.13+
- Node.js 20+
- PostgreSQL 16+
- `uv` (instalar: `curl -LsSf https://astral.sh/uv/install.sh | sh`)
- `pnpm` (instalar: `npm install -g pnpm`)
- `tmux` (para el script de inicio rápido)

## Configuración inicial de PostgreSQL

### 1. Crear la base de datos

```bash
psql -U postgres -h localhost -p 5432

CREATE DATABASE caguayo_inventario;

\q
```

### 2. Crear usuario lector (opcional pero necesario para algunas funcionalidades)

```bash
psql -U postgres -h localhost -p 5432

CREATE USER usuariolector WITH PASSWORD 'usuariolector123';

GRANT CONNECT ON DATABASE caguayo_inventario TO usuariolector;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO usuariolector;

\du usuariolector
```

### 3. Inicializar la base de datos manualmente

Para crear el esquema y datos iniciales:

```bash
# 1. Crear la base de datos (si no existe)
psql -U postgres -h localhost -c "CREATE DATABASE caguayo_sa;"

# 2. Ejecutar migraciones de Alembic (crea el esquema; no siembra catálogos)
cd backend
uv run alembic upgrade head

# 3. Inicializar catálogos base (monedas, provincias, grupos, funcionalidades)
uv run python -m scripts.init_catalogs caguayo_sa

# 4. Inicializar datos de oficina principal (admin, convenio base)
uv run python -m scripts.init_office caguayo_sa
```

**Notas:**

- El nombre de la base de datos (`caguayo_sa`) debe coincidir con el de `backend/.env` (variable `DATABASE_URL`).
- `alembic upgrade head` ejecuta la cadena real de migraciones. Los catálogos genéricos ya no se siembran durante las migraciones.
- `scripts.init_catalogs` inserta catálogos base de forma idempotente y requiere que el esquema ya esté migrado.
- Una base con tablas pero sin `alembic_version` no se trata como vacía ni se marca con `stamp`; requiere conciliación manual.
- `init_office.py` crea los datos específicos de la oficina principal (dependencia matriz, usuario admin, convenio base).
- Para re-inicializar desde cero:

  ```bash
  psql -U postgres -h localhost -d caguayo_sa -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
  cd backend
  uv run alembic upgrade head
  uv run python -m scripts.init_catalogs caguayo_sa
  uv run python -m scripts.init_office caguayo_sa
  ```

## Setup en nueva PC

### Instalación automática (recomendado)

```bash
git clone <repo-url>
cd caguayo
./scripts/setup.sh
```

El script `setup.sh` hace todo automáticamente:

1. Verifica prerequisitos (uv, pnpm, psql)
2. Crea `.env` con valores generados aleatoriamente
3. Verifica conexión a PostgreSQL
4. Crea bases de datos (auth + central)
5. Ejecuta migraciones Alembic
6. Inicializa datos de oficina (admin, dependencia matriz)

**Credenciales por defecto:**

| Campo | Valor |
|-------|-------|
| Usuario | admin |
| Contraseña | Admin123@ |

> **Importante**: Cambiar la contraseña del admin en el primer inicio de sesión.

### Instalación manual

```bash
# 1. Copiar y configurar .env
cp .env.example .env
# Editar .env con tus valores (SECRET_KEY, POSTGRES_PASSWORD, etc.)

# 2. Crear bases de datos
psql -U postgres -c "CREATE DATABASE caguayo;"
psql -U postgres -c "CREATE DATABASE caguayo_sa;"

# 3. Aplicar migraciones reales
cd backend
DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5432/caguayo_sa" uv run alembic upgrade head
DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5432/caguayo" uv run alembic upgrade head

# 4. Inicializar catálogos y datos de oficina en cada base
uv run python -m scripts.init_catalogs caguayo_sa
uv run python -m scripts.init_catalogs caguayo
uv run python -m scripts.init_office caguayo_sa
uv run python -m scripts.init_office caguayo

# 5. Iniciar el sistema
cd ..
./scripts/dev.sh
```

### Variables de entorno importantes

| Variable | Descripción | Ejemplo |
|----------|-------------|---------|
| `AUTH_DATABASE` | BD principal de autenticación | `caguayo` |
| `CENTRAL_DATABASE` | BD central para replicar esquema a tenants | `caguayo_sa` |
| `SECRET_KEY` | Clave secreta para JWT | `(generada por setup.sh)` |
| `POSTGRES_PASSWORD` | Contraseña de PostgreSQL | `(generada por setup.sh)` |

### Crear tenant nuevo (multi-tenant)

Para crear una nueva base de datos de tenant (ej: `caguayo_sa`):

**Desde el panel admin:**
1. Ir a Administración → Dependencias
2. Crear nueva dependencia con `base_datos = caguayo_sa`
3. Se crea automáticamente con esquema replicado + catálogos

**Manualmente:**
```bash
cd backend
uv run python -c "
from src.services.database_service import DatabaseService
DatabaseService.crear_base_datos('caguayo_sa', init_office=True)
"
```

Esto ejecuta:
1. `CREATE DATABASE caguayo_sa`
2. Ejecuta la cadena real de migraciones (`alembic upgrade head`)
3. Inicializa los catálogos base (`scripts.init_catalogs`)
4. Replica catálogos personalizados desde la BD central si está configurada
5. `init_office` (admin user, dependencia matriz)

## Usuario Superadministrador

Al inicializar la base de datos con `init_office.py`, se crea automáticamente un super usuario:

| Campo | Valor |
|-------|-------|
| **Alias** | admin |
| **Contraseña** | admin123 |
| **Grupo** | ADMINISTRADOR (acceso total) |
| **Dependencia** | Caguayo Matriz |

**Importante**: Cambiar la contraseña en el primer inicio de sesión.

## Database Setup

The application uses PostgreSQL as the database. The schema and seed data are created with Alembic and `scripts/init_office.py`.

### Inicio rápido

1. Configure environment (first time only):
   ```bash
   cp .env.example .env
   # Edit .env and set SECRET_KEY and POSTGRES_PASSWORD
   ```

2. Aplicar migraciones e inicializar datos de oficina (ver *Database Initialization* más abajo).

3. Levantar el sistema con `./scripts/dev.sh` (ver *Ejecutar el sistema*).

   Servicios disponibles:
   - Backend API: http://localhost:8000
   - Frontend: http://localhost:5173
   - API Docs: http://localhost:8000/docs

### Database Initialization

During setup, the following runs automatically:

1. Creates the database
2. Runs `alembic upgrade head` (applies the real migration chain; no generic seed insertion)
3. Runs `scripts.init_catalogs` (idempotent base catalogs)
4. Executes `scripts.init_office` (creates admin user, main office data)

The data is split into two steps, both outside the Alembic chain:

**Base catalogs** (applied by `scripts.init_catalogs`):
- Monedas (USD, EUR, CUP)
- Tipos de contrato, convenio, movimiento
- Estados de contrato
- Provincias y municipios de Cuba
- Grupos ADMINISTRADOR y LECTOR with their permissions
- Funcionalidades del sistema

**Office data** (applied by `scripts/init_office.py`):
- Main dependency (Caguayo S.A)
- Superuser account:

  | Campo | Valor |
  |-------|-------|
  | **Usuario (alias)** | `admin` |
  | **Contraseña** | `Admin123@` |
  | **Grupo** | ADMINISTRADOR |
  | **Dependencia** | Caguayo Matriz |

- Base client and reception agreement

> **⚠️ Importante**: Cambiar la contraseña en el primer inicio de sesión.

#### Migrar bases de datos existentes

Si tienes bases de datos creadas con `init.sql` que nunca usaron Alembic:

```bash
# Diagnóstico: informa bases con/sin alembic_version; no modifica ninguna base
cd backend
uv run python -m scripts.stamp_all_databases --dry-run
```

Una base preexistente con tablas y sin `alembic_version` (o con la tabla vacía)
requiere conciliación manual antes de aplicar migraciones: Alembic la rechaza y
nunca la marca con `stamp` automáticamente. Las bases vacías se inicializan con
`alembic upgrade head` seguido de `scripts.init_catalogs` e `scripts.init_office`.

### Ejecutar el sistema

#### Inicio rápido (recomendado)

Usa el script interactivo `scripts/dev.sh` — menú con Start / Stop / Restart / Status para backend + frontend:

```bash
./scripts/dev.sh
```

#### Manual — Backend

1. Ensure PostgreSQL is running. Configure your connection in `backend/.env`:
   ```bash
   DATABASE_URL=postgresql+psycopg://USUARIO:CONTRASEÑA@localhost:5432/caguayo
   ```

2. Install dependencies:
   ```bash
   cd backend
   uv sync
   ```

3. Create and apply database migrations:
   ```bash
   cd backend
   uv run alembic upgrade head
   ```

4. Initialize catalogs and office data (admin user, main dependency):
   ```bash
   uv run python -m scripts.init_catalogs caguayo_sa
   uv run python -m scripts.init_office caguayo_sa
   ```

5. Run the backend:
   ```bash
   cd backend
   uv run uvicorn main:app --host 0.0.0.0 --port 8000
   ```

### Access log: qué se oculta

El access log de Uvicorn se mantiene activo, pero un filtro registrado en
`backend/src/access_log_filter.py` descarta las peticiones de bajo ruido:

| Ruta | Motivo |
|---|---|
| `/api/v1/logs` y subrutas | El frontend reporta cada llamada a la API con un `POST /logs` (`frontend/src/lib/api.ts:20`). Sin el filtro, estas líneas superan a las del tráfico real de negocio. |
| `/health` | Sondas de healthcheck. |
| `/` | Endpoint raíz de comprobación. |

El resto del tráfico de API sigue apareciendo con normalidad. El filtro se registra
al importar `backend/main.py`, por lo que aplica a todos los entornos de ejecución.
Para desactivar el filtrado, comentá la llamada a `install_access_log_filter()` en `main.py`.

#### Manual — Frontend

1. Install dependencies:
   ```bash
   cd frontend
   pnpm install
   ```

2. Run the frontend:
   ```bash
   cd frontend
   pnpm dev
   ```

## Vistas de Base de Datos

El sistema utiliza vistas en PostgreSQL para optimizar consultas.

### v_databases

Vista que lista todas las bases de datos disponibles en el servidor PostgreSQL (excepto templates).

**Creación:**
```sql
CREATE OR REPLACE VIEW v_databases AS 
SELECT datname as nombre_database 
FROM pg_database 
WHERE datistemplate = false 
ORDER BY datname;
```

**Uso en el backend:**
```python
# En backend/src/routes/conexiones.py
cur.execute("SELECT nombre_database FROM v_databases ORDER BY nombre_database")
```

## Database Schema

The application has 56 database tables, including:

### Core Tables
- `clientes` - Customer information
- `productos` - Product inventory
- `ventas` - Sales records
- `servicios` - Service offerings

### Reference Tables
- `moneda` - Currency
- `categorias` - Product categories
- `subcategorias` - Subcategories
- `tipo_movimiento` - Movement types
- `tipo_dependencia` - Dependency types
- `tipo_convenio` - Convention types
- `tipo_cliente` - Client types
- `tipo_proveedor` - Supplier types
- `tipo_contrato` - Contract types
- `estado_contrato` - Contract statuses
- `tipo_entidad` - Entity types

### Extended Tables
- `clientes_persona_natural` - Natural person clients
- `clientes_persona_juridica` - Legal entity clients
- `cliente_tcp` - TCP clients
- `dependencia` - Dependencies
- `provincia` - Provinces
- `municipio` - Municipalities
- `grupo` - Groups
- `usuarios` - Users
- `funcionalidad` - Functionalities
- `grupo_funcionalidad` - Group functionalities
- `sesion` - Sessions
- `conexion_database` - Database connections
- `especialidades_artisticas` - Artistic specialties
- `productos_en_liquidacion` - Products in liquidation
- `item_anexo` - Annex items
- `item_factura` - Invoice items
- `item_venta_efectivo` - Cash sale items
- `cuenta_dependencias` - Account dependencies
- `log` - System logs
- `pago` - Payments
- `servicios` - Services
- `solicitud_servicio` - Service requests
- `etapas` - Stages
- `tareas_etapa` - Stage tasks
- `persona_etapa` - Stage persons
- `factura_servicio` - Service invoices
- `pago_factura_servicio` - Service payment invoices
- `persona_liquidacion` - Liquidation persons
- `certificacion` - Certifications
- `items_factura_servicio` - Service invoice items
- `datos_generales_dependencia` - General dependency data
- `anexo` - Annexes
- `liquidacion` - Liquidations
- `transaccion` - Transactions
- `convenio` - Conventions
- `contrato` - Contracts
- `venta_efectivo` - Cash sales
- `cuenta` - Accounts

## API Documentation

The backend API is documented with FastAPI and includes:

- RESTful endpoints for all CRUD operations
- Authentication and authorization
- Database connection management
- CORS configuration

## Frontend Features

The frontend provides:

- User interface for managing clients
- Product inventory management
- Sales and service tracking
- Reporting and analytics
- User management and permissions

### Rendimiento de carga

La primera visita se mide y se vigila con:

```bash
cd frontend
pnpm build
pnpm check:size             # 250 kB gzip inicial / 500 kB por chunk
pnpm medir:carga            # tabla por módulo + baseline
```

Qué no romper:

- No importar `recharts` de forma estática: los gráficos se cargan con
  `React.lazy` desde `DashboardPage`, `TopProductosCard` y `ReporteGrafico`.
- No añadir imports eager de páginas en `App.tsx`: cada ruta usa un cargador de
  `src/app/rutas/cargadores.ts` y su propio chunk.
- El prefetch (`usePrecargaInactiva`, hover en el menú) es best-effort: si falla,
  la navegación normal vuelve a pedir el chunk.
- Los cambios de `docs/presupuesto-bundle.md` deben reflejar números medidos, no
  estimados.

## Migration

The application uses Alembic for database migrations. All migration files are included in the repository.

To run migrations:

1. Ensure PostgreSQL is running
2. Set the DATABASE_URL environment variable
3. Run:
   ```bash
   cd backend
   uv run alembic upgrade head
   ```

To create a new migration:

1. Make changes to the models
2. Run:
   ```bash
   cd backend
   uv run alembic revision --autogenerate -m "migration description"
   ```

3. Apply the migration:
   ```bash
   uv run alembic upgrade head
   ```

## License

This project is licensed under the MIT License.


### Desarrollo local: comandos de dev.sh

El lanzador conserva el menú interactivo y permite automatizar comandos:

```bash
./scripts/dev.sh doctor
./scripts/dev.sh start
./scripts/dev.sh status
./scripts/dev.sh logs backend -f
./scripts/dev.sh restart
./scripts/dev.sh stop
```

`doctor` verifica autenticación PostgreSQL y las revisiones/tablas de mensajería
en AUTH_DATABASE y CENTRAL_DATABASE. El arranque normal no aplica migraciones automáticamente. El menú clásico y
los comandos start/restart permiten arrancar aunque falten migraciones de
mensajería, mostrando el aviso de doctor. PostgreSQL debe estar accesible. Con el backend y demás escritores detenidos,
`./scripts/dev.sh migrate caguayo` (o la base central configurada) crea un
respaldo privado, verifica que su catálogo sea legible y solicita confirmación
antes de actualizar. La lectura del catálogo no reemplaza una restauración de
prueba. No usar este comando sobre esquemas legacy sin revisar.

Los logs, PIDs y respaldos se guardan en `.dev/` (ignorado por Git).
Start y stop gestionan solo procesos de este checkout. Los servicios escuchan
en localhost. Exit (opción 5) y Ctrl+C en el menú clásico detienen el ERP,
pero no Kafka. Los comandos directos start/restart dejan el ERP en segundo plano. Si el script anterior dejó
procesos activos, detenerlos en su terminal original antes del primer start.

Kafka es opcional e independiente (opciones 6–9 del menú clásico): `./scripts/dev.sh kafka start`,
`kafka status`, `kafka logs` y `kafka stop` usan podman-compose y el proyecto
local deploy existente. No eliminan volúmenes ni arrancan workers de outbox.
El worker sigue siendo una operación explícita por tenant según la documentación
de tesis. El script requiere Linux, Python del entorno backend (uv sync),
pnpm y PostgreSQL; para migrar también pg_dump/pg_restore.


### Mantenimiento local seguro

`./scripts/setup.sh` conserva los .env, instala dependencias con lockfiles y ejecuta doctor. Configura credenciales locales antes de la comprobación. `./scripts/setup.sh --bootstrap` solicita confirmación, crea las bases configuradas que falten e inicializa exclusivamente las vacías; las existentes no se modifican. Las credenciales iniciales generadas quedan en `.dev/`, no se imprimen. Para bases existentes usa `./scripts/dev.sh migrate BASE`.

El antiguo `reset_y_migrar.sh` ya no ejecuta una cadena automática ni elimina datos: `./scripts/reset_y_migrar.sh migrate BASE` exige confirmación y respaldo; `./scripts/reset_y_migrar.sh etl BASE` simula el ETL y `--commit` exige confirmación, respaldo y destino CENTRAL_DATABASE. No hay reanudación automática de una importación parcialmente escrita. Revisa la simulación y detén escritores antes de aplicar cambios.

`./scripts/watchdog_reset.sh --timeout 60` sólo espera una conexión local; no elimina archivos PID ni reinicia PostgreSQL. En Termux usa `./scripts/dev-termux.sh start` (servicios en segundo plano con watchdog que relanza lo que Android mate) o `./scripts/dev-termux.sh run &` (un supervisor mantiene PostgreSQL, backend y frontend como hijos suyos para sobrevivir al paso de Termux a segundo plano). Se comparte el launcher sin --reload y el comando try se retiró (usa curl explícitamente). La configuración anterior de credenciales en Git debe considerarse expuesta y rotarse; no basta con borrar el archivo actual.


### Inferencia local (tesis, Fase 2.2)

Consulta [la guía de inferencia local](docs/tesis/FASE_2_2_INFERENCIA_LOCAL.md) para iniciar llama.cpp con un GGUF externo y medir el proveedor en CPU. `scripts/llm.sh` no descarga modelos ni arranca el ERP. El benchmark usa exclusivamente preguntas ficticias y guarda sus informes en `.dev/llm/`.
