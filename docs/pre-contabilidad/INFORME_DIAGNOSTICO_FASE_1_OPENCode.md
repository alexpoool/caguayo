# Informe de diagnóstico de la Fase 1 ejecutado con OpenCode

## 1. Portada

- **Proyecto:** ERP Caguayo / ITEMLI
- **Rama:** `pre-contabilidad`
- **Commit probado (SHA completo):** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Commit de trabajo base antes de sincronizar:** `d1c9cdd6` (la rama estaba 3 commits detrás de `origin/pre-contabilidad`; se actualizó con `git pull --ff-only` a petición del usuario antes de iniciar la auditoría)
- **Fecha/hora de ejecución:** 2026-12-16 14:55:41 -05:00 (inicio de auditoría 12:xx, cierre de informe 14:55)
- **Guía seguida:** `docs/pre-contabilidad/GUIA_EJECUCION_OPENCode_FASE_1.md`
- **Documento de referencia:** `docs/pre-contabilidad/PRUEBAS_DE_FASE_1.md`
- **Entorno:** Android 12, kernel `5.4.254-qgki-gea8c3f3383bc`, `aarch64`, shell fish (`/data/data/com.termux/files/usr/bin/fish`), directorio `/data/data/com.termux/files/home/caguayo`. 13 GB libres en `/data` (11 GB disponibles), MemTotal 3.5 GB, MemAvailable ~1.1 GB.
- **Rol:** auditor técnico de solo lectura. No se corrigió código, configuración, tests ni workflows. No se hizo commit ni push del informe.
- **Commit probado:** todas las pruebas y observaciones de este informe corresponden al commit `fe92733e3b1e1463dee2e92035c3bda188449e9c`, salvo indicación contraria.

## 2. Resumen ejecutivo

| Bloque | Estado global | Motivo |
|---|---|---|
| 1. Entorno y línea base | Aprobado | Rama, commit y estado del árbol confirmados |
| 2. Arquitectura | Parcial | Inventario y dependencias estáticos completos; servicios externos/docker no ejecutables |
| 3. Backend/API | Parcial | Sintaxis y Ruff ejecutados; importación/arranque bloqueados por dependencia de importación con RRHH; pruebas dinámicas bloqueadas sin DB desechable autorizada |
| 4. DB y migraciones | Parcial/Bloqueado | `alembic heads` ejecutado (1 cabeza); toda conexión/consulta/upgrade bloqueada sin DB desechable autorizada |
| 5. Seguridad | Parcial | Revisión estática completa; pruebas dinámicas de auth/IDOR/tenant bloqueadas sin entorno aislado autorizado |
| 6. Tests y CI/CD | Parcial | 31 tests backend puros y 31 archivos/138 tests frontend ejecutados; resto bloqueado por hooks RRHH, entorno o falta de autorización |
| 7. Integridad económica | Parcial | Mapa estático amplio; pruebas dinámicas bloqueadas; flujos de liquidaciones excluidos por alcance |
| 8. Integración y recuperación | Parcial | Revisión estática de outbox, backups y despliegue; restauración no ejecutada |

**Riesgos principales (detalle en sección 15):**

1. **H-001 (Crítico):** 325 de 400 endpoints inspeccionados (sin RRHH) no presentan ninguna comprobación de autenticación en su cuerpo, incluidos los 3 de `/pagos`, los 13 de `/movimientos`, los 11 de `/productos` y los 39 de `/configuracion`.
2. **H-002 (Crítico):** `GET /api/v1/usuarios-lista` exige solo un JWT decodificable (sin comprobar sesión activa ni funcionalidad) y devuelve `contrasenia` (hash) y `contrasenia_plana` (texto plano) de todos los usuarios.
3. **H-003 (Alto):** `backend/src/services/database_service.py:157` usa `admin_host`/`admin_port` antes de definirlos (F821). El `CREATE SERVER` de `postgres_fdw` siempre falla con `NameError` capturado silenciosamente.
4. **H-004 (Alto):** pagos sin bloqueo de fila, sin validación de moneda contra el contrato/factura, sin comprobación de estado `ANULADA` de la factura y con borrado físico del pago; posible sobrepago concurrente y pagos sobre facturas anuladas.
5. **H-005 (Alto):** `FacturaService.update` no valida estado ni pagos existentes: permite editar una factura anulada o con pagos y borra físicamente sus ítems.
6. **H-006 (Alto):** la ruta de inicialización de Alembic en base vacía (`env.py`) usa `create_all` + `stamp_to_head` en lugar de ejecutar la cadena de migraciones, por lo que CI no valida las migraciones y el esquema generado puede divergir del DDL migrado (p. ej. `pago.monto`).
7. **H-007 (Alto):** el `conftest.py` de backend ejecuta `DELETE` sobre tablas de RRHH contra la base real en `pytest_sessionfinish`; esto impide ejecutar cualquier suite `pytest` estándar bajo la exclusión obligatoria de RRHH.

**Limitaciones clave:** no se autorizó expresamente una base PostgreSQL temporal/desechable, por lo que todas las pruebas dinámicas contra DB (BE-09..BE-15, DB-02..DB-10, MIG-03..MIG-07, SEC-01..SEC-08, ECO dinámicos, INT-09) se dejaron **bloqueadas**. Tampoco hay Java/Gradle/Docker en Termux, por lo que la compilación Android quedó bloqueada.

## 3. Alcance y exclusiones

- **RRHH no fue investigado ni evaluado.** No se inspeccionó, ejecutó, consultó ni analizó código, modelos, rutas, DTO, servicios, tests, workflows, datos ni reglas de RRHH. Las únicas menciones a RRHH en este informe son dependencias técnicas inevitables detectadas por herramientas globales o por necesidad de documentar bloqueos:
  - `backend/main.py` importa modelos `Rrhh*` en el arranque de la app.
  - `backend/src/routes/api.py` importa y monta 24 routers de RRHH (18 líneas `include_router` con prefijo `rrhh`).
  - `backend/alembic` tiene una única cabeza con nombre de revisión de RRHH (`rrhh_cap_sin_sesiones_f2`); no se leyó su contenido funcional.
  - `backend/tests/conftest.py` contiene un hook global `pytest_sessionfinish` que ejecuta `DELETE`/`UPDATE` sobre tablas de RRHH (empleados, evaluaciones, nómina, asistencia, solicitudes, etc.).
  - `backend/src/core/numeric_policy.py` incluye tres pares tabla/columna de RRHH en la lista de enteros de negocio; no se evaluó su semántica.
  - `backend/tests/test_migration_heads.py` espera una cabeza con nombre de RRHH (`rrhh_turnos_nocturnos`).
  - `frontend/src/features/rrhh/**` existe y los tests globales de frontend lo incluyen.
- **Nómina:** excluida absolutamente; no analizada.
- **Liquidaciones / ETL de liquidaciones / pagos a personas (ECO-27, ECO-28, ECO-29, ECO-30):** clasificados como **excluidos por alcance; no evaluados** porque no se demostró independencia de RRHH ni hubo autorización expresa.
- **Ficha de Costo:** se mantiene excluida de la política de dos decimales por diseño (`is_excluded_table` en `numeric_policy.py`), verificado estáticamente en ECO-37.
- No se generaron ni usaron datos reales. No se imprimieron secretos.

## 4. Método de trabajo y salvaguardas aplicadas

- Lectura de archivos, inspección Git, búsqueda estática (ripgrep/glob) y análisis AST con Python del `.venv` del backend.
- Comandos de versión y diagnóstico del entorno.
- Ejecución de Ruff sin `--fix`.
- Ejecución de `alembic heads` (no importa `env.py`, no conecta a DB).
- Pruebas unitarias puras de backend ejecutadas en **copia temporal fuera del repositorio** (`/data/data/com.termux/files/usr/tmp/opencode/fase1/safe_tests`) con variables de entorno ficticias apuntando a una DB inexistente (`127.0.0.1:1`) para evitar cualquier conexión; sin `conftest.py` del repo, por lo tanto sin el hook de limpieza RRHH.
- Pruebas frontend ejecutadas con `vitest run` sobre lista explícita de 31 archivos (excluidos los 4 archivos con referencias a RRHH). ESLint ejecutado solo sobre directorios incluidos.
- No se ejecutaron: migraciones, `pytest` de la suite del repo, `alembic upgrade/current/history` con conexión, seeds, `uv sync`, `pnpm install`, builds, ni servicios.
- Efectos residuales: na.

**Nota de honestidad metodológica:** en una primera corrida aislada de backend se incluyó `tests/test_numeric_policy.py`, que contiene aserciones sobre columnas numéricas de tablas de RRHH (p. ej. `empleados.horas_a_trabajar`). Al detectarlo, ese archivo se retiró de la copia y se repitió la corrida limpia. La corrida reportada en TST-04 es solo la limpia (31 tests); la primera corrida (35 tests) se descarta y no se usa como evidencia.

## 5. Tabla maestra de pruebas

Leyenda de estados: **A**=Aprobada, **F**=Fallida, **P**=Parcial, **B**=Bloqueada, **NE**=No ejecutada, **EX**=Excluida por alcance, **NA**=No aplica.

| ID | Nombre | Estado | Método | Resultado breve | Evidencia |
|---|---|---|---|---|---|
| ENV-01 | SO, arquitectura, shell y ruta | A | Comandos | Android 12, aarch64, fish, repo en home | Anexo A.1 |
| ENV-02 | Espacio y memoria | A | Comandos | 11 GB libres; ~1.1 GB MemAvailable | Anexo A.1 |
| ENV-03 | Herramientas y versiones | A | Comandos | Git 2.54, Python 3.13.13, uv 0.11.24, Node 24.17, pnpm 12.23, psql 18.2; sin Java/Gradle/Docker | Anexo A.1 |
| ENV-04 | Estado Git | A | Git | Árbol limpio en `pre-contabilidad` | Anexo A.1 |
| ENV-05 | Remotos censurados | A | Git | Solo `origin` GitHub sin credenciales en URL | Anexo A.1 |
| ENV-06 | Ramas | A | Git | 143 ramas remotas; `pre-contabilidad` existe en local y remoto | Anexo A.1 |
| ENV-07 | HEAD y log | A | Git | `fe92733e...`; commits recientes de documentación pre-contabilidad | Anexo A.1 |
| ENV-08 | Comparación con dev/master | A | Git | vs dev: 27 detrás / 13 delante; vs master: 1 detrás / 777 delante | Anexo A.1 |
| ENV-09 | Inventario raíz | A | find | backend, frontend, mobile, etl, docs, scripts, deploy, .github presentes | Anexo A.1 |
| ARC-01 | Inventario por componente | P | find/conteo | backend 534 archivos, frontend 428, mobile 111, etl 43 (excluye caches/node_modules) | Anexo A.2 |
| ARC-02 | Manifiestos y lockfiles | A | Lectura | FastAPI/SQLModel/SQLAlchemy 2; React 18/Vite 7/Vitest 5; Android Compose; ETL psycopg2 | Anexo A.2 |
| ARC-03 | Puntos de entrada | P | Lectura | `backend/main.py` (893 líneas, HTML embebido), `api_router` prefijo `/api/v1`, `frontend/src/main.tsx`; mobile Gradle | Anexo A.2 |
| ARC-04 | Flujos router→DTO→servicio→repo→DB | P | Muestreo estático | Patrón habitual, con lógica y commits dentro de servicios | Anexo A.2 |
| ARC-05 | Catálogo de módulos incluidos | P | Estático | ventas, facturación, pagos, compras, productos/inventario, contratos/servicios, tesorería básica (cuentas), reportes, DJ08 | Anexo A.2 |
| ARC-06 | Dependencias cruzadas | P | Estático | Matriz en sección 7; ventas→existencias→saldos→productos_en_liquidacion | Sección 7 |
| ARC-07 | Variables de entorno | A | Estático | `SECRET_KEY` obligatorio en auth; `DATABASE_URL`, `AUTH_DATABASE` obligatorios; `CORS_ORIGINS` opcional; catálogo en Anexo A.2 | Anexo A.2 |
| ARC-08 | Servicios externos | P | Estático | PostgreSQL multitenant por BD; Kafka opcional (outbox); WebSocket/SSE; no verificados en ejecución | Anexo A.2 |
| ARC-09 | Despliegue | P | Lectura | systemd + Nginx + PostgreSQL local; compose Kafka solo tesis; no ejecutado | Anexo A.2 |
| ARC-10 | Documentación vs código | P | Comparación | Coincidencias y discrepancias en Anexo A.2 | Anexo A.2 |
| BE-01 | Sintaxis Python | A | AST | 218 archivos incluidos, 0 errores | Sección 8 |
| BE-02 | Ruff | F | Ruff check | 174 errores (79 F401, 69 F841, 2 F821, etc.) | Sección 8 |
| BE-03 | Importaciones selectivas | B | Estático | Importar `main` o `api` arrastra modelos/routers RRHH | Sección 8 |
| BE-04 | Configuración/carga de entorno | A | Estático | Validaciones y defaults documentados | Sección 8 |
| BE-05 | Arranque en modo prueba | B | Estático | Arranque importa RRHH; sin entorno aislado autorizado | Sección 8 |
| BE-06 | Manejo de errores | P | Estático | Handlers globales AppError/IntegrityError; varias rutas filtran `str(e)` | Sección 8 |
| BE-07 | Transacciones | P | Estático | Commits dentro de servicios; sesión cierra con rollback implícito | Sección 8 |
| BE-08 | Validaciones DTO/dominio/DB | P | Estático | Redondeo en DTOs de ventas; validaciones ausentes de moneda/estado en pagos | Sección 8 |
| BE-09 | Entrada válida operaciones críticas | B | Dinámica | Requiere DB desechable autorizada | Sección 8 |
| BE-10 | Omisión de campos obligatorios | B | Dinámica | Requiere DB desechable autorizada | Sección 8 |
| BE-11 | Tipos/límites/precisión | P | Estático + tests puros | DTOs validan `gt=0`,`ge=0`, redondeo HALF_UP; falta prueba HTTP | Sección 8 |
| BE-12 | IDs inexistentes | B | Dinámica | Requiere DB desechable autorizada | Sección 8 |
| BE-13 | Unicidad e idempotencia | P | Estático | `codigo_factura` UNIQUE; pagos sin clave idempotente | Sección 8 |
| BE-14 | Fallo entre pasos transaccionales | B | Dinámica | Requiere DB desechable autorizada | Sección 8 |
| BE-15 | Transiciones de estado | P | Estático | Ventas/Compras/Factura con transiciones parciales | Sección 8 |
| BE-16 | Regresión existente | P | Ejecución aislada | 31 tests puros pasan; resto bloqueado por conftest RRHH | Sección 8 |
| DB-01 | Versión PostgreSQL | A | Comandos | Cliente/servidor local PostgreSQL 18.2 instalado; servidor no responde en 5432 | Sección 9 |
| DB-02 | Conexión solo lectura | B | Dinámica | Sin DB desechable autorizada; no se conectó | Sección 9 |
| DB-03 | Inventario de objetos | B | Dinámica | Depende de DB autorizada | Sección 9 |
| DB-04 | PK/FK/UNIQUE/CHECK/ON DELETE | P | Estático | Revisados en modelos/migraciones; no confirmados en DB viva | Sección 9 |
| DB-05 | Índices | P | Estático | Índices declarados en modelos y migraciones | Sección 9 |
| DB-06 | Nullability/defaults | P | Estático | Comparación modelo/DTO/migración con desalineaciones | Sección 9 |
| DB-07 | Tipos numéricos | P | Estático | Matriz en sección 9; divergencia `create_all` vs migraciones | Sección 9 |
| DB-08 | Trazabilidad temporal/auditoría | P | Estático | Timestamps en documentos; sin actor/motivo en la mayoría | Sección 9 |
| DB-09 | Cascadas y borrados físicos | P | Estático | `ON DELETE CASCADE` en pago→factura, ventas/compras→cliente, etc. | Sección 9 |
| DB-10 | Consultas de huérfanos | B | Dinámica | Requiere copia/dataset autorizado; consultas diseñadas | Sección 9 |
| MIG-01 | Alembic heads | A | Comando | 1 cabeza (`rrhh_cap_sin_sesiones_f2`) | Sección 9 |
| MIG-02 | Historial/dependencias | P | Estático | Cadena con revisiones RRHH; no se leyó su contenido | Sección 9 |
| MIG-03 | `alembic current` | B | Dinámica | Sin DB autorizada | Sección 9 |
| MIG-04 | Base vacía | B | Dinámica | Sin DB temporal autorizada; además `env.py` usa `create_all`+stamp | Sección 9 |
| MIG-05 | Ruta histórica | B | Dinámica | Bloqueada por alcance RRHH y falta de DB | Sección 9 |
| MIG-06 | Comparación de esquemas | B | Dinámica | Sin DB temporal; evidencia estática de divergencia | Sección 9 |
| MIG-07 | Repetibilidad | B | Dinámica | Sin DB desechable | Sección 9 |
| MIG-08 | Operaciones destructivas | P | Estático | 276 coincidencias de ops destructivas en migraciones no-RRHH; listado y riesgos | Sección 9 |
| SEC-01 | Rutas privadas y auth | F | Estático | 325/400 endpoints sin referencia de auth | Sección 10 |
| SEC-02 | Token inválido | B | Dinámica | Sin servidor/DB aislada autorizada | Sección 10 |
| SEC-03 | Token expirado | P | Estático | `jose.jwt.decode` valida `exp`; sesión también valida `fecha_expiracion` | Sección 10 |
| SEC-04 | Usuario sin permiso | B | Dinámica | Requiere entorno aislado | Sección 10 |
| SEC-05 | Permisos por rol/escalamiento | F | Estático | Solo 1 uso de `require_funcionalidad` (backups); `/usuarios-lista` expone credenciales | Sección 10 |
| SEC-06 | Multi-tenancy | P | Estático | Selección de BD por token/servidor; no probado dinámicamente | Sección 10 |
| SEC-07 | IDOR | B | Dinámica | Sin entorno aislado | Sección 10 |
| SEC-08 | Permisos por acción sensible | F | Estático | Anular/eliminar/crear sin autorización en la mayoría | Sección 10 |
| SEC-09 | Secretos | P | Escaneo estático | Sin secretos literales reales; variables obligatorias; `.env` fuera de Git | Sección 10 |
| SEC-10 | CORS/cookies/headers | P | Estático | Orígenes explícitos, sin cookies; HSTS y headers en Nginx; `allow_credentials=True` | Sección 10 |
| SEC-11 | Exposición de datos | F | Estático | `/usuarios-lista` devuelve hash y contraseña plana; errores filtran `str(e)` | Sección 10 |
| SEC-12 | Auditoría de operaciones | F | Estático | Modelo `LogEntry` sin middleware activo; sin actor/motivo en operaciones económicas | Sección 10 |
| TST-01 | Inventario de tests | A | Inventario | Backend 68 archivos (18 RRHH); frontend 35 archivos (2 RRHH); mobile 10 archivos | Sección 11 |
| TST-02 | Config pytest/hooks | A | Lectura | `conftest.py` con hook destructivo RRHH y fixtures contra DB real | Sección 11 |
| TST-03 | Destino seguro | F | Estático | Fixtures y hook usan `DATABASE_URL` real; no hay salvaguarda de DB desechable | Sección 11 |
| TST-04 | Tests unitarios selectivos | P | Pytest aislado | 31/31 pasan en copia temporal sin conftest; resto bloqueado | Sección 11 |
| TST-05 | Integración | B | Dinámica | Requiere DB desechable autorizada | Sección 11 |
| TST-06 | Frontend | P | Vitest/ESLint | 31 archivos/138 tests pasan; ESLint incluidos exit 0; typecheck/build no ejecutados por alcance RRHH | Sección 11 |
| TST-07 | Android | B | Comandos | Sin Java/Gradle/SDK en entorno | Sección 11 |
| TST-08 | Cobertura | B | Dinámica | Requiere ejecutar más tests y config de cobertura | Sección 11 |
| TST-09 | Repetibilidad | P | Repetición parcial | Tests puros ejecutados dos veces con mismo resultado (35→31 tras retirar archivo mixto) | Sección 11 |
| TST-10 | Triage de fallos | P | Estático | Identificados 174 Ruff y 1 test desactualizado; sin fallos de test observados | Sección 11 |
| CI-01 | Inventario de workflows | A | Lectura | 11 workflows en `.github/workflows`, 5 de RRHH, 6 incluidos | Sección 11 |
| CI-02 | Validación YAML | P | Revisión estática | YAML legibles; no se ejecutó actionlint | Sección 11 |
| CI-03 | Triggers y ramas | F | Estático | `android-build.yml` solo dispara en rama `podman`; `pre-contabilidad-diagnostico` corre suite completa con RRHH | Sección 11 |
| CI-04 | Versiones runtime/dep | F | Estático | CI usa pnpm 12.23/Node 24 en un workflow, pnpm 10/Node 22 en otros; `packageManager` pnpm 12.23 | Sección 11 |
| CI-05 | Servicio PostgreSQL CI | P | Estático | postgres:16, usuario `postgres`, base `caguayo_test`, healthcheck pg_isready | Sección 11 |
| CI-06 | Job backend CI | F | Estático | `ruff check src tests` fallará (174 errores); init Alembic usa `create_all` en DB vacía | Sección 11 |
| CI-07 | Job frontend CI | P | Estático | typecheck/lint/tests/build con `pnpm check`; ejecuta tests RRHH | Sección 11 |
| CI-08 | Job Android CI | P | Estático | `testDebugUnitTest assembleDebug`; sin Java local para comprobar | Sección 11 |
| CI-09 | Artefactos/logs | P | Estático | JUnit backend, dist React y APK; retención 14 días | Sección 11 |
| CI-10 | Permisos y secretos | A | Estático | `permissions: contents: read` en workflows revisados; solo `GITHUB_TOKEN` implícito | Sección 11 |
| CI-11 | Ejecuciones CI existentes | B | Manual | Requiere integración GitHub autorizada | Sección 11 |
| ECO-01 | Estados y transiciones de prefactura/factura | P | Estático | FACTURA/PREFACTURA y ACTIVA/ANULADA; PUT sin control de estado; sin estado PAGADA/EMITIDA | Sección 12 |
| ECO-02 | Efectos de aprobar/convertir | P | Estático | Aprobar renumera, crea movimientos pendientes y valida stock sin bloqueo de fila | Sección 12 |
| ECO-03 | Numeración, unicidad y concurrencia | P | Estático | `MAX+1` sin `FOR UPDATE`; `codigo_factura` UNIQUE evita duplicado pero puede fallar por carrera | Sección 12 |
| ECO-04 | Fórmulas de ítems, descuentos, impuestos, subtotales y total | P | Estático + tests puros | Total=Σ cantidad×precio sin cuantizar; sin descuentos/impuestos; tests puros de redondeo pasan | Sección 12 |
| ECO-05 | Moneda en cabecera, ítems, pagos y saldos | P | Estático | `Contrato.id_moneda`; `Factura` sin moneda; pago sin validación de moneda ni conversión | Sección 12 |
| ECO-06 | Restricciones de edición tras emitir/confirmar | F | Estático | `FacturaService.update` no valida estado/pagos y borra físicamente ítems | Sección 12 |
| ECO-07 | Anulación, reversión y conservación del documento | P | Estático | Anulación lógica conserva factura/ítems/pagos; no revierte pagos ni audita motivo | Sección 12 |
| ECO-08 | Datos persistidos vs PDF/documento generado | B | Estático/dinámico | Generador PDF existe; no verificado que el PDF use el objeto persistido; sin prueba | Sección 12 |
| ECO-09 | Cálculo de saldo tras pagos parciales | P | Estático | `pendiente=monto-total_pagado`; sin `FOR UPDATE` puede haber sobrepago concurrente | Sección 12 |
| ECO-10 | Pago total y saldo cero | P | Estático | `monto == pendiente` aceptado; no cambia estado de factura | Sección 12 |
| ECO-11 | Sobrepago | P | Estático | Rechazo secuencial `monto > pendiente`; sin CHECK/trigger ni bloqueo | Sección 12 |
| ECO-12 | Validación de moneda pago vs documento | F | Estático | Pago no compara `id_moneda` con contrato/ítem; suma sin conversión | Sección 12 |
| ECO-13 | Idempotencia y duplicados de pagos | F | Estático | Sin clave de idempotencia ni restricción única; pagos duplicados posibles | Sección 12 |
| ECO-14 | Reversión de pago | P | Estático | Borrado físico y recálculo; sin trazabilidad ni reversión lógica | Sección 12 |
| ECO-15 | Límites transaccionales de crear pago | P | Estático | Una sesión/commit pero sin bloqueo de factura; concurrencia vulnerable | Sección 12 |
| ECO-16 | Prueba de concurrencia | B | Dinámica | Requiere DB desechable y dos sesiones concurrentes | Sección 12 |
| ECO-17 | Saldo/total pagado vs suma de pagos | P | Estático | `pago_actual` manual; no se recalcula al anular factura; sin verificación en datos | Sección 12 |
| ECO-18 | Eliminación de pagos | F | Estático | `DELETE /pagos/{id}` sin auth; borrado físico del pago sin rastro | Sección 12 |
| ECO-19 | Saldo por factura/cliente | P | Estático | Saldo factura derivable; sin servicio consolidado de CxC verificado | Sección 12 |
| ECO-20 | Estado de cuenta vs movimientos | B | Estático/dinámico | Sin libro de cuenta corriente; `Transaccion` es stub vacío | Sección 12 |
| ECO-21 | Trazabilidad compra → proveedor → recepción → documento → pago | F | Estático | Compras no crea movimientos, stock, CxP ni pago; ciclo no conectado | Sección 12 |
| ECO-22 | Saldo por proveedor | P/EX | Estático | Sin entidad de saldo por proveedor; flujo de liquidaciones excluido | Sección 12 |
| ECO-23 | Reconstrucción de existencias desde movimientos | P | Estático | `movimiento` confirmado es fuente; `saldos` derivado con `FOR UPDATE`; no verificado en DB | Sección 12 |
| ECO-24 | Anulación/reversión de movimiento de inventario | P | Estático | Cancelación marca movimiento `cancelado` y recalcula; no ejecutado | Sección 12 |
| ECO-25 | Recálculo/reordenamiento temporal de movimientos | P | Estático | Reconstruye cadena por `(fecha,id_movimiento)` si llega fuera de orden; sin prueba | Sección 12 |
| ECO-26 | Unicidad/idempotencia de documentos y movimientos | P | Estático | Solo `codigo_factura` único; movimientos/compras/ventas/pagos sin idempotencia | Sección 12 |
| ECO-27 | Liquidaciones no laborales | EX | Estático | Excluida por alcance; no evaluada ni ejecutada | Sección 12 |
| ECO-28 | Reejecución ETL no laboral y duplicados | EX | Estático | Excluida por alcance; no se ejecutó ETL ni se abrió el dump | Sección 12 |
| ECO-29 | Totales agregados origen/destino no laboral | EX | Estático | Excluida por alcance; no evaluada | Sección 12 |
| ECO-30 | Nómina y cálculos laborales | EX | Estático | Excluida absolutamente; no evaluada | Sección 12 |
| ECO-31 | Cajas, bancos, ingresos, egresos y transferencias | P | Estático | Solo catálogo `Cuenta`; sin libro de caja/banco ni transferencias | Sección 12 |
| ECO-32 | Conciliación bancaria | F | Estático | No existe funcionalidad de conciliación ni extractos | Sección 12 |
| ECO-33 | Duplicación de un mismo cobro entre módulos | P | Estático | `Pago` y `VentaEfectivo` sin vínculo ni deduplicación | Sección 12 |
| ECO-34 | Decimal/Numeric vs float/int | P | Estático | Importes en `Decimal`; `float` solo en parámetros de config; sin matriz DB | Sección 12 |
| ECO-35 | Política de redondeo | P | Estático + tests puros | HALF_UP a 2 dp en backend/frontend; tests puros pasan; total de factura sin cuantizar | Sección 12 |
| ECO-36 | Política de dos decimales en campos incluidos | P | Estático | Varios modelos monetarios sin `decimal_places=2` explícito | Sección 12 |
| ECO-37 | Ficha de Costo excluida de la política de dos decimales | A | Estático | `is_excluded_table` excluye `ficha_*`; política conforme | Sección 12 |
| ECO-38 | Validación de cero, negativos, máximos y escalas excesivas | P | Estático | DTOs de venta validan; `PagoCreate` sin `gt=0`; sin máximo de importe en dominio | Sección 12 |
| ECO-39 | Conversión de moneda | P | Estático | No hay servicio de tasas/conversión en flujos revisados; pago no convierte | Sección 12 |
| ECO-40 | Casos sintéticos de redondeo y conciliación entre capas | B | Dinámica | Solo pruebas puras de redondeo/DJ08; sin conciliación sintética entre capas | Sección 12 |
| INT-01 | Llamadas directas y escrituras cruzadas | P | Estático | Llamadas directas en misma transacción; compras aislado de inventario/pagos | Sección 13 |
| INT-02 | Eventos de módulos incluidos | P | Estático | Solo eventos de mensajería; sin eventos de dominio económico | Sección 13 |
| INT-03 | Outbox | P | Estático | Outbox con `FOR UPDATE`, backoff y orden por tenant; Kafka deshabilitado por defecto | Sección 13 |
| INT-04 | Idempotencia y deduplicación de consumidores | P | Estático | Sin consumidor en repo; sin claves idempotentes en pagos/facturas/movimientos | Sección 13 |
| INT-05 | Orden/versionado de eventos | P | Estático | Orden por creación para mensajería; sin eventos económicos | Sección 13 |
| INT-06 | Reintentos, dead-letter y recuperación | P | Estático | Reintentos indefinidos con backoff hasta 300 s; sin dead-letter | Sección 13 |
| INT-07 | Logs y correlación por operación | F | Estático | `LoggingMiddleware` comentado; sin request-id/correlation-id | Sección 13 |
| INT-08 | Backups: mecanismo, frecuencia, ubicación y retención | P | Estático | `pg_dump` custom, restore temporal y swap con `_prev_`; frecuencia/retención no evidenciadas | Sección 13 |
| INT-09 | Prueba de restauración | B | Dinámica | Requiere instancia temporal autorizada; no ejecutada | Sección 13 |
| INT-10 | Procedimiento de recuperación | P | Estático | Restore implementado con swap; sin runbook de desastre verificado; jobs en memoria | Sección 13 |
| NORM-01..10 | Investigación normativa | P | Documental | 10 preguntas pendientes; no se consultaron fuentes oficiales en esta sesión | Sección 14 |

---

## 6. Bloque 1 — Resultados detallados (ENV-01 a ENV-09)

### [ENV-01] Sistema operativo, arquitectura, shell y ruta
- **Estado:** Aprobada
- **Método:** Comandos de solo lectura
- **Alcance inspeccionado:** entorno Termux
- **Commit probado:** `fe92733e`
- **Comando/procedimiento:** `uname -a`, `getprop ro.build.version.release`, `getprop ro.product.cpu.abi`, `echo $SHELL`, `pwd`
- **Resultado esperado:** identificación de Sistema, versión, arquitectura, shell y ruta.
- **Resultado observado:** Linux 5.4.254-qgki-gea8c3f3383bc aarch64, Android 12, `arm64-v8a`, shell `/data/data/com.termux/files/usr/bin/fish`, ruta `/data/data/com.termux/files/home/caguayo`.
- **Evidencia:** salida en `/data/data/com.termux/files/usr/tmp/opencode/fase1/env01.txt`.
- **Conclusión:** entorno identificado. Termux con recursos limitados no impidió la auditoría estática.
- **Riesgo:** bajo.
- **Pendiente/bloqueo:** ninguno.

### [ENV-02] Espacio libre y memoria
- **Estado:** Aprobada
- **Método:** `df -h .`, `head -3 /proc/meminfo`
- **Comando/procedimiento:** `df -h .`, `head -3 /proc/meminfo`
- **Resultado esperado:** recursos disponibles y advertencia si limitan pruebas.
- **Resultado observado:** 51G tamaño, 40G usados, 11G disponibles (79%); MemTotal 3.568.988 kB; MemFree ~157 MB; MemAvailable ~1,1 GB.
- **Evidencia:** `/data/data/com.termux/files/usr/tmp/opencode/fase1/env02.txt`.
- **Conclusión:** memoria ajustada; no se lanzaron procesos pesados ni paralelos.
- **Riesgo:** bajo.
- **Alcance inspeccionado:** Entorno local, rama y repositorio Git
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Pendiente/bloqueo:** pruebas concurrentes o suites amplias no recomendadas en este dispositivo.

