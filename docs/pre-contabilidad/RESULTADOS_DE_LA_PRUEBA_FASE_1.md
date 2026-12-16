# Resultados de la prueba — Fase 1

- **Proyecto:** ERP Caguayo / ITEMLI
- **Rama:** `pre-contabilidad`
- **Commit probado (código de aplicación):** `9fdd46f21a4a2b8d3b68998bcb06f8a84066a665`
- **HEAD del repositorio durante la ronda 2:** `6c1339627ca48b3a4eaa288201b727a406320b0c` (solo agrega el documento de resultados del Bloque 1; sin cambios de código)
- **Fecha de ejecución:** Bloque 1: 2026-12-16T12:08:09-05:00. Ronda 2 (bloques 2 a 6, parcial): 2026-12-16, entre 12:25 y 14:03 (UTC-05:00).
- **Bloque ejecutado:** Bloque 1 completo; bloques 2 a 6 con alcance parcial; bloques 7 y 8 no ejecutados.
- **Estado general:** Bloque 1 aprobado; bloques 2 a 6 con resultados parciales, fallos y pendientes; bloques 7 y 8 pendientes.
- **Alcance:** el Bloque 1 se ejecutó solo, conforme a la entrega inicial de la sección 11 de `PRUEBAS_DE_FASE_1.md`. La ronda 2 registra las pruebas efectivamente ejecutadas después: inspección estática, base desechable, suite backend por archivos y pruebas ETL. No se ejecutaron todos los IDs de los bloques 2 a 8.

## 1. Ficha de ejecución

```text
BLOQUE: 1 — Entorno, repositorio y línea base
FECHA: 2026-12-16T12:08:09-05:00
RAMA: pre-contabilidad
COMMIT: 9fdd46f21a4a2b8d3b68998bcb06f8a84066a665
PRUEBAS EJECUTADAS: ENV-01 a ENV-09
RESULTADO: Aprobado
ERRORES O ADVERTENCIAS: sin errores. Se observa que no existe la rama local master; se usó la referencia remota origin/master. La rama local dev está desactualizada respecto a origin/dev.
PRUEBAS OMITIDAS Y MOTIVO: bloques 2 a 8, pendientes según la sección 11 del protocolo.
EVIDENCIA ADJUNTA: salidas de comandos incluidas en este documento, censuradas y sin secretos.
```

## 2. Actualización previa de la rama

Se ejecutó `git pull --ff-only origin pre-contabilidad` desde `pre-contabilidad`.

- Rango actualizado: `3b1201d7..9fdd46f2`
- Entregado: `PRUEBAS_DE_FASE_1.md` y enlace en `docs/pre-contabilidad/README.md`
- Resultado: fast-forward sin conflictos.

## 3. Resultados por prueba

| ID | Prueba | Estado | Resultado observado |
|---|---|---|---|
| ENV-01 | Sistema y arquitectura | Aprobada | Android 12, dispositivo DE2118, arquitectura `arm64-v8a`, kernel Linux `5.4.254-qgki-gea8c3f3383bc`, shell Fish. |
| ENV-02 | Recursos | Aprobada | Sistema de archivos de datos con 51G totales, 39G usados y 11G disponibles (79%). Memoria: 3.4Gi totales, ~0.9Gi disponibles; swap: 3.5Gi totales. Repositorio: ~419M. |
| ENV-03 | Herramientas | Aprobada | Git 2.54.0, Python 3.13.13, pip 26.1.2, Node v24.17.0, npm 11.17.0, psql 18.2, PostgreSQL 18.2. Ausentes: Bun, Java, Gradle, Docker y Podman. `ruff` disponible; `pytest` no disponible como comando global. |
| ENV-04 | Estado Git | Aprobada | Rama actual `pre-contabilidad`, árbol limpio, sin archivos modificados ni no rastreados, sincronizada con `origin/pre-contabilidad`. |
| ENV-05 | Remotos | Aprobada | Remoto `origin`: `https://github.com/alexpoool/caguayo.git` (fetch y push). Sin credenciales embebidas. |
| ENV-06 | Ramas | Aprobada | Existen `pre-contabilidad`, `dev` local, `origin/pre-contabilidad`, `origin/dev` y `origin/master`. No existe rama local `master`. |
| ENV-07 | Historial | Aprobada | HEAD en `9fdd46f21a4a2b8d3b68998bcb06f8a84066a665`; últimos commits revisados y registrados. |
| ENV-08 | Diferencias | Aprobada | `pre-contabilidad` respecto a `dev` local: 8 commits adelante, 0 atrás. Respecto a `origin/dev`: 8 adelante, 27 atrás. Respecto a `origin/master`: 772 adelante, 1 atrás. |
| ENV-09 | Árbol | Aprobada | Presentes `backend`, `frontend`, `mobile`, `docs`, `.github/workflows`, `etl`, `scripts`, `deploy` y `AGENTS.md`. |

## 4. Evidencia de entorno (ENV-01 a ENV-03)

```text
2026-12-16T12:08:09-05:00
Linux localhost 5.4.254-qgki-gea8c3f3383bc #1 SMP PREEMPT Tue Oct 14 23:27:55 CST 2025 aarch64 Android
SHELL=/data/data/com.termux/files/usr/bin/fish
PWD=/data/data/com.termux/files/home/caguayo
Modelo: DE2118
Android: 12
ABI: arm64-v8a
```

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/block/dm-45  51G   39G   11G  79% /data/data/com.google.android.gms
MemTotal:        3568988 kB
MemAvailable:     984068 kB
SwapTotal:       3670008 kB
du -sh .: 419M
```

```text
git: /data/data/com.termux/files/usr/bin/git (git version 2.54.0)
python: /data/data/com.termux/files/usr/bin/python (Python 3.13.13)
pip: 26.1.2
node: /data/data/com.termux/files/usr/bin/node (v24.17.0)
npm: /data/data/com.termux/files/usr/bin/npm (11.17.0)
psql: /data/data/com.termux/files/usr/bin/psql (PostgreSQL 18.2)
postgres: /data/data/com.termux/files/usr/bin/postgres (PostgreSQL 18.2)
ruff: /data/data/com.termux/files/usr/bin/ruff
Ausentes: bun, java, gradle, docker, podman, pytest (comando global)
```

## 5. Evidencia de repositorio (ENV-04 a ENV-08)

```text
## pre-contabilidad...origin/pre-contabilidad
On branch pre-contabilidad
Your branch is up to date with 'origin/pre-contabilidad'.
nothing to commit, working tree clean
```

```text
origin	https://github.com/alexpoool/caguayo.git (fetch)
origin	https://github.com/alexpoool/caguayo.git (push)
```

```text
9fdd46f21a4a2b8d3b68998bcb06f8a84066a665 (pre-contabilidad, origin/pre-contabilidad, HEAD)
1ac5505b3db620e5751c66ce6d96178b8ca412cb (dev local)
9d704d62f529a1e8b85b018106971ba0eee45bee (origin/dev)
928287ee36883f103cf514c535bd396917bac391 (origin/master)
```

Últimos commits:

```text
9fdd46f2 docs(pre-contabilidad): enlazar pruebas de fase 1
bacb3ab9 docs(pre-contabilidad): agregar protocolo de pruebas de fase 1
3b1201d7 Restaurar supervisor y watchdog en el launcher de Termux
a18af9e9 Corregir arranque Termux con PostgreSQL automático y head Alembic dinámico
3fb63495 docs: registrar resultado inicial de GitHub Actions
0a11bb8b docs: registrar hallazgos iniciales de pre-contabilidad
d7b39753 ci: añadir diagnóstico integral pre-contabilidad
ed5eab22 docs: documentar plan maestro de preparación contable
1ac5505b Merge pull request #165 from alexpoool/fix/rrhh-capacitacion-modal-formularios
cee79763 Completar documentación de modales de capacitación
```

Relaciones entre ramas:

```text
dev...pre-contabilidad (local):        0 adelante, 8 atrás desde pre-contabilidad
origin/dev...origin/pre-contabilidad: 27 adelante, 8 atrás desde pre-contabilidad
origin/master...origin/pre-contabilidad: 1 adelante, 772 atrás desde pre-contabilidad
```

La rama local `dev` no se modificó durante esta ejecución. Se hizo `git fetch` de `origin` para comparar referencias remotas actualizadas.

Diferencias de `pre-contabilidad` respecto a `dev` local (resumen de archivos):

```text
 .github/workflows/pre-contabilidad-diagnostico.yml | 172 ++++++
 README.md                                          |   2 +-
 docs/REGISTRO_DE_TRABAJO_Y_ESTADO.md               |  33 ++
 docs/pre-contabilidad/DIAGNOSTICO_INICIAL.md       | 214 +++++++
 .../PLAN_MAESTRO_PRECONTABILIDAD.md                | 449 ++++++++++++++
 docs/pre-contabilidad/PRUEBAS_DE_FASE_1.md         | 644 +++++++++++++++++++++
 docs/pre-contabilidad/README.md                    |  20 +
 scripts/dev-termux.sh                              | 497 +++++++++++++++-
 scripts/dev.py                                     |  30 +-
 scripts/maintenance.py                             |   4 +-
 10 files changed, 2036 insertions(+), 29 deletions(-)
```

## 6. Evidencia de estructura (ENV-09)

Entradas de primer nivel:

```text
.agents
.dev
.env
.env.example
.git
.github
.gitignore
AGENTS.md
README.md
backend
deploy
docs
etl
frontend
mobile
pyproject.toml
scripts
uv.lock
```

Componentes verificados:

```text
backend: presente
frontend: presente
mobile: presente
docs: presente
.github/workflows: presente
etl: presente
scripts: presente
deploy: presente
```

Workflows presentes en `.github/workflows`:

```text
alembic-heads.yml
android-build.yml
frontend-build.yml
frontend-check.yml
pre-contabilidad-diagnostico.yml
react-build.yml
rrhh-acreditaciones-tests.yml
rrhh-capacitacion-e2e.yml
rrhh-capacitacion-tests.yml
rrhh-competencias-fase3.yml
rrhh-empleados-contratos-tests.yml
```

## 7. Observaciones e incidencias

- No se produjeron errores durante el Bloque 1.
- No existe rama local `master`; las comparaciones contra `master` se realizaron con `origin/master`.
- La rama local `dev` está 27 commits por detrás de `origin/dev`; no se actualizó porque la tarea solicitó actualizar únicamente `pre-contabilidad`.
- No hay Bun, Java, Gradle, Docker ni Podman instalados. Esto condicionará los bloques de Android, frontend y ejecución en contenedores si se requieren esas herramientas.
- `pytest` no está disponible como comando global; será necesario verificar el entorno virtual o el gestor previsto antes de ejecutar pruebas (TST-02/TST-03).

## 8. Pruebas omitidas y motivo

| Bloque | Estado | Motivo |
|---|---|---|
| 2. Arquitectura | Pendiente | La sección 11 solicita completar únicamente el Bloque 1 y revisar resultados antes de avanzar. |
| 3. Backend | Pendiente | Depende del Bloque 2 y requiere definir entorno de prueba aislado. |
| 4. Base de datos y migraciones | Pendiente | Requiere base PostgreSQL temporal desechable y revisión previa del procedimiento. |
| 5. Seguridad | Pendiente | Requiere entorno aislado con datos sintéticos y autorización del responsable. |
| 6. Pruebas y CI/CD | Pendiente | Requiere completar TST-02 y TST-03 antes de ejecutar pytest. |
| 7. Integridad económica | Pendiente | Depende de bloques previos y de datos sintéticos en base desechable. |
| 8. Integración y recuperación | Pendiente | Depende de bloques previos y de entorno temporal para restauración. |

## 9. Conclusión del Bloque 1 (ronda 1)

El Bloque 1 se considera **aprobado**: se identificaron sin ambigüedad el repositorio, la rama `pre-contabilidad`, el commit exacto `9fdd46f21a4a2b8d3b68998bcb06f8a84066a665`, el estado limpio del árbol y las limitaciones del entorno Termux. No se modificó código, configuración, datos ni esquema; este documento es el único cambio de la ejecución.

---

# Ronda 2 — Bloques 2 a 6 (parcial)

## 10. Ficha de ejecución de la ronda 2

```text
BLOQUE: 2 a 6 (alcance parcial; bloques 7 y 8 no ejecutados)
FECHA: 2026-12-16, entre 12:25 y 14:03 (UTC-05:00)
RAMA: pre-contabilidad
COMMIT: 6c1339627ca48b3a4eaa288201b727a406320b0c (código de aplicación igual a 9fdd46f2)
PRUEBAS EJECUTADAS:
  - Compilación Python y Ruff sobre backend.
  - Importación de la app y enumeración de rutas FastAPI.
  - PostgreSQL 18.2 desechable en puerto 55432, base caguayo_test.
  - Alembic heads/history, upgrade heads en base vacía e init_office.
  - Suite backend por archivos: 66 archivos, 1010 pruebas recolectadas.
  - Suite ETL: 116 aprobadas, 12 omitidas.
  - Inspección estática de conftest, CORS, dependencias, configuración y workflows.