### [ENV-03] Versiones de herramientas
- **Estado:** Aprobada
- **Método:** `command -v <tool>` y `<tool> --version`
- **Comando/procedimiento:** loop sobre git, python3, pip, uv, node, npm, pnpm, bun, psql, java, gradle, docker
- **Resultado esperado:** tabla de disponibilidad sin instalar nada.
- **Resultado observado:** git 2.54.0; Python 3.13.13; pip 26.1.2; uv 0.11.24; node v24.17.0; npm 11.17.0; pnpm 12.23.0; psql 18.2; **sin Bun, Java, Gradle ni Docker**. El proyecto declara Python >=3.13 (`pyproject.toml` raíz y `backend/pyproject.toml`), frontend `packageManager: pnpm@12.23.0`, mobile Android Gradle/Java 17, Kafka opcional.
- **Evidencia:** `/data/data/com.termux/files/usr/tmp/opencode/fase1/env03.txt`; `frontend/package.json`, `mobile/app/build.gradle.kts`.
- **Conclusión:** backend y frontend ejecutables localmente; Android bloqueado; Docker no requerido en producción (despliegue nativo systemd).
- **Riesgo:** bajo.
- **Alcance inspeccionado:** Entorno local, rama y repositorio Git
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Pendiente/bloqueo:** Java/Gradle/SDK para TST-07.

### [ENV-04] Estado Git
- **Estado:** Aprobada
- **Método:** `git status --short --branch`, `git diff --stat`, `git diff --cached --stat`
- **Resultado esperado:** rama, limpieza y cambios preexistentes.
- **Resultado observado:** `## pre-contabilidad...origin/pre-contabilidad`, sin cambios ni staged.
- **Evidencia:** `/data/data/com.termux/files/usr/tmp/opencode/fase1/env04.txt`.
- **Conclusión:** árbol limpio al inicio y al cierre de la auditoría.
- **Riesgo:** bajo.
- **Alcance inspeccionado:** Entorno local, rama y repositorio Git
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Pendiente/bloqueo:** ninguno.

### [ENV-05] Remotos censurados
- **Estado:** Aprobada
- **Método:** `git remote -v` con censura
- **Resultado observado:** `origin https://github.com/alexpoool/caguayo.git` (fetch/push), sin credenciales en URL.
- **Evidencia:** `/data/data/com.termux/files/usr/tmp/opencode/fase1/env05.txt`.
- **Conclusión:** remoto único estándar HTTPS.
- **Riesgo:** bajo.
- **Alcance inspeccionado:** Entorno local, rama y repositorio Git
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** ninguno.

### [ENV-06] Ramas
- **Estado:** Aprobada
- **Método:** `git branch -vv`, `git branch -r`
- **Resultado observado:** rama activa `pre-contabilidad` siguiendo `origin/pre-contabilidad`; rama local `dev` desactualizada (27 detrás); 143 referencias remotas; existen `origin/dev`, `origin/master`, `origin/pre-contabilidad`.
- **Evidencia:** `/data/data/com.termux/files/usr/tmp/opencode/fase1/env06.txt`.
- **Conclusión:** rama objetivo correcta.
- **Riesgo:** bajo.
- **Alcance inspeccionado:** Entorno local, rama y repositorio Git
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** no se creó ninguna rama ni worktree.

### [ENV-07] HEAD, historial y fecha
- **Estado:** Aprobada
- **Método:** `git rev-parse HEAD`, `git log -n 15 --oneline --decorate`, `git log -1 --format='%ci %an'`
- **Resultado observado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`, 2026-12-16 15:45:15 -0400 (hora del commit), autor Leohf04. Últimos commits: documentación pre-contabilidad, guía OpenCode, pruebas fase 1, y antes de eso scripts de arranque Termux.
- **Evidencia:** `/data/data/com.termux/files/usr/tmp/opencode/fase1/env07.txt`.
- **Conclusión:** línea base fijada en `fe92733e3b1e1463dee2e92035c3bda188449e9c`.
- **Riesgo:** bajo.
- **Alcance inspeccionado:** Entorno local, rama y repositorio Git
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** ninguno.

### [ENV-08] Comparación con `dev` y `master`
- **Estado:** Aprobada
- **Método:** `git rev-list --left-right --count`, `git diff --stat`
- **Resultado observado:** `origin/dev...origin/pre-contabilidad` = 27 a la izquierda / 13 a la derecha. `origin/master...origin/pre-contabilidad` = 1 / 777. Diff vs dev: 12 archivos, 3114 inserciones, 29 eliminaciones (scripts y docs). Diff vs master: 328 archivos, principalmente la incorporación histórica de módulos y documentación.
- **Evidencia:** `/data/data/com.termux/files/usr/tmp/opencode/fase1/env08.txt`.
- **Conclusión:** la rama no contiene los últimos 27 commits de `dev`; el diagnóstico es válido solo para el SHA probado.
- **Riesgo:** medio (posible divergencia con correcciones recientes de dev no reflejadas).
- **Alcance inspeccionado:** Entorno local, rama y repositorio Git
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** decidir si se repetirá el diagnóstico sobre un rebase/merge futuro con `dev`; no se hizo merge.

### [ENV-09] Inventario de primer nivel
- **Estado:** Aprobada
- **Método:** `find` limitado con exclusión de `.git`, `node_modules`, `.venv`.
- **Resultado observado:** `.agents`, `.dev`, `.env` (no rastreado), `.env.example`, `.github` (11 workflows), `.gitignore`, `.pytest_cache`, `.ruff_cache`, `AGENTS.md`, `README.md`, `backend`, `deploy`, `docs`, `etl`, `frontend`, `mobile`, `pyproject.toml`, `scripts`, `uv.lock`.
- **Evidencia:** `/data/data/com.termux/files/usr/tmp/opencode/fase1/env09.txt`.
- **Conclusión:** componentes esperados presentes. `.env` local presente y correctamente ignorado por Git (`git ls-files` no lo devuelve).
- **Riesgo:** bajo.
- **Alcance inspeccionado:** Entorno local, rama y repositorio Git
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** ninguno.

**Cierre Bloque 1:** rama `pre-contabilidad`, commit `fe92733e3b1e1463dee2e92035c3bda188449e9c`, árbol limpio.

## 7. Bloque 2 — Resultados detallados (ARC-01 a ARC-10)

### [ARC-01] Inventario por componente
- **Estado:** Parcial (estático completo; sin análisis dinámico)
- **Método:** `find` + conteo por tipo excluyendo `node_modules`, `.venv`, `build`, `dist`, `__pycache__`.
- **Resultado observado:** `backend`: 534 archivos / 42 directorios; `frontend`: 428 archivos / 135 directorios; `mobile`: 111 archivos / 98 directorios; `etl`: 43 archivos / 8 directorios; `scripts`: 20; `deploy`: 11; `docs`: 28; `.github`: 13. Dentro de backend destacan `src/{routes,models,services,repository,dto,core,database,messaging,middleware,agent,utils,domain}`, `alembic/versions` (159 archivos), `tests` (68 archivos), `scripts`, `doc`.
- **Evidencia:** `/data/data/com.termux/files/usr/tmp/opencode/fase1/arc01.txt`.
- **Conclusión:** monorepo con backend FastAPI, frontend React/Vite, mobile Android Compose y ETL independiente.
- **Riesgo:** informativo.
- **Alcance inspeccionado:** Arquitectura, componentes y dependencias incluidos
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** conteos por tipo de archivo individual no calculados; el inventario excluye rutas RRHH en los análisis funcionales posteriores.

### [ARC-02] Manifiestos y lockfiles
- **Estado:** Aprobada
- **Método:** lectura de `pyproject.toml`, `backend/pyproject.toml`, `backend/requirements.txt`, `frontend/package.json`, `etl/requirements.txt`, `mobile/app/build.gradle.kts`.
- **Resultado observado:** Backend: Python >=3.13, FastAPI >=0.133.1, SQLModel >=0.0.37, SQLAlchemy[asyncio] >=2.0, asyncpg, psycopg2-binary, Alembic, reportlab, pillow, pydantic-settings, openpyxl; dev: httpx, pytest>=9, pytest-asyncio, ruff, aiosqlite; opcionales: aiokafka, `messaging`, `test`. Root `pyproject.toml` solo declara tooling (code-review-graph, ruff, ty). Frontend: React 18.3, react-router-dom 6.30.6, TanStack Query 5.90, decimal.js 10.6, recharts, lucide-react; dev: Vite 7.3, TypeScript 5.9, Vitest 5.1, Testing Library, MSW 3, Playwright, ESLint 8.57; `packageManager: pnpm@12.23.0`. Mobile: AGP/Kotlin/Compose/Room/DataStore/Security-crypto, compileSdk 34, minSdk 27, Java 17; versiones en `mobile/gradle/libs.versions.toml` (no desplegadas aquí). ETL: solo psycopg2-binary >=2.9 (README menciona además bcrypt ya presente en backend).
- **Evidencia:** archivos citados; `backend/uv.lock` y `frontend/pnpm-lock.yaml` presentes.
- **Conclusión:** versiones declaradas de forma general con `>=` en Python, lo que no fija versiones reproducibles fuera del lock; frontend con rangos `^`.
- **Riesgo:** medio (deriva de dependencias entre entornos; CI usa `uv sync --frozen` y `pnpm install --frozen-lockfile`, que sí respetan lockfiles).
- **Alcance inspeccionado:** Arquitectura, componentes y dependencias incluidos
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** no se resolvieron ni instalaron dependencias.

### [ARC-03] Puntos de entrada
- **Estado:** Parcial
- **Método:** lectura de `backend/main.py`, `backend/src/routes/api.py`, `frontend/src/config/api.ts`, `mobile` Gradle.
- **Resultado observado:**
  - Backend: `backend/main.py` crea `FastAPI`, carga `.env` con `load_dotenv(override=True)`, registra `CORS_ORIGINS`, monta `api_router` en `app.include_router(api_router)` (línea 156), sirve HTML embebido en `/usuarios-lista`, ejecuta `uvicorn.run("main:app", ...)` si es `__main__`. `api_router` tiene prefijo `/api/v1` y monta ~70 routers (`api.py:89-168`). No define `lifespan` ni eventos `startup`/`shutdown` ni ejecuta migraciones al arrancar.
  - Frontend: `frontend/src/config/api.ts` lee `VITE_API_BASE_URL` y falla explícitamente si falta en compilación de producción.
  - Mobile: proyecto Gradle con `app` y `gradle/libs.versions.toml`.
- **Evidencia:** `backend/main.py:1-156,893`, `backend/src/routes/api.py:1-205`, `frontend/src/config/api.ts:1-5`.
- **Conclusión:** arranque estándar FastAPI sin inicialización de esquema; la app importa todos los routers al cargar `main`.
- **Riesgo:** medio (importar `main` carga también routers/modelos de RRHH, lo que bloquea pruebas de importación aisladas bajo la exclusión vigente).
- **Alcance inspeccionado:** Arquitectura, componentes y dependencias incluidos
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** no se importó `main` por esa dependencia.

### [ARC-04] Muestreo de flujos router → DTO → servicio → repositorio/modelo → DB
- **Estado:** Parcial
- **Método:** inspección estática de `pagos`, `ventas_operaciones`/`contrato_service`, `movimiento_service`, `compra_service`, `saldo_service`, `servicio_service`.
- **Resultado observado:**
  - Pagos: `routes/pagos.py` → `PagoCreate/PagoRead` → `PagoService` → `pago_repo`/`Factura` → tablas `pago`, `factura`.
  - Facturas: `routes/ventas_operaciones.py` → DTOs de `ventas_dto` → `FacturaService` → `factura_repo`, `item_factura_repo`, `ExistenciaService`, `Movimiento`, `SaldoService`.
  - Movimientos: `routes/movimientos.py` → `movimiento_service` → `movimiento_repo`, `existencia_repo`, `SaldoService`, `ProductosEnLiquidacionService`.
  - Compras: `routes/compras.py` → `CompraService` → `compras_repo`, `detalle_compra_repo`, `Cliente`, `Productos`; **no** crea movimientos ni pagos.
- **Evidencia:** citas anteriores; `backend/src/services/compra_service.py` sin referencias a `Movimiento`, `Existencia` ni `pago`.
- **Conclusión:** separación de capas habitual, pero las reglas económicas críticas viven en servicios con `commit` propio y algunas operaciones cruzan módulos (existencias/saldos/productos en liquidación).
- **Riesgo:** medio.
- **Alcance inspeccionado:** Arquitectura, componentes y dependencias incluidos
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** flujos de liquidaciones no analizados por exclusión de alcance.

### [ARC-05] Catálogo de módulos funcionales incluidos
- **Estado:** Parcial
- **Método:** lectura de `routes/api.py`, modelos y servicios no-RRHH.
- **Resultado observado:** módulos incluidos identificados:
  - **Ventas/contratos:** `rutas ventas_operaciones`, `ventas`, `servicios` (proyectos, etapas, tareas, certificaciones, facturas/pagos de servicio, ofertas), `oferta_tienda`.
  - **Facturación/prefactura:** `FacturaService` (tipos FACTURA/PREFACTURA), `ItemFactura`, `Pago`, PDF vía `pdf_generator`/`pdf_template`.
  - **Pagos/cobros:** `routes/pagos.py`, `PagoService`; pagos de factura de servicio en `servicio_service`.
  - **Compras/proveedores:** `routes/compras.py`, `Compra`, `DetalleCompra`, `proveedor_convenio_service`; proveedores como clientes.
  - **Productos/inventario/movimientos:** `productos`, `categorias`, `subcategorias`, `anexos`, `convenios`, `existencias`, `movimientos`, `saldos`.
  - **Tesorería (limitada):** `cuentas` (catálogo de cuentas bancarias por cliente/dependencia/moneda); no existe módulo de caja/banco con movimientos ni conciliación (ver ECO-31/32).
  - **Reportes económicos:** `reportes_router` (ventas, clientes, proveedores, existencias, movimientos, ONAT, MINCULT, desempeño, liquidez vía liquidaciones excluidas).
  - **Obligaciones fiscales/modelos:** `dj08` (declaración jurada), `fichas_costo`/`fichas_tarifas` (excluidas de la política de dos decimales).
- **Evidencia:** `backend/src/routes/api.py:91-142`; directorios `src/models`, `src/services`, `src/routes`.
- **Conclusión:** catálogo suficiente para la fase; no se enumeran rutas ni módulos RRHH.
- **Riesgo:** informativo.
- **Alcance inspeccionado:** Arquitectura, componentes y dependencias incluidos
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** inventario completo de API por endpoint en el Anexo B.

### [ARC-06] Dependencias cruzadas entre módulos incluidos
- **Estado:** Parcial (estático; no se siguió cada llamada en ejecución)
- **Método:** búsqueda de imports y llamadas en servicios/rutas.
- **Resultado observado (matriz):**

| Origen | Destino | Mecanismo | Datos afectados | Evidencia | Riesgo |
|---|---|---|---|---|---|
| Ventas/Facturación | Existencias | llamada directa `ExistenciaService.validar_multiple` | stock/disponibilidad | `contrato_service.py:761-777,826-841` | alto: validación sin bloqueo de fila |
| Ventas/Facturación | Inventario (`Movimiento`) | creación directa de movimientos | estado `pendiente` de movimientos | `contrato_service.py:623-670` | medio |
| Ventas/Facturación | ProductosEnLiquidación | creación directa / anulación desvincula | `productos_en_liquidacion.id_factura` | `contrato_service.py:940-1000` | excluido por alcance en su parte de liquidación |
| Movimientos | Existencias/Ítems de anexo | llamada directa `ExistenciaService.*` | `productos.stock`, `item_anexo` | `movimiento_service.py` | alto |
| Movimientos | Saldos | llamada directa `SaldoService.registrar_confirmacion/recalcular_cadena` | snapshots `saldos` | `movimiento_service.py`, `saldo_service.py` | medio (bien acotado) |
| Movimientos | ProductosEnLiquidación | `ProductosEnLiquidacionService.generate_codigo` | códigos y filas | `movimiento_service.py:300+` | excluido en su parte de liquidación |
| Compras | Productos | lectura para existencia según validación | sin escritura de stock | `compra_service.py` | alto (compra no afecta inventario) |
| Pagos | Factura | lectura/escritura `pago_actual` | `factura.pago_actual` | `pago_service.py` | alto (sin bloqueo ni moneda) |
| Login/Usuarios | Auth/tenants | `_get_*_from_token` y `get_session` | sesiones/BD por tenant | `utils/dependencies.py`, `auth_service.py` | medio |

- **Evidencia:** grep dirigido e inspección de los servicios citados.
- **Conclusión:** existen dependencias directas entre ventas/facturación/movimientos/saldos correctamente acotadas en su mayoría, pero compras no está conectado con inventario ni con pagos, y pagos con facturas carece de controles de concurrencia y moneda.
- **Riesgo:** alto.
- **Alcance inspeccionado:** Arquitectura, componentes y dependencias incluidos
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Pendiente/bloqueo:** verificación dinámica de efectos y atomicidad bloqueada por falta de DB desechable.

### [ARC-07] Variables de entorno
- **Estado:** Aprobada (estática)
- **Método:** lectura de `.env.example`, `backend/.env.example`, `frontend/.env.example`, `config.py`, `connection.py`, `auth_service.py`, `main.py`.
- **Resultado observado:**

| Variable | Componente | Obligatoria | Default/Origen | Riesgo |
|---|---|---|---|---|
| `SECRET_KEY` | backend (auth_service, usuarios_lista) | Sí (lanza excepción si falta) | sin default real; `Settings` tiene `"change-me-in-production"` pero no lo usa auth | medio si se define débil |
| `DATABASE_URL` | backend | Sí (ValueError) | debe incluir BD; se conversión a `postgresql+asyncpg://` | alto si apunta a BD real en tests |
| `AUTH_DATABASE` | backend | Sí (`os.environ[...]` KeyError) | nombre BD de autenticación | medio |
| `CENTRAL_DATABASE` | backend | Sí en operaciones de provisioning FDW | — | medio |
| `CORS_ORIGINS` | backend | No | lista local por defecto (5173/3000) | medio si falta en producción |
| `BACKEND_HOST`, `BACKEND_PORT` | backend `__main__` | No | 0.0.0.0:8000 | bajo |
| `BACKUP_DIR` | backend backups | No | `/var/backups/postgresql` | bajo |
| `ADMIN_DB_USER/HOST/PORT/PASSWORD` | backend provisioning/backups | No (defaults/localhost/5432/`""`) | usados para FDW/backup | alto (password vacío si no se configura) |
| `KAFKA_ENABLED`, `KAFKA_BOOTSTRAP_SERVERS`, `KAFKA_MESSAGE_TOPIC` | backend messaging | No | false/localhost:9092 | bajo |
| `LLM_*` | backend agent | No | llama.cpp local | bajo |
| `EMPRESA_NOMBRE`, `EMPRESA_RAZON_SOCIAL` | backend branding | No | Caguayo | bajo |
| `VITE_API_BASE_URL` | frontend | Sí en build producción | sin default | medio |
| `SQL_ECHO` | backend | No | false | bajo |
- **Evidencia:** `backend/src/core/config.py`, `backend/src/database/connection.py:14-55`, `backend/src/services/auth_service.py:40-43`, `backend/main.py:120-150`, `.env.example` (solo nombres).
- **Conclusión:** el backend falla rápido si faltan `SECRET_KEY`, `DATABASE_URL` o `AUTH_DATABASE`; no se usó ni imprimió `.env`.
- **Riesgo:** medio.
- **Alcance inspeccionado:** Arquitectura, componentes y dependencias incluidos
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** verificar valores de producción (sin acceso).

### [ARC-08] Servicios externos y dependencias de infraestructura
- **Estado:** Parcial (estático; no se conectó a ningún servicio)
- **Método:** lectura de `connection.py`, `messaging/`, `compose.kafka.tesis.yml`, `backup_service.py`, `main.py`.
- **Resultado observado:** PostgreSQL por tenant (una BD por tenant, seleccionada por JWT/servidor; engine cacheado en `_engines`); Kafka opcional mediante `KAFKA_ENABLED=false` por defecto y patrón outbox; WebSocket manager y SSE de logs en memoria del proceso; servicios externos: reportlab (PDF local), LLM local opcional; almacenamiento: sistema de archivos local (`BACKUP_DIR`, `etl/dumps`); no hay caché externa. `deploy/compose.kafka.tesis.yml` usa `apache/kafka:3.9.1` solo para tesis.
- **Evidencia:** `backend/src/database/connection.py`, `backend/src/messaging/*.py`, `deploy/compose.kafka.tesis.yml`.
- **Conclusión:** el sistema es funcionalmente monoproceso con PostgreSQL; Kafka, WebSocket/SSE y jobs de backup asumen estado en memoria por proceso (ver riesgo de `--workers 2`).
- **Riesgo:** medio.
- **Alcance inspeccionado:** Arquitectura, componentes y dependencias incluidos
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** no se verificó conectividad a PostgreSQL local (`pg_isready` respondió “no response”).

### [ARC-09] Despliegue y operación
- **Estado:** Parcial (estático)
- **Método:** lectura de `deploy/README.md`, `deploy/nginx/caguayo.conf`, `deploy/systemd/caguayo-backend.service`, `deploy/compose.kafka.tesis.yml`, `deploy/scripts`.
- **Resultado observado:** producción nativa en Debian (sin contenedores): Nginx sirve `frontend/dist` y hace proxy a `127.0.0.1:8000`; systemd ejecuta `uvicorn main:app --host 127.0.0.1 --port 8000 --workers 2`; PostgreSQL local; HTTPS con CA local; dnsmasq opcional; scripts `install-production.sh`, `deploy.sh`, `bootstrap-databases.sh`, `status.sh`, `configure-dnsmasq.sh`, `generate-local-tls.sh`. El compose Kafka es solo para tesis.
- **Evidencia:** `deploy/systemd/caguayo-backend.service:13`, `deploy/nginx/caguayo.conf`, `deploy/README.md`.
- **Conclusión:** despliegue reproducible documentado. El uso de 2 workers contradice el estado en memoria de backups/WebSocket/SSE.
- **Riesgo:** medio.
- **Alcance inspeccionado:** Arquitectura, componentes y dependencias incluidos
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** no se ejecutaron scripts ni se comprobó el servidor de producción.

### [ARC-10] Documentación vs implementación
- **Estado:** Parcial
- **Método:** comparación de `README.md`, `deploy/README.md`, `backend/README.md` (si existe), `AGENTS.md`, `mobile/README.md`, `etl/README.md` con código.
- **Resultado observado:**

| Documento | Afirmación | Evidencia de código | Coincidencia | Acción |
|---|---|---|---|---|
| `deploy/README.md` | Backend usa uvicorn en 127.0.0.1:8000 | `caguayo-backend.service` así lo define | Coincide (añade `--workers 2`) | Documentar limitación de 2 workers con estado en memoria |
| `deploy/README.md` | Producción sin contenedores | scripts systemd/nginx presentes | Coincide | Ninguna |
| `etl/README.md` | ETL idempotente y sin escritura sin `--commit` | `etl/main.py` revisado solo en estructura; migraciones de liquidaciones excluidas | No verificable en esta fase | Prueba ETL aislada con dumps autorizados |
| `backend/uv.lock` / `frontend/pnpm-lock.yaml` | CI instala con `--frozen` | Workflows lo usan | Coincide parcialmente: versiones pnpm/Node inconsistentes entre workflows | Unificar versiones CI |
| `AGENTS.md` | PR a `dev`, no trabajar en `dev/master` | Flujo de ramas cumple | Coincide | Ninguna |
| `PRUEBAS_DE_FASE_1.md` | Documento base de pruebas | Existe y coincide en alcance | Coincide | Ninguna |

- **Evidencia:** documentos y archivos citados.
- **Conclusión:** documentación operativa alineada en lo esencial; inconsistencia de versiones en CI y de workers/estado en memoria.
- **Riesgo:** medio.
- **Alcance inspeccionado:** Arquitectura, componentes y dependencias incluidos
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** revisión de documentación generada por fases previas no incluida.

---

## 8. Bloque 3 — Resultados detallados (BE-01 a BE-16)

### [BE-01] Compilación sintáctica del backend incluido
- **Estado:** Aprobada
- **Método:** análisis AST con `backend/.venv/bin/python` (sin escribir bytecode ni `__pycache__`)
- **Alcance inspeccionado:** todos los `.py` de `backend/src` y `backend/main.py` excepto rutas/nombres con `rrhh`
- **Commit probado:** `fe92733e`
- **Comando/procedimiento:** script Python `ast.parse` sobre cada archivo; excluye `.venv` y `__pycache__`
- **Resultado esperado:** 0 errores de sintaxis
- **Resultado observado:** `archivos analizados: 218`, `errores de sintaxis: 0`
- **Evidencia:** salida de comandos de esta sesión (Anexo A.3)
- **Conclusión:** el código incluido compila sintácticamente.
- **Riesgo:** bajo.
- **Pendiente/bloqueo:** no cubre errores de importación (BE-03) ni de tipos (mypy/ty no ejecutado).

### [BE-02] Ruff sin `--fix`
- **Estado:** Fallida
- **Método:** `backend/.venv/bin/ruff check src main.py --exclude ... --statistics` y `--select F821,F811,E712,E711`
- **Alcance inspeccionado:** `backend/src` y `backend/main.py` excluyendo rutas y nombres RRHH
- **Comando/procedimiento:** Ruff del `.venv` (versión instalada), sin escritura
- **Resultado esperado:** sin errores de lint
- **Resultado observado:** **174 errores**: 79 F401 unused-import, 69 F841 unused-variable, 8 E402, 8 F811, 5 E712, 2 E711, 2 F821, 1 F541. Los F821 están en `src/services/database_service.py:157` (`admin_host`, `admin_port`). Los F811 en `src/dto/__init__.py:400-407` (redefinición de DTOs de backup). E712/E711 en `productos_en_liquidacion_repo.py` y `servicio_service.py`.
- **Evidencia:** Anexo A.3; `backend/src/services/database_service.py:145-158`.
- **Conclusión:** la calidad estática no está limpia. El CI `pre-contabilidad-diagnostico.yml` ejecuta `uv run ruff check src tests` y fallará con este estado. F821 en `database_service.py` es un defecto confirmado de código (variable usada antes de `admin_host = os.getenv(...)` en línea 174), no solo estilo.
- **Riesgo:** alto (F821); medio (resto).
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Pendiente/bloqueo:** corregir en tarea separada, fuera del alcance de este diagnóstico.

### [BE-03] Importaciones selectivas de módulos incluidos
- **Estado:** Bloqueada (metodología: dependencia de importación con RRHH)
- **Método:** inspección estática del grafo de imports
- **Alcance:** `backend/main.py`, `backend/src/routes/api.py`, `backend/src/utils/__init__.py`
- **Resultado esperado:** importar módulos incluidos sin cargar código RRHH.
- **Resultado observado:** `main.py` importa explícitamente ~35 modelos `Rrhh*` y `api.py` importa 24 routers RRHH y los incluye en `api_router`. `src/utils/__init__.py` importa `auth` → `auth_service` → `Usuarios`/servicios; no se verificó importación aislada de cada servicio. No se ejecutó ninguna importación que cargue RRHH.
- **Evidencia:** `backend/main.py:8-75`, `backend/src/routes/api.py:52-87,144-168`.
- **Conclusión:** la app no puede importarse íntegramente sin cargar módulos RRHH; bajo la regla de exclusión no se ejecutó `import main`. La importación de módulos aislados (p. ej. `src.services.pago_service`) no se probó por requerir variables de entorno y posible cadena de imports no verificada.
- **Riesgo:** alto (dependencia técnica de importación).
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Pendiente/bloqueo:** refactor futuro para desacoplar el registro de routers/modelos RRHH; prueba de importación aislada con entorno autorizado.

### [BE-04] Configuración y carga de variables
- **Estado:** Aprobada (estática)
- **Método:** lectura de `config.py`, `connection.py`, `auth_service.py`, `.env.example`
- **Resultado observado:** `Settings` (pydantic-settings) valida rangos de parámetros LLM; `auth_service` exige `SECRET_KEY`; `connection.py` exige `DATABASE_URL` y `AUTH_DATABASE`; `main.py` llama `load_dotenv(override=True)` lo que sobrescribe variables del entorno con `.env` (riesgo si el servicio define variables en systemd y existe `.env` distinto). `Settings.SECRET_KEY` default `"change-me-in-production"` no se usa para firmar (auth usa `os.getenv`), pero puede confundir.
- **Evidencia:** `backend/src/core/config.py:6-42`, `backend/src/services/auth_service.py:40-43`, `backend/src/database/connection.py:33-44`, `backend/main.py:74`.
- **Conclusión:** hay fallo rápido ante ausencia de variables; validación de `CORS_ORIGINS` y `BACKEND_PORT` limitada.
- **Riesgo:** medio (`load_dotenv(override=True)` y default de `SECRET_KEY` en Settings).
- **Alcance inspeccionado:** Backend incluido (excluido RRHH)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** no se validó la configuración real de despliegue.

### [BE-05] Arranque en modo de prueba
- **Estado:** Bloqueada
- **Método:** análisis estático de `main.py` en busca de `lifespan`, `on_event`, `startup`, migraciones/seeds.
- **Resultado observado:** no hay eventos de inicio, migraciones automáticas ni seeds en `main.py`. El obstáculo es la importación de módulos RRHH (BE-03) y la exigencia de variables de entorno de base de datos. `alembic/env.py` sí contiene inicialización/seed si se ejecuta Alembic (no es el arranque de la app).
- **Resultado esperado:** arrancar la app sin escribir ni iniciar procesos externos.
- **Conclusión:** estáticamente el arranque no escribe por sí mismo, pero no se ejecutó por la dependencia de importación con RRHH y la falta de entorno aislado autorizado.
- **Riesgo:** medio.
- **Alcance inspeccionado:** Backend incluido (excluido RRHH)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Pendiente/bloqueo:** autorización de entorno aislado y refactor de importación o prueba con stub.

### [BE-06] Manejo de errores HTTP
- **Estado:** Parcial
- **Método:** lectura de `main.py` (handlers), `routes/pagos.py`, `routes/ventas_operaciones.py`, `routes/compras.py`, `core/exceptions.py`.
- **Resultado observado:** handlers globales para `AppError` (NotFound 404, Validation 422, BusinessLogic 400/status) y `IntegrityError` (409 con mensaje amable). Sin handler global para `Exception` (FastAPI devuelve 500 genérico). Varias rutas capturan `Exception` y devuelven `detail=f"... {str(e)}"` (p. ej. `pagos.py:23,35`; `ventas_operaciones.py` en crear contrato filtra `str(e)` solo si contiene texto de validación entera). `create_all`/errores internos pueden filtrar detalles en esos casos.
- **Evidencia:** `backend/main.py:876-893`, `backend/src/routes/pagos.py:13-35`.
- **Conclusión:** la base es razonable, pero hay rutas que exponen mensajes internos. `eliminar_pago` captura `HTTPException`, hace rollback en error y devuelve 500 genérico (correcto); `crear_pago`/`obtener_pagos` filtran `str(e)`.
- **Riesgo:** medio.
- **Alcance inspeccionado:** Backend incluido (excluido RRHH)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** prueba dinámica de códigos HTTP bloqueada.

### [BE-07] Transacciones de operaciones económicas
- **Estado:** Parcial (estático)
- **Método:** revisión de `PagoService`, `FacturaService`, `MovimientoService.confirmar_movimiento`, `CompraService`, `get_session`.
- **Resultado observado:**
  - `get_session` entrega una `AsyncSession` y la cierra al final del request (rollback implícito de lo no confirmado).
  - `PagoService.create`: valida, crea pago, actualiza `factura.pago_actual` y hace `db.commit()` en una sola transacción lógica; no hay `SELECT ... FOR UPDATE` sobre la factura ni bloqueo de pagos concurrentes.
  - `PagoService.delete`: borra físicamente el pago y recalcula `pago_actual` con `commit()`.
  - `FacturaService.create`: crea factura e ítems, valida stock y crea movimientos pendientes antes de un único `commit()`; si falla la validación lanza `BusinessLogicError`.
  - `FacturaService.aprobar`: lee la factura sin bloqueo (`get_by_id_with_details`), valida stock, renumera, crea movimientos y hace `commit()`; no hay `FOR UPDATE` ni idempotencia explícita.
  - `MovimientoService.confirmar_movimiento`: actualiza stock, registra saldo con `SaldoService` (que usa `FOR UPDATE` sobre la última fila de `saldos`) en la misma transacción antes del `commit()`.
- **Conclusión:** las escrituras principales están dentro de una transacción por operación, pero las validaciones de stock/saldo y numeración leen sin bloquear las filas del documento, lo que abre carreras bajo concurrencia.
- **Riesgo:** alto.
- **Alcance inspeccionado:** Backend incluido (excluido RRHH)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** BE-14 y ECO-16 bloqueados.

### [BE-08] Validaciones DTO/dominio/DB
- **Estado:** Parcial (estático)
- **Método:** lectura de `ventas_dto.py`, `pago_dto.py`, `pago_service.py`, `contrato_service.py`, `core/rounding.py`, `models/pago.py`.
- **Resultado observado:**
  - DTOs de venta (`DetalleVentaCreate`, `VentaBase`) redondean con `round_to_two_decimals` (ROUND_HALF_UP) y validan `cantidad > 0`, `precio_unitario >= 0`, `total >= 0`, estado en `{PENDIENTE, COMPLETADA, ANULADA}`.
  - `PagoCreate`: `monto: Decimal = 0.00` sin `gt=0` ni `decimal_places`/`max_digits` en el DTO; el dominio valida `monto <= 0` y `monto > pendiente`. No valida `id_moneda` contra la moneda del contrato/factura ni `tipo_pago` contra catálogo.
  - `Factura`: el monto total se calcula en servicio como `sum(cantidad * precio)` sin redondeo explícito por ítem ni total (aunque el DTO de ítems redondea).
  - DB: modelo `Pago.monto` sin `decimal_places`/`max_digits`; migración `add_pago_table` declara `Numeric(15,2)`. `Factura.monto` y `pago_actual` sin atributos de precisión en el modelo.
- **Conclusión:** reglas de importes duplicadas/incompletas entre DTO, dominio y DB; el pago no valida moneda ni estado de la factura; la factura no relee reglas del DTO al actualizarse.
- **Riesgo:** alto.
- **Alcance inspeccionado:** Backend incluido (excluido RRHH)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** BE-11/ECO-35/ECO-40 dinámicos bloqueados; pruebas puras de redondeo sí pasaron (TST-04).

### [BE-09] Entrada válida de operaciones críticas
- **Estado:** Bloqueada
- **Método:** dinámica con DB desechable
- **Resultado esperado:** respuesta y persistencia esperadas.
- **Resultado observado:** no ejecutada. No hubo autorización explícita de base temporal y `conftest.py` apunta a `DATABASE_URL` real con limpieza RRHH.
- **Conclusión:** sin evidencia dinámica.
- **Riesgo:** alto por operaciones críticas no verificadas.
- **Alcance inspeccionado:** Backend incluido (excluido RRHH)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Pendiente/bloqueo:** autorización de PostgreSQL desechable (p. ej. contenedor o cluster temporal `initdb`) y conftest aislado.

### [BE-10] Omisión de campos obligatorios
- **Estado:** Bloqueada (misma causa que BE-09).
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Backend incluido (excluido RRHH)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** entorno DB autorizado.

### [BE-11] Tipos incorrectos, límites, negativos y precisión
- **Estado:** Parcial
- **Método:** revisión estática de validadores Pydantic/SQLModel + tests puros de redondeo.
- **Resultado observado:** redondeo a 2 decimales HALF_UP validado por `test_decimal.py` y `test_dj08_*` (31 tests puros pasan). DTOs de ventas usan `Decimal`. `test_dto_rounding.py` no se ejecutó porque importa DTOs de RRHH (archivo mixto). No hay validación de precisión máxima en `PagoCreate` ni de moneda.
- **Riesgo:** alto.
- **Alcance inspeccionado:** Backend incluido (excluido RRHH)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Pendiente/bloqueo:** prueba HTTP/DB con payloads inválidos bloqueada.

### [BE-12] IDs inexistentes
- **Estado:** Bloqueada (misma causa que BE-09). Estático: varios servicios lanzan `ValueError`/404 o `HTTPException` (p. ej. `crear_pago` 400 "Factura no encontrada"; `PagoService.delete` devuelve 404). Sin prueba dinámica no se confirma en todos los endpoints.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Backend incluido (excluido RRHH)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

### [BE-13] Unicidad e idempotencia
- **Estado:** Parcial (estático)
- **Resultado observado:** `Factura.codigo_factura` tiene `unique=True`; `Pago` no tiene clave de idempotencia ni restricción única sobre `(id_factura, fecha, monto, referencia)`; no hay `idempotency_key` en `PagoCreate`. La numeración de facturas se calcula con `MAX` + 1 (`siguiente_secuencia_factura`) sin bloqueo. `ItemFactura`, `Movimiento` y `DetalleVenta` no muestran claves de deduplicación.
- **Evidencia:** `backend/src/models/contrato.py:115-117`; `backend/src/services/contrato_service.py:699-717`; `backend/src/models/pago.py`.
- **Conclusión:** pueden registrarse pagos duplicados (reintentos de red, doble clic) y la numeración puede colisionar bajo concurrencia (la restricción UNIQUE evita duplicado pero produce error).
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Backend incluido (excluido RRHH)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** prueba de duplicados bloqueada.

### [BE-14] Fallo entre pasos transaccionales
- **Estado:** Bloqueada (sin DB desechable autorizada). Estático: los servicios hacen `commit` único por operación principal; solo `PagoService.delete` hace `delete` + recálculo + `commit`; `CompraService.delete` borra detalles y compra antes del `commit`. No se observó `commit` intermedio en los flujos revisados.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Backend incluido (excluido RRHH)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

### [BE-15] Transiciones de estado
- **Estado:** Parcial (estático)
- **Resultado observado:**
  - Compras: `PENDIENTE → {COMPLETADA, ANULADA}`, COMPLETADA/ANULADA terminales (`compra_service.py:19-23`); `delete` solo rechaza COMPLETADA (permite borrar ANULADA y PENDIENTE); `create` inicia PENDIENTE.
  - Ventas: estado en DTO `{PENDIENTE, COMPLETADA, ANULADA}`; actualización no revisada a fondo.
  - Factura: `ACTIVA`/`ANULADA`; `FacturaService.create` crea ACTIVA; `aprobar` rechaza ANULADA y solo acepta tipo PREFACTURA; `delete` marca ANULADA; `FacturaService.update` **no valida estado**.
  - Pago: sin estado; `PagoService.create` no rechaza facturas ANULADAS.
- **Conclusión:** transiciones incompletas y no aplicadas de forma uniforme; ausencia de validación de estado en actualización de factura y creación de pagos.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Backend incluido (excluido RRHH)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** pruebas de transiciones prohibidas bloqueadas.

### [BE-16] Pruebas de regresión existentes
- **Estado:** Parcial
- **Método:** inventario y ejecución aislada (TST-04) de tests puros.
- **Resultado observado:** 68 archivos de tests en backend (18 con nombre `rrhh*` no ejecutados; otros mixtos como `test_dto_rounding.py` importan DTO RRHH y no se ejecutaron). En copia temporal sin conftest pasaron 31 tests puros de decimales/DJ08. El resto de tests requiere `DATABASE_URL` real y/o `client`/`db_session`; no se ejecutó.
- **Riesgo:** alto (cobertura de regresión real no verificada).
- **Alcance inspeccionado:** Backend incluido (excluido RRHH)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Pendiente/bloqueo:** entorno aislado autorizado y separación del conftest.

### Inventario de API (resumen por router incluido)

Se inspeccionaron 400 endpoints en 39 archivos de routers de `backend/src/routes` excluyendo archivos `rrhh*` (más 1 endpoint informativo `/` en `api.py`, no incluido en el total de 400). El detalle máquina-generado de método, ruta, handler y auth estática está en el Anexo B. **Cobertura de columnas exigidas por la guía:** método+path+handler+auth estática están completos en el Anexo B; DTO/servicio/modelo/tablas/efectos se detallan para las rutas críticas en la tabla siguiente y se describen por patrón para el resto; **no se enumeraron rutas RRHH**.

| Módulo / router | Endpoints | Auth estática | DTO principal | Servicio/repo/modelo | Tablas principales | Efecto/observación | Resultado |
|---|---:|---|---|---|---|---|---|
| `pagos.py` | 3 | 0/3 | `PagoCreate/PagoRead` | `PagoService`/`pago_repo`/`Pago`, `Factura` | `pago`, `factura` | Alta/borrado sin auth; sin moneda/estado; borrado físico | Fallida (H-001,H-004) |
| `ventas_operaciones.py` | 31 | 13/31 (los POST de contrato, factura, venta-efectivo y oferta-tienda no usan `verify_auth`; el resto de escrituras sí) | DTOs de contratos, facturas, ofertas, venta efectivo | `ContratoService`, `FacturaService`, `VentaEfectivoService`, `OfertaTiendaService` | `contrato`, `suplemento`, `factura`, `item_factura`, `pago`, `movimiento`, `saldos` | Varias rutas de lectura y `crear_contrato` sin auth; numeración sin bloqueo | Fallida/Parcial |
| `movimientos.py` | 13 | 0/13 | `MovimientoCreate/Read` | `MovimientoService`, existencias, saldos | `movimiento`, `productos`, `item_anexo`, `saldos` | Confirmación/cancelación sin auth; transacción cuidada en saldos | Fallida (auth) |
| `productos.py` | 11 | 0/11 | `ProductosCreate/Read` | `producto_service`/repo | `productos` | CRUD económico sin auth | Fallida (auth) |
| `compras.py` | 5 | 3/5 (POST/PUT/DELETE `verify_auth`; GET sin auth) | `CompraCreate/Update/Read` | `CompraService`/`compras_repo` | `compras`, `detalle_compras` | No genera movimiento/stock ni pago; transiciones básicas | Parcial/Fallida |
| `existencias.py` | 7 | 0/7 | DTOs existencias | `ExistenciaService` | `productos`, movimientos | Consultas/ajustes de stock sin auth | Fallida (auth) |
| `anexos.py` | 5 | 2/5 | DTOs anexos | `anexo_service` | `anexo`, `item_anexo` | Dos POST/DELETE con auth; resto sin auth | Fallida (auth) |
| `convenios.py` | 7 | 2/7 | DTOs convenios | `proveedor_convenio_service` | `convenio`, `anexo` | Ídem | Fallida (auth) |
| `servicios.py` | 69 | 9/69 | DTOs de servicios/proyectos | `servicio_service` | `proyectos_servicio`, `etapas`, `facturas_servicio`, `pagos_factura_servicio`, `certificaciones` | Mayoría sin auth; módulo grande | Fallida (auth) |
| `configuracion.py` | 39 | 0/39 | DTOs configuración | varios | catálogos/config | Sin auth | Fallida (auth) |
| `dependencias.py` | 19 | 0/19 | DTOs dependencias | `tipo_dependencia_service` | `dependencia` | Sin auth | Fallida (auth) |
| `administracion.py` | 18 | 2/18 | `dto/administracion` | `usuario_service` etc. | usuarios/grupos/funcionalidades | Gestión de usuarios sin auth salvo dos endpoints | Fallida (auth) |
| `dj08.py` | 16 | 0/16 | `dj08_dto` | `dj08_service` | `dj08_*` | Modelo fiscal; sin auth en ningún endpoint | Fallida (auth) |
| `mensajeria.py` | 13 | 0/13 | `mensajeria_dto` | `mensajeria_service`, `outbox` | `conversaciones`, `mensajes`, `outbox` | Mensajería sin auth (no económica) | Fallida (auth) |
| `cuentas.py` | 6 | 0/6 | `cuentas_dto` | `cuenta_service` | `cuenta` | Catálogo de cuentas bancarias sin auth | Fallida (auth) |
| `clientes*.py` (4 routers) | 21 | 0/21 | `clientes_dto` | `cliente_service` | `clientes`, `cliente_natural/juridica/tcp` | Maestro de terceros sin auth | Fallida (auth) |
| `reportes_router.py` | 23 | 23/23 | DTOs reportes/PDF | `reportes_service`, `pdf_generator` | múltiples tablas | Lectura y previsualización con `verify_auth` en todos los handlers según AST | Aprobado (estático) |
| `proyecto_router.py` | 2 | 2/2 | DTOs proyecto | `reportes_service` | proyectos | Con auth | Aprobado (estático) |
| `backups.py` | 6 | 2/6 | DTOs backup | `backup_service` | FS + PostgreSQL | `require_funcionalidad("backups")` en creación/listado/restauración; polling con `verify_auth_token_only`; resto sin auth | Parcial |
| `auth.py` | 7 | 1/7 con helper (+ logout valida header manualmente) | `auth_dto` | `auth_service` | `usuarios`, `sesion` | Login/registro sin auth (esperado); `/auth/me` con auth; logout valida header manualmente | Aprobado (esperado) |
| `usuarios_lista.py` | 6 | 6/6 con `_verify_token` | DTOs propios | acceso directo a modelos | `usuarios`, `grupos`, `dependencias` | Auth débil (solo JWT), expone hash y contraseña plana | Fallida (H-002) |
| `fichas_costo.py` / `fichas_tarifas.py` | 13 | 0/13 | DTOs ficha | `ficha_*_service` | `ficha_*` | Sin auth; excluidas de política de 2 decimales | Fallida (auth)/Parcial |
| `logger.py` | 4 | 0/4 | `LogEntryResponse` | acceso directo `LogEntry` | `log` | Sin auth; expone logs | Fallida (auth) |
| `liquidaciones.py`, `productos_en_liquidacion.py` | 20 | 8/20 | DTOs liquidación | `liquidacion_service` | `liquidacion`, `productos_en_liquidacion` | **Excluido por alcance** (flujos ambiguos) | EX |
| `ventas.py`, `categorias.py`, `subcategorias.py`, `monedas.py`, `tipos_*`, `branding.py`, `dashboard.py`, `conexiones.py`, `mensajeria_ws.py` | 42 | 6/42 (ventas 3/5; resto sin auth) | varios | varios | catálogos | Sin auth en su mayoría | Fallida (auth) |

## 9. Bloque 4 — Resultados detallados (DB-01 a DB-10, MIG-01 a MIG-08)

### [DB-01] Versión PostgreSQL
- **Estado:** Aprobada (estática)
- **Método:** `psql --version`, `pg_isready`
- **Resultado observado:** cliente/servidor PostgreSQL **18.2** instalado en Termux (`/data/data/com.termux/files/usr/bin/postgres`, `initdb`, `pg_ctl`, `pg_isready`). `pg_isready` contra socket por defecto `/data/data/com.termux/files/usr/tmp:5432` respondió `no response`. No se inició ningún servidor.
- **Evidencia:** salida de comandos de esta sesión.
- **Conclusión:** hay binarios locales para crear una DB temporal, pero no se autorizó su uso.
- **Riesgo:** bajo.
- **Alcance inspeccionado:** Modelo de datos y PostgreSQL (sin conexión dinámica)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [DB-02] Conexión de solo lectura
- **Estado:** Bloqueada
- **Método:** no ejecutado
- **Resultado observado:** sin autorización de DB temporal/desechable y sin destino de solo lectura autorizado; no se leyeron credenciales de `.env`. No se conectó a ninguna base.
- **Conclusión:** todo el bloqueo dinámico de DB deriva de esta falta de autorización.
- **Riesgo:** alto (no se confirma estado real del esquema ni integridad de datos).
- **Alcance inspeccionado:** Modelo de datos y PostgreSQL (sin conexión dinámica)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Pendiente/bloqueo:** autorización expresa de PostgreSQL temporal (`initdb` en directorio temporal) o credencial de solo lectura a copia.

### [DB-03] Inventario de objetos de BD
- **Estado:** Bloqueada (dinámica). Estático: modelos SQLModel en `backend/src/models` (excluidos `rrhh_*`) definen tablas incluidos: `anexo`, `anexo_producto`, `categoria`, `cliente`, `cliente_juridica`, `cliente_natural`, `cliente_tcp`, `compra`, `contrato`, `convenio`, `cuenta`, `cuenta_dependencia`, `datos_generales_dependencia`, `dependencia`, `detalle_compra`, `detalle_venta`, `dj08`, `especialidades_artisticas`, `ficha_costo`, `ficha_tarifa`, `funcionalidades`, `item_anexo`, `item_factura`, `item_venta_efectivo`, `liquidacion`, `log`, `mensajeria`, `mensajeria_outbox`, `moneda`, `movimiento`, `oferta_tienda`, `pago`, `precio_item_anexo`, `producto`, `productos_en_liquidacion`, `saldo`, `servicio`, `sesion`, `tipo_cliente`, `tipo_convenio`, `tipo_cuenta`, `tipo_entidad`, `tipo_proveedor`, `transaccion`, `usuarios`, `venta`, etc. No se inventarían vistas/secuencias vivas.
- **Conclusión:** catálogo inferido de modelos y 159 migraciones; falta confirmación en base real.
- **Riesgo:** medio.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Modelo de datos y PostgreSQL (sin conexión dinámica)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

### [DB-04] PK, FK, UNIQUE, CHECK y ON DELETE/UPDATE
- **Estado:** Parcial (estático). Hallazgos relevantes:
  - `Pago.id_factura` FK a `factura.id_factura` con `ondelete="CASCADE"`; `id_moneda` FK nullable sin cascada.
  - `Factura.codigo_factura` `unique=True`.
  - `Ventas.id_cliente` y `Compra.id_cliente` FK a `clientes.id_cliente` con `ondelete="CASCADE"`.
  - `Movimiento` tiene FK a producto/dependencia/tipo/moneda/factura/venta/compra/anexo (ver `movimiento.py`), algunas nullable.
  - `Cuenta.id_tipo_cuenta` FK con `ondelete="RESTRICT"` en el modelo.
  - `Saldos` índice por producto/dependencia/fecha; sin FK explícita a producto/dependencia en el modelo (solo campos enteros con índice) — **identificado en `models/saldo.py`**: `id_producto: int = Field(foreign_key="productos.id_producto")` y `id_dependencia` en el bloque leído tienen `foreign_key` en `Field(foreign_key=...)` (verificado en líneas 30-31 del modelo: sin `ondelete`, default NO ACTION).
  - No se encontraron `CHECK` constraints declaradas en modelos revisados (SQLModel no las expone por defecto); no confirmable en DB sin conexión.
- **Conclusión:** relaciones declaradas en modelos; cascadas peligrosas en pagos y terceros; ausencia de CHECKs de dominio (montos positivos, moneda coherente) que refuercen validaciones de aplicación.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Modelo de datos y PostgreSQL (sin conexión dinámica)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** introspección de constraints reales en DB temporal.

### [DB-05] Índices
- **Estado:** Parcial (estático). Índices declarados: `saldos(id_producto,id_dependencia,fecha)`, `ventas(id_cliente, estado, fecha)`, `compras(id_cliente, estado, fecha)`, `factura(codigo_factura, id_contrato)`, `contrato(cliente, estado, moneda, tipo)`, `mensajeria_outbox(publicado_en, creado_en, id)`, `conversaciones(canal, ultimo_mensaje_en)`, `mensajes(id_conversacion, creado_en)`, etc. No se pudo analizar uso real con `EXPLAIN` ni detectar índices ausentes en consultas críticas (p. ej. búsquedas por `id_factura` en pagos no tienen índice explícito; FK no implica índice en PostgreSQL).
- **Conclusión:** hay índices razonables en documentos y catálogos; posible ausencia de índice en `pago.id_factura` (consultado por `PagoService.get_by_factura`). No verificado en DB.
- **Riesgo:** medio.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Modelo de datos y PostgreSQL (sin conexión dinámica)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [DB-06] Nullability/defaults de columnas vs modelos/DTO
- **Estado:** Parcial (estático). Ejemplos:
  - `Pago`: DDL `monto Numeric(15,2) NOT NULL`; modelo `monto: Decimal = Field(default=Decimal("0.00"))` sin `decimal_places/max_digits`; DTO `monto: Decimal = Decimal("0.00")` en `PagoBase` (usado también en `PagoRead`), permite crear sin monto (default 0 → dominio rechaza `<=0`).
  - `Pago.id_moneda` nullable en modelo/DDL; `Factura` no tiene `id_moneda`; la moneda vive en `Contrato.id_moneda` y en `ItemFactura.id_moneda`.
  - `Compra.total` default 0; `Contrato.monto` default 0.00; `Factura.estado` default `"ACTIVA"`, `tipo` default `"FACTURA"`.
  - `VentaEfectivo.slip`, `cajero` obligatorios; `codigo` opcional.
- **Conclusión:** desalineaciones menores; la más relevante es la falta de precisión/escala en modelos vs DDL de migración.
- **Riesgo:** medio.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Modelo de datos y PostgreSQL (sin conexión dinámica)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [DB-07] Tipos numéricos y precisión
- **Estado:** Parcial (estático)

| Campo | Tipo DB (migración/modelo) | Tipo Python/DTO | Precisión/escala | Discrepancia |
|---|---|---|---|---|
| `pago.monto` | `Numeric(15,2)` en migración; `Decimal` sin precisión en modelo | `Decimal` | 2 dp en DB migrada; indefinida con `create_all` | Alta: divergencia según ruta de creación |
| `factura.monto`, `pago_actual` | `Decimal` modelo (sin `decimal_places`) | `Decimal` | sin restricción en modelo; DTOs redondean a 2 en ventas | Media |
| `contrato.monto`, `suplemento.monto` | `Decimal` modelo | `Decimal` | 2 dp asumido por regla | Media |
| `detalle_venta.cantidad/precio_unitario/subtotal` | `Numeric(15,2)`/modelo `Decimal(decimal_places=2,max_digits=15)` | `Decimal` | 2 dp | Correcto vía DTO |
| `compra.total` | `Decimal(default=0)` modelo | `Decimal` | sin restricción explícita | Media |
| `saldos.saldo` | `Decimal(decimal_places=2,max_digits=15)` | `Decimal` | 2 dp | Correcto |
| `productos_en_liquidacion.precio/cantidad` | `Decimal` | `Decimal` | 2 dp en DTOs propios (módulo excluido) | Excluido |
| `ficha_*` importes | `Decimal` con `_AMT` | `Decimal` | Excluido de la política de 2 dp por diseño | Conforme a exclusión |
| Contadores/IDs | Integer | int | enteros | Correcto |
- **Conclusión:** la política uniforme de dos decimales depende de validadores DTO y de migraciones, no de restricciones de columna en todos los casos; la ruta `create_all` de Alembic en base vacía produce tipos sin precisión.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Modelo de datos y PostgreSQL (sin conexión dinámica)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** verificación con `information_schema` en DB temporal.

### [DB-08] Timestamps, actor y auditoría
- **Estado:** Parcial (estático). `Ventas`/`Compra` tienen `fecha`, `fecha_registro`, `fecha_actualizacion`; `Factura` tiene `fecha` pero no `creada_en`/`actualizada_en`/`creada_por`; `Pago` solo `fecha`; `Contrato` `fecha` y `vigencia`; `LogEntry` guarda usuario/ip/endpoint pero su middleware `LoggingMiddleware` está comentado en `main.py` (`# app.add_middleware(LoggingMiddleware)` línea 154) y solo se usa desde RRHH y `utils/logger.py`. No hay campos `id_usuario`/`motivo` en pagos, facturas, movimientos ni anulaciones.
- **Conclusión:** trazabilidad temporal parcial; no hay auditoría funcional de quién/cuándo/por qué modificó o anuló un documento económico.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Modelo de datos y PostgreSQL (sin conexión dinámica)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** diseño de auditoría fuera de alcance de esta fase (solo diagnóstico).

### [DB-09] Cascadas y borrados físicos
- **Estado:** Parcial (estático). Cascadas `ondelete="CASCADE"` detectadas en: `pago.id_factura → factura`; `ventas.id_cliente → clientes`; `compras.id_cliente → clientes`; detalles → venta/compra (ver modelos); `conversacion_participantes/mensajes → conversaciones` (`CASCADE`); `mensajes.id_remitente` `SET NULL`. Borrados físicos en servicios: `PagoService.delete` (`db.delete(pago)`), `FacturaService.update` borra ítems (`db.delete(old_item)`), `CompraService.delete` borra detalles y compra (solo rechaza COMPLETADA, permite PENDIENTE/ANULADA), `FacturaService.delete` es lógico (`estado=ANULADA`) y desvincula productos_en_liquidacion y movimientos (los pasa a `cancelado`, no los borra).
- **Conclusión:** el borrado lógico de facturas está bien orientado, pero pagos se borran físicamente y compras ANULADAS/PENDIENTES se borran físicamente; el `ON DELETE CASCADE` de pago→factura borraría pagos si alguna vez se borrara físicamente una factura.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Modelo de datos y PostgreSQL (sin conexión dinámica)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** prueba de borrado en DB temporal.

### [DB-10] Consultas de detección de huérfanos
- **Estado:** Bloqueada (diseñada, no ejecutada). Consultas de solo lectura propuestas para cuando exista copia/DB autorizada (sin datos personales):
  - `SELECT COUNT(*) FROM pago p LEFT JOIN factura f ON f.id_factura=p.id_factura WHERE f.id_factura IS NULL;`
  - `SELECT COUNT(*) FROM detalle_venta d LEFT JOIN ventas v ON v.id_venta=d.id_venta WHERE v.id_venta IS NULL;`
  - `SELECT COUNT(*) FROM detalle_compra d LEFT JOIN compras c ON c.id_compra=d.id_compra WHERE c.id_compra IS NULL;`
  - `SELECT f.id_factura, f.monto, f.pago_actual, COALESCE(SUM(p.monto),0) FROM factura f LEFT JOIN pago p ON p.id_factura=f.id_factura WHERE f.estado <> 'ANULADA' GROUP BY f.id_factura HAVING f.pago_actual <> COALESCE(SUM(p.monto),0);`
  - `SELECT COUNT(*) FROM movimiento m LEFT JOIN productos p ON p.id_producto=m.id_producto WHERE p.id_producto IS NULL;`
  - `SELECT COUNT(*) FROM saldos s LEFT JOIN productos p ON p.id_producto=s.id_producto LEFT JOIN dependencia d ON d.id_dependencia=s.id_dependencia WHERE p.id_producto IS NULL OR d.id_dependencia IS NULL;`
  - Reconstrucción de saldo: `SELECT id_producto, id_dependencia, SUM(cantidad * t.factor) FROM movimiento m JOIN tipo_movimiento t ON t.id_tipo_movimiento=m.id_tipo_movimiento WHERE m.estado='confirmado' GROUP BY 1,2` comparado con la última fila de `saldos`.
- **Evidencia:** diseño propio a partir de los modelos revisados.
- **Conclusión:** no se conoce la existencia real de huérfanos ni diferencias de saldo.
- **Riesgo:** alto.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Modelo de datos y PostgreSQL (sin conexión dinámica)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Pendiente/bloqueo:** DB temporal/copia autorizada.

### [MIG-01] `alembic heads`
- **Estado:** Aprobada
- **Método:** `backend/.venv/bin/alembic heads` (solo lee el directorio de scripts; no ejecuta `env.py` ni conecta a DB)
- **Resultado esperado:** identificar número de cabezas y si la cadena es aislable de RRHH.
- **Resultado observado:** una sola cabeza: `rrhh_cap_sin_sesiones_f2 (head)`. 159 archivos en `versions`. La única cabeza tiene nombre de revisión de RRHH; no se leyó su contenido.
- **Evidencia:** salida de esta sesión; contraste con `tests/test_migration_heads.py` que espera `rrhh_turnos_nocturnos` (desactualizado, ver H-009).
- **Conclusión:** el grafo es de cabeza única, pero la cabeza y parte de la cadena dependen de revisiones de RRHH; no es posible ejecutar la cadena completa bajo la exclusión de RRHH sin estrategia aprobada.
- **Riesgo:** alto (dependencia técnica de alcance).
- **Alcance inspeccionado:** Migraciones Alembic
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Pendiente/bloqueo:** definir estrategia de migración aislada (p. ej. rama base sin RRHH) — decisión del usuario.

### [MIG-02] Historial y dependencias de migraciones
- **Estado:** Parcial (estático, sin leer contenido funcional de revisiones RRHH). Existencia de revisiones con nombres RRHH en `versions` (p. ej. `add_rrhh_tables.py` y otras con prefijo `rrhh`), así como `backfill_*`, `auto_generar_codigos_entidades.py`, `merge_*`. Se revisaron solo metadatos (nombres) y migraciones no-RRHH en lo referente a operaciones destructivas (MIG-08).
- **Conclusión:** no se determinó qué revisiones RRHH son imprescindibles para las tablas incluidas sin analizarlas; por regla crítica no se ejecutó la cadena.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Migraciones Alembic
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** MIG-03 a MIG-07.

### [MIG-03] `alembic current`
- **Estado:** Bloqueada. No se conectó a base alguna. No usar `DATABASE_URL` real sin autorización.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Migraciones Alembic
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

### [MIG-04] Inicializar base vacía
- **Estado:** Bloqueada (sin DB temporal autorizada) y con hallazgo estático H-006: `backend/alembic/env.py` en `do_run_migrations` detecta `_is_fresh_db(connection)` (sin `alembic_version` o vacía) y llama a `create_all_and_seed(connection)`: `target_metadata.create_all(connection)`, `_seed_generic_data(connection)` (semillas de monedas, provincias, grupos, funcionalidades, tipos, etc.) y `_stamp_to_head(connection)` (inserta las cabezas sin ejecutar migraciones). En bases existentes sí ejecuta `context.run_migrations()`, con comprobación previa de tablas legacy de mensajería (`conversation`, `conversation_participant`, `message`) que aborta si existen.
- **Conclusión:** una base nueva creada por `alembic upgrade heads` **no** pasa por la cadena de migraciones; se crea desde modelos y se marca como cabeza. Esto invalida la reproducibilidad “migración pura” y explica posibles divergencias de tipos.
- **Riesgo:** alto.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Migraciones Alembic
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Pendiente/bloqueo:** autorización de DB temporal y decisión sobre estrategia de migración.

### [MIG-05] Ruta histórica
- **Estado:** Bloqueada por doble causa: falta de autorización de DB temporal y dependencia de cadena con RRHH (regla crítica de la guía: no ejecutar cadena completa si requiere migraciones RRHH).
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Migraciones Alembic
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** estrategia aprobada de aislamiento.

### [MIG-06] Comparación de esquemas nueva vs histórica
- **Estado:** Bloqueada dinámicamente. Evidencia estática de divergencia probable: `create_all` nunca conoce las precisiones declaradas explícitamente en migraciones; p. ej. `Pago.monto` en modelo no declara `decimal_places`/`max_digits`, mientras `add_pago_table.py` define `sa.Numeric(precision=15, scale=2)`. Tampoco ejecuta upgrades de columnas añadidas por migraciones posteriores que no estén reflejadas de forma idéntica en modelos. No confirmado en DB.
- **Riesgo:** alto.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Migraciones Alembic
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Pendiente/bloqueo:** DB temporal.

### [MIG-07] Repetibilidad de inicialización
- **Estado:** Bloqueada (sin DB desechable). Estático: `create_all_and_seed` usa `_insert_if_not_exists` con comprobaciones; la repetición sobre base ya marcada como no vacía entraría por la ruta normal de migraciones (y fallaría previsiblemente si las tablas se crearon por `create_all` sin historia). No verificado.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Migraciones Alembic
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

### [MIG-08] Operaciones destructivas en migraciones
- **Estado:** Parcial (estático). Búsqueda en `backend/alembic/versions/*.py` excluyendo archivos con `rrhh` en el nombre: 276 coincidencias de patrones destructivos (`op.drop_table`, `op.drop_column`, `DELETE FROM`, `TRUNCATE`, `batch_alter_table`, `op.execute`). Ejemplos de migraciones no-RRHH que contienen drop/delete: `add_pago_table.py` (downgrade `drop_table`), `add_compras_tables.py`, `add_contratos_tables`, `add_saldos_table.py`, `add_mensajeria_tables.py`, `add_estado_anulada_factura.py`, `add_log_table.py`, `auto_generar_codigos_entidades.py`, `backfill_codigos_conv_item.py`, `backfill_valores_monto.py`, `sync_db_to_models.py`, entre otras. No se inspeccionó cada una en detalle línea a línea; se recomienda revisión dirigida antes de ejecutar migraciones en bases productivas.
- **Conclusión:** existen migraciones con backfills y drops; los downgrades suelen eliminar datos. Riesgo de pérdida si se ejecutan downgrades o cambios de tipo en producción.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Migraciones Alembic
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** listado detallado por revisión y análisis de pérdida potencial (tarea separada, solo estático).

---

## 10. Bloque 5 — Resultados detallados (SEC-01 a SEC-12)