RESULTADO:
  - Bloque 1 aprobado.
  - Backend: 856 passed, 150 failed, 0 errors, 4 skipped (1010 pruebas).
  - ETL: 116 passed, 12 skipped.
  - 42 archivos de test verdes y 24 con fallos u omisiones.
  - No se ejecutaron pruebas de frontend, Android, cobertura, CI remoto,
    restauración, concurrencia ni la matriz completa de seguridad/economía.
ERRORES O ADVERTENCIAS:
  - 150 fallos en la suite backend; se detallan por archivo y por grupo.
  - El intento de suite completa en un solo proceso perdió el postmaster
    de PostgreSQL por recursos y produjo 436 errores de conexión; se
    reemplazó por ejecuciones por archivo con base recreada.
  - Dos pruebas de registro intentaron conectar a localhost:5432
    (caguayo_sa/caguayo_test) por nombres/puertos codificados; la conexión
    fue rechazada y no se tocó ninguna base real.
PRUEBAS OMITIDAS Y MOTIVO:
  - Frontend: no ejecutado en esta ronda.
  - Android: bloqueado por ausencia de Java, Gradle y SDK.
  - Cobertura, concurrencia, restauración y bloques 7/8: no ejecutados.
EVIDENCIA ADJUNTA:
  - Salidas y conteos incluidos en este documento; logs temporales en
    /data/data/com.termux/files/usr/tmp/preconta_fase1 (fuera del repo).