### [SEC-01] Inventario de rutas privadas y controles de acceso
- **Estado:** Fallida
- **Método:** análisis AST de 400 handlers en 39 archivos de `backend/src/routes/*.py` (excluidos `rrhh*` y el endpoint informativo de `api.py`) + lectura de `utils/dependencies.py`, `utils/auth.py`, `services/auth_service.py`.
- **Alcance:** todos los routers incluidos.
- **Resultado esperado:** rutas privadas rechazan acceso anónimo salvo excepciones justificadas (login/registro/health/branding).
- **Resultado observado:** de 400 endpoints, 75 tienen alguna referencia de autenticación en el cuerpo de la función y **325 no**. Las excepciones legítimas esperadas son login/registro, `/auth/logout` (que valida header manualmente) y `branding`; el resto son operaciones económicas, de configuración o administración sin control (el `GET /` de `api.py` es informativo). Rutas críticas sin auth: `/pagos` (3/3), `/movimientos` (13/13), `/productos` (11/11), `/existencias` (7/7), `/configuracion` (39/39), `/dependencias` (19/19), `/cuentas` (6/6), `/clientes*` (21/21), `/administracion` (16/18), `/dj08` (16/16), `POST /contratos` (opcional header, sin `verify_auth`), `POST /facturas`, `POST /ventas-efectivo`, `POST /ofertas-tienda`, `GET` de facturas/contratos/ventas/compras sin auth.
- **Evidencia:** anexo B y sección 8 (resumen por router); `backend/src/routes/pagos.py:12-39`; `backend/src/routes/ventas_operaciones.py:49-66`.
- **Conclusión:** el sistema no aplica autenticación de forma generalizada; el control de acceso depende de que el frontend no llame a esos endpoints, lo que no es medida de seguridad.
- **Riesgo:** crítico.
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Pendiente/bloqueo:** SEC-02/04/07 dinámicos bloqueados; corrección de auth fuera de alcance de este diagnóstico.

### [SEC-02] Token inválido
- **Estado:** Bloqueada (dinámica). Estático: `verify_auth`/`require_auth` comprueban prefijo `Bearer`, decodifican y validan sesión; `_verify_token` en `usuarios_lista.py` solo decodifica JWT con `SECRET_KEY` y no comprueba que la sesión siga viva (logout no invalida el token en ese endpoint).
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Rutas, autenticación y controles de seguridad
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

### [SEC-03] Token expirado
- **Estado:** Parcial (estático). `jose.jwt.decode` valida `exp`; `create_access_token` fija `exp` (minutos configurables en `auth_service.py:60-70`). `get_current_user` además verifica `sesion.fecha_expiracion` (`auth_service.py:348`). No se probó dinámicamente.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Rutas, autenticación y controles de seguridad
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [SEC-04] Usuario autenticado sin permiso
- **Estado:** Bloqueada (dinámica). Estático: no existe un RBAC generalizado en endpoints; `require_funcionalidad` solo se usa en backups (y quizá algún otro; búsqueda: 1 fábrica). No se puede afirmar denegación 403 consistente porque la mayoría de endpoints no comprueba funcionalidad.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Rutas, autenticación y controles de seguridad
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

### [SEC-05] Permisos por rol y escalamiento
- **Estado:** Fallida (estático)
- **Resultado observado:** funciones de permisos: `get_funcionalidades_by_token` existe, pero la única comprobación efectiva encontrada es `require_funcionalidad("backups")` en `routes/backups.py:36`. `usuarios_lista.py` permite listar/crear/actualizar/eliminar usuarios a cualquier JWT válido sin comprobar grupo/funcionalidad; además devuelve `contrasenia` (hash bcrypt) y `contrasenia_plana` (contraseña en claro) en `listar_usuarios`, `crear_usuario` y `actualizar_usuario` (`usuarios_lista.py:134-135,240-241,314-315`). Cualquier usuario autenticado puede leer credenciales de otros (incluido admin) y escalar privilegios.
- **Evidencia:** `backend/src/routes/usuarios_lista.py:23-34,96-140,187-245,249-319`; `backend/src/models/usuarios.py:39-40`; migración `c1e6f9a2348c_add_contrasenia_plana_to_usuarios.py`.
- **Conclusión:** escalamiento trivial desde cualquier cuenta (incluso si se corrigiera el resto de endpoints sin auth).
- **Riesgo:** crítico.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Rutas, autenticación y controles de seguridad
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** corrección fuera de alcance; revisar también el HTML embebido en `main.py` que muestra contraseñas en claro (`password-cell`).

### [SEC-06] Multi-tenancy / aislamiento entre entidades
- **Estado:** Parcial (estático)
- **Resultado observado:** el diseño selecciona base de datos por request/tenant (`get_session` usa `_current_db`; `get_auth_session` usa `AUTH_DATABASE` o nombre del token/servidor). `_sessionmaker_for_current_db` usa `_current_db`. No hay `tenant_id` en tablas (cada tenant es una BD). Riesgo: si `_current_db` no se resetea correctamente entre requests o en conexiones reutilizadas, podría mezclarse; no se probó con dos tenants sintéticos.
- **Evidencia:** `backend/src/database/connection.py:14-105`, `backend/src/utils/dependencies.py:20-80`.
- **Conclusión:** aislamiento por base de datos es el mecanismo y parece consistente por contexto; no hay evidencia dinámica.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Rutas, autenticación y controles de seguridad
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** prueba con dos entidades sintéticas en DB temporal.

### [SEC-07] IDOR / acceso horizontal
- **Estado:** Bloqueada (dinámica). Estático: la mayoría de rutas de lectura por ID no verifican pertenencia/propietario (no hay filtro por dependencia del usuario en `GET /facturas/{id}`, `/pagos/factura/{factura_id}`, etc.). No se probó con datos sintéticos.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Rutas, autenticación y controles de seguridad
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

### [SEC-08] Permisos para crear/confirmar/anular/reversar/eliminar
- **Estado:** Fallida (estático)
- **Resultado observado:** no existe matriz de permisos por acción; crear/actualizar/eliminar en ventas, pagos, movimientos, productos y facturación se controlan como máximo con presencia de token (`verify_auth`) y en muchos casos sin token. `require_funcionalidad` solo en backups. No hay separación de roles (crear vs confirmar vs anular vs eliminar) en el backend para operaciones económicas.
- **Riesgo:** crítico.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Rutas, autenticación y controles de seguridad
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Se observa incumplimiento/condición desfavorable según el resultado observado; confirmar dinámicamente cuando aplique.
- **Pendiente/bloqueo:** diseño de matriz de permisos y pruebas dinámicas.

### [SEC-09] Escaneo de secretos
- **Estado:** Parcial (estático, sin herramientas dedicadas instaladas más allá de grep/Python).
- **Método:** `git ls-files` buscando `.env`, `secret`, `.pem`, `.key`, credenciales; escaneo regex de literales `password/secret/token/api_key` y URLs con credenciales en `backend/src`, `main.py`, `scripts`, `deploy`, `etl` (sin imprimir valores).
- **Resultado observado:** `.env` está en `.gitignore` y no rastreado; solo `.env.example` versionados. Siete coincidencias de URL con credenciales son interpolaciones de variables de entorno (`database_service.py`, `backup_service.py`, `stamp_all_databases.py`), no literales. Una coincidencia en `scripts/maintenance.py:95` resultó ser un f-string para nombre de archivo de credencial privada, no un secreto. El script de mantenimiento genera contraseña aleatoria y la escribe en archivo privado en `.dev/STATE`, no en el repo (se verificó la lógica; no se leyó `.dev`). `deploy/README.md` instruye generar `SECRET_KEY` con `openssl rand`. No se encontraron claves privadas ni tokens versionados.
- **Riesgo:** medio (por la línea de contraseña plana en BD, no por secretos del repo).
- **Alcance inspeccionado:** Rutas, autenticación y controles de seguridad
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Pendiente/bloqueo:** escáner dedicado (gitleaks/trufflehog) no instalado; no se instaló.

### [SEC-10] CORS, cookies, cabeceras y despliegue
- **Estado:** Parcial (estático)
- **Resultado observado:** `CORSMiddleware` con lista explícita de orígenes (`CORS_ORIGINS` o cuatro orígenes locales), `allow_credentials=True`, métodos GET/POST/PUT/DELETE/OPTIONS/PATCH, `allow_headers=["*"]`, expone `X-Total-Count`. No se usan cookies (token Bearer en header Authorization). Nginx añade `X-Content-Type-Options nosniff`, `Referrer-Policy`, HSTS, TLSv1.2/1.3, oculta versión, `client_max_body_size 50m`; HTTPS con CA local. Riesgo: `allow_credentials=True` con `allow_headers=["*"]` sin `allow_origin_regex` restrictivo si `CORS_ORIGINS` se deja vacío en producción (defaults locales, no wildcard) — aceptable; no hay CSP en Nginx (revisar). El frontend guarda el token en `localStorage`/estado (revisar `frontend/src/features/auth`; no inspeccionado a fondo).
- **Conclusión:** configuración de navegador razonable; falta CSP y revisión de almacenamiento de token.
- **Riesgo:** medio.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Rutas, autenticación y controles de seguridad
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** pruebas contra servicios reales no autorizadas.

### [SEC-11] Exposición de datos sensibles en respuestas/logs
- **Estado:** Fallida (estático)
- **Resultado observado:** `/api/v1/usuarios-lista` devuelve hashes y contraseñas en claro (H-002). La página HTML embebida en `main.py` muestra la contraseña plana en una celda copiable. Rutas como `pagos.py` devuelven `str(e)` de excepciones internas (posible fuga de detalles de SQL/entorno). `GET /logs` y `/logs/stream` sin auth exponen logs de aplicación/requests con `usuario_nombre`, IP y endpoints. El modelo `Usuario` almacena `contrasenia_plana`.
- **Riesgo:** crítico.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Rutas, autenticación y controles de seguridad
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Se observa incumplimiento/condición desfavorable según el resultado observado; confirmar dinámicamente cuando aplique.
- **Pendiente/bloqueo:** pruebas con respuestas reales sintéticas bloqueadas.

### [SEC-12] Auditoría de operaciones económicas
- **Estado:** Fallida (estático)
- **Resultado observado:** no existen campos de actor (`id_usuario`), fecha de acción ni motivo en `pago`, `factura`, `movimiento`, `compra`, `venta_efectivo`. `LogEntry` existe pero `LoggingMiddleware` está comentado en `main.py:154`; `LogEntry` solo se usa desde `utils/logger.py` y servicios RRHH (excluido). No hay registro de quién anula una factura o elimina un pago. `PagoService.delete` no deja rastro del pago eliminado.
- **Evidencia:** `backend/main.py:153-154`; `backend/src/models/pago.py`, `contrato.py`; `backend/src/services/pago_service.py:63-80`.
- **Conclusión:** la auditoría de operaciones económicas es insuficiente para trazabilidad contable y recuperación forense.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Rutas, autenticación y controles de seguridad
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** diseño de auditoría fuera de alcance de esta fase.

## 11. Bloque 6 — Resultados detallados (TST-01 a TST-10, CI-01 a CI-11)

### [TST-01] Inventario de pruebas
- **Estado:** Aprobada (estático)
- **Resultado observado:** backend `backend/tests`: 68 archivos `test_*.py` (18 con `rrhh` en el nombre, excluidos; archivos mixtos con imports RRHH: `test_dto_rounding.py` principalmente). Frontend: 35 archivos `*.test.ts(x)` en `src` (2 en `features/rrhh`, excluidos; `app/rutas/cargadores.test.ts` y `config/rutas.catalogo.test.ts` también referencian RRHH y se excluyeron de la corrida). Mobile: 10 archivos de test Kotlin en `mobile/app/src/test/kotlin/...` (auth, reports, settings, ApiClientRedact). ETL: carpeta `etl/tests` (no ejecutada, flujos de migración no verificados/excluidos en su parte de liquidaciones).
- **Riesgo:** informativo.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Pruebas automatizadas incluidas
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Conforme a lo verificado en el alcance estático/documental de esta prueba.
- **Pendiente/bloqueo:** no se ejecutó ninguna suite global.

### [TST-02] Configuración pytest, conftest, fixtures y hooks
- **Estado:** Aprobada (lectura)
- **Resultado observado:** `backend/pyproject.toml` fija `testpaths=["tests"]`, `asyncio_mode="auto"`. `backend/tests/conftest.py` define:
  - `db_session`: crea engine async contra `DATABASE_URL` **real**.
  - `client`: `TestClient(app)` sobrescribe `get_session`/`get_auth_session` con engine hacia `DATABASE_URL` **real**; importa `main` (carga RRHH).
  - `auth_headers`: hace login real con usuario `admin`/contraseña conocida contra la BD real y reutiliza tokens; ejecuta `DELETE /api/v1/etapas/999999999` como sonda.
  - `pytest_sessionfinish`: conector `psycopg2` a `DATABASE_URL` y ejecuta `UPDATE`/`DELETE` sobre tablas `empleados`, `evaluaciones`, `pago_x_resultado`, `periodo_evaluaciones`, `objetivos`, `deducciones`, `bonificaciones`, `asistencia`, `solicitudes` (RRHH). Se ejecuta al finalizar **cualquier** sesión pytest de backend.
- **Conclusión:** la suite del repo no es segura para ejecutarse bajo la guía: toca la BD real y RRHH. Es la causa principal del bloqueo de TST-04/05 y de la imposibilidad de usar `pytest` estándar en el repo.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Pruebas automatizadas incluidas
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** refactor de conftest en tarea separada con autorización.

### [TST-03] Demostración de destino seguro
- **Estado:** Fallida
- **Resultado observado:** no hay salvaguarda que impida que `DATABASE_URL` apunte a una base real; conftest asume la BD real. No se leyó `.env` ni se comprobó si existe un `DATABASE_URL` actual. Cualquier ejecución local de `pytest` en `backend` escribiría en el destino configurado y borraría filas RRHH por patrón.
- **Conclusión:** no se puede demostrar aislamiento; ejecución bloqueada correctamente.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Pruebas automatizadas incluidas
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [TST-04] Pruebas unitarias selectivas (copia aislada)
- **Estado:** Parcial (aprobadas las ejecutadas)
- **Método:** copia temporal de 4 archivos puros (sin conftest) a `/data/data/com.termux/files/usr/tmp/opencode/fase1/safe_tests`, ejecución con `PYTHONDONTWRITEBYTECODE=1`, `SECRET_KEY=dummy-test-only`, `DATABASE_URL=postgresql://u:p@127.0.0.1:1/none`, `AUTH_DATABASE=none`, `PYTHONPATH=backend`, `pytest -q -p no:cacheprovider`.
- **Archivos ejecutados:** `test_decimal.py`, `test_dj08_calculo.py`, `test_dj08_dto.py` (31 tests). (La primera corrida incluyó además `test_numeric_policy.py` con aserciones sobre columnas RRHH; se retiró y no se cuenta.)
- **Resultado observado:** `31 passed, 6 warnings in 6.27s`. Otras 4 advertencias de Pydantic deprecado por `class Config`/`class Settings` y DTOs de auth.
- **Conclusión:** la lógica pura de redondeo decimal y cálculos DJ08 probados funciona. No es evidencia del comportamiento de endpoints ni de persistencia.
- **Riesgo:** bajo para lo ejecutado.
- **Alcance inspeccionado:** Pruebas automatizadas incluidas
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** resto de tests (DB/HTTP) bloqueado por TST-02/03 y falta de DB desechable.

### [TST-05] Pruebas de integración
- **Estado:** Bloqueada. Requieren DB desechable autorizada; la suite usa DB real y hooks RRHH.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Pruebas automatizadas incluidas
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

### [TST-06] Frontend: typecheck, lint, tests y build
- **Estado:** Parcial
- **Método:** `pnpm exec vitest run <31 archivos incluidos>`; `pnpm exec eslint` sobre `src/features/{ventas,compra,inventario,reportes,terceros,proyectos,dj08,administracion,auth,dashboard} src/services src/utils src/shared --ext ts,tsx --max-warnings 0`.
- **Resultado observado:** Vitest: **31 archivos, 138 tests passed** (64.72s). ESLint: exit 0 sin salida. `node_modules` ya estaba instalado; no se modificó el lockfile. No se ejecutó `pnpm typecheck` ni `pnpm build` porque el `tsconfig`/build global analiza también `src/features/rrhh` (fuera de alcance). Los tests excluidos fueron `features/rrhh/application/casos-uso.test.ts`, `features/rrhh/ui/reportesUtils.test.ts`, `app/rutas/cargadores.test.ts` (referencia rutas RRHH) y `config/rutas.catalogo.test.ts` (afirma sobre módulo RRHH).
- **Evidencia:** salida de esta sesión; `frontend/vitest.config.ts`, `frontend/src/test/setup.ts`.
- **Conclusión:** el código frontend incluido probado está sano; lint incluido limpio. typecheck/build no verificados.
- **Riesgo:** medio.
- **Alcance inspeccionado:** Pruebas automatizadas incluidas
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** typecheck/build con configuración que excluya RRHH, o autorización para ejecución global.

### [TST-07] Android
- **Estado:** Bloqueada
- **Resultado observado:** sin `java`, `gradle` ni Android SDK en Termux; no se intentó instalar. `mobile/` contiene 10 archivos de test unitario Kotlin; CI `android-build.yml` y `pre-contabilidad-diagnostico.yml` tienen jobs que ejecutan `./gradlew --no-daemon testDebugUnitTest assembleDebug` en `ubuntu-24.04`. El workflow `android-build.yml` solo se dispara en rama `podman`, por lo que no corre en `dev`/`pre-contabilidad`.
- **Riesgo:** medio.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Pruebas automatizadas incluidas
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Pendiente/bloqueo:** entorno con JDK 17 + SDK Android o ejecución CI autorizada.

### [TST-08] Cobertura
- **Estado:** Bloqueada. `vitest.config.ts` define umbrales por área; no se ejecutó cobertura porque requiere la suite completa (incluye RRHH) o configuración selectiva. `pytest-cov` no configurado en `backend/pyproject.toml`; no se ejecutó.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Pruebas automatizadas incluidas
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

### [TST-09] Repetibilidad
- **Estado:** Parcial. Los 4 archivos puros se ejecutaron en dos corridas (35 y 31 tests) con resultados estables; no hubo pruebas de integración repetibles.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Pruebas automatizadas incluidas
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [TST-10] Triage de fallos
- **Estado:** Parcial. No hubo fallos de tests ejecutados. Hallazgos clasificados:
  - **Defecto de código confirmado:** F821 en `database_service.py:157`; auth ausente en endpoints; H-002/H-004/H-005.
  - **Prueba desactualizada:** `backend/tests/test_migration_heads.py` espera `rrhh_turnos_nocturnos` mientras la cabeza real es `rrhh_cap_sin_sesiones_f2`.
  - **Fixtures/entorno:** conftest global con DB real y hooks RRHH; imposibilidad de ejecutar suite.
  - **Limitación de entorno:** sin Java/Gradle/Docker; sin DB temporal autorizada.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Pruebas automatizadas incluidas
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [CI-01] Inventario de workflows
- **Estado:** Aprobada
- **Resultado observado:** `.github/workflows/`: `alembic-heads.yml`, `frontend-check.yml`, `frontend-build.yml`, `react-build.yml`, `android-build.yml`, `pre-contabilidad-diagnostico.yml` (incluidos); `rrhh-acreditaciones-tests.yml`, `rrhh-capacitacion-e2e.yml`, `rrhh-capacitacion-tests.yml`, `rrhh-competencias-fase3.yml`, `rrhh-empleados-contratos-tests.yml` (RRHH, no inspeccionados en contenido; solo nombres).
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Workflows de CI/CD
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Conforme a lo verificado en el alcance estático/documental de esta prueba.
- **Riesgo:** Bajo en lo verificado; ver limitaciones de la sección.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [CI-02] Validación YAML
- **Estado:** Parcial. Los 6 workflows incluidos se leyeron completos y su estructura YAML es válida a simple vista; no se ejecutó un parser YAML dedicado ni actionlint (no instalados). No se detectaron referencias a acciones inexistentes en lo revisado.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Workflows de CI/CD
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [CI-03] Triggers y ramas
- **Estado:** Fallida
- **Resultado observado:**
  - `alembic-heads.yml`: PR/push a `dev` por paths de backend/alembic + workflow_dispatch; ejecuta `scripts/check_migrations.sh` (no revisado en contenido aquí).
  - `frontend-check.yml`: PR sin filtro de rama (con paths frontend) y push a `dev`/`fix/grupos-modulos-headbar`; ejecuta `pnpm check` (typecheck, lint, check:arch, check:ui, check:palette, test, build, check:size, medir:carga), es decir corre tests RRHH.
  - `frontend-build.yml`: PR/push a `dev`; typecheck+build.
  - `react-build.yml`: push/PR a `dev` y `master` + dispatch; build y artefacto.
  - `android-build.yml`: **solo push/PR a rama `podman`** + dispatch; no corre en `dev` ni `pre-contabilidad` (posible rama obsoleta).
  - `pre-contabilidad-diagnostico.yml`: push a `pre-contabilidad` (paths backend/frontend/mobile/workflows) y PR a `dev`; tres jobs: backend (PostgreSQL 16 servicio, compileall, ruff, alembic heads/history, alembic upgrade heads, pytest completo + JUnit), frontend (typecheck, lint, test, build), android (tests y assembleDebug + APK).
- **Conclusión:** existen ejecuciones no deseadas fuera de alcance (suites completas con tests RRHH) y un workflow Android que no se dispara en las ramas activas. No se disparó ningún workflow.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Workflows de CI/CD
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** revisar `check_migrations.sh` y política de CI.

### [CI-04] Versiones runtime/dependencias
- **Estado:** Fallida (inconsistencia)
- **Resultado observado:** `frontend-check.yml` y `pre-contabilidad-diagnostico.yml` usan pnpm 12.23.0 y Node 24; `frontend-build.yml` y `react-build.yml` usan pnpm 10 y Node 22. `frontend/package.json` declara `packageManager: pnpm@12.23.0` y lockfile `pnpm-lock.yaml` (v9 según README de despliegue). Backend: todos usan Python 3.13 y `uv sync --frozen` con `backend/uv.lock`. Acciones con versiones mezcladas (checkout@v4/v5, setup-node@v4/v5).
- **Conclusión:** riesgo de fallos o builds no reproducibles por mezcla de pnpm/Node entre workflows.
- **Riesgo:** medio.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Workflows de CI/CD
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [CI-05] Servicio PostgreSQL en CI
- **Estado:** Parcial
- **Resultado observado:** servicio `postgres:16` (imagen oficial), usuario/contraseña de servicio efímeros definidos en el workflow (valores de prueba), base `caguayo_test`, port 5432, healthcheck `pg_isready -U postgres -d caguayo_test` (`interval 10s`, `timeout 5s`, `retries 10`). Es una base efímera del job (aislada del entorno local). Variables del job: `DATABASE_URL=postgresql+asyncpg://<usuario>:<password>@localhost:5432/caguayo_test`, `AUTH_DATABASE=caguayo_test`, `SECRET_KEY=<valor-sintetico-ci>`, `ENVIRONMENT=test`, `KAFKA_ENABLED=false`.
- **Conclusión:** el servicio CI es desechable y aislado; sin embargo el job ejecuta `pytest` completo (con tests y hooks RRHH) y `ruff` que fallará.
- **Riesgo:** medio.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Workflows de CI/CD
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** CI-11 bloqueado (no se consultaron ejecuciones en GitHub).

### [CI-06] Job backend
- **Estado:** Fallida (estático)
- **Resultado observado:** pasos: checkout, setup-python 3.13, setup-uv, `uv sync --frozen`, `python -m compileall -q src tests`, `ruff check src tests`, `alembic heads`, `alembic history`, `alembic upgrade heads`, `pytest -q --junitxml=../diagnostico-backend-junit.xml`, subida de artefacto (retención 14 días). Problemas: (a) `ruff` fallará con los 174 errores actuales (y los tests RRHH no se comprobaron); (b) `alembic upgrade heads` en DB vacía entra por `create_all_and_seed` y no ejercita la cadena de migraciones; (c) `pytest` completo incluye RRHH y el hook destructivo; (d) no ejecuta `ruff format`/typecheck Python.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Workflows de CI/CD
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Se observa incumplimiento/condición desfavorable según el resultado observado; confirmar dinámicamente cuando aplique.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [CI-07] Job frontend
- **Estado:** Parcial
- **Resultado observado:** `pre-contabilidad-diagnostico` ejecuta typecheck, lint, unit tests y build; `frontend-check.yml` ejecuta `pnpm check` (más comprobaciones de arquitectura/UI/paleta/tamaño/carga). Ambos ejecutan los tests RRHH incluidos en la suite global. No hay paso de E2E Playwright en CI (existe script `e2e`).
- **Riesgo:** medio.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Workflows de CI/CD
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [CI-08] Job Android
- **Estado:** Parcial (estático). En `pre-contabilidad-diagnostico` y `android-build.yml`: JDK 17, instalación de plataformas Android 34/build-tools 34, setup-gradle, validación de wrapper, `./gradlew --no-daemon testDebugUnitTest assembleDebug`. `android-build.yml` solo en rama `podman`.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Workflows de CI/CD
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** no ejecutable localmente por falta de JDK/SDK.

### [CI-09] Artefactos, logs y cobertura
- **Estado:** Parcial
- **Resultado observado:** `diagnostico-backend-junit.xml` (retención 14 días), `caguayo-react-dist` (frontend/dist, 14 días), `diagnostico-android-debug` APK (14 días). No se configuró cobertura en CI; no se suben logs de aplicación. `pre-contabilidad-diagnostico` usa `cancel-in-progress: false` (evita cancelar ejecuciones en curso).
- **Riesgo:** bajo/medio.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Workflows de CI/CD
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [CI-10] Permisos y secretos
- **Estado:** Aprobada (estático)
- **Resultado observado:** workflows revisados declaran `permissions: contents: read` cuando declaran permisos; no usan secretos de repositorio; usan credenciales de servicio Postgres solo para la DB efímera; el `SECRET_KEY` de CI es un valor de prueba explícitamente no productivo. `GITHUB_TOKEN` no se imprime ni se usa en scripts. No se consultaron secretos del repositorio GitHub.
- **Riesgo:** bajo.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Workflows de CI/CD
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Conforme a lo verificado en el alcance estático/documental de esta prueba.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [CI-11] Ejecuciones CI existentes
- **Estado:** Bloqueada. Requiere integración GitHub autenticada; no se ejecutó `gh` ni consultas a la API. Existe referencia histórica en `docs/pre-contabilidad/` a un registro previo de GitHub Actions, pero no se usó como evidencia nueva.

---
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Workflows de CI/CD
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

## 12. Bloque 7 — Resultados detallados (ECO-01 a ECO-40)

> **Alcance:** todas las pruebas dinámicas de este bloque requieren base desechable autorizada y datos sintéticos; se dejaron **bloqueadas** (B). Las inspecciones estáticas se hicieron sobre servicios, modelos, DTOs y pruebas puras existentes. Los flujos de **liquidaciones/pagos a personas/nómina/ETL de liquidaciones** quedan **excluidos por alcance** (EX) sin evaluar.

### Facturación y prefacturas

### [ECO-01] Estados y transiciones de prefactura/factura
- **Estado:** Parcial (estático)
- **Método:** lectura de `contrato_service.py`, `models/contrato.py`, `routes/ventas_operaciones.py`, `ventas_dto.py`.
- **Alcance:** `Factura.estado` (`ACTIVA`/`ANULADA`), `Factura.tipo` (`FACTURA`/`PREFACTURA`), endpoints `POST /facturas`, `POST /facturas/{id}/aprobar`, `PUT /facturas/{id}`, `DELETE /facturas/{id}`.
- **Commit probado:** `fe92733e`.
- **Resultado esperado:** máquina de estados explícita y transiciones restringidas.
- **Resultado observado:**
  ```
  crear FACTURA    -> ACTIVA (tipo FACTURA) -> items + movimientos pendientes + valida stock
  crear PREFACTURA -> ACTIVA (tipo PREFACTURA) -> solo guarda items
  aprobar PREFACTURA -> [mismo registro] tipo FACTURA, renumero FT, items, movimientos pendientes
  DELETE factura   -> estado ANULADA (lógico)
  PUT factura      -> sin comprobación de estado (puede editar ACTIVA o ANULADA)
  aprobar ANULADA  -> BusinessLogicError (rechazado)
  aprobar FACTURA  -> BusinessLogicError "ya está aprobada" (rechazado)
  ```
  Quién puede ejecutar: `aprobar`, `actualizar`, `eliminar` exigen `verify_auth` (JWT válido), sin rol/funcionalidad; `crear` no exige auth (`authorization` opcional).
- **Evidencia:** `contrato_service.py:722-790,792-890,906-929,931-991`; `ventas_operaciones.py:285-415`.
- **Conclusión:** no existe estado `PAGADA` ni `EMITIDA`; la edición no está bloqueada tras emitir/anular; la aprobación no usa bloqueo de fila.
- **Riesgo:** alto.
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Pendiente/bloqueo:** pruebas dinámicas de transiciones (bloqueadas).

### [ECO-02] Efectos de aprobar/convertir
- **Estado:** Parcial (estático)
- **Resultado observado:** `aprobar`: valida stock en dependencia del aprobador, obtiene secuencia `FACTURA` (MAX+1), renumera `codigo_factura`, cambia `tipo=FACTURA`, regenera `codigo` de cada `ItemFactura`, crea movimientos de venta pendientes, hace `commit`. `crear FACTURA`: valida stock, crea items y movimientos pendientes, `commit`. No descuenta stock directamente (los movimientos quedan pendientes de confirmación). El `aprobar` no valida pagos previos ni estado de pagos.
- **Conclusión:** efectos ordenados dentro de una transacción pero sin bloqueo de concurrencia; la pre-factura puede haber recibido pagos (PagoService no comprueba tipo/estado).
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** prueba dinámica.

### [ECO-03] Numeración, unicidad y concurrencia
- **Estado:** Parcial (estático)
- **Resultado observado:** `generar_codigo_factura` produce `{FT|PFT}.{aa}.{id_contrato:03d}.{secuencia:03d}`. `siguiente_secuencia_factura` usa `SELECT MAX(...) + 1` sin `FOR UPDATE` ni secuencia DB. `factura.codigo_factura` tiene `unique=True`; dos transacciones concurrentes pueden obtener la misma secuencia: una gana, la otra falla con `IntegrityError` (409). Al anular no se reutiliza número; al aprobar se continúa serie `FACTURA`. `id_contrato` con formato de 3 dígitos y secuencia 3 dígitos (`:03d`) crecerá de longitud si supera 999 (no rompe, solo cambia formato).
- **Evidencia:** `contrato_service.py:699-717`; `utils/codigos_entidad.py:87-107`.
- **Conclusión:** unicidad garantizada por restricción, pero fallos espurios bajo concurrencia y sin secuencia atómica.
- **Riesgo:** medio.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** prueba de concurrencia bloqueada (ECO-16).

### [ECO-04] Fórmulas de ítems, descuentos, impuestos, subtotales y total
- **Estado:** Parcial (estático + tests puros de redondeo)
- **Resultado observado:** `_calcular_monto_items` (factura) = `Σ Decimal(cantidad) * Decimal(precio_venta)` con `Decimal` y sin cuantizar; `_calcular_monto_items` de venta efectivo igual. Ítems de venta DTO redondean a 2 dp (HALF_UP). No se encontraron campos de descuento/impuesto en `Factura`/`ItemFactura`; sí existen parámetros fiscales/porcentajes en `config.py` (`DEFAULT_TRIBUTARIO=5.0`) y `Anexo.comision`; la facturación de contratos no aplica impuestos en el flujo revisado. Regla de redondeo central: `round_to_two_decimals` con `ROUND_HALF_UP` (validado por 31 tests puros). No hay prueba del total de factura con decimales.
- **Conclusión:** el cálculo de total es simple suma de productos; falta cuantización explícita del total antes de persistir; impuestos/descuentos no forman parte del documento factura.
- **Riesgo:** medio.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** prueba con ejemplos sintéticos bloqueada.

### [ECO-05] Moneda en cabecera, ítems, pagos y saldos
- **Estado:** Parcial (estático)
- **Resultado observado:** `Contrato.id_moneda` (obligatorio); `Factura` **no** tiene `id_moneda`; `ItemFactura.id_moneda` (ver `models/item_factura.py`, FK a moneda); `Pago.id_moneda` nullable; `Anexo`/`item_anexo` tienen `id_moneda`; `ProductosEnLiquidacion.id_moneda`; `VentaEfectivo` no tiene moneda propia (sus ítems sí). No hay conversión de monedas en el flujo de pagos; `PagoService.create` no valida que `pago.id_moneda` coincida con la moneda del contrato/factura ni convierte.
- **Conclusión:** moneda explícita en contrato, ítems y pago, pero sin coherencia obligatoria ni conversión; riesgo de sumar pagos en moneda distinta contra `factura.monto`/`pago_actual` sin tasa.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** ECO-12/ECO-39 dinámicos bloqueados.

### [ECO-06] Restricciones de edición tras emitir/confirmar
- **Estado:** Fallida (estático)
- **Resultado observado:** `FacturaService.update` no comprueba `estado` ni `tipo` ni si existen pagos: permite modificar una factura ANULADA o con pagos, borra sus ítems anteriores (`db.delete(old_item)`), y recalcula `monto` si recibe `items`; no revierte/crea movimientos de stock al cambiar ítems de una factura ya creada. `PUT /facturas/{id}` exige token pero no rol. En compras, `CompraService.update` valida transiciones de estado, pero permite actualizar campos de una compra COMPLETADA (no bloquea cambios de contenido tras completar, solo transición de estado) — revisar `CompraUpdate` (no inspeccionado campo a campo).
- **Evidencia:** `contrato_service.py:906-929`; `ventas_operaciones.py:379-398`.
- **Conclusión:** defecto confirmado de integridad: edición de facturas anuladas/con pagos y borrado físico de ítems sin trazabilidad.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** prueba dinámica.

### [ECO-07] Anulación, reversión y conservación del documento
- **Estado:** Parcial (estático)
- **Resultado observado:** `DELETE /facturas/{id}` (`FacturaService.delete`) marca `estado=ANULADA`, conserva la fila, ítems y pagos; revierte `item_anexo.vendido` restando cantidades (con `max(0, ...)` que puede ocultar errores), desvincula `productos_en_liquidacion.id_factura = None`, pasa movimientos asociados a `cancelado` y recalcula saldos de los pares afectados. **No** revierte ni marca los pagos existentes (siguen activos y `pago_actual` sigue >0 tras anular). No registra motivo, usuario ni fecha de anulación. Al reanudar `item_anexo.vendido` con `max(0, ...)` puede quedar inconsistente si hubo otras ventas.
- **Evidencia:** `contrato_service.py:931-991`.
- **Conclusión:** conservación del documento lograda; historia de efectos compensatorios incompleta (pagos no revertidos, sin auditoría).
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** prueba dinámica.

### [ECO-08] Datos persistidos vs PDF/documento generado
- **Estado:** Bloqueada (requiere datos sintéticos y generación autorizada). Estático: `utils/pdf_generator.py`/`pdf_template.py` generan PDF desde estructuras recibidas; no hay endpoint revisado que compare automáticamente con la BD; se desconoce si el PDF de factura se genera desde el objeto persistido o desde datos de request. No se generó ningún PDF.

### Pagos y cobros
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

### [ECO-09] Cálculo de saldo tras pagos parciales
- **Estado:** Parcial (estático)
- **Resultado observado:** `PagoService.create`: `total_pagado = pago_repo.get_total_pagado(db, id_factura)` (suma de pagos), `pendiente = factura.monto - total_pagado`; si `data.monto > pendiente` lanza error; actualiza `factura.pago_actual = total_pagado + data.monto`; `commit`. El saldo pendiente no se persiste (se calcula `monto - pago_actual`). No hay `FOR UPDATE` sobre `factura` ni sobre los pagos; dos pagos concurrentes pueden leer el mismo `total_pagado` y ambos pasar la validación → sobrepago.
- **Evidencia:** `pago_service.py:11-43`, `pago_repo.get_total_pagado` (revisar consulta en `repository/pago_repo.py`).
- **Conclusión:** fórmula reconstruible pero vulnerable a concurrencia; sin redondeo/cuantización del monto al guardar (delegado a DTO/DB).
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Pendiente/bloqueo:** ECO-16 bloqueado.

### [ECO-10] Pago total y saldo cero
- **Estado:** Parcial (estático). `data.monto == pendiente` se acepta (solo rechaza `>`); `pago_actual` quedaría igual a `monto`. No se cambia estado de factura a pagada (no existe). No probado dinámicamente.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-11] Sobrepago
- **Estado:** Parcial (estático). Validación secuencial `monto > pendiente` → error 400; no hay validación a nivel DB (CHECK/trigger) ni bloqueo. En concurrencia puede producirse sobrepago. Prueba en DB temporal bloqueada.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-12] Validación de moneda pago vs documento
- **Estado:** Fallida (estático). `PagoService.create` no compara `data.id_moneda` con `contrato.id_moneda` ni con `ItemFactura.id_moneda`; `Pago.id_moneda` es opcional. Un pago en moneda distinta se suma contra `factura.monto` sin conversión. Evidencia: `pago_service.py:11-43`, `models/pago.py:20-26`.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Se observa incumplimiento/condición desfavorable según el resultado observado; confirmar dinámicamente cuando aplique.
- **Riesgo:** Medio/alto según el impacto descrito en la sección; requiere seguimiento.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-13] Idempotencia y duplicados de pagos
- **Estado:** Fallida (estático). No hay clave de idempotencia ni restricción única; dos peticiones idénticas crean dos pagos si hay saldo suficiente (o el segundo falla si excede). No hay detección de pagos duplicados (misma referencia/monto/fecha). *
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Se observa incumplimiento/condición desfavorable según el resultado observado; confirmar dinámicamente cuando aplique.
- **Riesgo:** Medio/alto según el impacto descrito en la sección; requiere seguimiento.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-14] Reversión de pago
- **Estado:** Parcial (estático). `PagoService.delete` borra físicamente el pago y recalcula `factura.pago_actual = total_pagado` (tras borrar); no conserva el registro original, no registra auditoría, no es reversible ni trazable. Endpoint `DELETE /pagos/{id}` sin autenticación. Evidencia: `pago_service.py:63-80`, `routes/pagos.py:38-56`.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-15] Límites transaccionales de crear pago
- **Estado:** Parcial (estático). `create`: lectura de factura, suma de pagos, inserción de pago y actualización de `factura.pago_actual` + `commit` en una sesión; sin `FOR UPDATE`; si falla el `commit` se pierde todo (correcto), pero si dos transacciones concurrentes leen el mismo estado, ambas pueden confirmar. No hay aislamiento serializable explícito (PostgreSQL READ COMMITTED por defecto).
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-16] Prueba de concurrencia
- **Estado:** Bloqueada. Requiere DB desechable y dos sesiones concurrentes; no ejecutada.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

### [ECO-17] Saldo/total pagado vs suma de pagos
- **Estado:** Parcial (estático). `factura.pago_actual` se mantiene manualmente en `PagoService.create/delete`; no se recalcula en otros flujos (p. ej. si se anula una factura, `pago_actual` no se toca; si se borra físicamente una factura por cascada, los pagos desaparecen). La fórmula de reconstrucción es `SUM(pago.monto) WHERE id_factura = :id`; no verificada en datos reales.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-18] Eliminación de pagos
- **Estado:** Fallida (estático). `DELETE /pagos/{id_pago}` sin auth y `PagoService.delete` borra físicamente el pago. No hay estado de pago ni restricción que impida borrar pagos confirmados (todos los pagos son “confirmados” al crearse). Riesgo de borrado silencioso y pérdida de trazabilidad. Evidencia: `routes/pagos.py:38-56`; `pago_service.py:63-80`.

### Cuentas por cobrar, compras e inventario
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Se observa incumplimiento/condición desfavorable según el resultado observado; confirmar dinámicamente cuando aplique.
- **Riesgo:** Medio/alto según el impacto descrito en la sección; requiere seguimiento.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-19] Saldo por factura/cliente
- **Estado:** Parcial (estático). Saldo por factura = `factura.monto - factura.pago_actual` (o `- SUM(pagos)`). Saldo por cliente requeriría sumar facturas activas y restar pagos; no existe servicio consolidado de CxC revisado; `reportes_service` podría calcularlo (no auditado a fondo). Sin verificación dinámica.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-20] Estado de cuenta vs movimientos
- **Estado:** Bloqueada (dinámica). No hay libro de movimientos de cuenta corriente de clientes en los modelos revisados (solo facturas, pagos, ventas, contratos); `Transaccion` es una tabla vacía (stub, `models/transaccion.py`).
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

### [ECO-21] Trazabilidad compra → proveedor → recepción → documento → pago
- **Estado:** Fallida (estático). `Compra` tiene `id_cliente` (proveedor como cliente), `DetalleCompra` referencia productos; `CompraService` no crea `Movimiento`, no actualiza stock/existencias, no crea cuentas por pagar ni `Pago`, y `Pago` solo referencia `Factura` (de venta) / facturas de servicio. No hay vínculo `compra → pago` en modelos. La recepción de mercancía ocurre por el módulo de movimientos con `tipo` RECEPCION/compra, sin relación a `Compra.id_compra` (ver `Movimiento` campos: `id_compra` existe para trazabilidad de origen). En consecuencia, el ciclo de compras a proveedores no está conectado de extremo a extremo.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Se observa incumplimiento/condición desfavorable según el resultado observado; confirmar dinámicamente cuando aplique.
- **Pendiente/bloqueo:** confirmar dinámicamente y con ETL legacy si el flujo real es por movimientos.

### [ECO-22] Saldo por proveedor
- **Estado:** Excluido/Parcial. No existe entidad de saldo por proveedor en los modelos incluidos; `proveedores` son clientes con tipo. No se inspeccionó el flujo de liquidaciones (excluido).
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-23] Reconstrucción de existencias desde movimientos
- **Estado:** Parcial (estático)
- **Resultado observado:** fuente de verdad: `movimiento` confirmado; `saldos` es snapshot derivado por `(id_producto, id_dependencia, fecha)` con `saldo = Σ(cantidad × tipo_movimiento.factor)` en unidades; valor monetario se calcula al leer (`saldo × precio_compra actual`). `SaldoService.recalcular_cadena` borra snapshots del par y los reinserta en orden `(fecha, id_movimiento)`. `MovimientoService.confirmar_movimiento` actualiza además `productos.stock` (ver bloque de stock en la parte final del servicio) y `item_anexo`. Las pruebas existentes `test_saldos_service.py`, `test_movimiento_confirm.py` requieren DB y no se ejecutaron.
- **Conclusión:** la reconstrucción es posible y está documentada; el snapshot se mantiene con bloqueo `FOR UPDATE` en la última fila, pero la exactitud de `productos.stock` vs `saldos` no se confirmó dinámicamente.
- **Riesgo:** medio.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** consultas DB-10.

### [ECO-24] Anulación/reversión de movimiento de inventario
- **Estado:** Parcial (estático). `MovimientoService.cancelar_movimiento` revierte efectos secundarios: ajusta `vendido`/`entrada`, elimina `ProductosEnLiquidacion` creados, etc. (según docstring), y llama a `SaldoService.recalcular_cadena`; el movimiento original se conserva con estado `cancelado` (no se borra). Verificado parcialmente en `contrato_service.delete`, que marca movimientos `cancelado` y recalcula. No se ejecutó.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-25] Recálculo/reordenamiento temporal de movimientos
- **Estado:** Parcial (estático). `SaldoService.registrar_confirmacion` inserta snapshot si el movimiento es posterior al último; si es anterior o misma fecha, reconstruye la cadena completa. `recalcular_cadena` ordena por `(fecha, id_movimiento)` y agrega `Decimal`. No hay prueba dinámica de movimientos fuera de orden.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-26] Unicidad/idempotencia de documentos y movimientos
- **Estado:** Parcial (estático). `Factura.codigo_factura` único; `Movimiento` sin restricción única de deduplicación (puede duplicarse manualmente); `Compra`/`Venta` sin claves de idempotencia; `Pago` sin clave. No existe `idempotency_key` en los DTOs revisados. Prueba dinámica bloqueada.

### Tesorería y procesos económicos no relacionados con RRHH
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-27] Liquidaciones no laborales
- **Estado:** **Excluida por alcance; no evaluada.** No se demostró independencia de RRHH ni hubo autorización expresa. No se inspeccionó ni ejecutó.
- **Método:** No ejecutada; prueba excluida por alcance.
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** No ejecutado por exclusión de alcance.
- **Resultado esperado:** No aplica: prueba excluida por alcance (no evaluada).
- **Resultado observado:** No se obtuvo resultado; prueba excluida por alcance (ver Estado).
- **Evidencia:** Ver Estado y justificación de alcance en las secciones 3 y 17.
- **Conclusión:** No evaluada por exclusión de alcance; no se emite conclusión funcional.
- **Riesgo:** No evaluado en esta fase.
- **Pendiente/bloqueo:** Requiere autorización expresa y demostración de independencia (excepto nómina, excluida siempre).

### [ECO-28] Reejecución ETL no laboral y duplicados
- **Estado:** **Excluida por alcance; no evaluada** (misma condición). No se ejecutó ETL ni se abrió `etl/dumps/comercial.sql.gpg`.
- **Método:** No ejecutada; prueba excluida por alcance.
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** No ejecutado por exclusión de alcance.
- **Resultado esperado:** No aplica: prueba excluida por alcance (no evaluada).
- **Resultado observado:** No se obtuvo resultado; prueba excluida por alcance (ver Estado).
- **Evidencia:** Ver Estado y justificación de alcance en las secciones 3 y 17.
- **Conclusión:** No evaluada por exclusión de alcance; no se emite conclusión funcional.
- **Riesgo:** No evaluado en esta fase.
- **Pendiente/bloqueo:** Requiere autorización expresa y demostración de independencia (excepto nómina, excluida siempre).

### [ECO-29] Totales agregados origen/destino no laboral
- **Estado:** **Excluida por alcance; no evaluada.**
- **Método:** No ejecutada; prueba excluida por alcance.
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** No ejecutado por exclusión de alcance.
- **Resultado esperado:** No aplica: prueba excluida por alcance (no evaluada).
- **Resultado observado:** No se obtuvo resultado; prueba excluida por alcance (ver Estado).
- **Evidencia:** Ver Estado y justificación de alcance en las secciones 3 y 17.
- **Conclusión:** No evaluada por exclusión de alcance; no se emite conclusión funcional.
- **Riesgo:** No evaluado en esta fase.
- **Pendiente/bloqueo:** Requiere autorización expresa y demostración de independencia (excepto nómina, excluida siempre).

### [ECO-30] Nómina y cálculos laborales
- **Estado:** **Excluida absolutamente; no evaluada.** No se produce resultado funcional.
- **Método:** No ejecutada; prueba excluida por alcance.
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** No ejecutado por exclusión de alcance.
- **Resultado esperado:** No aplica: prueba excluida por alcance (no evaluada).
- **Resultado observado:** No se obtuvo resultado; prueba excluida por alcance (ver Estado).
- **Evidencia:** Ver Estado y justificación de alcance en las secciones 3 y 17.
- **Conclusión:** No evaluada por exclusión de alcance; no se emite conclusión funcional.
- **Riesgo:** No evaluado en esta fase.
- **Pendiente/bloqueo:** Requiere autorización expresa y demostración de independencia (excepto nómina, excluida siempre).

### [ECO-31] Cajas, bancos, ingresos, egresos y transferencias
- **Estado:** Parcial (estático)
- **Resultado observado:** catálogo `Cuenta` (cliente/dependencia/moneda/tipo_cuenta, titular, banco, sucursal, número, dirección) y `CuentaDependencia`; `Pago` tiene `tipo_pago` texto libre (por defecto `"TRANSFERENCIA"`), `referencia`, `id_moneda` — no hay catálogo de tipos de pago ni cuenta bancaria destino en el pago; `VentaEfectivo` registra ventas de mostrador con `cajero`, `slip`, dependencia y monto, sin vínculo a `Pago` ni a apertura/cierre de caja. No hay libro de caja, banco, ingresos, egresos ni transferencias con asientos. `Transaccion` es tabla vacía (stub).
- **Conclusión:** tesorería limitada a catálogo de cuentas y registro de pagos/ventas efectivo; sin libro contable ni conciliación.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** definición funcional pendiente.

### [ECO-32] Conciliación bancaria
- **Estado:** Fallida/No aplica parcialmente (estático). No se encontró ningún mecanismo de conciliación bancaria (importación de extractos, emparejamiento, estados de conciliación) en modelos, servicios o rutas incluidos. No se ejecutó con extractos sintéticos porque no existe la funcionalidad.
- **Riesgo:** alto (brecha funcional para integración contable).
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Se observa incumplimiento/condición desfavorable según el resultado observado; confirmar dinámicamente cuando aplique.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-33] Duplicación de un mismo cobro entre módulos
- **Estado:** Parcial (estático). `Pago` (facturas) y `VentaEfectivo` (mostrador) son fuentes separadas sin vínculo; un mismo cobro podría registrarse en ambas sin detección. No hay clave de deduplicación compartida ni conciliación. Prueba dinámica bloqueada.

### Precisión numérica y monedas
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-34] Decimal/Numeric vs float/int
- **Estado:** Parcial (estático). Modelos económicos usan `Decimal`; DTOs de ventas usan `Decimal` con redondeo; `config.py` usa `float` para `DEFAULT_TRIBUTARIO`, `DEFAULT_PORCENTAJE_COMISION` (parámetros de configuración, no montos persistidos); `factura_service`/`compra_service` convierten con `Decimal(str(...))` en varios puntos. Revisar `models/*.py` para campos de importe declarados como `float`/`int`: la búsqueda de `Float` en modelos no-RRHH no devolvió coincidencias (solo `Decimal`); cantidades enteras permitidas por política (`BUSINESS_INTEGER_COLUMNS`). `Anexo.comision` es `Decimal` 2 dp. No se ejecutó análisis completo de todas las columnas contra `information_schema`.
- **Conclusión:** uso mayoritario correcto de `Decimal`; riesgos en parámetros `float` de configuración y en la falta de precisión declarada en algunos modelos.
- **Riesgo:** medio.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** matriz completa en DB temporal.

### [ECO-35] Política de redondeo
- **Estado:** Aprobada parcialmente (estático + tests puros). Backend: `src/core/rounding.py` y `src/utils/decimal.py` implementan `ROUND_HALF_UP` a 2 decimales, rechazan NaN/Infinito; tests puros `test_decimal.py` (incluye casos `2.125→2.13`, `2.135→2.14`, bancario no usado) pasan. Frontend: `src/utils/decimal.ts` configura `Decimal.set({precision:20, rounding: Decimal.ROUND_HALF_UP})` y `roundToTwoDecimals`/`formatCifra`. SQL: no se encontró `ROUND(...)` ni casts de redondeo en migraciones/consultas críticas; la DB almacena `Numeric(15,2)` y redondea al asignar según PostgreSQL (half away from zero), coherente con HALF_UP para positivos; revisar negativos si se permiten. `FacturaService._calcular_monto_items` no cuantiza antes de guardar (delegado a la DB).
- **Conclusión:** política consistente en Python/frontend; no verificada en operaciones SQL y en la persistencia de facturas.
- **Riesgo:** medio.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** ECO-40 dinámico bloqueado.

### [ECO-36] Política de dos decimales en campos incluidos
- **Estado:** Parcial (estático). Campos con 2 dp declarados en modelos: `detalle_venta.compra` (`cantidad`, `precio_unitario`, `subtotal`), `anexo_producto`, `pago.monto` (solo migración), `saldos.saldo` (`Decimal(decimal_places=2,max_digits=15)`), DJ08 (`_AMT`), fichas (excluidas por política). Campos sin `decimal_places` explícito en modelo: `Factura.monto`, `Factura.pago_actual`, `Contrato.monto`, `Suplemento.monto`, `Compra.total`, `Pago.monto`. Evidencia: `models/contrato.py:65,93,116-117,143`, `models/compra.py:36`, `models/pago.py:23`.
- **Conclusión:** no todos los campos incluidos declaran la escala de dos decimales en el modelo; la garantía depende de DTO/migración/DB.
- **Riesgo:** medio.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-37] Ficha de Costo excluida de la política de dos decimales
- **Estado:** Aprobada (estático). `src/core/numeric_policy.py:is_excluded_table` devuelve `True` para `alembic_version` y cualquier tabla que empiece por `ficha_`; `should_normalize_business_numeric` devuelve `False` para esas tablas. `ficha_*` no se normaliza a dos decimales por política acordada. Existe `tests/test_numeric_policy.py` que lo verifica (no ejecutado en la corrida limpia por contener aserciones RRHH; lectura estática de sus primeras líneas confirma el caso `ficha_*`). No se modificó la política.
- **Riesgo:** bajo.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Conforme a lo verificado en el alcance estático/documental de esta prueba.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [ECO-38] Validación de cero, negativos, máximos y escalas excesivas
- **Estado:** Parcial (estático). DTOs de venta: `gt=0` cantidad, `ge=0` precio/subtotal/total, `max_digits=15, decimal_places=2` en cantidad; `PagoCreate` no valida `gt=0` (dominio sí); `Pago.monto` sin límites de dígitos en modelo; `Factura.monto` sin restricciones; `round_to_two_decimals` acepta valores enormes (test `999999999999.999 → 1000000000000.00`) sin límite máximo; `PagoService.create` valida `<=0` y exceso sobre pendiente; no hay validación de máximo de importe en dominio. `_calcular_monto_items` no rechaza precios negativos si el DTO no los valida (los DTOs de ítems de factura: verificar `ItemFacturaCreate` en `ventas_dto.py`; no se leyó completo).
- **Riesgo:** medio.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Pendiente/bloqueo:** pruebas de límites bloqueadas.

### [ECO-39] Conversión de moneda
- **Estado:** Parcial (estático). Existen `modelos Moneda` (nombre, símbolo, etc.) y `TipoCambio`/similares no identificados en el escaneo inicial; no se encontró servicio de conversión con tasa/fecha/fuente en los módulos incluidos revisados; pagos no convierten moneda. No se halló `tasa` en `PagoService`/`FacturaService`/`CompraService`. `Moneda` es catálogo; `MonedaService` CRUD.
- **Conclusión:** conversión de moneda no implementada en los flujos de facturación/pagos revisados; brecha documentada.
- **Riesgo:** alto.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Pendiente/bloqueo:** confirmar con búsqueda más amplia de `tasa`/`cambio` en todo backend en tarea separada.

### [ECO-40] Casos sintéticos de redondeo y conciliación entre capas
- **Estado:** Bloqueada (dinámica). Se ejecutaron solo pruebas puras de redondeo (`test_decimal.py`) y DJ08. No se ejecutaron casos sintéticos de factura/pago contra DB ni comparación entre capas.

### Mapa global por hecho económico (resumen)

| Hecho | Documento fuente | Entidad responsable | Campos del importe | Fórmula | Moneda | Redondeo | Estado/transiciones | Movimientos asociados | Reconstrucción de saldo | Corrección/reversión | Auditoría | Pruebas/evidencia |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Factura de venta | `factura`, `item_factura` | `FacturaService` | `factura.monto`, `item_factura.cantidad/precio_venta` | `Σ cantidad×precio_venta` (`_calcular_monto_items`) | `contrato.id_moneda`; ítems `id_moneda` | DTO 2dp; total sin cuantizar | ACTIVA; tipo PREFACTURA→FACTURA; ANULADA | Movimientos venta pendientes → confirmados descuentan stock y crean `saldos` | `monto - pago_actual` | Anular (`estado=ANULADA`, revierte movimientos/anexos) | Sin actor/motivo | ECO-01..08 (estático) |
| Prefactura | `factura` (tipo PREFACTURA) | `FacturaService` | igual | igual | igual | igual | ACTIVA PREFACTURA → aprobar → FACTURA o anular | Ninguno hasta aprobar | — | Aprobar/anular | Sin auditoría | ECO-01/02 |
| Pago de factura | `pago` | `PagoService` | `pago.monto` | Suma de pagos; `pago_actual` actualizado | `pago.id_moneda` sin validar | DB `Numeric(15,2)` | Sin estado; borrado físico | Actualiza `factura.pago_actual` | `SUM(pago.monto)` | DELETE físico | Sin auditoría | ECO-09..18 (estático) |
| Venta efectivo | `venta_efectivo`, `item_venta_efectivo` | `VentaEfectivoService` | `monto`, ítems | `Σ cantidad×precio_venta` | Ítems `id_moneda` | DTO 2dp | Sin estado | Movimientos venta | No vinculado a caja | DELETE físico (endpoint con auth) | Sin auditoría | Parcial |
| Compra | `compras`, `detalle_compras` | `CompraService` | `total`, `detalle.subtotal` | Suma de detalles | Sin moneda en cabecera/detalle | 2dp en `detalle_compra` | PENDIENTE→COMPLETADA/ANULADA; terminales | Ninguno | No aplica | DELETE físico si no COMPLETADA | Sin auditoría | ECO-21/22 (estático) |
| Movimiento de inventario | `movimiento` | `MovimientoService` | `cantidad`, `precio_compra`, `precio_venta` | `cantidad × tipo.factor` | `moneda_compra`/`moneda_venta` | `Decimal`; saldos 2dp | `pendiente`→`confirmado`→`cancelado` | Actualiza `productos.stock`, `item_anexo`, `saldos` | Última fila `saldos`; `Σ movimientos confirmados` | Cancelación revierte | `cancelación` recalcula cadena | Sin auditoría de actor | ECO-23..26 (estático) |
| Cuenta bancaria | `cuenta` | `CuentaService` | — | Catálogo | `id_moneda` | — | Sin estados | No hay movimientos de tesorería | — | CRUD | Sin auditoría | ECO-31 (estático) |

---
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Flujos económicos incluidos (excluidos liquidaciones/personas/nómina)
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

## 13. Bloque 8 — Resultados detallados (INT-01 a INT-10)

### [INT-01] Llamadas directas y escrituras cruzadas
- **Estado:** Parcial (estático). Ver matriz de ARC-06. Los mecanismos son llamadas directas en proceso (imports de servicios/repositorios) dentro de la misma transacción SQL; no hay llamadas HTTP entre módulos ni eventos para operaciones económicas (la mensajería/outbox es solo de mensajería de usuarios).
- **Conclusión:** acoplamiento directo controlado en su mayoría; compras aislado de inventario/pagos.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Integración, observabilidad y respaldo
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [INT-02] Eventos de módulos incluidos
- **Estado:** Parcial (estático)
- **Resultado observado:** `messaging/contracts.py` define `MessageEvent` para mensajería; `event_bus.py` define `EventPublisher` y `KafkaEventPublisher`; no se encontraron eventos de dominio económicos (factura creada, pago registrado, movimiento confirmado) en el código revisado. La integración es llamada directa, no eventos.
- **Evidencia:** `backend/src/messaging/*.py`; búsqueda de `EventPublisher`/`evento` en servicios no-RRHH.
- **Conclusión:** no hay bus de eventos para hechos económicos; cualquier integración contable futura deberá definirse.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Integración, observabilidad y respaldo
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [INT-03] Outbox
- **Estado:** Parcial (estático)
- **Resultado observado:** `models/mensajeria_outbox.py` (clave UUID, payload JSON/JSONB, `publicado_en`, `siguiente_intento_en`, `intentos`, `ultimo_error`, índice por pendiente). `outbox_worker.publicar_uno`: transacción `db.begin()`, `SELECT ... WHERE publicado_en IS NULL ORDER BY creado_en,id LIMIT 1 FOR UPDATE`, valida `siguiente_intento_en`, valida envelope contra tenant y `event_id == fila.id`, publica con timeout 15s; en error incrementa `intentos` y backoff `min(300, 2**min(intentos,8))`; en éxito setea `publicado_en`. Garantía: al menos una vez, orden por tenant (un pendiente bloquea posteriores). `KAFKA_ENABLED=false` por defecto y el worker termina con `SystemExit` si está deshabilitado.
- **Conclusión:** implementación correcta para mensajería; no aplica a operaciones económicas todavía.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Integración, observabilidad y respaldo
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [INT-04] Idempotencia y deduplicación de consumidores
- **Estado:** Parcial (estático). El docstring del worker indica que el consumidor debe deduplicar por `event_id`; no se encontró consumidor en el repo (solo productor/worker). No hay claves idempotentes en pagos/facturas/movimientos (ECO-13/26).
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Integración, observabilidad y respaldo
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [INT-05] Orden/versionado de eventos
- **Estado:** Parcial (estático). `MessageEvent` (contratos) incluye `event_id`/`tenant_id`/posible versión; no revisado campo a campo. El worker impide adelantar eventos pendientes (orden por creación). No hay eventos económicos.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Integración, observabilidad y respaldo
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [INT-06] Reintentos, dead-letter y recuperación
- **Estado:** Parcial (estático). Reintentos con backoff exponencial acotado a 300 s y sin límite de intentos (reintenta indefinidamente). No hay dead-letter queue: un evento permanentemente inválido bloquea la cola del tenant (orden estricto). `ultimo_error` guarda solo el nombre del tipo de excepción.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Integración, observabilidad y respaldo
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [INT-07] Logs y correlación por operación
- **Estado:** Fallida (estático). `LoggingMiddleware` está comentado en `main.py`; no hay request-id/correlation-id en logs ni respuestas; el logger usa `logging.basicConfig` a consola. `LogEntry` solo se puebla desde `utils/logger.py` (revisar) y servicios RRHH. No se puede seguir una operación de extremo a extremo por logs.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Integración, observabilidad y respaldo
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Se observa incumplimiento/condición desfavorable según el resultado observado; confirmar dinámicamente cuando aplique.
- **Riesgo:** Medio/alto según el impacto descrito en la sección; requiere seguimiento.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [INT-08] Backups: mecanismo, frecuencia, ubicación y retención
- **Estado:** Parcial (estático)
- **Resultado observado:** `backup_service.py` (946 líneas): `BACKUP_DIR` configurable (por defecto `/var/backups/postgresql`); backups por base de datos con `pg_dump --format=custom`; validación de nombres con regex `^([a-zA-Z0-9_]+)\.dump$` y resolución confinada a `BACKUP_DIR`; restauración con `pg_restore` paralelo a base temporal `{bd}_restore_tmp_<id>`, validación TOC (`pg_restore --list`), swap con base previa `{bd}_prev_<fecha>` y `ALTER DATABASE ... RENAME` con 3 intentos y espera 2 s; jobs en memoria (`backup_job_manager`). No se encontró en lo revisado un schedule/cron/`systemd timer` que ejecute backups periódicos (revisar `deploy` y scripts; no se halló unidad timer). Retención no verificada (se vio mención de limpieza/retención en el módulo, pero no su valor exacto).
- **Conclusión:** mecanismo de backup/restore bien diseñado y salvaguardado; frecuencia/retención no evidenciadas en esta revisión; estado de jobs en memoria choca con `--workers 2`.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Integración, observabilidad y respaldo
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

### [INT-09] Prueba de restauración
- **Estado:** Bloqueada. Requiere instancia temporal autorizada; no se restauró nada ni se tocó ninguna base real. Estático: existe endpoint/job de restauración (`routes/backups.py`) y pruebas `test_backup*` (si existen) no ejecutadas.
- **Método:** Dinámica (no ejecutada por bloqueo); revisión estática cuando se indica.
- **Alcance inspeccionado:** Integración, observabilidad y respaldo
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Sin ejecución dinámica; inspección estática de archivos citados en el apartado.
- **Resultado esperado:** Obtener evidencia verificable del comportamiento descrito en la prueba.
- **Resultado observado:** Sin resultado dinámico. Ver detalle estático en Estado y Conclusión.
- **Evidencia:** Archivos citados en este apartado y salidas de solo lectura del Anexo A.
- **Conclusión:** No se obtuvo evidencia dinámica; comportamiento no confirmado por bloqueo.
- **Riesgo:** Pendiente de determinar; el bloqueo impide descartar defectos.
- **Pendiente/bloqueo:** Autorización de DB temporal/desechable o entorno aislado indicado en Estado; ver secciones 16 y 17.

### [INT-10] Procedimiento de recuperación
- **Estado:** Parcial (estático). Hay documentación en `deploy/README.md` y `deploy/scripts/status.sh`; el procedimiento de restauración está implementado con swap y base `_prev_`. No se verificó un runbook de recuperación ante desastre ni responsables ni comprobaciones posteriores a la restauración; los jobs de backup/restore viven en memoria de un worker.
- **Método:** Revisión estática/documental de solo lectura (ver Resultado observado y Evidencia).
- **Alcance inspeccionado:** Integración, observabilidad y respaldo
- **Commit probado:** `fe92733e3b1e1463dee2e92035c3bda188449e9c`
- **Comando/procedimiento:** Inspección de solo lectura de los archivos/comandos citados; sin escritura.
- **Resultado esperado:** Comportamiento/estado conforme a la regla descrita en la prueba, o defecto documentado con evidencia.
- **Resultado observado:** Ver detalle en Estado, Conclusión y Evidencia de este apartado.
- **Evidencia:** Referencias de código, documentos y salidas de solo lectura citadas en este apartado; Anexo A.
- **Conclusión:** Cobertura parcial; ver resultado observado y pendientes.
- **Riesgo:** Medio/pendiente de confirmar dinámicamente.
- **Pendiente/bloqueo:** Ninguno adicional en esta prueba; ver pendientes de la sección.