```

## 11. Salvaguardas y entorno aislado

- **PostgreSQL desechable:** clúster temporal inicializado en `/data/data/com.termux/files/usr/tmp/preconta_fase1/data`, puerto `55432`, base `caguayo_test`. No se usó la base real ni datos reales.
- **Copia aislada del backend:** `/data/data/com.termux/files/usr/tmp/preconta_fase1/backend_iso`, sin `backend/.env` y con `.venv` enlazado al del repositorio. Se exportaron variables de prueba no sensibles (`DATABASE_URL`, `AUTH_DATABASE`, `SECRET_KEY` de prueba, `ADMIN_DB_*`, `POSTGRES_*`, `KAFKA_ENABLED=false`).
- **Reinicio por archivo:** para cada archivo se eliminó y recreó `caguayo_test`, se ejecutó `alembic upgrade heads` y `python -m scripts.init_office caguayo_test`, y luego se lanzó `pytest` con tiempo límite. La siembra `init_office` insertó una dependencia, un usuario, un cliente, un convenio y un anexo; el catálogo quedó con 2 grupos y 40 funcionalidades.
- **Ajuste por memoria:** el entorno Termux tiene 3.4 GiB de RAM y el postmaster fue terminado al ejecutar toda la suite junta. Las ejecuciones por archivo usaron `shared_buffers=16MB`, `max_connections=20`, `work_mem=1MB`, `maintenance_work_mem=16MB`.
- **Revisión de `backend/tests/conftest.py`:** las fixtures usan `DATABASE_URL` directamente; `pytest_sessionfinish` abre una conexión con `psycopg2` y ejecuta varios `UPDATE`/`DELETE` sobre tablas de nómina/evaluaciones/empleados. Esto ratifica el riesgo D-07 del diagnóstico inicial: la suite solo debe ejecutarse contra una base desechable.
- **Fuga de destino detectada:** `tests/test_register.py` codifica la base `caguayo_sa` y `tests/test_register_grupo.py` toma `ADMIN_DB_NAME` para conexiones directas y para el payload; además el registro resuelve la conexión por el registro de dependencias en `localhost:5432`. En el entorno aislado esas conexiones fueron rechazadas (`Connection refused`) o fallaron porque `caguayo_sa` no existe en el puerto 55432. No hubo acceso a datos reales.

## 12. Bloque 2 — Arquitectura y estructura (ARC-01 a ARC-10)

**Estado del bloque:** parcial; inventario y tecnologías inspeccionados, dependencias cruzadas y diferencias documentales sin auditoría exhaustiva.

| ID | Prueba | Estado | Resultado observado |
|---|---|---|---|
| ARC-01 | Inventario de carpetas | Aprobada | Backend con 276 archivos `.py` en `src` (57 rutas, 56 servicios, 60 modelos, 46 DTO, 18 repositorios, 7 dominio, 5 mensajería, 10 utilidades), 158 migraciones y 66 archivos de test. `frontend/src` con 369 archivos, `mobile` con 111, `etl` con 37 `.py`, `backend/scripts` 14 `.py`, `deploy` 11 y `.github/workflows` 11. |
| ARC-02 | Tecnologías | Aprobada | Backend: Python >=3.13, FastAPI >=0.133.1, SQLModel >=0.0.37, SQLAlchemy >=2.0, asyncpg, psycopg2, Alembic >=1.12, python-jose, bcrypt, reportlab, openpyxl. Pruebas: pytest >=9, pytest-asyncio, httpx, aiosqlite; `ruff` local 0.15.19 frente a `>=0.15.20` declarado. Frontend: React ^18.3.1, Vite ^7.3.1, TypeScript ^5.9.3, Vitest ^5.1.0, Playwright ^1.65.0, `pnpm@12.23.0`. Mobile: Android Gradle Plugin 8.6.0, Kotlin 2.0.20, Compose. |
| ARC-03 | Puntos de entrada | Aprobada | `backend/main.py` crea la app FastAPI, ejecuta `load_dotenv(override=True)`, monta `api_router` bajo `/api/v1` y CORS; la app importada expone 591 rutas `APIRoute`. Frontend Vite/React y app Android con Gradle. |
| ARC-04 | Capas backend | Aprobada con reservas | Existen carpetas separadas de rutas, DTO, servicios, repositorios, modelos, dominio, mensajería y utilidades. La inspección no fue exhaustiva para medir uniformidad real entre módulos. |
| ARC-05 | Módulos de negocio | Aprobada | Rutas por módulo (principales): `servicios` 69, `configuracion` 39, `rrhh_catalogos` 35, `ventas_operaciones` 31, `rrhh_capacitacion` 31, `rrhh_competencias` 26, `reportes_router` 23, `dependencias` 19, `administracion` 18, `dj08` 16, `movimientos` 13, `mensajeria` 13, `liquidaciones` 12, `rrhh_nomina` 12, `productos` 11, `pagos` 3, `ventas` 5, `compras` 5. |
| ARC-06 | Dependencias cruzadas | Requiere análisis | No se completó inventario de accesos directos entre módulos; queda pendiente para la siguiente ronda. |
| ARC-07 | Configuración | Aprobada (nombres, sin secretos) | Variables detectadas en backend: `ADMIN_DB_HOST/PORT/USER/PASSWORD/NAME`, `ADMIN_CONN_DB`, `ADMIN_DEFAULT_PASSWORD_HASH`, `AUTH_DATABASE`, `BACKEND_HOST`, `BACKEND_PORT`, `BACKUP_DIR`, `CENTRAL_DATABASE`, `CORS_ORIGINS`, `DATABASE_URL`, `PG_DB`, `POSTGRES_DB`, `PROYECTO_DIR`, `SECRET_KEY`, `SQL_ECHO`. Frontend: `VITE_API_BASE_URL`, `VITE_EMPRESA_NOMBRE`, `VITE_EMPRESA_RAZON_SOCIAL`. `SECRET_KEY` es obligatoria al importar autenticación. |
| ARC-08 | Servicios externos | Aprobada (inventario) | PostgreSQL como almacén principal; mensajería/Outbox y WebSocket en `backend/src/messaging` con opción Kafka (`deploy/compose.kafka.tesis.yml`); backups y ETL por archivos. No se ejecutaron contenedores (Docker/Podman ausentes). |
| ARC-09 | Ejecución y despliegue | Parcial | Hay 11 workflows en `.github/workflows`, scripts en `scripts`/`deploy` (nginx, systemd) y un compose de Kafka. No se ejecutó despliegue ni contenedores en Termux. |
| ARC-10 | Documentación | Requiere análisis | No se completó la comparación entre arquitectura documentada y código; pendiente. |

## 13. Bloque 3 — Backend, calidad y contratos (BE-01 a BE-16)

### 13.1 Inspección estática

| ID | Prueba | Estado | Resultado observado |
|---|---|---|---|
| BE-01 | Sintaxis Python | Aprobada | `python -m compileall -q backend/src backend/tests` terminó con código 0. |
| BE-02 | Linter | Fallida (hallazgos) | `ruff check backend/src`: 188 errores. `ruff check backend/tests`: 45 errores. Total 233 (127 corregibles automáticamente). Desglose: F401 96, F841 69, E402 44, F811 8, E712 8, E701 2, E711 2, F821 2, F541 2. |
| BE-03 | Importaciones | Parcial | La app importó y enumeró 591 rutas. `tests/test_solicitudes_total_header.py` falló por `ImportError: cannot import name 'solicitud_servicio_repo' from 'src.repository.servicio_repo'`. |
| BE-04 | Configuración | Aprobada (prueba aislada) | La configuración cargó con variables de prueba; se verificó que `SECRET_KEY` es obligatoria y no se imprimieron valores sensibles. |
| BE-05 | Arranque | Parcial | La app y el cliente de pruebas arrancaron en el entorno aislado; no se dejó un servidor Uvicorn independiente en ejecución. |
| BE-06 | Manejo de errores | Parcial | `test_error_handling`: 9 passed. `test_auth_endpoints`: 22 passed, 1 failed (`PATCH /api/v1/anexos/1` devolvió 405 en lugar de 401). |
| BE-07 | Transacciones | Requiere análisis | No se auditó flujo por flujo en esta ronda; se mantiene el hallazgo estático D-03 sobre doble commit en pagos. |
| BE-08 | Validación | Parcial / con fallos | Se observaron fallos de contrato: `TipoMovimientoCreate/Read/Update.factor` tipado como `int` en DTO frente a `Decimal` en modelo/migración; errores 400/409 en validaciones RRHH; `PersonaLiquidacionUpdate` sin atributo `numero`. |

### 13.2 Inventario de API y autorización preliminar

- La app expone **591 rutas `APIRoute`**.
- Un conteo heurístico sobre dependencias declarativas halló 402 rutas sin `Depends(...)` de autenticación reconocible. **Esto no demuestra que sean públicas:** muchos módulos llaman `await verify_auth(...)` dentro del cuerpo del endpoint.
- Caso confirmado por inspección estática: `backend/src/routes/pagos.py` define `POST /api/v1/pagos`, `GET /api/v1/pagos/factura/{factura_id}` y `DELETE /api/v1/pagos/{pago_id}` sin dependencia ni llamada de autenticación. Esto ratifica D-01; falta la prueba HTTP dedicada de reproducción.
- `backend/src/routes/compras.py`, `ventas.py`, `anexos.py`, `convenios.py` y `liquidaciones.py` usan verificación imperativa en varias operaciones. La matriz completa endpoint/rol/efecto queda pendiente.

### 13.3 Pruebas de comportamiento (BE-09 a BE-16)

Resultado global de la suite backend en base desechable: **856 passed, 150 failed, 0 errors, 4 skipped** de 1010 pruebas. El detalle por archivo está en la sección 16.1. Los fallos impiden declarar aprobadas BE-09 a BE-16 de forma global; se registran como hallazgos para triage.

## 14. Bloque 4 — Base de datos, esquema y migraciones (DB-01 a DB-10, MIG-01 a MIG-08)

**Estado del bloque:** parcial; se verificaron motor, conexión aislada, cabeza y ruta de base nueva. No se ejecutaron inventario completo de constraints/índices/tipos, ruta histórica, comparación de rutas ni repetición.

| ID | Prueba | Estado | Resultado observado |
|---|---|---|---|
| DB-01 | Motor y versión | Aprobada | PostgreSQL 18.2 (servidor y cliente) en Android arm64. |
| DB-02 | Conexión | Aprobada | Conexión desde entorno aislado a `127.0.0.1:55432/caguayo_test`; sin credenciales divulgadas. |
| DB-03 | Esquemas y tablas | Parcial | En base nueva se crearon 124 tablas desde modelos. No se completó inventario de vistas, secuencias ni esquemas. |
| DB-04 | Relaciones | No ejecutada | Pendiente inventario de PK/FK/UNIQUE/CHECK/ON DELETE. |
| DB-05 | Índices | No ejecutada | Pendiente. |
| DB-06 | Nulabilidad/defaults | No ejecutada | Pendiente comparación modelos versus esquema. |
| DB-07 | Tipos numéricos | Parcial | Se detectó inconsistencia de tipos en `TipoMovimiento.factor` (DTO `int` vs modelo/migración `Decimal`). No hay inventario completo. |
| DB-08 | Auditoría temporal | No ejecutada | Pendiente. |
| DB-09 | Borrados | No ejecutada | Pendiente inventario de cascadas; D-02 sigue vigente por código. |
| DB-10 | Datos huérfanos | No ejecutada | Pendiente. |
| MIG-01 | Heads | Aprobada | `alembic heads` reporta una sola cabeza: `rrhh_cap_sin_sesiones_f2 (head)`. Hay 158 archivos de migración y 159 líneas en `alembic history`. |
| MIG-02 | Historial | Parcial | Se confirmó el grafo de 158 revisiones; no se transcribió toda la cadena ni se explicó cada rama. |
| MIG-03 | Revisión actual | No ejecutada | No se comprobó la versión registrada en una base preexistente (solo base nueva temporal). |
| MIG-04 | Base nueva | Aprobada con reserva | `alembic upgrade heads` salió con código 0: detectó base nueva, creó tablas desde modelos, sembró catálogo y marcó la cabeza (`Alembic stamped to head`). Ver D-06: no recorre la cadena histórica. |
| MIG-05 | Ruta histórica | No ejecutada | Pendiente aplicar migraciones desde revisión base en otra base temporal. |
| MIG-06 | Comparación | No ejecutada | Pendiente comparar esquema por metadata contra esquema por cadena histórica. |
| MIG-07 | Repetibilidad | No ejecutada | Pendiente repetir el proceso y comprobar ausencia de duplicados. |
| MIG-08 | Operaciones destructivas | Requiere análisis | No se hizo auditoría específica de `DROP`, `DELETE`, cambios de tipo y backfills en las 158 migraciones. |

Evidencia de la ruta nueva: `alembic upgrade heads` creó 124 tablas; `python -m scripts.init_office caguayo_test` terminó con código 0 e insertó dependencia, usuarios, clientes, convenio y anexo (conteos posteriores: `usuarios=1`, `dependencia=1`, `grupo=2`, `funcionalidad=40`).

## 15. Bloque 5 — Seguridad, autenticación y autorización (SEC-01 a SEC-12)

**Estado del bloque:** parcial. No se ejecutó la matriz completa por rol/tenant sobre datos sintéticos.

| ID | Prueba | Estado | Resultado observado |
|---|---|---|---|
| SEC-01 | Endpoints sin token | Parcial / Fallida | `test_auth_endpoints`: 22 passed, 1 failed (`PATCH /api/v1/anexos/1` devolvió 405 en vez de 401). Inspección estática ratifica D-01 en los 3 endpoints de pagos sin autenticación. Falta prueba HTTP dedicada y matriz completa. |
| SEC-02 | Token inválido | No ejecutada | Pendiente matriz negativa. |
| SEC-03 | Token expirado | No ejecutada | Pendiente matriz negativa. |
| SEC-04 | Usuario sin permiso | No ejecutada | Pendiente. |
| SEC-05 | Escalamiento de privilegios | No ejecutada | Pendiente. |
| SEC-06 | Aislamiento entre entidades | No ejecutada | Pendiente. |
| SEC-07 | Acceso directo a recursos | No ejecutada | Pendiente. |
| SEC-08 | Operaciones sensibles | No ejecutada | Pendiente prueba de permisos específicos. |
| SEC-09 | Secretos | Parcial | No se imprimieron secretos en la evidencia; solo se registraron nombres de variables. No se ejecutó escáner de secretos. |
| SEC-10 | CORS y configuración | Parcial | `backend/main.py` registra `CORSMiddleware` y carga orígenes desde `CORS_ORIGINS`; no se validó configuración de despliegue real. |
| SEC-11 | Datos personales | No ejecutada | Pendiente con datos sintéticos. |
| SEC-12 | Auditoría | No ejecutada | Pendiente verificar eventos de auditoría. |

## 16. Bloque 6 — Suite de pruebas y CI/CD

### 16.1 Resultados backend por archivo

Ejecución: copia aislada del backend en `/data/data/com.termux/files/usr/tmp/preconta_fase1/backend_iso`, PostgreSQL 18.2 desechable en `127.0.0.1:55432/caguayo_test`, base recreada por archivo con `alembic upgrade heads` e `init_office`, `pytest -q --tb=line tests/<archivo>.py`. Los totales por archivo:

| Archivo | Passed | Failed | Errors | Skipped | Estado |
|---|---:|---:|---:|---:|---|
| `tests/test_access_log_filter.py` | 20 | 0 | 0 | 0 | Aprobada |
| `tests/test_agent_llm.py` | 34 | 0 | 0 | 0 | Aprobada |
| `tests/test_auth_endpoints.py` | 22 | 1 | 0 | 0 | Fallida |
| `tests/test_benchmark_llm.py` | 6 | 0 | 0 | 0 | Aprobada |
| `tests/test_clientes_crud.py` | 4 | 2 | 0 | 0 | Fallida |
| `tests/test_codigos_entidad.py` | 23 | 0 | 0 | 0 | Aprobada |
| `tests/test_compras_integration.py` | 25 | 0 | 0 | 0 | Aprobada |
| `tests/test_decimal.py` | 19 | 0 | 0 | 0 | Aprobada |
| `tests/test_dj08_calculo.py` | 6 | 0 | 0 | 0 | Aprobada |
| `tests/test_dj08_dto.py` | 6 | 0 | 0 | 0 | Aprobada |
| `tests/test_dto_model_contract.py` | 32 | 3 | 0 | 0 | Fallida |
| `tests/test_dto_rounding.py` | 28 | 0 | 0 | 0 | Aprobada |
| `tests/test_dto_validations.py` | 33 | 0 | 0 | 0 | Aprobada |
| `tests/test_eliminaciones_compra_venta_proyectos.py` | 3 | 9 | 0 | 0 | Fallida |
| `tests/test_error_handling.py` | 9 | 0 | 0 | 0 | Aprobada |
| `tests/test_ficha_costo_calculo.py` | 8 | 0 | 0 | 0 | Aprobada |
| `tests/test_funcionalidades_catalogo.py` | 3 | 0 | 0 | 0 | Aprobada |
| `tests/test_import_order.py` | 3 | 0 | 0 | 0 | Aprobada |
| `tests/test_liquidacion_validation.py` | 3 | 9 | 0 | 2 | Fallida |
| `tests/test_mensajeria_migration_graph.py` | 0 | 1 | 0 | 0 | Fallida |
| `tests/test_mensajeria_outbox.py` | 1 | 0 | 0 | 0 | Aprobada |
| `tests/test_mensajeria_persistencia.py` | 4 | 0 | 0 | 0 | Aprobada |
| `tests/test_mensajeria_schema_error.py` | 1 | 0 | 0 | 0 | Aprobada |
| `tests/test_mensajeria_service.py` | 19 | 0 | 0 | 0 | Aprobada |
| `tests/test_mensajeria_ws.py` | 5 | 0 | 0 | 0 | Aprobada |
| `tests/test_messaging_contracts.py` | 3 | 0 | 0 | 0 | Aprobada |
| `tests/test_migracion_identidad.py` | 10 | 0 | 0 | 0 | Aprobada |
| `tests/test_migration_heads.py` | 0 | 1 | 0 | 0 | Fallida |
| `tests/test_movimiento_confirm.py` | 0 | 0 | 0 | 2 | Parcial (omitidas) |
| `tests/test_numeric_policy.py` | 4 | 0 | 0 | 0 | Aprobada |
| `tests/test_ofertas_tienda.py` | 5 | 5 | 0 | 0 | Fallida |
| `tests/test_persona_liquidacion_numero.py` | 0 | 1 | 0 | 0 | Fallida |
| `tests/test_prefacturas_factura.py` | 2 | 5 | 0 | 0 | Fallida |
| `tests/test_productos_liquidacion_codigo.py` | 4 | 0 | 0 | 0 | Aprobada |
| `tests/test_register.py` | 3 | 3 | 0 | 0 | Fallida |
| `tests/test_register_grupo.py` | 1 | 2 | 0 | 0 | Fallida |
| `tests/test_reporte_buscar_productos_item_anexo.py` | 0 | 7 | 0 | 0 | Fallida |
| `tests/test_reporte_existencias_jerarquia.py` | 8 | 0 | 0 | 0 | Aprobada |
| `tests/test_reportes.py` | 58 | 1 | 0 | 0 | Fallida |
| `tests/test_reportes_bugs.py` | 22 | 0 | 0 | 0 | Aprobada |
| `tests/test_reportes_movimientos_dependencia.py` | 7 | 0 | 0 | 0 | Aprobada |
| `tests/test_reportes_nombres_completos.py` | 2 | 0 | 0 | 0 | Aprobada |
| `tests/test_rrhh_acreditaciones_fase1.py` | 2 | 0 | 0 | 0 | Aprobada |
| `tests/test_rrhh_capacitacion_fase2.py` | 9 | 0 | 0 | 0 | Aprobada |
| `tests/test_rrhh_competencias_fase1.py` | 3 | 0 | 0 | 0 | Aprobada |
| `tests/test_rrhh_competencias_fase3.py` | 2 | 0 | 0 | 0 | Aprobada |
| `tests/test_rrhh_eliminaciones.py` | 3 | 9 | 0 | 0 | Fallida |
| `tests/test_rrhh_empleado_contrato.py` | 5 | 0 | 0 | 0 | Aprobada |
| `tests/test_rrhh_fase0.py` | 4 | 0 | 0 | 0 | Aprobada |
| `tests/test_rrhh_fase1.py` | 14 | 0 | 0 | 0 | Aprobada |
| `tests/test_rrhh_fase2.py` | 16 | 0 | 0 | 0 | Aprobada |
| `tests/test_rrhh_fase3.py` | 34 | 10 | 0 | 0 | Fallida |
| `tests/test_rrhh_fase4.py` | 66 | 4 | 0 | 0 | Fallida |
| `tests/test_rrhh_fase5.py` | 55 | 0 | 0 | 0 | Aprobada |
| `tests/test_rrhh_fase6.py` | 46 | 1 | 0 | 0 | Fallida |
| `tests/test_rrhh_fase7.py` | 28 | 36 | 0 | 0 | Fallida |
| `tests/test_rrhh_fase8.py` | 25 | 28 | 0 | 0 | Fallida |
| `tests/test_rrhh_fase9.py` | 19 | 0 | 0 | 0 | Aprobada |
| `tests/test_rrhh_lecturas_serializacion.py` | 3 | 0 | 0 | 0 | Aprobada |
| `tests/test_rrhh_pago_resultado.py` | 2 | 9 | 0 | 0 | Fallida |
| `tests/test_saldos_service.py` | 7 | 0 | 0 | 0 | Aprobada |
| `tests/test_solicitudes_total_header.py` | 2 | 2 | 0 | 0 | Fallida |
| `tests/test_total_headers_smoke.py` | 24 | 0 | 0 | 0 | Aprobada |
| `tests/test_venta_efectivo_correcciones.py` | 12 | 1 | 0 | 0 | Fallida |
| `tests/test_ventas_integration.py` | 25 | 0 | 0 | 0 | Aprobada |
| `tests/test_websocket_manager.py` | 4 | 0 | 0 | 0 | Aprobada |

**Totales:** 66 archivos, 856 passed, 150 failed, 0 errors, 4 skipped; 42 archivos verdes y 24 con fallos u omisiones.

Ajustes de ejecución que afectan la lectura de los totales:

- `test_codigos_entidad` falló inicialmente con `ConnectionRefusedError` porque el postmaster murió por recursos; tras el ajuste de memoria pasó a 23 passed.
- `test_rrhh_fase3` se repitió tras el ajuste: 34 passed, 10 failed (antes 20 passed, 8 failed, 16 errors por conexión rechazada).
- `test_migracion_identidad` pasó de 3 passed, 7 failed a 10 passed al enlazar `etl` junto a la copia aislada; los fallos iniciales fueron del montaje de la copia, no del código.
- `test_register_grupo` se repitió con `ADMIN_DB_NAME=caguayo_test`: 1 passed, 2 failed; el fallo previo con `relation "dependencia" does not exist` se debió a haber usado `ADMIN_DB_NAME=postgres` en el arnés.

### 16.2 Fallos backend agrupados

Los 150 fallos se concentran en estos grupos:

- **RRHH (97 fallos):** `rrhh_fase3` 10 (códigos 400/409, validaciones Pydantic, estados esperados como `vacaciones`/`LIBRE` frente a valores reales), `rrhh_fase4` 4 (salida anterior a entrada aceptada con 201/200 en lugar de 400), `rrhh_fase6` 1 (`assert []` en método de pago por defecto), `rrhh_fase7` 36 (mayoría `Solo puedes crear solicitudes para ti` y códigos 403/404/400), `rrhh_fase8` 28 y `rrhh_pago_resultado` 9 (mayoría `KeyError: 'Formal'`), `rrhh_eliminaciones` 9 (principalmente `NotNullViolationError` en `empleados.estado`, `tipos_pago.activo`).
- **Ventas, prefacturas, ofertas y eliminaciones (20 fallos):** `ofertas_tienda` 5, `prefacturas_factura` 5, `venta_efectivo_correcciones` 1, `eliminaciones_compra_venta_proyectos` 9. Predominan `NotNullViolationError` de `estado` en `convenio`/`factura`/`proyectos_servicio`, `ForeignKeyViolationError` `contrato_id_estado_fkey` y stock insuficiente en un flujo de venta.
- **Reportes, clientes y liquidaciones (20 fallos):** `liquidacion_validation` 9 (`coroutine object is not iterable`, `Decimal` inválido, validaciones de `LiquidacionRead`), `reporte_buscar_productos_item_anexo` 7 (`TypeError` por falta de `id_dependencia` y `sqlite3.OperationalError: no such table: movimiento`), `clientes_crud` 2 (texto de error distinto y límite 10000 rechazado con 422), `reportes` 1 (falta clave `total_entradas`), `persona_liquidacion_numero` 1 (`PersonaLiquidacionUpdate` sin atributo `numero`).
- **Autenticación/registro (6 fallos):** `auth_endpoints` 1 (405 en lugar de 401 en PATCH), `register` 3 (base `caguayo_sa` codificada y conexión a puerto 5432 rechazada), `register_grupo` 2 (endpoint de grupos 404 y conexión al registro en puerto 5432 rechazada).
- **Migraciones (2 fallos):** `test_migration_heads` y `test_mensajeria_migration_graph` esperan la cabeza `rrhh_turnos_nocturnos`, pero la cabeza real es `rrhh_cap_sin_sesiones_f2`.
- **Contratos y utilidades (5 fallos):** `dto_model_contract` 3 (`TipoMovimiento*.factor` es `int`/`Optional[int]` en lugar de `Decimal`), `solicitudes_total_header` 2 (`ImportError` de `solicitud_servicio_repo`).

### 16.3 Pruebas ETL

Comando ejecutado desde `etl` con el Python del entorno virtual del backend: `python -m pytest -q tests`. Resultado: **116 passed, 12 skipped**, código de salida 0, 1.35 s. Las 12 omitidas corresponden a marcadores `skipif` que requieren dumps o binarios no disponibles en este entorno (`test_fases_liquidaciones_etapa.py`, `test_fases_solicitudes.py`, partes de `test_generar_dumps.py`).

### 16.4 Frontend, Android, cobertura y CI

| ID | Prueba | Estado | Resultado observado |
|---|---|---|---|
| TST-01 | Inventario de pruebas | Aprobada (inventario) | 66 archivos pytest backend, 5 archivos ETL, configuración Vitest/Playwright en frontend; pruebas Android presentes en el proyecto pero no ejecutables aquí. |
| TST-02 | Configuración pytest | Aprobada con riesgo | `conftest.py` revisado; hook de limpieza con `UPDATE`/`DELETE` confirmado (D-07). |
| TST-03 | Seguridad de destino | Aprobada con reserva | Toda la suite backend se ejecutó contra PostgreSQL desechable local en puerto 55432; copia sin `.env`. Dos suites intentaron conexiones a puerto 5432 por configuración codificada, rechazadas sin tocar base real. |
| TST-04 | Backend unitario | Parcial | Suite mezclada unitaria/integración; 856 passed. Fallos y omisiones detallados arriba. |
| TST-05 | Backend integración | Parcial / con fallos | Ejecutada contra PostgreSQL 18.2 desechable; 150 fallos. Intento de suite completa en un proceso falló por caída del postmaster (65 failed, 505 passed, 4 skipped, 436 errors), no reproducible con ejecución por archivo. |
| TST-06 | Frontend | No ejecutada | No se ejecutaron typecheck, lint, test ni build en esta ronda. |
| TST-07 | Android | Bloqueada | Java, Gradle y SDK ausentes en Termux. |
| TST-08 | Cobertura | No ejecutada | No se ejecutó cobertura por módulo. |
| TST-09 | Repetibilidad | Pendiente | No se repitieron dos veces todos los archivos; se observó sensibilidad al estado de PostgreSQL y al montaje aislado. |
| TST-10 | Fallos, flaky y omitidas | Parcial | 4 omitidas en backend por datos/condiciones del entorno (`test_liquidacion_validation` 2, `test_movimiento_confirm` 2); 12 omitidas en ETL. Caídas de PostgreSQL y fallos de montaje fueron ambientales. |
| CI-01 | Inventario de workflows | Aprobada (estático) | 11 workflows presentes. `pre-contabilidad-diagnostico.yml` define jobs `backend`, `frontend` y `android`, disparadores `push`, `pull_request` y `workflow_dispatch`, permiso `contents: read` y servicio `postgres:16`. |
| CI-02 | Sintaxis YAML | No ejecutada | No se validó el YAML con parser/actionlint en esta ronda. |
| CI-03 | Triggers | No ejecutada | Sin evidencia de ejecución remota en esta ronda. |
| CI-04 | Dependencias | Requiere análisis | Se compara estáticamente versión local de Ruff (0.15.19) con requisito `>=0.15.20`; no se verificaron lockfiles en CI. |
| CI-05 | PostgreSQL de CI | No ejecutada | El workflow declara `postgres:16`; no se ejecutó CI remoto. |
| CI-06 | Backend CI | No ejecutada | Sin estado remoto verificado en esta ronda. |
| CI-07 | Frontend CI | No ejecutada | Sin estado remoto verificado en esta ronda. |
| CI-08 | Android CI | No ejecutada | Sin estado remoto verificado en esta ronda. |
| CI-09 | Artefactos | No ejecutada | Sin evidencia de carga de artefactos en esta ronda. |
| CI-10 | Secretos/permisos | Parcial (estático) | El workflow declara permiso `contents: read`; no se auditó el uso de secretos en todos los workflows. |
| CI-11 | Resultado integral | No ejecutada | Sin ejecución remota verificada en esta ronda. |

## 17. Bloques 7 y 8 — no ejecutados

- **Bloque 7 — Integridad económica (ECO-01 a ECO-40):** no se ejecutaron pruebas sintéticas específicas de facturación, pagos, compras, inventario, tesorería, conciliación, ETL de liquidaciones, monedas ni redondeo. La suite existente aporta señales parciales (por ejemplo, fallos en prefacturas, ofertas, ventas y liquidaciones), pero no sustituye la matriz ECO.
- **Bloque 8 — Integración, observabilidad y recuperación (INT-01 a INT-10):** no se ejecutaron pruebas de restauración, fallo de consumidor, idempotencia de eventos aguas abajo ni recuperación. Solo hay resultados parciales de pruebas unitarias de mensajería (Outbox 1 passed, servicio 19 passed, WebSocket 5 passed, contratos 3 passed) y de configuración de logging; no se verificó backup/restauración.

## 18. Resumen consolidado de la ronda 2

| Bloque | Estado | Evidencia principal |
|---|---|---|
| 1. Entorno y repositorio | Aprobado | Salidas de la ronda 1 en este documento; commit `9fdd46f2`. |
| 2. Arquitectura | Parcial | Inventario de carpetas, tecnologías, 591 rutas, variables y servicios; ARC-06/ARC-10 pendientes. |
| 3. Backend | Parcial / con fallos | Compilación y Ruff ejecutados; app importada; 150 fallos en suite; matriz de API incompleta. |
| 4. Base de datos y migraciones | Parcial | PostgreSQL 18.2 aislado; una cabeza `rrhh_cap_sin_sesiones_f2`; base nueva con 124 tablas; ruta histórica y comparación pendientes. |
| 5. Seguridad | Parcial | Prueba de endpoints de autenticación con 1 fallo; D-01 confirmado por código; matriz por rol/tenant pendiente. |
| 6. Pruebas y CI/CD | Parcial | Backend 856/150/4 y ETL 116/12; frontend/Android/cobertura no ejecutados; CI remoto no verificado. |
| 7. Integridad económica | Pendiente | No ejecutado. |
| 8. Integración y recuperación | Pendiente | No ejecutado; solo pruebas unitarias parciales de mensajería. |

## 19. Hallazgos de la ronda 2

| ID | Prueba relacionada | Severidad | Tipo | Descripción | Recomendación |
|---|---|---|---|---|---|
| H-001 | MIG-01, TST-05 | Media | Deuda técnica / prueba desactualizada | `test_migration_heads` y `test_mensajeria_migration_graph` esperan `rrhh_turnos_nocturnos`, pero la única cabeza real es `rrhh_cap_sin_sesiones_f2`. | Actualizar la expectativa de las pruebas o documentar la decisión sobre la cabeza vigente antes de fusionar migraciones. |
| H-002 | SEC-01 / D-01 | Crítica | Defecto confirmado por inspección | Las tres rutas de `pagos.py` no declaran ni ejecutan autenticación. La suite no tiene una prueba negativa dedicada a esos endpoints. | Añadir prueba HTTP sin token en base desechable y proteger creación, consulta y borrado de pagos con autenticación y permiso granular. |
| H-003 | BE-09 a BE-16, TST-05 | Alta | Defecto / pruebas en desacuerdo | 150 de 1010 pruebas backend fallan; 97 corresponden a RRHH (fases 3, 4, 6, 7, 8, pago_resultado y eliminaciones), 20 a ventas/prefacturas/ofertas/eliminaciones y 20 a reportes/clientes/liquidaciones. | Triage por grupo en base desechable; decidir en cada caso si el defecto está en implementación, fixture o expectativa, y registrar evidencia antes de corregir. |
| H-004 | TST-03, BE-03 | Alta | Riesgo de entorno/prueba | `test_register.py` codifica la base `caguayo_sa`; `test_register_grupo.py` y el registro usan configuración de conexión que apunta a `localhost:5432`. En entorno aislado en puerto 55432 fallaron por conexión rechazada o base inexistente. | Parametrizar base/host/puerto en las pruebas y arnés; prohibir nombres de bases reales en pruebas de integración. |
| H-005 | TST-05 | Alta | Defecto de código/prueba | `tests/test_solicitudes_total_header.py` no puede importar `solicitud_servicio_repo` desde `src.repository.servicio_repo`. | Verificar si el símbolo fue renombrado/eliminado y alinear prueba con el repositorio real. |
| H-006 | TST-05 | Media | Prueba desactualizada / fixture | `test_reporte_buscar_productos_item_anexo` llama `buscar_productos_item_anexo` sin el argumento requerido `id_dependencia` y algunas pruebas usan SQLite sin tabla `movimiento`. | Actualizar firma esperada y preparar esquema SQLite o usar PostgreSQL desechable en esas pruebas. |
| H-007 | BE-08, DB-07 | Media | Contrato numérico | `TipoMovimientoCreate/Read/Update.factor` se expone como `int`/`Optional[int]`, mientras el modelo/migración lo guarda como `Decimal`. | Revisar política numérica del campo y alinear DTO, modelo y pruebas. |
| H-008 | TST-05 | Media | Fixture / integridad | Varios fallos de RRHH y ventas insertan filas sin `estado` (o `activo`) en columnas NOT NULL, o violan FKs de estado de contrato. | Revisar fixtures y semillas de catálogo/estados; confirmar si faltan datos base o si los tests no reflejan el esquema actual. |
| H-009 | TST-05 | Media | Defecto de pruebas | Grupos de fallos con causas repetidas: `KeyError: 'Formal'` (37 casos), `Solo puedes crear solicitudes para ti` (fase 7), `coroutine object is not iterable` en liquidaciones, `ImportError` en solicitudes. | Priorizar corrección de pruebas y contratos de datos antes de interpretar estos fallos como defectos funcionales. |
| H-010 | TST-05, TST-04 | Alta | Limitación de entorno | La suite completa en un proceso pierde el postmaster de PostgreSQL en Termux (65 failed, 505 passed, 4 skipped, 436 errors); la ejecución por archivo con memoria reducida sí completa los 66 archivos. | Ejecutar la suite completa en CI con PostgreSQL de servicio o aumentar recursos; no usar el resultado de la corrida interrumpida como línea base. |
| H-011 | TST-09 | Media | Limitación de evidencia | No se demostró repetibilidad completa ni cobertura; frontend y Android no se ejecutaron en esta ronda. | Programar ronda dedicada de TST-06/07/08/09 y comparar dos ejecuciones equivalentes. |

## 20. Conclusión de la ronda 2

La ronda 2 **no cierra** los bloques 2 a 8. Deja una línea base reproducible del backend aislado (856 passed, 150 failed, 4 skipped), de ETL (116 passed, 12 skipped), de compilación/lint y de la ruta de base nueva de Alembic. Confirma por inspección el riesgo D-01 en pagos, detecta desalineación entre pruebas y código en varios módulos y documenta riesgos de configuración de las pruebas (D-07 y H-004). No se modificó código, configuración, esquema ni datos reales; este documento es el único cambio de la ronda 2.