## 14. Investigación normativa

No se consultaron fuentes oficiales en esta sesión; **no se declara cumplimiento normativo**. Preguntas pendientes de validación con asesoría jurídica/contable:

| ID | Pregunta normativa concreta | Fuente oficial a consultar | Norma/disposición verificada | Apartado | Regla del sistema afectada | Estado |
|---|---|---|---|---|---|---|
| NORM-01 | Marco contable y financiero aplicable a la entidad y actividad de Caguayo (persona jurídica cubana) | Ministerio de Finanzas y Precios (MFP) de Cuba; Gaceta Oficial | No verificada en esta sesión | Por determinar | Modelo de documentos, obligaciones de registro, integración contable futura | Pendiente |
| NORM-02 | Normas cubanas vigentes sobre contabilidad, documentos justificantes, conservación y control interno | Resoluciones MFP vigentes (p. ej. normas cubanas de contabilidad/NC) y Gaceta Oficial | No verificada | Por determinar | Conservación de facturas/pagos/movimientos; auditoría | Pendiente |
| NORM-03 | Tratamiento fiscal e impuestos aplicables (IVA/impuesto sobre ventas, servicios, etc.) | MFP, Oficina Nacional de Administración Tributaria (ONAT) | No verificada | Por determinar | Cálculo de impuestos en facturación (hoy no implementado), DJ08 | Pendiente / asesoría especializada |
| NORM-04 | Reglas sobre facturación, numeración, anulaciones y rectificaciones | MFP/ONAT, normativa de facturación vigente | No verificada | Por determinar | Numeración `FT/PFT`, anulación lógica, rectificativas | Pendiente |
| NORM-05 | Tratamiento de pagos, bancos, caja y conciliaciones | Banco Central de Cuba / MFP | No verificada | Por determinar | Caja/banco/conciliación (no implementada) | Pendiente / asesoría especializada |
| NORM-06 | Monedas, tasas de cambio y fechas de reconocimiento | Banco Central de Cuba / MFP | No verificada | Por determinar | Multimoneda sin conversión en pagos | Pendiente |
| NORM-07 | Compras, proveedores, inventarios y costo | MFP / normativa de inventarios | No verificada | Por determinar | `CompraService` no genera inventario; costo por saldos × precio actual | Pendiente |
| NORM-08 | Requisitos de auditoría, trazabilidad y conservación documental | MFP / normativa de control interno | No verificada | Por determinar | Ausencia de auditoría de actor/motivo; borrado físico de pagos | Pendiente |
| NORM-09 | Requisitos de protección de datos y seguridad aplicables | Legislación cubana de protección de datos personales y ciberseguridad | No verificada | Por determinar | Contraseñas en claro, exposición en `/usuarios-lista` | Pendiente / asesoría especializada |
| NORM-10 | Requisitos de documentos electrónicos y firma digital | MFP / Ministerio de Comunicaciones | No verificada | Por determinar | PDF generado sin firma; conservación digital | Pendiente |

> El identificador `NORM-0x` se usa solo como referencia de este informe, no proviene de la guía.

## 15. Hallazgos

Cada hallazgo distingue su naturaleza: **defecto confirmado**, **riesgo**, **deuda técnica**, **prueba defectuosa/desactualizada**, **limitación de entorno**, **decisión funcional pendiente** o **requisito normativo pendiente**.

### H-001 — Endpoints económicos y administrativos sin autenticación
- **Categoría / naturaleza:** defecto confirmado (seguridad) / riesgo crítico
- **Severidad:** Crítico
- **Evidencia:** análisis AST sobre 400 handlers no-RRHH: 325 sin referencia a auth. Ejemplos: `backend/src/routes/pagos.py` (3 endpoints, ninguno con `verify_auth`/token), `movimientos.py` (13/13), `productos.py` (11/11), `configuracion.py` (39/39), `existencias.py` (7/7), `cuentas.py` (6/6), `clientes*.py` (21/21); en `ventas_operaciones.py` `crear_contrato` usa header opcional y crea sin exigir token (`ventas_operaciones.py:49-66`).
- **Impacto:** cualquiera con acceso de red a la API puede crear/leer/eliminar pagos, movimientos, productos, facturas y configuración sin credenciales. No es defendible solo ocultando controles en el frontend.
- **Reproducción:** `curl -X POST http://<host>/api/v1/pagos -H 'Content-Type: application/json' -d '{...}'` (no ejecutado; requirió DB). Estático: abrir `routes/pagos.py`.
- **Recomendación:** exigir `Depends(verify_auth)`/`require_funcionalidad` en todos los routers incluidos (o middleware global con lista blanca de rutas públicas) y aplicar RBAC por acción.

### H-002 — `/usuarios-lista` expone hashes y contraseñas en claro a cualquier token válido
- **Categoría / naturaleza:** defecto confirmado (seguridad)
- **Severidad:** Crítico
- **Evidencia:** `backend/src/routes/usuarios_lista.py:23-34` (`_verify_token` solo decodifica JWT, no comprueba sesión ni funcionalidad), `:96-140` (`listar_usuarios` devuelve `contrasenia=u.contrasenia` y `contrasenia_plana=u.contrasenia_plana`), `:240-241`, `:314-315`; modelo `backend/src/models/usuarios.py:39-40`; migración `c1e6f9a2348c_add_contrasenia_plana_to_usuarios.py`; HTML de `backend/main.py` muestra la contraseña plana.
- **Impacto:** cualquier usuario autenticado (o con token no revocado tras logout) obtiene credenciales de todos los usuarios, incluido admin; escalamiento total. Además almacenar contraseña en claro incumple buenas prácticas y probablemente normativa de protección de datos.
- **Reproducción:** login con usuario sintético y `GET /api/v1/usuarios-lista` (no ejecutado).
- **Recomendación:** eliminar `contrasenia_plana` y del DTO de respuesta `contrasenia`; invalidar token tras logout comprobando `sesion`; exigir funcionalidad administrativa; no mostrar contraseñas en la UI.

### H-003 — `NameError` en creación de servidor FDW (`admin_host`, `admin_port`)
- **Categoría / naturaleza:** defecto confirmado (código)
- **Severidad:** Alto
- **Evidencia:** `backend/src/services/database_service.py:157` usa `admin_host` y `admin_port` antes de definirlos en `:174-175`; Ruff F821 en `:157:23` y `:157:55`; la excepción `NameError` es capturada por `except Exception as e` en `:163` y solo se registra.
- **Impacto:** la creación del servidor `servidor_central` vía `postgres_fdw` siempre falla; la provisión/migración entre bases central/tenant no dispone de FDW funcional. El error queda oculto en log.
- **Reproducción:** llamar a la función de provisión que ejecuta ese bloque (no ejecutado, requiere DB); estático: leer líneas 145-180.
- **Recomendación:** mover la lectura de `admin_host`/`admin_port` antes del `CREATE SERVER` y añadir prueba unitaria de la construcción de la consulta.

### H-004 — Pagos: concurrencia, moneda, estado de factura y borrado físico
- **Categoría / naturaleza:** defecto confirmado (integridad económica)
- **Severidad:** Alto
- **Evidencia:** `backend/src/services/pago_service.py:11-43` (sin `FOR UPDATE`; no valida `id_moneda` contra contrato/ítem; no verifica `factura.estado == "ANULADA"`; no valida `factura.tipo`); `:63-80` borra el pago físicamente; `backend/src/routes/pagos.py:38-56` sin auth; `models/pago.py` `ondelete="CASCADE"` en `id_factura`; `factura.estado` no cambia al pagarse.
- **Impacto:** sobrepagos por concurrencia; pagos en moneda distinta sumados sin conversión; pagos sobre facturas anuladas; pérdida de historia por borrado; anulación de factura con pagos deja `pago_actual > 0`.
- **Reproducción:** diseño de dos POST concurrentes contra factura con saldo (bloqueado). Estático: código citado.
- **Recomendación:** bloquear factura con `SELECT ... FOR UPDATE`, validar moneda/estado/tipo, usar estado/reverso lógico del pago con auditoría, recalcular `pago_actual` derivado de pagos activos, y no permitir borrado físico.

### H-005 — Edición de factura sin control de estado y borrado físico de ítems
- **Categoría / naturaleza:** defecto confirmado (integridad)
- **Severidad:** Alto
- **Evidencia:** `backend/src/services/contrato_service.py:906-929` (`FacturaService.update` no comprueba `estado`/`tipo`/pagos; `db.delete(old_item)` en `:917`; recalcula `monto` con `sum(...)` en `:921` sin redondeo); `backend/src/routes/ventas_operaciones.py:379-398` solo `verify_auth`.
- **Impacto:** modificación de facturas anuladas o con pagos; pérdida de ítems originales; descuadre con `pago_actual` y movimientos.
- **Reproducción:** Revisar `contrato_service.py:906-929`: `PUT /facturas/{id}` no lee `estado`, pagos ni tipo antes de borrar ítems; prueba dinámica bloqueada sin DB.
- **Recomendación:** restringir edición a borradores/prefactura sin pagos, rechazar anuladas, conservar historia de ítems (o versionar), aplicar redondeo y recalcular total en dominio.

### H-006 — Alembic en base vacía no ejecuta migraciones (`create_all` + `stamp_to_head`)
- **Categoría / naturaleza:** defecto confirmado (proceso de migraciones) / riesgo
- **Severidad:** Alto
- **Evidencia:** `backend/alembic/env.py:371-394` (`do_run_migrations`): si `_is_fresh_db(connection)` llama a `create_all_and_seed(connection)` (`:340-355`) que hace `target_metadata.create_all`, `_seed_generic_data` y `_stamp_to_head`; solo las bases existentes ejecutan `context.run_migrations()`. CI `pre-contabilidad-diagnostico.yml` inicializa con `alembic upgrade heads` sobre DB vacía.
- **Impacto:** la cadena de migraciones no se prueba en CI; el esquema creado en base nueva deriva de los modelos (p. ej. `Pago.monto` sin `Numeric(15,2)`), divergiendo del creado por migraciones históricas; no se detectan errores en migraciones.
- **Reproducción:** Ejecutar `alembic upgrade heads` sobre base vacía y comparar `information_schema.columns` y `alembic_version`; bloqueado sin DB temporal. Estático: `alembic/env.py:371-394`.
- **Recomendación:** ejecutar la cadena real en base vacía (con estrategia para revisiones RRHH o una base/rama sin RRHH) y eliminar el atajo `create_all`+stamp o limitarlo a un modo de desarrollo explícito.

### H-007 — Suite `pytest` del repo toca la base real y RRHH (conftest global)
- **Categoría / naturaleza:** limitación/defecto de pruebas
- **Severidad:** Alto (riesgo operativo)
- **Evidencia:** `backend/tests/conftest.py`: `db_session`/`client` usan `DATABASE_URL` real; `pytest_sessionfinish` conecta con psycopg2 y ejecuta `UPDATE`/`DELETE` sobre `empleados`, `evaluaciones`, `pago_x_resultado`, `periodo_evaluaciones`, `objetivos`, `deducciones`, `bonificaciones`, `asistencia`, `solicitudes`.
- **Impacto:** ejecutar la suite completa modifica/borra datos de RRHH en el entorno configurado; imposibilita pruebas seguras bajo la exclusión de la guía; CI lo ejecuta contra su Postgres efímero (no productivo) pero sigue incluyendo RRHH.
- **Reproducción:** Leer `backend/tests/conftest.py`; la suite no se ejecutó para no disparar el hook `pytest_sessionfinish` contra la BD real/RRHH.
- **Recomendación:** fixture explícita de DB de pruebas con guardas (`ENVIRONMENT=test`), hook de limpieza solo sobre tablas sintéticas o por base aislada, y separación de la suite por módulos.

### H-008 — Moneda y conversión ausentes en pagos/facturación
- **Categoría / naturaleza:** defecto/brecha funcional
- **Severidad:** Alto
- **Evidencia:** `Pago.id_moneda` opcional (`models/pago.py:26`); `Factura` sin `id_moneda`; sin referencias a `tasa`/`cambio` en `src` no-RRHH (grep sin resultados); `PagoService` no compara monedas.
- **Impacto:** imposibilidad de garantizar conciliación multimoneda; riesgos de descuadre en integración contable.
- **Reproducción:** Leer `pago_service.py` y `models/pago.py`; búsqueda de `tasa`/`cambio`/conversión en `src` sin resultados. Prueba sintética bloqueada sin DB.
- **Recomendación:** definir regla de moneda por documento, validar coherencia pago-documento y, si aplica, tabla de tasas con fecha/fuente.

### H-009 — Numeración concurrente con `MAX+1` sin bloqueo
- **Categoría / naturaleza:** riesgo/deuda técnica
- **Severidad:** Medio
- **Evidencia:** `contrato_service.py:699-717`; `Factura.codigo_factura unique=True` (`models/contrato.py:115`).
- **Impacto:** bajo concurrencia, facturas/prefacturas pueden fallar con 409 al colisionar la secuencia; no produce duplicados.
- **Reproducción:** Dos `POST /facturas` concurrentes sobre el mismo contrato (bloqueado sin DB). Estático: `contrato_service.py:699-717`.
- **Recomendación:** secuencia atómica por contrato/serie (`SELECT ... FOR UPDATE` sobre contador o secuencia PostgreSQL).

### H-010 — Trazabilidad y auditoría insuficientes
- **Categoría / naturaleza:** defecto/brecha funcional
- **Severidad:** Alto
- **Evidencia:** modelos sin `id_usuario`/`motivo`/`creada_en` en factura/pago/movimiento; `LoggingMiddleware` comentado en `main.py:154`; `PagoService.delete` borra sin rastro; anulación de factura sin motivo ni actor.
- **Impacto:** no se puede auditar quién creó/anuló/pagó, requisito habitual contable y de control interno.
- **Reproducción:** Revisar modelos `factura`, `pago`, `movimiento` y `main.py:154`; no hay campos de actor/motivo ni middleware de logging activo.
- **Recomendación:** campos de auditoría y bitácora de eventos económicos (actor, fecha, acción, motivo, documento).

### H-011 — `/api/v1/logs` sin autenticación
- **Categoría / naturaleza:** defecto confirmado (seguridad)
- **Severidad:** Medio/Alto
- **Evidencia:** `backend/src/routes/logger.py` 4 endpoints sin auth (verificado en análisis AST); `GET /logs` y `/logs/stream` exponen `usuario_nombre`, IP, endpoints y mensajes de error.
- **Reproducción:** Leer `backend/src/routes/logger.py`; prueba HTTP no ejecutada. Estático: 4 endpoints sin auth en el AST (Anexo B).
- **Recomendación:** exigir autenticación y permiso administrativo; minimizar datos personales en logs (SEC-11).

### H-012 — Fugas de detalles internos en respuestas 500
- **Categoría / naturaleza:** defecto confirmado (seguridad)
- **Severidad:** Medio
- **Evidencia:** `routes/pagos.py:23,35` devuelven `str(e)`; otras rutas capturan `Exception` de forma similar.
- **Reproducción:** Leer `routes/pagos.py:23,35`; provocar un error interno requiere DB/app (bloqueado). Estático: `detail=f"Error ... {str(e)}"`.
- **Recomendación:** mensaje genérico al cliente y log interno con ID de correlación.

### H-013 — Estado en memoria con `uvicorn --workers 2`
- **Categoría / naturaleza:** riesgo operativo
- **Severidad:** Medio
- **Evidencia:** `deploy/systemd/caguayo-backend.service` usa `--workers 2`; `backup_job_manager`, WebSocket manager y SSE de logs viven en memoria del proceso; `README` de deploy no advierte.
- **Impacto:** polling de jobs de backup/restore puede consultar otro worker; mensajes WebSocket/SSE dirigidos a otro worker no llegan.
- **Reproducción:** Leer `deploy/systemd/caguayo-backend.service:13` y los gestores en memoria (`backup_job_manager`); no se levantó el servicio.
- **Recomendación:** un solo worker, o estado compartido (p. ej. store/DB/Redis) y adaptación de WebSocket/SSE.

### H-014 — Prueba de cabecera Alembic desactualizada
- **Categoría / naturaleza:** prueba defectuosa/desactualizada
- **Severidad:** Bajo
- **Evidencia:** `backend/tests/test_migration_heads.py` espera `["rrhh_turnos_nocturnos"]`; `alembic heads` real devuelve `rrhh_cap_sin_sesiones_f2`.
- **Impacto:** el test fallará al ejecutarse (no ejecutado por alcance).
- **Reproducción:** Comparar `backend/.venv/bin/alembic heads` (`rrhh_cap_sin_sesiones_f2`) con `backend/tests/test_migration_heads.py` (`rrhh_turnos_nocturnos`).
- **Recomendación:** actualizar expectativa o derivar la cabeza esperada del código; no tocado en esta fase.

### H-015 — CI inconsistente: Ruff fallará, versión pnpm/Node dispar, Android en rama `podman`
- **Categoría / naturaleza:** defecto de CI/deuda
- **Severidad:** Medio
- **Evidencia:** `.github/workflows` revisados; 174 errores Ruff (BE-02); `android-build.yml` triggers `branches: [podman]`; `frontend-build.yml`/`react-build.yml` pnpm 10 + Node 22 frente a pnpm 12.23.0 + Node 24 en `frontend-check.yml`/`pre-contabilidad-diagnostico.yml` y `packageManager` del frontend.
- **Reproducción:** Leer los workflows citados; `ruff` local devolvió 174 errores. No se ejecutaron workflows en GitHub.
- **Recomendación:** unificar versiones (Node 24/pnpm 12.23), corregir triggers Android a `dev`/`pre-contabilidad`, y no ejecutar `ruff` como gate hasta corregir o desactivar reglas acordadas.

### H-016 — Compras desconectadas de inventario y pagos
- **Categoría / naturaleza:** brecha funcional / decisión funcional pendiente
- **Severidad:** Alto
- **Evidencia:** `compra_service.py` sin referencias a `Movimiento`, `Existencia` ni `Pago`; modelo `Pago` solo referencia `Factura`; `Movimiento.id_compra` existe pero no hay creación automática al completar compra.
- **Reproducción:** Leer `compra_service.py` (sin `Movimiento`/`Existencia`/`Pago`) y `models/pago.py` (solo `id_factura`). Prueba dinámica bloqueada.
- **Recomendación:** definir y documentar el flujo compras→recepción→CxP/tesorería; decidir si la recepción seguirá siendo manual por movimientos.

### H-017 — Sin tesorería de caja/banco ni conciliación
- **Categoría / naturaleza:** brecha funcional / requisito pendiente
- **Severidad:** Alto
- **Evidencia:** solo catálogo `Cuenta` y `tipo_pago` texto libre; `Transaccion` vacía; sin conciliación (ECO-31/32).
- **Reproducción:** Leer `models/cuenta.py`, `models/transaccion.py`, `routes/cuentas.py` y búsqueda de conciliación/extractos sin resultados.
- **Recomendación:** definir alcance de tesorería y conciliación antes de la integración contable.

### H-018 — `load_dotenv(override=True)` y default engañoso de `SECRET_KEY`
- **Categoría / naturaleza:** riesgo/deuda
- **Severidad:** Bajo
- **Evidencia:** `main.py:74`; `core/config.py:16` default `"change-me-in-production"` mientras `auth_service.py:40-43` exige la variable de entorno.
- **Reproducción:** Leer `main.py:74` y `core/config.py:16`; no se ejecutó la app ni se leyó `.env`.
- **Recomendación:** no sobrescribir variables del entorno en producción (`override=False`) y eliminar defaults engañosos.

### H-019 — `test_numeric_policy.py` incluye columnas RRHH y `numeric_policy.py` referencia RRHH
- **Categoría / naturaleza:** deuda técnica de separación de módulos (fuera de alcance funcional)
- **Severidad:** Bajo
- **Evidencia:** `src/core/numeric_policy.py:14-16` incluye `empleados`, `nomina_empleados`, `calificaciones`; `tests/test_numeric_policy.py:36-54`.
- **Reproducción:** Leer `src/core/numeric_policy.py:14-16` y `tests/test_numeric_policy.py:36-54`; archivo retirado de la corrida aislada.
- **Recomendación:** separar políticas por dominio si se quiere aislar el módulo RRHH; no se modificó.

### H-020 — `Transaccion` es un modelo vacío
- **Categoría / naturaleza:** deuda técnica
- **Severidad:** Informativo/Bajo
- **Evidencia:** `backend/src/models/transaccion.py` solo define `id_transaccion`, sin columnas ni referencias en servicios revisados.
- **Reproducción:** Leer `backend/src/models/transaccion.py`; solo define `id_transaccion`; `grep` de `Transaccion` sin uso funcional en servicios/rutas.
- **Recomendación:** eliminar o completar según diseño.

### H-021 — Flujos ambiguos y RRHH excluidos impiden cerrar el diagnóstico dinámico
- **Categoría / naturaleza:** limitación de alcance/entorno
- **Severidad:** Alto para el cierre de fase
- **Evidencia:** reglas de exclusión de la guía; ausencia de autorización de DB desechable; cadena Alembic con cabeza RRHH; `conftest.py` con limpieza RRHH.
- **Reproducción:** Ver bloqueos de secciones 16 y 17; evidencia: `alembic heads` y `backend/tests/conftest.py`.
- **Recomendación:** obtener autorización explícita del usuario para una base temporal `initdb` y definir estrategia de aislamiento de migraciones/pruebas.

### H-022 — Divergencia modelos vs DDL en escalas numéricas
- **Categoría / naturaleza:** defecto/riesgo de esquema
- **Severidad:** Alto
- **Evidencia:** `models/pago.py:23` sin `decimal_places/max_digits` vs `alembic/versions/add_pago_table.py` `sa.Numeric(precision=15, scale=2)`; `Factura.monto`/`pago_actual`, `Contrato.monto`, `Compra.total` sin escala en modelo. Combinado con H-006 (`create_all` en base nueva), el tipo real depende de la ruta de creación.
- **Reproducción:** Comparar `models/pago.py:23` con `alembic/versions/add_pago_table.py` y modelos monetarios; confirmación dinámica bloqueada.
- **Recomendación:** declarar `decimal_places=2`/`max_digits` en todos los modelos monetarios y alinear migraciones; prueba de comparación de esquemas en DB temporal.

### H-023 — `PagoService` no registra estado del pago ni impide pagos sobre facturas de tipo/estado inválido
- **Categoría / naturaleza:** defecto confirmado (integridad)
- **Severidad:** Alto
- **Evidencia:** `pago_service.py:11-30`; no comprueba `factura.estado`, `factura.tipo` ni pagos previos en pre-factura; `Factura` no tiene estado de pago.
- **Reproducción:** Leer `pago_service.py:11-30`; prueba de pago sobre factura ANULADA/PREFACTURA bloqueada sin DB. Estático: no se comprueba `estado`/`tipo`.
- **Recomendación:** validar estado/tipo, definir estados de pago/cobro y conciliación con factura.

## 16. Riesgos y dependencias que impiden cerrar pruebas

1. **Ausencia de autorización de base temporal/desechable:** bloquea BE-09..BE-15, DB-02..DB-10, MIG-03..MIG-07, SEC-02/04/07, TST-05/08, ECO dinámicos e INT-09.
2. **Dependencia técnica de importación con RRHH (`main.py`, `api.py`):** bloquea BE-03/BE-05/importaciones de la app y el arranque de prueba.
3. **Cadena Alembic con revisiones RRHH y cabeza RRHH:** MIG-04/MIG-05/MIG-06 no pueden ejecutarse íntegras sin estrategia aprobada; regla crítica de la guía.
4. **`conftest.py` global con escritura sobre RRHH/DB real:** bloquea TST-02/03/04/05 con pytest estándar y hace peligrosa la ejecución local.
5. **Entorno Termux sin JDK/Gradle/SDK Android:** bloquea TST-07; Docker ausente no es requerido en producción.
6. **Acceso a GitHub Actions no autorizado:** bloquea CI-11.
7. **Datos normativos oficiales no consultados:** todas las NORM pendientes.
8. **Flujos de liquidaciones/ETL con dumps cifrados:** excluidos por alcance y sin autorización; ECO-27..30 no evaluados.

## 17. Pruebas no ejecutadas y motivos

| ID(s) | Motivo concreto | Condición para ejecutar |
|---|---|---|
| BE-03, BE-05 | Importación/arranque carga modelos y routers RRHH; exclusión obligatoria | Refactor para aislar registro RRHH o entorno con stub autorizado |
| BE-09..BE-15 | Pruebas dinámicas requieren DB desechable autorizada | Autorización expresa y DB temporal `initdb`/contenedor |
| BE-16 (resto) | Suite pytest usa DB real y hook destructivo RRHH | Conftest aislado + DB desechable |
| DB-02..DB-03, DB-10 | Sin DB temporal/copia autorizada | Igual |
| DB-04..DB-09 (confirmación dinámica) | Solo revisión estática | Igual |
| MIG-03..MIG-07 | Sin DB temporal y cadena con revisiones RRHH | Estrategia aprobada de aislamiento + DB temporal |
| SEC-02, SEC-04, SEC-07 | Requieren entorno aislado | Servidor de prueba con DB sintética |
| TST-05, TST-08 | Igual | Igual |
| TST-07 | Sin Java/Gradle/Android SDK en Termux | Entorno con JDK 17 + SDK o ejecución CI autorizada |
| TST-06 typecheck/build | `tsconfig`/build analizan `features/rrhh` | Configuración que excluya RRHH o autorización para ejecución global |
| CI-11 | Sin integración GitHub autorizada | Autorización/credenciales de consulta `gh` |
| ECO dinámicos y ECO-40 | Sin DB desechable; datos sintéticos | Igual que BE-09 |
| ECO-27, ECO-28, ECO-29, ECO-30 | Excluidos por alcance (RRHH y flujos ambiguos) | Autorización expresa y demostración de independencia (solo 27-29; 30 nunca) |
| INT-09 | Sin instancia temporal autorizada | Autorización de restauración en entorno aislado |
| NORM-01..10 | Sin consulta a fuentes oficiales en esta sesión | Investigación documental/asesoría |

## 18. Conclusión de preparación por módulo incluido

No se emite ninguna conclusión sobre RRHH.

### Ventas / contratos / pre-facturas / facturación
- **Integridad de datos:** parcial; edición sin estado ni bloqueo, numeración por `MAX+1`, cascadas y borrado físico de ítems en actualización; total sin cuantizar explícitamente.
- **Trazabilidad:** insuficiente (sin actor/motivo, sin timestamps completos, sin auditoría; `LoggingMiddleware` desactivado).
- **Reglas de negocio:** aprobación y anulación implementadas con efectos razonables, pero pagos no validan estado/tipo y anulación no revierte pagos.
- **Seguridad:** crítica: mayoría de endpoints de lectura/creación sin auth; escritura con solo token sin rol.
- **Pruebas:** 31 tests puros de redondeo/DJ08 pasan; sin pruebas dinámicas de facturación; `test_prefacturas_factura.py` no ejecutado (requiere DB).
- **Dependencias:** `ExistenciaService`, `SaldoService`, `ProductosEnLiquidacion` (parte excluida), `Pago`.
- **Preparación para integración contable:** **baja** hasta corregir H-001/002/004/005/010/022/023.
- **Bloqueos/evidencia faltante:** DB desechable, pruebas de concurrencia y persistencia.

### Pagos y cobros
- **Integridad:** alta exposición a sobrepago concurrente, moneda incoherente, pagos en facturas anuladas y borrado físico.
- **Trazabilidad:** nula (borrado sin rastro).
- **Reglas:** básicas presentes (≤ pendiente, >0); incompletas.
- **Seguridad:** crítica (sin auth en los 3 endpoints).
- **Pruebas:** bloqueadas.
- **Preparación contable:** **nula/baja**.
- **Bloqueos:** DB desechable y decisiones de estado de pago/reverso.

### Compras / proveedores
- **Integridad:** transiciones básicas correctas; `delete` permite borrar ANULADA/PENDIENTE; no conecta inventario ni pagos/CxP.
- **Trazabilidad:** limitada a fechas creación/actualización.
- **Reglas:** sin efecto sobre stock ni obligaciones.
- **Seguridad:** lectura sin auth, escritura con solo token.
- **Pruebas:** `test_compras_integration.py` no ejecutado (DB).
- **Preparación contable:** **baja**; requiere definición del ciclo compras→recepción→CxP→pago.

### Productos / inventario / movimientos / saldos
- **Integridad:** diseño de saldos derivados bien documentado y con `FOR UPDATE`; fuente de verdad `movimiento` confirmado; riesgo de inconsistencias en `productos.stock`/`item_anexo` no verificadas; movimientos sin idempotencia.
- **Trazabilidad:** sin actor/motivo.
- **Reglas:** confirmación/cancelación revierten efectos (parcialmente verificado estático).
- **Seguridad:** crítica (movimientos 13/13, productos 11/11, existencias 7/7 sin auth).
- **Pruebas:** `test_saldos_service.py`, `test_movimiento_confirm.py`, `test_numeric_policy.py` no ejecutados/no usados en corrida limpia; tests puros de redondeo pasan.
- **Preparación contable:** **media-baja**; la base de reconstrucción de existencias es buena, falta validación dinámica y auditoría.

### Tesorería / cuentas bancarias
- **Integridad:** solo catálogo de cuentas; sin libro de caja/banco ni conciliación.
- **Preparación contable:** **muy baja/insuficiente**; brecha funcional (H-017).

### Servicios / proyectos / facturación de servicios
- **Integridad:** módulo extenso (69 endpoints) con solo 9 con auth; reglas de facturas/pagos de servicio no auditadas a fondo.
- **Seguridad:** crítica.
- **Preparación contable:** **baja** hasta auditoría específica y auth.

### Reportes / DJ08 / fichas de costo
- **Reportes:** mitad sin `verify_auth` según AST; generan PDF/Excel; no verificados con datos sintéticos.
- **DJ08:** lógica de cálculo y DTO cubiertos por tests puros (31 pasan); persistencia/DB no probada; 16/16 endpoints sin auth.
- **Ficha de costo:** confirmada su exclusión de la política de dos decimales; pruebas no ejecutadas por DB/alcance.
- **Preparación contable:** parcial; reportes son base útil pero requieren auth y verificación.

### Integración / mensajería / backups
- **Mensajería/outbox:** implementación correcta con `FOR UPDATE` y reintentos; sin consumidor/dead-letter.
- **Backups/restauración:** diseño robusto con swap y validación; sin prueba de restauración ni evidencia de frecuencia/retención; jobs en memoria con 2 workers.
- **Preparación contable:** media en infraestructura de respaldo; no en integración contable de hechos.

## 19. Plan de siguientes investigaciones y decisiones que requieren al usuario

1. **Autorizar base de datos temporal/desechable** (p. ej. `initdb` en directorio temporal de Termux o contenedor PostgreSQL) con usuario explícito para ejecutar BE-09..BE-15, DB-02..DB-10, MIG-03..MIG-07, SEC-02..SEC-08, TST-05 y ECO dinámicos. Sin esta autorización la fase **no puede cerrarse**.
2. **Decidir estrategia de aislamiento de Alembic/RRHH** para MIG-04..MIG-07 y corregir H-006 (no usar `create_all`+stamp en CI; cadena real con base limpia o rama aislada).
3. **Decidir sobre pruebas y conftest:** refactor de `conftest.py` para no tocar RRHH/DB real y ejecutar `pytest` seguro (H-007).
4. **Priorizar correcciones de seguridad críticas:** H-001 (auth global/RBAC), H-002 (`/usuarios-lista` y `contrasenia_plana`), H-004/H-005/H-023 (integridad de pagos/facturas), H-010 (auditoría), en ramas y PR separados según `AGENTS.md`.
5. **Definir alcance funcional pendiente:** tesorería/caja/conciliación, CxP de compras, multimoneda/conversión, estados de pago y políticas de borrado.
6. **Revisar y corregir CI** (H-015): versiones Node/pnpm, triggers Android, tratamiento de Ruff y de la suite RRHH.
7. **Repetir el diagnóstico** sobre el commit resultante tras las correcciones y sobre `dev` actualizado (la rama está 27 commits detrás de `dev`).
8. **Investigar fuentes normativas oficiales** (sección 14) con responsabilidad designada; no se declara cumplimiento hasta verificarlas.
9. **Decidir sobre los flujos excluidos** (liquidaciones/ETL): si se requiere evaluarlos, documentar su independencia de RRHH y dar autorización expresa; nómina sigue excluida siempre.

**Criterios de cierre de la fase (sección 8 de la guía):** *no se declara la fase cerrada.* Quedan pruebas críticas bloqueadas (integridad económica dinámica, DB real, migraciones, seguridad dinámica y concurrencia) y hallazgos críticos/altos abiertos. Este informe constituye un **diagnóstico parcial** con condiciones pendientes.



## 20. Anexo de comandos y salidas relevantes, censurados

> **Censura aplicada:** no se muestran valores de `.env`, variables de entorno locales, contraseñas, tokens ni cadenas de conexión reales. Las credenciales `postgres/postgres` de CI son valores efímeros definidos en el workflow y se muestran como `<usuario>/<password>` en este anexo. Los comandos de escritura, instalación, conexión a bases y ejecución de suites globales **no se ejecutaron**.

### Anexo A.1 — Entorno, rama y herramientas

| Bloque / ID | Comando o procedimiento | Salida observada (censurada) |
|---|---|---|
| ENV-01 | `uname -a`; `getprop ro.build.version.release`; `getprop ro.product.cpu.abi`; `echo $SHELL`; `pwd` | `Linux localhost 5.4.254-qgki-gea8c3f3383bc ... aarch64 Android 12`; `arm64-v8a`; shell fish; `/data/data/com.termux/files/home/caguayo` |
| ENV-02 | `df -h .`; `head -3 /proc/meminfo` | 51G tamaño, 40G usados, 11G disponibles (79%); MemTotal 3568988 kB; MemFree 156996 kB; MemAvailable 1096236 kB |
| ENV-03 | Bucle de versiones: `git --version`, `python3 --version`, `pip --version`, `uv --version`, `node --version`, `npm --version`, `pnpm --version`, `psql --version`, `command -v bun java gradle docker` | git 2.54.0; Python 3.13.13; pip 26.1.2; uv 0.11.24; node v24.17.0; npm 11.17.0; pnpm 12.23.0; psql (PostgreSQL) 18.2; bun/java/gradle/docker: NO DISPONIBLE |
| ENV-04 | `git status --short --branch`; `git diff --stat`; `git diff --cached --stat` | `## pre-contabilidad...origin/pre-contabilidad` sin cambios ni staged |
| ENV-05 | `git remote -v` (censurado) | `origin https://github.com/alexpoool/caguayo.git` (fetch/push), sin credenciales embebidas |
| ENV-06 | `git branch -vv`; `git branch -r`; conteo de ramas remotas | `* pre-contabilidad fe92733e [origin/pre-contabilidad]`; `origin/dev`, `origin/master`, `origin/pre-contabilidad`; 143 referencias remotas |
| ENV-07 | `git rev-parse HEAD`; `git log -n 15 --oneline --decorate`; `git log -1 --format='%ci %an'` | `fe92733e3b1e1463dee2e92035c3bda188449e9c`; autor Leohf04; fecha `2026-12-16 15:45:15 -0400` |
| ENV-08 | `git rev-list --left-right --count origin/dev...HEAD`; `git rev-list --left-right --count origin/master...HEAD`; `git diff --stat` | vs `origin/dev`: 27 detrás / 13 delante (12 archivos, +3114/-29); vs `origin/master`: 1 detrás / 777 delante (328 archivos) |
| ENV-09 | Listado de primer nivel (sin `.git`, `node_modules`, `.venv`) | `.agents`, `.dev`, `.env`, `.env.example`, `.github`, `.gitignore`, `.pytest_cache`, `.ruff_cache`, `AGENTS.md`, `README.md`, `backend`, `deploy`, `docs`, `etl`, `frontend`, `mobile`, `pyproject.toml`, `scripts`, `uv.lock` |
| ARC-01 | `find` y conteo por componente excluyendo cachés/`node_modules`/`.venv` | backend 534 archivos/42 dirs; frontend 428/135; mobile 111/98; etl 43/8; scripts 20/3; deploy 11/4; docs 28/5; .github 13/2 |

### Anexo A.2 — Verificaciones estáticas y pruebas selectivas

| Bloque / ID | Comando o procedimiento | Salida observada |
|---|---|---|
| BE-01 | `PYTHONDONTWRITEBYTECODE=1 backend/.venv/bin/python` + `ast.parse` sobre 218 archivos no-RRHH de `src` y `main.py` | `archivos analizados: 218`, `errores de sintaxis: 0` |
| BE-02 | `backend/.venv/bin/ruff check src main.py --exclude ... --statistics` (sin `--fix`) | **174 errores**: 79 F401, 69 F841, 8 E402, 8 F811, 5 E712, 2 E711, 2 F821, 1 F541. F821 en `database_service.py:157`; F811 en `dto/__init__.py:400-407` |
| DB-01 | `psql --version`; `command -v postgres initdb pg_ctl pg_isready`; `pg_isready` | psql/postgres 18.2 instalados; `pg_isready` respondió `no response` en socket local 5432 |
| MIG-01 | `backend/.venv/bin/alembic heads` (sin conexión) | `rrhh_cap_sin_sesiones_f2 (head)` — cabeza única |
| TST-04 | Copia aislada en `/data/data/com.termux/files/usr/tmp/opencode/fase1/safe_tests`; `PYTHONDONTWRITEBYTECODE=1 SECRET_KEY=dummy-test-only DATABASE_URL=postgresql://u:p@127.0.0.1:1/none AUTH_DATABASE=none PYTHONPATH=backend backend/.venv/bin/pytest -q -p no:cacheprovider` | `31 passed, 6 warnings` (archivos: `test_decimal.py`, `test_dj08_calculo.py`, `test_dj08_dto.py`). La corrida previa con `test_numeric_policy.py` (35 tests) se descartó por contener aserciones sobre columnas RRHH; no se usa como evidencia |
| TST-06 | `cd frontend && pnpm exec vitest run <lista de 31 archivos test no-RRHH>` | 31 archivos, **138 tests aprobados** (~65 s) |
| TST-06 | `cd frontend && pnpm exec eslint src/features/{ventas,compra,inventario,reportes,terceros,proyectos,dj08,administracion,auth,dashboard} src/services src/utils src/shared --ext ts,tsx --max-warnings 0` | exit 0, sin salida |
| CI-05 / CI-10 | Lectura estática de `.github/workflows/*.yml` | PostgreSQL `postgres:16` efímero; credenciales de servicio (`<usuario>/<password>`) solo en el job; `SECRET_KEY` de CI sintética no productiva; `permissions: contents: read` |

### Anexo A.3 — Comandos NO ejecutados (y motivo)

| Comando / acción | Motivo |
|---|---|
| `pytest` en el repositorio (backend) | `backend/tests/conftest.py` apunta a `DATABASE_URL` real y su hook global ejecuta `DELETE`/`UPDATE` sobre tablas RRHH |
| `alembic current`, `alembic history`, `alembic upgrade heads`, `alembic downgrade` con conexión | Requieren base desechable autorizada y la cadena contiene revisiones RRHH bajo exclusión estricta |
| `uvicorn`, `import main` o prueba de arranque de la app | `main.py` y `routes/api.py` importan modelos/routers RRHH; sin entorno aislado autorizado |
| Pruebas HTTP/dinámicas (BE-09..BE-15, SEC-02/04/07, ECO dinámicos, INT-09) | Sin PostgreSQL temporal/desechable autorizado ni datos sintéticos |
| `pnpm install`, `pnpm typecheck`, `pnpm build` | `tsconfig`/build global incluyen `src/features/rrhh`; no se autorizó ejecución global ni modificar configuración |
| Gradle/Android (`./gradlew testDebugUnitTest assembleDebug`) | Sin Java, Gradle ni Android SDK en el entorno Termux |
| Consultas a GitHub Actions / `gh` / API de GitHub | Sin integración/credenciales autorizadas para CI-11 |
| ETL (`etl/main.py`, dumps cifrados) y flujos de liquidaciones | Excluidos por alcance/no autorizados; no se abrió `etl/dumps/comercial.sql.gpg` |
| Escáner de secretos dedicado (gitleaks/trufflehog) | No instalado; no se instalaron dependencias. Se usó grep/inspección de `git ls-files` |

### Anexo B — Inventario de API incluido (401 handlers)

> Rutas relativas a `/api/v1` (prefijo de `api_router`). La fila 24 (`api.py`, `GET /`) es el endpoint informativo raíz. **No se incluyen rutas RRHH.** Columna **Auth estática** = presencia de referencia a helper de autenticación (`verify_auth`, `require_auth`, `require_funcionalidad`, `_verify_token`, `get_current_user`, `verify_auth_token_only`) dentro del cuerpo del handler según AST; `no` significa ausencia de referencia detectable (no demuestra por sí solo que la ruta sea pública si existiera dependencia/middleware global, pero no se encontró middleware global de auth). Total: 75 handlers de routers con referencia y 325 sin referencia (más el `/` informativo de `api.py`).

| # | Archivo | Método | Ruta (relativa a `/api/v1`) | Línea | Handler | Auth estática |
|---:|---|---|---|---|---|---|
| 1 | administracion.py | GET | `/administracion/cuentas` | administracion.py:29 | `listar_cuentas` | no |
| 2 | administracion.py | POST | `/administracion/cuentas` | administracion.py:38 | `crear_cuenta` | no |
| 3 | administracion.py | GET | `/administracion/cuentas/{cuenta_id}` | administracion.py:46 | `obtener_cuenta` | no |
| 4 | administracion.py | PUT | `/administracion/cuentas/{cuenta_id}` | administracion.py:57 | `actualizar_cuenta` | no |
| 5 | administracion.py | DELETE | `/administracion/cuentas/{cuenta_id}` | administracion.py:69 | `eliminar_cuenta` | no |
| 6 | administracion.py | GET | `/administracion/funcionalidades/catalogo` | administracion.py:79 | `obtener_catalogo_funcionalidades` | sí |
| 7 | administracion.py | POST | `/administracion/funcionalidades/asegurar` | administracion.py:90 | `asegurar_funcionalidades` | sí |
| 8 | administracion.py | GET | `/administracion/funcionalidades` | administracion.py:167 | `listar_funcionalidades` | no |
| 9 | administracion.py | GET | `/administracion/grupos` | administracion.py:177 | `listar_grupos` | no |
| 10 | administracion.py | POST | `/administracion/grupos` | administracion.py:186 | `crear_grupo` | no |
| 11 | administracion.py | GET | `/administracion/grupos/{grupo_id}` | administracion.py:194 | `obtener_grupo` | no |
| 12 | administracion.py | PUT | `/administracion/grupos/{grupo_id}` | administracion.py:205 | `actualizar_grupo` | no |
| 13 | administracion.py | DELETE | `/administracion/grupos/{grupo_id}` | administracion.py:217 | `eliminar_grupo` | no |
| 14 | administracion.py | GET | `/administracion/usuarios` | administracion.py:227 | `listar_usuarios` | no |
| 15 | administracion.py | POST | `/administracion/usuarios` | administracion.py:236 | `crear_usuario` | no |
| 16 | administracion.py | GET | `/administracion/usuarios/{usuario_id}` | administracion.py:254 | `obtener_usuario` | no |
| 17 | administracion.py | PUT | `/administracion/usuarios/{usuario_id}` | administracion.py:265 | `actualizar_usuario` | no |
| 18 | administracion.py | DELETE | `/administracion/usuarios/{usuario_id}` | administracion.py:293 | `eliminar_usuario` | no |
| 19 | anexos.py | GET | `/anexos` | anexos.py:45 | `listar_anexos` | no |
| 20 | anexos.py | GET | `/anexos/{anexo_id}` | anexos.py:110 | `obtener_anexo` | no |
| 21 | anexos.py | POST | `/anexos` | anexos.py:153 | `crear_anexo` | no |
| 22 | anexos.py | POST | `/anexos/{anexo_id}/operaciones` | anexos.py:308 | `operaciones_anexo` | sí |
| 23 | anexos.py | DELETE | `/anexos/{anexo_id}` | anexos.py:536 | `eliminar_anexo` | sí |
| 24 | api.py | GET | `/` | api.py:171 | `api_info` | no |
| 25 | auth.py | POST | `/auth/login` | auth.py:29 | `login` | no |
| 26 | auth.py | POST | `/auth/register` | auth.py:45 | `register` | no |
| 27 | auth.py | POST | `/auth/logout` | auth.py:60 | `logout` | no |
| 28 | auth.py | GET | `/auth/me` | auth.py:78 | `get_current_user` | sí |
| 29 | auth.py | GET | `/auth/funcionalidades` | auth.py:106 | `get_funcionalidades` | no |
| 30 | auth.py | GET | `/auth/buscar-alias/{alias}` | auth.py:121 | `buscar_alias` | no |
| 31 | auth.py | PUT | `/auth/perfil` | auth.py:135 | `actualizar_perfil` | no |
| 32 | backups.py | GET | `/backups/bases-datos` | backups.py:39 | `listar_bases_datos_con_backups` | sí |
| 33 | backups.py | GET | `/backups/bases-datos/{base_datos}/listar` | backups.py:57 | `listar_backups_base_datos` | no |
| 34 | backups.py | POST | `/backups/bases-datos/{base_datos}/crear` | backups.py:74 | `crear_backup_base_datos` | no |
| 35 | backups.py | POST | `/backups/bases-datos/{base_datos}/restaurar` | backups.py:92 | `restaurar_backup_base_datos` | no |
| 36 | backups.py | GET | `/backups/jobs/{job_id}` | backups.py:138 | `obtener_estado_job` | sí |
| 37 | backups.py | DELETE | `/backups/{archivo}` | backups.py:158 | `eliminar_backup` | no |
| 38 | branding.py | GET | `/config/branding` | branding.py:14 | `obtener_branding` | no |
| 39 | categorias.py | GET | `/categorias` | categorias.py:11 | `listar_categorias` | no |
| 40 | categorias.py | POST | `/categorias` | categorias.py:20 | `crear_categoria` | no |
| 41 | categorias.py | GET | `/categorias/{categoria_id}` | categorias.py:28 | `obtener_categoria` | no |
| 42 | categorias.py | PUT | `/categorias/{categoria_id}` | categorias.py:36 | `actualizar_categoria` | no |
| 43 | categorias.py | DELETE | `/categorias/{categoria_id}` | categorias.py:45 | `eliminar_categoria` | no |
| 44 | clientes.py | GET | `/clientes` | clientes.py:15 | `listar_clientes` | no |
| 45 | clientes.py | POST | `/clientes` | clientes.py:56 | `crear_cliente` | no |
| 46 | clientes.py | GET | `/clientes/search` | clientes.py:86 | `buscar_clientes` | no |
| 47 | clientes.py | GET | `/clientes/naturales` | clientes.py:94 | `listar_clientes_naturales` | no |
| 48 | clientes.py | GET | `/clientes/por-ids` | clientes.py:130 | `listar_clientes_por_ids` | no |
| 49 | clientes.py | GET | `/clientes/{cliente_id}` | clientes.py:138 | `obtener_cliente` | no |
| 50 | clientes.py | PUT | `/clientes/{cliente_id}` | clientes.py:150 | `actualizar_cliente` | no |
| 51 | clientes.py | DELETE | `/clientes/{cliente_id}` | clientes.py:179 | `eliminar_cliente` | no |
| 52 | clientes_juridicas.py | GET | `/clientes/juridica` | clientes_juridicas.py:13 | `listar_clientes_juridicos` | no |
| 53 | clientes_juridicas.py | POST | `/clientes/juridica/{cliente_id}` | clientes_juridicas.py:23 | `crear_cliente_juridico` | no |
| 54 | clientes_juridicas.py | GET | `/clientes/juridica/{cliente_id}` | clientes_juridicas.py:39 | `obtener_cliente_juridico` | no |
| 55 | clientes_juridicas.py | PUT | `/clientes/juridica/{cliente_id}` | clientes_juridicas.py:51 | `actualizar_cliente_juridico` | no |
| 56 | clientes_juridicas.py | DELETE | `/clientes/juridica/{cliente_id}` | clientes_juridicas.py:71 | `eliminar_cliente_juridico` | no |
| 57 | clientes_naturales.py | POST | `/clientes/natural/{cliente_id}` | clientes_naturales.py:12 | `crear_cliente_natural` | no |
| 58 | clientes_naturales.py | GET | `/clientes/natural/{cliente_id}` | clientes_naturales.py:28 | `obtener_cliente_natural` | no |
| 59 | clientes_naturales.py | PUT | `/clientes/natural/{cliente_id}` | clientes_naturales.py:40 | `actualizar_cliente_natural` | no |
| 60 | clientes_naturales.py | DELETE | `/clientes/natural/{cliente_id}` | clientes_naturales.py:58 | `eliminar_cliente_natural` | no |
| 61 | clientes_tcp.py | POST | `/clientes/tcp/{cliente_id}` | clientes_tcp.py:12 | `crear_cliente_tcp` | no |
| 62 | clientes_tcp.py | GET | `/clientes/tcp/{cliente_id}` | clientes_tcp.py:28 | `obtener_cliente_tcp` | no |
| 63 | clientes_tcp.py | PUT | `/clientes/tcp/{cliente_id}` | clientes_tcp.py:40 | `actualizar_cliente_tcp` | no |
| 64 | clientes_tcp.py | DELETE | `/clientes/tcp/{cliente_id}` | clientes_tcp.py:58 | `eliminar_cliente_tcp` | no |
| 65 | compras.py | GET | `/compras` | compras.py:19 | `listar_compras` | no |
| 66 | compras.py | GET | `/compras/{id_compra}` | compras.py:46 | `obtener_compra` | no |
| 67 | compras.py | POST | `/compras` | compras.py:61 | `crear_compra` | sí |
| 68 | compras.py | PUT | `/compras/{id_compra}` | compras.py:78 | `actualizar_compra` | sí |
| 69 | compras.py | DELETE | `/compras/{id_compra}` | compras.py:98 | `eliminar_compra` | sí |
| 70 | conexiones.py | GET | `/conexiones` | conexiones.py:37 | `get_conexiones` | no |
| 71 | conexiones.py | POST | `/conexiones/test` | conexiones.py:72 | `test_conexion` | no |
| 72 | configuracion.py | GET | `/configuracion/tipos-contrato` | configuracion.py:52 | `listar_tipos_contrato` | no |
| 73 | configuracion.py | POST | `/configuracion/tipos-contrato` | configuracion.py:61 | `crear_tipo_contrato` | no |
| 74 | configuracion.py | GET | `/configuracion/tipos-contrato/{tipo_id}` | configuracion.py:69 | `obtener_tipo_contrato` | no |
| 75 | configuracion.py | PUT | `/configuracion/tipos-contrato/{tipo_id}` | configuracion.py:80 | `actualizar_tipo_contrato` | no |
| 76 | configuracion.py | DELETE | `/configuracion/tipos-contrato/{tipo_id}` | configuracion.py:92 | `eliminar_tipo_contrato` | no |
| 77 | configuracion.py | GET | `/configuracion/estados-contrato` | configuracion.py:102 | `listar_estados_contrato` | no |
| 78 | configuracion.py | POST | `/configuracion/estados-contrato` | configuracion.py:111 | `crear_estado_contrato` | no |
| 79 | configuracion.py | GET | `/configuracion/estados-contrato/{estado_id}` | configuracion.py:119 | `obtener_estado_contrato` | no |
| 80 | configuracion.py | PUT | `/configuracion/estados-contrato/{estado_id}` | configuracion.py:130 | `actualizar_estado_contrato` | no |
| 81 | configuracion.py | DELETE | `/configuracion/estados-contrato/{estado_id}` | configuracion.py:142 | `eliminar_estado_contrato` | no |
| 82 | configuracion.py | GET | `/configuracion/tipos-clientes` | configuracion.py:153 | `listar_tipos_proveedor` | no |
| 83 | configuracion.py | POST | `/configuracion/tipos-clientes` | configuracion.py:162 | `crear_tipo_proveedor` | no |
| 84 | configuracion.py | GET | `/configuracion/tipos-clientes/{tipo_id}` | configuracion.py:170 | `obtener_tipo_proveedor` | no |
| 85 | configuracion.py | PUT | `/configuracion/tipos-clientes/{tipo_id}` | configuracion.py:181 | `actualizar_tipo_proveedor` | no |
| 86 | configuracion.py | DELETE | `/configuracion/tipos-clientes/{tipo_id}` | configuracion.py:193 | `eliminar_tipo_proveedor` | no |
| 87 | configuracion.py | GET | `/configuracion/tipos-proveedores` | configuracion.py:204 | `listar_tipos_proveedor2` | no |
| 88 | configuracion.py | POST | `/configuracion/tipos-proveedores` | configuracion.py:213 | `crear_tipo_proveedor2` | no |
| 89 | configuracion.py | GET | `/configuracion/tipos-proveedores/{tipo_id}` | configuracion.py:221 | `obtener_tipo_proveedor2` | no |
| 90 | configuracion.py | PUT | `/configuracion/tipos-proveedores/{tipo_id}` | configuracion.py:232 | `actualizar_tipo_proveedor2` | no |
| 91 | configuracion.py | DELETE | `/configuracion/tipos-proveedores/{tipo_id}` | configuracion.py:244 | `eliminar_tipo_proveedor2` | no |
| 92 | configuracion.py | GET | `/configuracion/tipos-convenios` | configuracion.py:255 | `listar_tipos_convenio` | no |
| 93 | configuracion.py | POST | `/configuracion/tipos-convenios` | configuracion.py:264 | `crear_tipo_convenio` | no |
| 94 | configuracion.py | GET | `/configuracion/tipos-convenios/{tipo_id}` | configuracion.py:272 | `obtener_tipo_convenio` | no |
| 95 | configuracion.py | PUT | `/configuracion/tipos-convenios/{tipo_id}` | configuracion.py:283 | `actualizar_tipo_convenio` | no |
| 96 | configuracion.py | DELETE | `/configuracion/tipos-convenios/{tipo_id}` | configuracion.py:295 | `eliminar_tipo_convenio` | no |
| 97 | configuracion.py | GET | `/configuracion/tipos-dependencia` | configuracion.py:306 | `listar_tipos_dependencia` | no |
| 98 | configuracion.py | POST | `/configuracion/tipos-dependencia` | configuracion.py:315 | `crear_tipo_dependencia` | no |
| 99 | configuracion.py | GET | `/configuracion/tipos-dependencia/{tipo_id}` | configuracion.py:336 | `obtener_tipo_dependencia` | no |
| 100 | configuracion.py | PUT | `/configuracion/tipos-dependencia/{tipo_id}` | configuracion.py:347 | `actualizar_tipo_dependencia` | no |
| 101 | configuracion.py | DELETE | `/configuracion/tipos-dependencia/{tipo_id}` | configuracion.py:359 | `eliminar_tipo_dependencia` | no |
| 102 | configuracion.py | GET | `/configuracion/especialidades` | configuracion.py:375 | `listar_especialidades` | no |
| 103 | configuracion.py | POST | `/configuracion/especialidades` | configuracion.py:385 | `crear_especialidad` | no |
| 104 | configuracion.py | GET | `/configuracion/especialidades/{especialidad_id}` | configuracion.py:393 | `obtener_especialidad` | no |
| 105 | configuracion.py | PUT | `/configuracion/especialidades/{especialidad_id}` | configuracion.py:404 | `actualizar_especialidad` | no |
| 106 | configuracion.py | DELETE | `/configuracion/especialidades/{especialidad_id}` | configuracion.py:416 | `desactivar_especialidad` | no |
| 107 | configuracion.py | POST | `/configuracion/especialidades/{especialidad_id}/reactivar` | configuracion.py:428 | `reactivar_especialidad` | no |
| 108 | configuracion.py | GET | `/configuracion/migracion/estado` | configuracion.py:448 | `estado_migracion` | no |
| 109 | configuracion.py | POST | `/configuracion/migracion/analizar` | configuracion.py:454 | `analizar_migracion` | no |
| 110 | configuracion.py | POST | `/configuracion/migracion/ejecutar` | configuracion.py:464 | `ejecutar_migracion` | no |
| 111 | convenios.py | GET | `/convenios` | convenios.py:48 | `listar_convenios` | no |
| 112 | convenios.py | GET | `/convenios/simple` | convenios.py:90 | `listar_convenios_simple` | no |
| 113 | convenios.py | GET | `/convenios/count` | convenios.py:102 | `contar_convenios` | no |
| 114 | convenios.py | GET | `/convenios/{convenioid}` | convenios.py:116 | `obtener_convenio` | no |
| 115 | convenios.py | POST | `/convenios` | convenios.py:133 | `crear_convenio` | no |
| 116 | convenios.py | PATCH | `/convenios/{convenioid}` | convenios.py:185 | `actualizar_convenio` | sí |
| 117 | convenios.py | DELETE | `/convenios/{convenioid}` | convenios.py:222 | `eliminar_convenio` | sí |
| 118 | cuentas.py | GET | `/cuentas` | cuentas.py:12 | `listar_cuentas` | no |
| 119 | cuentas.py | GET | `/cuentas/by-cliente/{id_cliente}` | cuentas.py:22 | `obtener_cuentas_por_cliente` | no |
| 120 | cuentas.py | POST | `/cuentas` | cuentas.py:31 | `crear_cuenta` | no |
| 121 | cuentas.py | GET | `/cuentas/{cuenta_id}` | cuentas.py:43 | `obtener_cuenta` | no |
| 122 | cuentas.py | PUT | `/cuentas/{cuenta_id}` | cuentas.py:55 | `actualizar_cuenta` | no |
| 123 | cuentas.py | DELETE | `/cuentas/{cuenta_id}` | cuentas.py:73 | `eliminar_cuenta` | no |
| 124 | dashboard.py | GET | `/dashboard/stats` | dashboard.py:10 | `get_dashboard_stats` | no |
| 125 | dashboard.py | GET | `/dashboard/trends` | dashboard.py:21 | `get_ventas_trends` | no |
| 126 | dashboard.py | GET | `/dashboard/movimientos-trends` | dashboard.py:35 | `get_movimientos_trends` | no |
| 127 | dependencias.py | GET | `/dependencias` | dependencias.py:88 | `listar_dependencias` | no |
| 128 | dependencias.py | GET | `/dependencias/jerarquia` | dependencias.py:117 | `listar_dependencias_jerarquia` | no |
| 129 | dependencias.py | GET | `/dependencias/bases-de-datos` | dependencias.py:141 | `get_bases_de_datos` | no |
| 130 | dependencias.py | POST | `/dependencias` | dependencias.py:168 | `crear_dependencia` | no |
| 131 | dependencias.py | GET | `/dependencias/cuentas` | dependencias.py:302 | `listar_cuentas_dependencias` | no |
| 132 | dependencias.py | GET | `/dependencias/cuentas/{cuenta_id}` | dependencias.py:344 | `obtener_cuenta_dependencia` | no |
| 133 | dependencias.py | GET | `/dependencias/cuentas/dependencia/{id_dependencia}` | dependencias.py:358 | `obtener_cuentas_por_dependencia` | no |
| 134 | dependencias.py | POST | `/dependencias/cuentas` | dependencias.py:380 | `crear_cuenta_dependencia` | no |
| 135 | dependencias.py | PUT | `/dependencias/cuentas/{cuenta_id}` | dependencias.py:394 | `actualizar_cuenta_dependencia` | no |
| 136 | dependencias.py | DELETE | `/dependencias/cuentas/{cuenta_id}` | dependencias.py:415 | `eliminar_cuenta_dependencia` | no |
| 137 | dependencias.py | GET | `/dependencias/{dependencia_id}` | dependencias.py:433 | `obtener_dependencia` | no |
| 138 | dependencias.py | PUT | `/dependencias/{dependencia_id}` | dependencias.py:463 | `actualizar_dependencia` | no |
| 139 | dependencias.py | DELETE | `/dependencias/{dependencia_id}` | dependencias.py:511 | `eliminar_dependencia` | no |
| 140 | dependencias.py | GET | `/dependencias/tipos` | dependencias.py:542 | `listar_tipos_dependencia` | no |
| 141 | dependencias.py | POST | `/dependencias/tipos` | dependencias.py:552 | `crear_tipo_dependencia` | no |
| 142 | dependencias.py | PUT | `/dependencias/tipos/{tipo_id}` | dependencias.py:561 | `actualizar_tipo_dependencia` | no |
| 143 | dependencias.py | DELETE | `/dependencias/tipos/{tipo_id}` | dependencias.py:574 | `eliminar_tipo_dependencia` | no |
| 144 | dependencias.py | GET | `/dependencias/ubicaciones/provincias` | dependencias.py:584 | `listar_provincias` | no |
| 145 | dependencias.py | GET | `/dependencias/ubicaciones/municipios` | dependencias.py:596 | `listar_municipios` | no |
| 146 | dj08.py | GET | `/dj08/actividades` | dj08.py:46 | `listar_actividades` | no |
| 147 | dj08.py | POST | `/dj08/actividades` | dj08.py:60 | `crear_actividad` | no |
| 148 | dj08.py | PUT | `/dj08/actividades/{id_actividad}` | dj08.py:78 | `actualizar_actividad` | no |
| 149 | dj08.py | DELETE | `/dj08/actividades/{id_actividad}` | dj08.py:101 | `eliminar_actividad` | no |
| 150 | dj08.py | GET | `/dj08/tributos` | dj08.py:115 | `listar_tributos` | no |
| 151 | dj08.py | POST | `/dj08/tributos` | dj08.py:121 | `crear_tributo` | no |
| 152 | dj08.py | PUT | `/dj08/tributos/{id_tributo}` | dj08.py:132 | `actualizar_tributo` | no |
| 153 | dj08.py | DELETE | `/dj08/tributos/{id_tributo}` | dj08.py:146 | `eliminar_tributo` | no |
| 154 | dj08.py | POST | `/dj08/calcular` | dj08.py:158 | `calcular_dj08` | no |
| 155 | dj08.py | POST | `/dj08/exportar-pdf` | dj08.py:176 | `exportar_dj08` | no |
| 156 | dj08.py | GET | `/dj08/declaraciones` | dj08.py:208 | `listar_declaraciones` | no |
| 157 | dj08.py | GET | `/dj08/declaraciones/{id_declaracion}` | dj08.py:223 | `obtener_declaracion` | no |
| 158 | dj08.py | POST | `/dj08/declaraciones` | dj08.py:235 | `guardar_dj` | no |
| 159 | dj08.py | PUT | `/dj08/declaraciones/{id_declaracion}/presentar` | dj08.py:254 | `presentar_declaracion` | no |
| 160 | dj08.py | DELETE | `/dj08/declaraciones/{id_declaracion}` | dj08.py:272 | `eliminar_declaracion` | no |
| 161 | dj08.py | POST | `/dj08/declaraciones/{id_declaracion}/exportar-pdf` | dj08.py:288 | `exportar_declaracion_pdf` | no |
| 162 | existencias.py | GET | `/existencias/anexo/{id_anexo}` | existencias.py:44 | `get_existencias_por_anexo` | no |
| 163 | existencias.py | GET | `/existencias/dependencia/{id_dependencia}` | existencias.py:58 | `get_existencias_por_dependencia` | no |
| 164 | existencias.py | GET | `/existencias/hibridas` | existencias.py:76 | `get_existencias_hibridas` | no |
| 165 | existencias.py | GET | `/existencias/producto/{id_producto}` | existencias.py:93 | `get_existencia_producto` | no |
| 166 | existencias.py | POST | `/existencias/validar` | existencias.py:111 | `validar_disponibilidad` | no |
| 167 | existencias.py | POST | `/existencias/validar-multiples` | existencias.py:127 | `validar_multiple` | no |
| 168 | existencias.py | GET | `/existencias/resumen` | existencias.py:144 | `get_resumen_existencias` | no |
| 169 | fichas_costo.py | GET | `/fichas-costo` | fichas_costo.py:32 | `listar_fichas` | no |
| 170 | fichas_costo.py | GET | `/fichas-costo/producto/{id_producto}/ultima` | fichas_costo.py:51 | `ultima_ficha_por_producto` | no |
| 171 | fichas_costo.py | GET | `/fichas-costo/{id_ficha}` | fichas_costo.py:66 | `obtener_ficha` | no |
| 172 | fichas_costo.py | POST | `/fichas-costo` | fichas_costo.py:74 | `crear_ficha` | no |
| 173 | fichas_costo.py | PUT | `/fichas-costo/{id_ficha}` | fichas_costo.py:90 | `actualizar_ficha` | no |
| 174 | fichas_costo.py | POST | `/fichas-costo/{id_ficha}/exportar` | fichas_costo.py:123 | `exportar_ficha` | no |
| 175 | fichas_costo.py | POST | `/fichas-costo/{id_ficha}/exportar-pdf` | fichas_costo.py:156 | `exportar_ficha_pdf_endpoint` | no |
| 176 | fichas_costo.py | DELETE | `/fichas-costo/{id_ficha}` | fichas_costo.py:181 | `eliminar_ficha` | no |
| 177 | fichas_tarifas.py | GET | `/fichas-tarifas` | fichas_tarifas.py:22 | `listar_tarifas` | no |
| 178 | fichas_tarifas.py | GET | `/fichas-tarifas/{id_tarifa}` | fichas_tarifas.py:36 | `obtener_tarifa` | no |
| 179 | fichas_tarifas.py | POST | `/fichas-tarifas` | fichas_tarifas.py:44 | `crear_tarifa` | no |
| 180 | fichas_tarifas.py | PUT | `/fichas-tarifas/{id_tarifa}` | fichas_tarifas.py:59 | `actualizar_tarifa` | no |
| 181 | fichas_tarifas.py | DELETE | `/fichas-tarifas/{id_tarifa}` | fichas_tarifas.py:75 | `eliminar_tarifa` | no |
| 182 | liquidaciones.py | GET | `/liquidaciones` | liquidaciones.py:24 | `listar_liquidaciones` | no |
| 183 | liquidaciones.py | GET | `/liquidaciones/pendientes` | liquidaciones.py:48 | `listar_liquidaciones_pendientes` | no |
| 184 | liquidaciones.py | GET | `/liquidaciones/liquidadas` | liquidaciones.py:68 | `listar_liquidaciones_liquidadas` | no |
| 185 | liquidaciones.py | GET | `/liquidaciones/cliente/{cliente_id}` | liquidaciones.py:88 | `listar_liquidaciones_por_cliente` | no |
| 186 | liquidaciones.py | GET | `/liquidaciones/productos-pendientes/cliente/{cliente_id}` | liquidaciones.py:101 | `listar_productos_pendientes_por_cliente` | no |
| 187 | liquidaciones.py | GET | `/liquidaciones/productos-anexo/cliente/{cliente_id}` | liquidaciones.py:117 | `listar_items_anexo_con_estado` | no |
| 188 | liquidaciones.py | POST | `/liquidaciones` | liquidaciones.py:133 | `crear_liquidacion` | no |
| 189 | liquidaciones.py | GET | `/liquidaciones/{liquidacion_id}` | liquidaciones.py:152 | `obtener_liquidacion` | no |
| 190 | liquidaciones.py | PUT | `/liquidaciones/{liquidacion_id}` | liquidaciones.py:164 | `actualizar_liquidacion` | sí |
| 191 | liquidaciones.py | POST | `/liquidaciones/{liquidacion_id}/confirmar` | liquidaciones.py:189 | `confirmar_liquidacion` | sí |
| 192 | liquidaciones.py | DELETE | `/liquidaciones/{liquidacion_id}` | liquidaciones.py:214 | `eliminar_liquidacion` | sí |
| 193 | liquidaciones.py | PATCH | `/liquidaciones/{liquidacion_id}/aprobar` | liquidaciones.py:241 | `aprobar_liquidacion` | sí |
| 194 | logger.py | GET | `/logs/stream` | logger.py:15 | `stream_logs` | no |
| 195 | logger.py | GET | `/logs` | logger.py:62 | `get_logs` | no |
| 196 | logger.py | GET | `/logs/stats` | logger.py:122 | `get_log_stats` | no |
| 197 | logger.py | POST | `/logs` | logger.py:179 | `create_log` | no |
| 198 | mensajeria.py | GET | `/mensajeria/capabilities` | mensajeria.py:145 | `messaging_capabilities` | no |
| 199 | mensajeria.py | GET | `/mensajeria/contacts` | mensajeria.py:157 | `buscar_contactos` | no |
| 200 | mensajeria.py | POST | `/mensajeria/conversations` | mensajeria.py:166 | `crear_conversacion` | no |
| 201 | mensajeria.py | GET | `/mensajeria/conversations` | mensajeria.py:177 | `listar_conversaciones` | no |
| 202 | mensajeria.py | GET | `/mensajeria/conversations/{id_conversacion}` | mensajeria.py:199 | `obtener_conversacion` | no |
| 203 | mensajeria.py | PATCH | `/mensajeria/conversations/{id_conversacion}` | mensajeria.py:210 | `actualizar_conversacion` | no |
| 204 | mensajeria.py | GET | `/mensajeria/conversations/{id_conversacion}/participants` | mensajeria.py:225 | `listar_participantes` | no |
| 205 | mensajeria.py | GET | `/mensajeria/conversations/{id_conversacion}/unread` | mensajeria.py:239 | `contar_no_leidos` | no |
| 206 | mensajeria.py | POST | `/mensajeria/conversations/{id_conversacion}/messages` | mensajeria.py:253 | `enviar_mensaje` | no |
| 207 | mensajeria.py | GET | `/mensajeria/conversations/{id_conversacion}/messages` | mensajeria.py:279 | `listar_mensajes` | no |
| 208 | mensajeria.py | PATCH | `/mensajeria/messages/{id_mensaje}/delivered` | mensajeria.py:304 | `marcar_mensaje_entregado` | no |
| 209 | mensajeria.py | PATCH | `/mensajeria/messages/{id_mensaje}/read` | mensajeria.py:319 | `marcar_mensaje_leido` | no |
| 210 | mensajeria.py | POST | `/mensajeria/messages` | mensajeria.py:344 | `publicar_evento_legado` | no |
| 211 | mensajeria_ws.py | WEBSOCKET | `/mensajeria/ws/conversations/{id_conversacion}` | mensajeria_ws.py:84 | `conversacion_websocket` | no |
| 212 | monedas.py | GET | `/monedas` | monedas.py:11 | `listar_monedas` | no |
| 213 | monedas.py | POST | `/monedas` | monedas.py:22 | `crear_moneda` | no |
| 214 | monedas.py | GET | `/monedas/{moneda_id}` | monedas.py:42 | `obtener_moneda` | no |
| 215 | monedas.py | PUT | `/monedas/{moneda_id}` | monedas.py:50 | `actualizar_moneda` | no |
| 216 | monedas.py | DELETE | `/monedas/{moneda_id}` | monedas.py:59 | `eliminar_moneda` | no |
| 217 | movimientos.py | GET | `/movimientos/tipos` | movimientos.py:23 | `listar_tipos_movimiento` | no |
| 218 | movimientos.py | GET | `/movimientos` | movimientos.py:34 | `listar_movimientos` | no |
| 219 | movimientos.py | GET | `/movimientos/pendientes` | movimientos.py:52 | `listar_movimientos_pendientes` | no |
| 220 | movimientos.py | GET | `/movimientos/recepciones-stock` | movimientos.py:66 | `listar_recepciones_stock` | no |
| 221 | movimientos.py | GET | `/movimientos/stock` | movimientos.py:77 | `obtener_stock_producto_dependencia` | no |
| 222 | movimientos.py | GET | `/movimientos/productos-por-dependencia` | movimientos.py:101 | `obtener_productos_por_dependencia` | no |
| 223 | movimientos.py | POST | `/movimientos` | movimientos.py:120 | `crear_movimiento` | no |
| 224 | movimientos.py | POST | `/movimientos/ajuste` | movimientos.py:140 | `crear_ajuste` | no |
| 225 | movimientos.py | GET | `/movimientos/{movimiento_id}` | movimientos.py:221 | `obtener_movimiento` | no |
| 226 | movimientos.py | GET | `/movimientos/{movimiento_id}/origen` | movimientos.py:233 | `obtener_origen_movimiento` | no |
| 227 | movimientos.py | PUT | `/movimientos/{movimiento_id}/confirmar` | movimientos.py:257 | `confirmar_movimiento` | no |
| 228 | movimientos.py | PUT | `/movimientos/{movimiento_id}/cancelar` | movimientos.py:280 | `cancelar_movimiento` | no |
| 229 | movimientos.py | DELETE | `/movimientos/{movimiento_id}` | movimientos.py:297 | `eliminar_movimiento` | no |
| 230 | pagos.py | POST | `/pagos` | pagos.py:12 | `crear_pago` | no |
| 231 | pagos.py | GET | `/pagos/factura/{factura_id}` | pagos.py:26 | `obtener_pagos_por_factura` | no |
| 232 | pagos.py | DELETE | `/pagos/{pago_id}` | pagos.py:38 | `eliminar_pago` | no |
| 233 | productos.py | POST | `/productos` | productos.py:14 | `create_producto` | no |
| 234 | productos.py | GET | `/productos` | productos.py:32 | `read_productos` | no |
| 235 | productos.py | GET | `/productos/search/{nombre}` | productos.py:54 | `search_productos` | no |
| 236 | productos.py | GET | `/productos/anexo/{anexo_id}` | productos.py:59 | `get_productos_by_anexo` | no |
| 237 | productos.py | GET | `/productos/factura/{factura_id}` | productos.py:78 | `get_productos_by_factura` | no |
| 238 | productos.py | GET | `/productos/con-stock` | productos.py:97 | `get_productos_con_stock` | no |
| 239 | productos.py | GET | `/productos/next-codigo/{id_subcategoria}` | productos.py:116 | `next_codigo_producto` | no |
| 240 | productos.py | GET | `/productos/con-stock-item-anexo` | productos.py:128 | `get_productos_con_stock_item_anexo` | no |
| 241 | productos.py | GET | `/productos/{producto_id}` | productos.py:147 | `read_producto` | no |
| 242 | productos.py | PUT | `/productos/{producto_id}` | productos.py:155 | `update_producto` | no |
| 243 | productos.py | DELETE | `/productos/{producto_id}` | productos.py:165 | `delete_producto` | no |
| 244 | productos_en_liquidacion.py | GET | `/productos-en-liquidacion` | productos_en_liquidacion.py:30 | `listar_productos` | no |
| 245 | productos_en_liquidacion.py | GET | `/productos-en-liquidacion/liquidadas` | productos_en_liquidacion.py:49 | `listar_productos_liquidados` | no |
| 246 | productos_en_liquidacion.py | GET | `/productos-en-liquidacion/pendientes` | productos_en_liquidacion.py:68 | `listar_productos_pendientes` | no |
| 247 | productos_en_liquidacion.py | POST | `/productos-en-liquidacion` | productos_en_liquidacion.py:87 | `crear_producto` | no |
| 248 | productos_en_liquidacion.py | GET | `/productos-en-liquidacion/{producto_id}` | productos_en_liquidacion.py:102 | `obtener_producto` | no |
| 249 | productos_en_liquidacion.py | PUT | `/productos-en-liquidacion/{producto_id}` | productos_en_liquidacion.py:116 | `actualizar_producto` | sí |
| 250 | productos_en_liquidacion.py | POST | `/productos-en-liquidacion/{producto_id}/liquidar` | productos_en_liquidacion.py:141 | `liquidar_producto` | sí |
| 251 | productos_en_liquidacion.py | DELETE | `/productos-en-liquidacion/{producto_id}` | productos_en_liquidacion.py:165 | `eliminar_producto` | sí |
| 252 | proyecto_router.py | GET | `/proyecto/` | proyecto_router.py:41 | `obtener_reporte_creadores` | sí |
| 253 | proyecto_router.py | GET | `/proyecto/preview` | proyecto_router.py:95 | `preview_creadores` | sí |
| 254 | reportes_router.py | GET | `/reportes/personas` | reportes_router.py:72 | `listar_personas` | sí |
| 255 | reportes_router.py | GET | `/reportes/productos-item-anexo` | reportes_router.py:99 | `buscar_productos_item_anexo_endpoint` | sí |
| 256 | reportes_router.py | GET | `/reportes/desempeno/terceros` | reportes_router.py:117 | `listar_terceros_informe_desempeno` | sí |
| 257 | reportes_router.py | GET | `/reportes/proveedores-dependencia` | reportes_router.py:137 | `obtener_reporte_proveedores_dependencia` | sí |
| 258 | reportes_router.py | GET | `/reportes/existencias` | reportes_router.py:188 | `obtener_reporte_existencias` | sí |
| 259 | reportes_router.py | GET | `/reportes/movimientos-dependencia` | reportes_router.py:233 | `obtener_reporte_movimientos_dependencia` | sí |
| 260 | reportes_router.py | GET | `/reportes/movimientos-producto` | reportes_router.py:288 | `obtener_reporte_movimientos_producto` | sí |
| 261 | reportes_router.py | GET | `/reportes/clientes` | reportes_router.py:356 | `obtener_reporte_clientes` | sí |
| 262 | reportes_router.py | GET | `/reportes/proyectos` | reportes_router.py:404 | `obtener_reporte_proyectos` | sí |
| 263 | reportes_router.py | GET | `/reportes/desempeno` | reportes_router.py:458 | `obtener_reporte_desempeno` | sí |
| 264 | reportes_router.py | GET | `/reportes/onat` | reportes_router.py:506 | `obtener_reporte_onat` | sí |
| 265 | reportes_router.py | GET | `/reportes/mincult` | reportes_router.py:566 | `obtener_reporte_mincult` | sí |
| 266 | reportes_router.py | GET | `/reportes/liquidaciones` | reportes_router.py:618 | `obtener_reporte_liquidaciones` | sí |
| 267 | reportes_router.py | GET | `/reportes/existencias/preview` | reportes_router.py:676 | `preview_existencias` | sí |
| 268 | reportes_router.py | GET | `/reportes/movimientos-dependencia/preview` | reportes_router.py:714 | `preview_movimientos_dependencia` | sí |
| 269 | reportes_router.py | GET | `/reportes/movimientos-producto/preview` | reportes_router.py:775 | `preview_movimientos_producto` | sí |
| 270 | reportes_router.py | GET | `/reportes/proveedores-dependencia/preview` | reportes_router.py:834 | `preview_proveedores_dependencia` | sí |
| 271 | reportes_router.py | GET | `/reportes/clientes/preview` | reportes_router.py:877 | `preview_clientes` | sí |
| 272 | reportes_router.py | GET | `/reportes/proyectos/preview` | reportes_router.py:912 | `preview_proyectos` | sí |
| 273 | reportes_router.py | GET | `/reportes/desempeno/preview` | reportes_router.py:963 | `preview_desempeno` | sí |
| 274 | reportes_router.py | GET | `/reportes/onat/preview` | reportes_router.py:1012 | `preview_onat` | sí |
| 275 | reportes_router.py | GET | `/reportes/mincult/preview` | reportes_router.py:1067 | `preview_mincult` | sí |
| 276 | reportes_router.py | GET | `/reportes/liquidaciones/preview` | reportes_router.py:1110 | `preview_liquidaciones` | sí |
| 277 | servicios.py | GET | `/servicios` | servicios.py:82 | `get_servicios` | no |
| 278 | servicios.py | GET | `/servicios/{id}` | servicios.py:93 | `get_servicio` | no |
| 279 | servicios.py | POST | `/servicios` | servicios.py:101 | `create_servicio` | no |
| 280 | servicios.py | PUT | `/servicios/{id}` | servicios.py:111 | `update_servicio` | no |
| 281 | servicios.py | DELETE | `/servicios/{id}` | servicios.py:121 | `delete_servicio` | sí |
| 282 | servicios.py | GET | `/proyectos-servicio` | servicios.py:157 | `get_proyectos_servicio` | no |
| 283 | servicios.py | GET | `/proyectos-servicio/{id}` | servicios.py:178 | `get_proyecto` | no |
| 284 | servicios.py | GET | `/proyectos-servicio/cliente/{cliente_id}` | servicios.py:186 | `get_proyectos_by_cliente` | no |
| 285 | servicios.py | GET | `/proyectos-servicio/contrato/{contrato_id}` | servicios.py:195 | `get_proyectos_by_contrato` | no |
| 286 | servicios.py | POST | `/proyectos-servicio` | servicios.py:204 | `create_proyecto` | no |
| 287 | servicios.py | PUT | `/proyectos-servicio/{id}` | servicios.py:214 | `update_proyecto` | no |
| 288 | servicios.py | POST | `/proyectos-servicio/{id}/confirmar` | servicios.py:231 | `confirmar_proyecto_servicio` | no |
| 289 | servicios.py | POST | `/proyectos-servicio/{id}/asignar-contrato` | servicios.py:245 | `asignar_contrato_proyecto_servicio` | no |
| 290 | servicios.py | DELETE | `/proyectos-servicio/{id}` | servicios.py:270 | `delete_proyecto` | sí |
| 291 | servicios.py | GET | `/etapas` | servicios.py:302 | `get_all_etapas` | no |
| 292 | servicios.py | GET | `/etapas/proyecto/{proyecto_id}/paginado` | servicios.py:311 | `get_etapas_by_proyecto_paginado` | no |
| 293 | servicios.py | GET | `/etapas/proyecto/{proyecto_id}` | servicios.py:324 | `get_etapas_by_proyecto` | no |
| 294 | servicios.py | GET | `/etapas/{id}` | servicios.py:331 | `get_etapa` | no |
| 295 | servicios.py | POST | `/etapas` | servicios.py:339 | `create_etapa` | no |
| 296 | servicios.py | PUT | `/etapas/{id}` | servicios.py:344 | `update_etapa` | no |
| 297 | servicios.py | DELETE | `/etapas/{id}` | servicios.py:354 | `delete_etapa` | sí |
| 298 | servicios.py | GET | `/tareas-etapa/etapa/{etapa_id}` | servicios.py:388 | `get_tareas_by_etapa` | no |
| 299 | servicios.py | POST | `/tareas-etapa` | servicios.py:393 | `create_tarea_etapa` | no |
| 300 | servicios.py | PUT | `/tareas-etapa/{id}` | servicios.py:403 | `update_tarea_etapa` | no |
| 301 | servicios.py | DELETE | `/tareas-etapa/{id}` | servicios.py:413 | `delete_tarea_etapa` | sí |
| 302 | servicios.py | GET | `/persona-etapa/etapa/{etapa_id}/clientes` | servicios.py:447 | `get_clientes_by_etapa` | no |
| 303 | servicios.py | GET | `/persona-etapa/etapa/{etapa_id}` | servicios.py:460 | `get_personas_by_etapa` | no |
| 304 | servicios.py | POST | `/persona-etapa` | servicios.py:465 | `create_persona_etapa` | no |
| 305 | servicios.py | PUT | `/persona-etapa/{etapa_id}/{persona_id}/{moneda_id}` | servicios.py:472 | `update_persona_etapa` | sí |
| 306 | servicios.py | DELETE | `/persona-etapa/{etapa_id}/{persona_id}` | servicios.py:497 | `delete_persona_etapa` | sí |
| 307 | servicios.py | GET | `/facturas-servicio` | servicios.py:532 | `get_facturas_servicio` | no |
| 308 | servicios.py | GET | `/facturas-servicio/{id}` | servicios.py:543 | `get_factura_servicio` | no |
| 309 | servicios.py | GET | `/facturas-servicio/etapa/{etapa_id}` | servicios.py:551 | `get_facturas_by_etapa` | no |
| 310 | servicios.py | GET | `/facturas-servicio/etapa/{etapa_id}/validar-pago` | servicios.py:558 | `validar_pago_factura_etapa` | no |
| 311 | servicios.py | POST | `/facturas-servicio` | servicios.py:567 | `create_factura_servicio` | no |
| 312 | servicios.py | PUT | `/facturas-servicio/{id}` | servicios.py:577 | `update_factura_servicio` | no |
| 313 | servicios.py | DELETE | `/facturas-servicio/{id}` | servicios.py:587 | `delete_factura_servicio` | no |
| 314 | servicios.py | GET | `/facturas-servicio/{id}/items` | servicios.py:593 | `get_factura_servicio_items` | no |
| 315 | servicios.py | GET | `/facturas-servicio/{id}/with-items` | servicios.py:600 | `get_factura_servicio_with_items` | no |
| 316 | servicios.py | POST | `/facturas-servicio/{id}/aprobar` | servicios.py:612 | `aprobar_factura_servicio` | no |
| 317 | servicios.py | GET | `/ofertas` | servicios.py:635 | `get_ofertas` | no |
| 318 | servicios.py | GET | `/ofertas/{id}` | servicios.py:649 | `get_oferta` | no |
| 319 | servicios.py | GET | `/ofertas/etapa/{etapa_id}` | servicios.py:657 | `get_ofertas_by_etapa` | no |
| 320 | servicios.py | POST | `/ofertas` | servicios.py:662 | `create_oferta` | no |
| 321 | servicios.py | PUT | `/ofertas/{id}` | servicios.py:675 | `update_oferta` | no |
| 322 | servicios.py | DELETE | `/ofertas/{id}` | servicios.py:688 | `delete_oferta` | no |
| 323 | servicios.py | GET | `/ofertas/{id}/items` | servicios.py:694 | `get_oferta_items` | no |
| 324 | servicios.py | GET | `/ofertas/{id}/with-items` | servicios.py:699 | `get_oferta_with_items` | no |
| 325 | servicios.py | POST | `/ofertas/{id}/confirmar` | servicios.py:707 | `confirmar_oferta` | no |
| 326 | servicios.py | GET | `/pagos-factura-servicio/factura/{factura_id}` | servicios.py:737 | `get_pagos_by_factura` | no |
| 327 | servicios.py | POST | `/pagos-factura-servicio` | servicios.py:746 | `create_pago_factura` | no |
| 328 | servicios.py | DELETE | `/pagos-factura-servicio/{id}` | servicios.py:755 | `delete_pago_factura` | sí |
| 329 | servicios.py | GET | `/persona-liquidacion` | servicios.py:789 | `get_liquidaciones` | no |
| 330 | servicios.py | GET | `/persona-liquidacion/pagos/etapa/{id_etapa}` | servicios.py:800 | `get_pagos_disponibles_etapa` | no |
| 331 | servicios.py | GET | `/persona-liquidacion/disponible` | servicios.py:811 | `get_disponible_liquidar` | no |
| 332 | servicios.py | GET | `/persona-liquidacion/validar/{id_etapa}/{id_persona}` | servicios.py:828 | `validar_liquidar_persona` | no |
| 333 | servicios.py | GET | `/persona-liquidacion/etapa/{id_etapa}/persona/{id_persona}` | servicios.py:843 | `get_liquidaciones_by_etapa_persona` | no |
| 334 | servicios.py | GET | `/persona-liquidacion/persona/{id_persona}` | servicios.py:856 | `get_liquidaciones_by_persona` | no |
| 335 | servicios.py | GET | `/persona-liquidacion/{id}` | servicios.py:867 | `get_liquidacion` | no |
| 336 | servicios.py | POST | `/persona-liquidacion` | servicios.py:875 | `create_liquidacion` | no |
| 337 | servicios.py | PUT | `/persona-liquidacion/{id}` | servicios.py:887 | `update_liquidacion` | no |
| 338 | servicios.py | POST | `/persona-liquidacion/{id}/confirmar` | servicios.py:899 | `confirmar_liquidacion` | no |
| 339 | servicios.py | DELETE | `/persona-liquidacion/{id}` | servicios.py:919 | `delete_liquidacion` | sí |
| 340 | servicios.py | GET | `/certificaciones` | servicios.py:955 | `get_certificaciones` | no |
| 341 | servicios.py | GET | `/certificaciones/etapa/{id_etapa}` | servicios.py:966 | `get_certificaciones_by_etapa` | no |
| 342 | servicios.py | GET | `/certificaciones/{id}` | servicios.py:973 | `get_certificacion` | no |
| 343 | servicios.py | POST | `/certificaciones` | servicios.py:981 | `create_certificacion` | no |
| 344 | servicios.py | PUT | `/certificaciones/{id}` | servicios.py:988 | `update_certificacion` | no |
| 345 | servicios.py | DELETE | `/certificaciones/{id}` | servicios.py:998 | `delete_certificacion` | sí |
| 346 | subcategorias.py | POST | `/subcategorias` | subcategorias.py:13 | `create_subcategoria` | no |
| 347 | subcategorias.py | GET | `/subcategorias` | subcategorias.py:21 | `listar_subcategorias` | no |
| 348 | subcategorias.py | GET | `/subcategorias/{subcategoria_id}` | subcategorias.py:30 | `obtener_subcategoria` | no |
| 349 | subcategorias.py | PUT | `/subcategorias/{subcategoria_id}` | subcategorias.py:38 | `actualizar_subcategoria` | no |
| 350 | subcategorias.py | DELETE | `/subcategorias/{subcategoria_id}` | subcategorias.py:47 | `eliminar_subcategoria` | no |
| 351 | tipos_cuenta.py | GET | `/tipos-cuenta` | tipos_cuenta.py:12 | `listar_tipos_cuenta` | no |
| 352 | tipos_cuenta.py | POST | `/tipos-cuenta` | tipos_cuenta.py:17 | `crear_tipo_cuenta` | no |
| 353 | tipos_cuenta.py | PUT | `/tipos-cuenta/{tipo_id}` | tipos_cuenta.py:26 | `actualizar_tipo_cuenta` | no |
| 354 | tipos_cuenta.py | DELETE | `/tipos-cuenta/{tipo_id}` | tipos_cuenta.py:38 | `eliminar_tipo_cuenta` | no |
| 355 | tipos_entidad.py | GET | `/tipos-entidad` | tipos_entidad.py:13 | `listar_tipos_entidad` | no |
| 356 | tipos_entidad.py | POST | `/tipos-entidad` | tipos_entidad.py:21 | `crear_tipo_entidad` | no |
| 357 | tipos_entidad.py | GET | `/tipos-entidad/{tipo_entidad_id}` | tipos_entidad.py:35 | `obtener_tipo_entidad` | no |
| 358 | tipos_entidad.py | PUT | `/tipos-entidad/{tipo_entidad_id}` | tipos_entidad.py:47 | `actualizar_tipo_entidad` | no |
| 359 | tipos_entidad.py | DELETE | `/tipos-entidad/{tipo_entidad_id}` | tipos_entidad.py:65 | `eliminar_tipo_entidad` | no |
| 360 | usuarios_lista.py | GET | `/usuarios-lista` | usuarios_lista.py:95 | `listar_usuarios` | sí |
| 361 | usuarios_lista.py | GET | `/usuarios-lista/dependencias` | usuarios_lista.py:146 | `listar_dependencias` | sí |
| 362 | usuarios_lista.py | GET | `/usuarios-lista/grupos` | usuarios_lista.py:166 | `listar_grupos` | sí |
| 363 | usuarios_lista.py | POST | `/usuarios-lista` | usuarios_lista.py:186 | `crear_usuario` | sí |
| 364 | usuarios_lista.py | PUT | `/usuarios-lista/{id_usuario}` | usuarios_lista.py:248 | `actualizar_usuario` | sí |
| 365 | usuarios_lista.py | DELETE | `/usuarios-lista/{id_usuario}` | usuarios_lista.py:322 | `eliminar_usuario` | sí |
| 366 | ventas.py | GET | `/ventas` | ventas.py:18 | `listar_ventas` | no |
| 367 | ventas.py | GET | `/ventas/{id_venta}` | ventas.py:45 | `obtener_venta` | no |
| 368 | ventas.py | POST | `/ventas` | ventas.py:60 | `crear_venta` | sí |
| 369 | ventas.py | PUT | `/ventas/{id_venta}` | ventas.py:77 | `actualizar_venta` | sí |
| 370 | ventas.py | DELETE | `/ventas/{id_venta}` | ventas.py:97 | `eliminar_venta` | sí |
| 371 | ventas_operaciones.py | POST | `/contratos` | ventas_operaciones.py:48 | `crear_contrato` | no |
| 372 | ventas_operaciones.py | GET | `/contratos` | ventas_operaciones.py:70 | `obtener_contratos` | no |
| 373 | ventas_operaciones.py | GET | `/contratos/{contrato_id}` | ventas_operaciones.py:90 | `obtener_contrato` | no |
| 374 | ventas_operaciones.py | GET | `/contratos/{contrato_id}/items-disponibles` | ventas_operaciones.py:102 | `obtener_items_disponibles` | no |
| 375 | ventas_operaciones.py | PUT | `/contratos/{contrato_id}` | ventas_operaciones.py:117 | `actualizar_contrato` | sí |
| 376 | ventas_operaciones.py | DELETE | `/contratos/{contrato_id}` | ventas_operaciones.py:138 | `eliminar_contrato` | sí |
| 377 | ventas_operaciones.py | POST | `/suplementos` | ventas_operaciones.py:170 | `crear_suplemento` | sí |
| 378 | ventas_operaciones.py | GET | `/suplementos/contrato/{contrato_id}` | ventas_operaciones.py:188 | `obtener_suplementos_por_contrato` | no |
| 379 | ventas_operaciones.py | GET | `/suplementos` | ventas_operaciones.py:203 | `obtener_suplementos` | no |
| 380 | ventas_operaciones.py | GET | `/suplementos/{suplemento_id}` | ventas_operaciones.py:219 | `obtener_suplemento` | no |
| 381 | ventas_operaciones.py | PUT | `/suplementos/{suplemento_id}` | ventas_operaciones.py:231 | `actualizar_suplemento` | sí |
| 382 | ventas_operaciones.py | DELETE | `/suplementos/{suplemento_id}` | ventas_operaciones.py:252 | `eliminar_suplemento` | sí |
| 383 | ventas_operaciones.py | POST | `/facturas` | ventas_operaciones.py:284 | `crear_factura` | no |
| 384 | ventas_operaciones.py | GET | `/facturas` | ventas_operaciones.py:304 | `obtener_facturas` | no |
| 385 | ventas_operaciones.py | GET | `/facturas/contrato/{contrato_id}` | ventas_operaciones.py:319 | `obtener_facturas_por_contrato` | no |
| 386 | ventas_operaciones.py | POST | `/facturas/{factura_id}/aprobar` | ventas_operaciones.py:335 | `aprobar_factura` | sí |
| 387 | ventas_operaciones.py | GET | `/facturas/{factura_id}` | ventas_operaciones.py:366 | `obtener_factura` | no |
| 388 | ventas_operaciones.py | PUT | `/facturas/{factura_id}` | ventas_operaciones.py:378 | `actualizar_factura` | sí |
| 389 | ventas_operaciones.py | DELETE | `/facturas/{factura_id}` | ventas_operaciones.py:399 | `eliminar_factura` | sí |
| 390 | ventas_operaciones.py | POST | `/ventas-efectivo` | ventas_operaciones.py:431 | `crear_venta_efectivo` | no |
| 391 | ventas_operaciones.py | GET | `/ventas-efectivo` | ventas_operaciones.py:452 | `obtener_ventas_efectivo` | no |
| 392 | ventas_operaciones.py | GET | `/ventas-efectivo/{venta_id}` | ventas_operaciones.py:468 | `obtener_venta_efectivo` | no |
| 393 | ventas_operaciones.py | PUT | `/ventas-efectivo/{venta_id}` | ventas_operaciones.py:480 | `actualizar_venta_efectivo` | sí |
| 394 | ventas_operaciones.py | POST | `/ofertas-tienda` | ventas_operaciones.py:513 | `crear_oferta_tienda` | no |
| 395 | ventas_operaciones.py | GET | `/ofertas-tienda` | ventas_operaciones.py:532 | `obtener_ofertas_tienda` | no |
| 396 | ventas_operaciones.py | GET | `/ofertas-tienda/contrato/{contrato_id}` | ventas_operaciones.py:553 | `obtener_ofertas_tienda_por_contrato` | no |
| 397 | ventas_operaciones.py | GET | `/ofertas-tienda/{oferta_id}` | ventas_operaciones.py:571 | `obtener_oferta_tienda` | no |
| 398 | ventas_operaciones.py | PUT | `/ofertas-tienda/{oferta_id}` | ventas_operaciones.py:583 | `actualizar_oferta_tienda` | sí |
| 399 | ventas_operaciones.py | DELETE | `/ofertas-tienda/{oferta_id}` | ventas_operaciones.py:608 | `eliminar_oferta_tienda` | sí |
| 400 | ventas_operaciones.py | POST | `/ofertas-tienda/{oferta_id}/convertir` | ventas_operaciones.py:635 | `convertir_oferta_tienda` | sí |
| 401 | ventas_operaciones.py | DELETE | `/ventas-efectivo/{venta_id}` | ventas_operaciones.py:676 | `eliminar_venta_efectivo` | sí |


<!-- FIN_INFORME -->
