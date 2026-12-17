# Resultados de la prueba — Fase 1 (revisión corregida)

- **Proyecto:** ERP Caguayo / ITEMLI
- **Rama:** `pre-contabilidad`
- **HEAD de esta revisión:** `a32c98dca14496ce7aad75d83e412415c528e740`
- **Commit histórico del código probado:** `9fdd46f21a4a2b8d3b68998bcb06f8a84066a665`
- **Commit histórico del informe de la ronda 2:** `6c1339627ca48b3a4eaa288201b727a406320b0c` (solo documentación)
- **Fecha de esta revisión:** 2026-12-17 (UTC-05:00)
- **Entorno:** Android 12, Termux, `arm64-v8a`; PostgreSQL 18.2; Python 3.13; Git 2.54.
- **Estado del árbol al iniciar la revisión:** limpio y sincronizado con `origin/pre-contabilidad`.
- **Naturaleza de esta revisión:** auditoría documental y estática del informe anterior, más una prueba HTTP aislada del router de pagos, sin base de datos y sin importar módulos fuera de alcance. No se ejecutó la suite ni la app completa.
- **Archivo modificado:** únicamente este documento.

Esta versión sustituye el contenido anterior de este mismo archivo. Se eliminaron de la narrativa y de las estadísticas los módulos y flujos fuera de alcance. Los resultados históricos que se conservan se identifican expresamente como tales y no se presentan como evidencia limpia de la Fase 1.

## 1. Ficha de ejecución y commit

| Campo | Valor |
|---|---|
| Bloque auditado | Fase 1 completa, con evidencia histórica parcial |
| Rama | `pre-contabilidad` |
| HEAD de la revisión | `a32c98dca14496ce7aad75d83e412415c528e740` |
| Código de aplicación probado históricamente | `9fdd46f21a4a2b8d3b68998bcb06f8a84066a665` |
| Diferencia de código desde el commit probado | Sin cambios de aplicación; los commits posteriores solo agregan documentación |
| Fecha histórica de ejecución | 2026-12-16, Bloque 1 a las 12:08; ronda 2 entre 12:25 y 14:03 (UTC-05:00) |
| Pruebas dinámicas nuevas | Una prueba HTTP aislada de las 3 rutas de pagos el 2026-12-17 (script temporal, sin DB ni módulos fuera de alcance) |
| Alcance de la prueba aislada | Router real de pagos en app FastAPI mínima; `get_session` sustituido por HTTP 418 centinela; sin auth global ni base de datos |
| Pruebas dinámicas históricas | Backend por archivos, migraciones y ETL en PostgreSQL desechable; validez parcial |
| Base de datos | PostgreSQL 18.2 desechable en puerto temporal; no se usó la base real |
| Autorización para un nuevo entorno aislado | No otorgada; la prueba aislada no abrió base de datos ni ejecutó la app completa |
| Resultado global | Fase 1 **no cerrada**; diagnóstico parcial |
| Archivos de aplicación, tests, configuración o workflows modificados | Ninguno |

La revisión actual se limitó a leer código y documentos, recalcular la tabla histórica, verificar hallazgos por inspección estática y ejecutar una prueba HTTP aislada del router de pagos. No se ejecutó `pytest`, no se abrió una base de datos y no se levantó un servidor.

## 2. Alcance y exclusiones

### 2.1 Exclusión absoluta de RRHH

RRHH está fuera del alcance de esta fase. **No se inspeccionó, ejecutó, contó, describió ni utilizó** código, datos, pruebas, hooks, migraciones, reglas, workflows ni resultados de RRHH. Tampoco se incorporaron estadísticas, inventarios ni conclusiones de RRHH. Las filas y afirmaciones correspondientes fueron eliminadas de este informe.

### 2.2 Exclusión de liquidaciones, personas y nómina

Los flujos de liquidaciones y personas quedan **excluidos por alcance** mientras no se demuestre técnicamente su independencia de RRHH y el usuario autorice expresamente su evaluación. La nómina queda excluida en todos los casos.

En consecuencia:

- No se usan los resultados de los archivos dedicados a liquidaciones o personas: `tests/test_liquidacion_validation.py`, `tests/test_persona_liquidacion_numero.py` y `tests/test_productos_liquidacion_codigo.py`.
- Los archivos mixtos que contienen casos de esos flujos se conservan solo como observación histórica; sus totales no se computan como evidencia limpia.
- No se ejecutó ni se reproduce el ETL vinculado a liquidaciones o personas.

### 2.3 Otras exclusiones y bloqueos

| Elemento | Tratamiento | Motivo |
|---|---|---|
| RRHH | Excluido absolutamente | Fuera del alcance de la preparación contable |
| Liquidaciones y personas | Excluido por alcance | Falta demostrar independencia y obtener autorización |
| Nómina | Excluido absolutamente | Fuera del alcance |
| ETL de liquidaciones o personas | Excluido | Depende de flujos excluidos |
| Prueba HTTP aislada de pagos | Ejecutada sin base de datos | Router real en app FastAPI mínima; `get_session` sustituido por 418 centinela |
| Prueba negativa contra la app completa | Bloqueada | Requiere entorno desechable y arnés aislado |
| Frontend | No ejecutado | Sin corrida en esta revisión |
| Android | Bloqueado | Java, Gradle y SDK ausentes en Termux |
| CI remoto | Bloqueado | Sin acceso ni autorización a GitHub Actions |
| Restauración y recuperación | No ejecutado | Sin entorno temporal autorizado |

### 2.4 Tratamiento del historial

La tabla histórica por archivo incluía archivos fuera de alcance. Esos archivos se eliminaron de este informe y no se contabilizan. Los archivos dedicados a liquidaciones o personas también se excluyeron. Lo que queda se presenta en la sección 5.8 y se recalcula en la sección 6.

## 3. Resumen ejecutivo

**La Fase 1 no está cerrada.** Existe un diagnóstico parcial, con evidencia histórica útil pero no admisible como corrida limpia, y con validaciones críticas todavía bloqueadas en la app completa.

Estado resumido:

- **Bloque 1:** aprobado. El repositorio, la rama y el commit histórico están identificados; el árbol estaba limpio.
- **Bloques 2 a 6:** parciales. Hay inventario, inspección estática y resultados históricos, pero faltan pruebas clave y la corrida histórica no cumple el aislamiento exigido.
- **Bloques 7 y 8:** pendientes. No hay evidencia de la matriz de integridad económica ni de recuperación e idempotencia.

Hallazgos principales:

1. **Crítico:** las tres rutas de pagos no tienen autenticación declarada ni verificación imperativa. Es un defecto confirmado por inspección estática y por una prueba HTTP aislada: las tres alcanzaron el handler sin auth. La prueba contra la app completa sigue bloqueada.
2. **Alto:** el servicio de pagos no bloquea la fila de la factura, no valida moneda ni estado y borra pagos físicamente. El riesgo de sobrepago o pérdida de trazabilidad no está probado dinámicamente.
3. **Alto:** la ruta de base nueva crea las tablas desde los modelos y marca la cabeza de Alembic, sin recorrer la cadena histórica. Los defaults de servidor y constraints pueden diferir del esquema migrado.
4. **Alto:** dos pruebas de registro codifican nombre de base, host y puerto, y usan conexión directa. Sin aislamiento estricto pueden apuntar a una base real.
5. **Medio:** el preview de movimientos por dependencia calcula `total_entradas` y `total_salidas`, pero no los devuelve en la respuesta.
6. **Medio:** varios fallos históricos son defectos de prueba o de fixture, no defectos funcionales. Entre ellos: importación de un símbolo inexistente, firma desactualizada, expectativa incorrecta sobre `factor` y expectativa incorrecta sobre `PATCH`.

Correcciones relevantes frente al informe anterior:

- No se presentan estadísticas ni inventarios de RRHH.
- El hallazgo sobre `TipoMovimiento.factor` se corrige: DTO y modelo usan `int`; la prueba espera `Decimal` por error.
- El hallazgo sobre la cabeza de migraciones se corrige: es una expectativa desactualizada de dos pruebas, no un defecto funcional demostrado.
- El fallo de `PATCH /anexos/1` se corrige: 405 es una respuesta válida para un método no implementado; no demuestra un fallo de autorización.
- El fallo de `test_solicitudes_total_header` se corrige: es una importación obsoleta, no un defecto del endpoint.
- El fallo de `test_reporte_buscar_productos_item_anexo` se corrige: es una prueba y un fixture desactualizados, no un defecto del servicio.
- El fallo del preview de movimientos se confirma como defecto de código: los totales se calculan y se omiten de la respuesta.

## 4. Estado real de los ocho bloques

| Bloque | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|
| 1. Entorno y repositorio | Aprobado | ENV-01 a ENV-09; HEAD y árbol verificados | — | Repetir ficha si cambia el entorno |
| 2. Arquitectura | Parcial | Inventario y tecnologías inspeccionados | ARC-06 y ARC-10 sin completar | Auditoría de dependencias y documentación |
| 3. Backend | Parcial, con fallos | Compilación e importación históricas; suite por archivos | Varios fallos son de prueba/fixture; H-005 es de código | Corrida limpia y triage definitivo |
| 4. Base de datos y migraciones | Parcial | PostgreSQL 18.2; una cabeza; ruta de base nueva | H-004: base nueva desde metadata y `stamp` | Ruta histórica, comparación y constraints |
| 5. Seguridad | Parcial, riesgo crítico | Inspección de rutas y prueba HTTP aislada (3/3 sin auth) | H-001: pagos sin autenticación | Prueba contra app completa y matriz negativa |
| 6. Pruebas y CI/CD | Parcial | Suite histórica, inventario de workflows | H-002, H-014, H-015 | Suite limpia, frontend, Android y CI |
| 7. Integridad económica | Pendiente | Sin matriz ECO ejecutada | — | Autorizar datos sintéticos y base desechable |
| 8. Integración y recuperación | Pendiente | Solo pruebas unitarias de mensajería | No hay prueba de recuperación | Entorno de restauración y pruebas de fallo |

## 5. Resultados detallados por prueba

### 5.1 Bloque 1 — ENV-01 a ENV-09

| ID | Prueba | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|---|
| ENV-01 | Sistema y arquitectura | Aprobada | Android 12, `arm64-v8a`, kernel Linux 5.4 | — | — |
| ENV-02 | Recursos | Aprobada | 51G totales, 11G disponibles; 3.4GiB de RAM | Memoria limitada para la suite completa | Repetir en entorno con más recursos |
| ENV-03 | Herramientas | Aprobada | Git, Python, Node, psql, PostgreSQL y Ruff presentes | Faltan Java, Gradle, SDK, Docker y Podman | CI para Android y contenedores |
| ENV-04 | Estado Git | Aprobada | Rama `pre-contabilidad`, árbol limpio al iniciar | — | — |
| ENV-05 | Remotos | Aprobada | `origin` configurado; sin credenciales embebidas | — | — |
| ENV-06 | Ramas | Aprobada | Rama de trabajo y referencias remotas presentes | No existe rama local `master` | Usar `origin/master` |
| ENV-07 | Historial | Aprobada | HEAD histórico `9fdd46f2`; HEAD actual `a32c98dc` | Los commits posteriores son documentales | — |
| ENV-08 | Diferencias | Aprobada | Comparaciones contra `dev` y `origin/dev` registradas | `dev` local desactualizada | Actualizar antes de integrar |
| ENV-09 | Árbol | Aprobada | `backend`, `frontend`, `mobile`, `docs`, `etl`, `scripts`, `deploy` y workflows presentes | — | — |

### 5.2 Bloque 2 — ARC-01 a ARC-10

| ID | Prueba | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|---|
| ARC-01 | Inventario de carpetas | Parcial | Estructura de componentes verificada | No se reproducen conteos globales que incluyan módulos fuera de alcance | Inventario solo de módulos incluidos |
| ARC-02 | Tecnologías | Aprobada | FastAPI, SQLModel, SQLAlchemy, Alembic, React, Vite, Kotlin y Compose | Ruff local menor que el requisito declarado | Alinear versión de Ruff |
| ARC-03 | Puntos de entrada | Aprobada | `backend/main.py` monta la API y CORS; app importada | El total global de rutas no se usa | — |
| ARC-04 | Capas backend | Aprobada con reservas | Rutas, DTO, servicios, repositorios y modelos separados | No se midió uniformidad real entre módulos | Muestreo de flujos |
| ARC-05 | Módulos de negocio | Parcial | Rutas de ventas, compras, pagos, movimientos, reportes y contratos | Inventario de módulos incluidos incompleto | Completar catálogo sin módulos excluidos |
| ARC-06 | Dependencias cruzadas | Requiere análisis | Sin inventario completo | Riesgo de acoplamiento no medido | Rastrear imports y llamadas |
| ARC-07 | Configuración | Aprobada, sin secretos | Variables de entorno inventariadas por nombre | `SECRET_KEY` es obligatoria al importar auth | Revisar configuración de despliegue |
| ARC-08 | Servicios externos | Aprobada, inventario | PostgreSQL, mensajería/Outbox, WebSocket y backups | No se ejecutaron contenedores; ETL queda fuera de alcance | Probar en CI |
| ARC-09 | Ejecución y despliegue | Parcial | Workflows y scripts presentes | Sin despliegue ejecutado | Validar en entorno controlado |
| ARC-10 | Documentación | Requiere análisis | Sin comparación exhaustiva | Discrepancias no medidas | Comparar documentación y código |

### 5.3 Bloque 3 — BE-01 a BE-16

| ID | Prueba | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|---|
| BE-01 | Sintaxis Python | No admisible como evidencia limpia | Compilación histórica global | Incluyó rutas fuera de alcance | Reejecutar sobre selección incluida |
| BE-02 | Linter | No admisible como evidencia limpia | Ruff histórico global | Los conteos incluyen rutas fuera de alcance | Reejecutar sobre archivos incluidos |
| BE-03 | Importaciones | Parcial, con fallo | App importada; fallo en `test_solicitudes_total_header` | H-008: símbolo obsoleto en la prueba | Corregir prueba |
| BE-04 | Configuración | Aprobada, prueba aislada | Carga con variables de prueba | — | — |
| BE-05 | Arranque | Parcial | App y cliente de pruebas arrancaron | Sin servidor independiente | Prueba de arranque dedicada |
| BE-06 | Manejo de errores | Parcial | `test_error_handling` histórico aprobado; auth con 1 fallo | H-011: expectativa incorrecta de 405 | Ajustar prueba |
| BE-07 | Transacciones | Requiere análisis | Inspección estática de pagos | H-016: sin bloqueo, moneda/estado ni borrado lógico | Pruebas de concurrencia |
| BE-08 | Validación | Parcial, con fallos | Contratos DTO/modelo | H-007: expectativa errónea sobre `factor` | Corregir prueba o política |
| BE-09 | Entrada válida | Parcial | Suite histórica | Sin corrida limpia | Reejecutar |
| BE-10 | Entrada inválida | Parcial | Suite histórica | Sin corrida limpia | Reejecutar |
| BE-11 | Duplicados | Parcial | Suite histórica | Sin corrida limpia | Reejecutar |
| BE-12 | Permisos | Pendiente | Sin matriz | — | Autorizar entorno |
| BE-13 | Rollback | Pendiente | Sin prueba | — | Autorizar entorno |
| BE-14 | Fallo entre pasos | Pendiente | Sin prueba | — | Autorizar entorno |
| BE-15 | Estados terminales | Pendiente | Sin matriz | — | Autorizar entorno |
| BE-16 | Regresión | Parcial | 45 archivos históricos no excluidos | H-002: hook global fuera de alcance | Corrida limpia |

### 5.4 Bloque 4 — DB-01 a DB-10 y MIG-01 a MIG-08

| ID | Prueba | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|---|
| DB-01 | Motor y versión | Aprobada | PostgreSQL 18.2 cliente y servidor | — | — |
| DB-02 | Conexión | Aprobada | Conexión a base desechable temporal | Sin credenciales divulgadas | — |
| DB-03 | Esquemas y tablas | Parcial | Base nueva creada desde modelos | El conteo global incluye objetos fuera de alcance y no se reproduce | Inventario solo incluido |
| DB-04 | Relaciones | No ejecutada | Sin inventario de PK/FK/UNIQUE/CHECK | — | Autorizar base desechable |
| DB-05 | Índices | No ejecutada | Sin inventario | — | Autorizar base desechable |
| DB-06 | Nulabilidad/defaults | No ejecutada | Sin comparación modelo/esquema | H-006 sugiere diferencias de defaults | Comparar |
| DB-07 | Tipos numéricos | Parcial | Política numérica y modelos revisados | `factor` es entero discreto; la prueba espera Decimal | Corregir expectativa |
| DB-08 | Auditoría temporal | No ejecutada | Sin revisión | — | Definir alcance |
| DB-09 | Borrados | No ejecutada | Sin inventario de cascadas | H-016: borrado físico de pagos | Inventariar y probar |
| DB-10 | Datos huérfanos | No ejecutada | Sin consultas | — | Autorizar copia/dataset |
| MIG-01 | Heads | Aprobada con dependencia técnica | Una sola cabeza | El identificador corresponde a una revisión fuera de alcance y no se reproduce | Documentar dependencia |
| MIG-02 | Historial | Parcial | Grafo revisado parcialmente | No se aisló la cadena incluida | Revisar sin contenido excluido |
| MIG-03 | Revisión actual | No ejecutada | Solo base nueva temporal | — | Consultar base autorizada |
| MIG-04 | Base nueva | Aprobada con reserva | `upgrade heads` terminó con código 0 | H-004: crea desde metadata y marca la cabeza | Verificar ruta histórica |
| MIG-05 | Ruta histórica | No ejecutada | Sin base temporal autorizada | — | Autorizar y aislar |
| MIG-06 | Comparación | No ejecutada | Sin comparación de esquemas | — | Comparar rutas |
| MIG-07 | Repetibilidad | No ejecutada | Sin repetición | — | Repetir dos veces |
| MIG-08 | Operaciones destructivas | Requiere análisis | Sin auditoría de DROP/DELETE/backfills | — | Revisar migraciones incluidas |

### 5.5 Bloque 5 — SEC-01 a SEC-12

| ID | Prueba | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|---|
| SEC-01 | Endpoints sin token | Fallida / confirmada en aislamiento | Inspección de `pagos.py`; prueba aislada: las 3 rutas devolvieron 418 centinela (manejador alcanzado sin auth) | H-001: tres rutas de pagos sin autenticación | Prueba contra app completa y matriz negativa |
| SEC-02 | Token inválido | No ejecutada | Sin matriz | — | Autorizar entorno |
| SEC-03 | Token expirado | No ejecutada | Sin matriz | — | Autorizar entorno |
| SEC-04 | Usuario sin permiso | No ejecutada | Sin matriz | — | Autorizar entorno |
| SEC-05 | Escalamiento de privilegios | No ejecutada | Sin prueba | — | Autorizar entorno |
| SEC-06 | Aislamiento entre entidades | No ejecutada | Sin prueba | — | Autorizar entorno |
| SEC-07 | Acceso directo a recursos | No ejecutada | Sin prueba | — | Autorizar entorno |
| SEC-08 | Operaciones sensibles | No ejecutada | Sin matriz de permisos | — | Autorizar entorno |
| SEC-09 | Secretos | Parcial | No se imprimieron secretos; solo nombres de variables | Sin escáner de secretos | Ejecutar escáner |
| SEC-10 | CORS y configuración | Parcial | `CORSMiddleware` y orígenes por variable | Sin validación de despliegue | Revisar configuración real |
| SEC-11 | Datos personales | No ejecutada | Sin datos sintéticos | — | Autorizar dataset |
| SEC-12 | Auditoría | No ejecutada | Sin verificación de eventos | — | Definir y probar |

### 5.6 Bloque 6 — TST-01 a TST-10 y CI-01 a CI-11

| ID | Prueba | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|---|
| TST-01 | Inventario de pruebas | Aprobada, inventario | Archivos de backend y frontend identificados; ETL excluido | — | Mantener actualizado |
| TST-02 | Configuración pytest | Aprobada con riesgo | `conftest.py` revisado | H-002: hook final fuera de alcance | Sustituir por arnés limpio |
| TST-03 | Seguridad de destino | Aprobada con reserva | Base desechable; dos pruebas intentaron otra conexión | H-003: configuración codificada | Parametrizar |
| TST-04 | Backend unitario | Parcial | Suite histórica por archivos | H-002: no evidencia limpia | Reejecutar |
| TST-05 | Backend integración | Parcial, no admisible | Suite histórica en PostgreSQL desechable | H-002 y H-014 | Corrida limpia en CI |
| TST-06 | Frontend | No ejecutada | Sin typecheck, lint, test ni build | — | Autorizar y ejecutar |
| TST-07 | Android | Bloqueada | Java, Gradle y SDK ausentes | — | CI o instalación autorizada |
| TST-08 | Cobertura | No ejecutada | Sin medición | — | Definir alcance incluido |
| TST-09 | Repetibilidad | Pendiente | Sin dos corridas equivalentes | H-015 | Repetir |
| TST-10 | Fallos, flaky y omitidas | Parcial | 2 omitidas en el subconjunto permitido; fallos clasificados | H-006, H-007, H-008, H-009, H-010, H-011, H-012, H-013 | Triage definitivo |
| CI-01 | Inventario de workflows | Aprobada, estático | Workflows presentes; jobs de backend, frontend y Android | — | — |
| CI-02 | Sintaxis YAML | No ejecutada | Sin parser/actionlint | — | Validar |
| CI-03 | Triggers | No ejecutada | Sin evidencia remota | — | Autorizar GitHub |
| CI-04 | Dependencias | Requiere análisis | Ruff local menor que el requisito | — | Alinear |
| CI-05 | PostgreSQL de CI | No ejecutada | Workflow declara PostgreSQL de servicio | — | Ejecutar CI |
| CI-06 | Backend CI | No ejecutada | Sin estado remoto | — | Autorizar |
| CI-07 | Frontend CI | No ejecutada | Sin estado remoto | — | Autorizar |
| CI-08 | Android CI | No ejecutada | Sin estado remoto | — | Autorizar |
| CI-09 | Artefactos | No ejecutada | Sin evidencia de carga | — | Autorizar |
| CI-10 | Secretos/permisos | Parcial, estático | Permiso `contents: read` declarado | Sin auditoría completa | Revisar todos los workflows |
| CI-11 | Resultado integral | No ejecutada | Sin ejecución remota | — | Autorizar |

### 5.7 Bloques 7 y 8 — ECO e INT

| ID | Prueba | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|---|
| ECO-01 a ECO-40 | Integridad económica | Pendiente | No se ejecutó la matriz ECO | No hay evidencia de facturación, pagos, compras, inventario, tesorería, conciliación ni redondeo | Autorizar datos sintéticos y base desechable |
| ECO-27 a ECO-29 | Liquidaciones y personas | Excluido por alcance | No evaluado | — | Demostrar independencia y autorizar |
| ECO-30 | Nómina | Excluido absolutamente | No evaluado | — | No aplica; fuera de alcance |
| INT-01 a INT-10 | Integración, observabilidad y recuperación | Pendiente | Solo pruebas unitarias de mensajería | No hay prueba de restauración, fallo de consumidor, orden ni idempotencia | Entorno temporal autorizado |

Las pruebas unitarias de mensajería (Outbox, servicio, WebSocket y contratos) no sustituyen la validación de integración ni de recuperación del Bloque 8.

### 5.8 Suite backend histórica — archivos no excluidos

Ejecución histórica: copia aislada del backend, PostgreSQL 18.2 desechable, base recreada por archivo con `alembic upgrade heads` e inicialización, y `pytest` por archivo. **Todos estos archivos se ejecutaron con el `conftest.py` del repositorio, cuyo hook final opera tablas fuera de alcance.** Por eso la tabla es una observación histórica, no evidencia limpia de Fase 1.

Los logs históricos de los archivos listados están en `/data/data/com.termux/files/usr/tmp/preconta_fase1/file_test_*.log`, fuera del repositorio. No se abrieron logs de archivos excluidos.

| Archivo | Passed | Failed | Skipped | Estado histórico | Contenido |
|---|---:|---:|---:|---|---|
| `tests/test_access_log_filter.py` | 20 | 0 | 0 | Aprobada | Limpio |
| `tests/test_agent_llm.py` | 34 | 0 | 0 | Aprobada | Limpio |
| `tests/test_auth_endpoints.py` | 22 | 1 | 0 | Fallida | Mixto |
| `tests/test_benchmark_llm.py` | 6 | 0 | 0 | Aprobada | Limpio |
| `tests/test_clientes_crud.py` | 4 | 2 | 0 | Fallida | Limpio |
| `tests/test_codigos_entidad.py` | 23 | 0 | 0 | Aprobada | Mixto |
| `tests/test_compras_integration.py` | 25 | 0 | 0 | Aprobada | Limpio |
| `tests/test_decimal.py` | 19 | 0 | 0 | Aprobada | Limpio |
| `tests/test_dj08_calculo.py` | 6 | 0 | 0 | Aprobada | Limpio |
| `tests/test_dj08_dto.py` | 6 | 0 | 0 | Aprobada | Limpio |
| `tests/test_dto_model_contract.py` | 32 | 3 | 0 | Fallida | Mixto |
| `tests/test_dto_rounding.py` | 28 | 0 | 0 | Aprobada | Mixto |
| `tests/test_dto_validations.py` | 33 | 0 | 0 | Aprobada | Limpio |
| `tests/test_eliminaciones_compra_venta_proyectos.py` | 3 | 9 | 0 | Fallida | Mixto |
| `tests/test_error_handling.py` | 9 | 0 | 0 | Aprobada | Mixto |
| `tests/test_ficha_costo_calculo.py` | 8 | 0 | 0 | Aprobada | Limpio |
| `tests/test_funcionalidades_catalogo.py` | 3 | 0 | 0 | Aprobada | Mixto |
| `tests/test_import_order.py` | 3 | 0 | 0 | Aprobada | Limpio |
| `tests/test_mensajeria_migration_graph.py` | 0 | 1 | 0 | Fallida | Mixto |
| `tests/test_mensajeria_outbox.py` | 1 | 0 | 0 | Aprobada | Limpio |
| `tests/test_mensajeria_persistencia.py` | 4 | 0 | 0 | Aprobada | Limpio |
| `tests/test_mensajeria_schema_error.py` | 1 | 0 | 0 | Aprobada | Limpio |
| `tests/test_mensajeria_service.py` | 19 | 0 | 0 | Aprobada | Limpio |
| `tests/test_mensajeria_ws.py` | 5 | 0 | 0 | Aprobada | Limpio |
| `tests/test_messaging_contracts.py` | 3 | 0 | 0 | Aprobada | Limpio |
| `tests/test_migracion_identidad.py` | 10 | 0 | 0 | Aprobada | Limpio |
| `tests/test_migration_heads.py` | 0 | 1 | 0 | Fallida | Mixto |
| `tests/test_movimiento_confirm.py` | 0 | 0 | 2 | Parcial (omitidas) | Limpio |
| `tests/test_numeric_policy.py` | 4 | 0 | 0 | Aprobada | Mixto |
| `tests/test_ofertas_tienda.py` | 5 | 5 | 0 | Fallida | Limpio |
| `tests/test_prefacturas_factura.py` | 2 | 5 | 0 | Fallida | Limpio |
| `tests/test_register.py` | 3 | 3 | 0 | Fallida | Limpio |
| `tests/test_register_grupo.py` | 1 | 2 | 0 | Fallida | Limpio |
| `tests/test_reporte_buscar_productos_item_anexo.py` | 0 | 7 | 0 | Fallida | Limpio |
| `tests/test_reporte_existencias_jerarquia.py` | 8 | 0 | 0 | Aprobada | Limpio |
| `tests/test_reportes.py` | 58 | 1 | 0 | Fallida | Mixto |
| `tests/test_reportes_bugs.py` | 22 | 0 | 0 | Aprobada | Mixto |
| `tests/test_reportes_movimientos_dependencia.py` | 7 | 0 | 0 | Aprobada | Limpio |
| `tests/test_reportes_nombres_completos.py` | 2 | 0 | 0 | Aprobada | Limpio |
| `tests/test_saldos_service.py` | 7 | 0 | 0 | Aprobada | Mixto |
| `tests/test_solicitudes_total_header.py` | 2 | 2 | 0 | Fallida | Limpio |
| `tests/test_total_headers_smoke.py` | 24 | 0 | 0 | Aprobada | Mixto |
| `tests/test_venta_efectivo_correcciones.py` | 12 | 1 | 0 | Fallida | Limpio |
| `tests/test_ventas_integration.py` | 25 | 0 | 0 | Aprobada | Limpio |
| `tests/test_websocket_manager.py` | 4 | 0 | 0 | Aprobada | Limpio |

**Totales de la tabla:** 45 archivos, 513 aprobadas, 43 fallidas, 2 omitidas; 558 casos.

## 6. Estadística recalculada y verificable

### 6.1 Método de recálculo

Se partió de la tabla histórica por archivo, se eliminaron los archivos fuera de alcance y los archivos dedicados a liquidaciones o personas, y se sumaron los conteos restantes. No se reejecutó ninguna prueba de la tabla histórica; la prueba aislada de pagos es nueva y no se suma a esos totales. El recálculo es verificable contra la tabla de la sección 5.8.

### 6.2 Totales del subconjunto permitido

| Subconjunto | Archivos | Passed | Failed | Skipped | Total |
|---|---:|---:|---:|---:|---:|
| Archivos no excluidos (histórico) | 45 | 513 | 43 | 2 | 558 |
| Contenido limpio dentro de esos 45 | 31 | 278 | 27 | 2 | 307 |
| Contenido mixto dentro de esos 45 | 14 | 235 | 16 | 0 | 251 |
| Archivos dedicados a liquidaciones/personas | 3 | No computado | No computado | No computado | No computado |
| RRHH | Excluido | No computado | No computado | No computado | No computado |

**Validez:** la corrida histórica usó el `conftest.py` del repositorio, cuyo `pytest_sessionfinish` ejecuta operaciones sobre tablas fuera de alcance. Por tanto:

- Los 45 archivos son admisibles solo como **observación histórica**.
- Los 31 archivos de contenido limpio no constituyen una corrida limpia de Fase 1, porque el hook global se ejecutó igualmente.
- No existe una corrida nueva de suite, RRHH-free, que sustituya estos totales.

### 6.3 Tabla consolidada

| ID | Prueba | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|---|
| ENV-01 a ENV-09 | Entorno y repositorio | Aprobado | Sección 5.1; HEAD `a32c98dc` | — | Repetir si cambia el entorno |
| ARC-01 a ARC-10 | Arquitectura | Parcial | Sección 5.2 | ARC-06 y ARC-10 incompletos | Auditoría de dependencias y documentación |
| BE-01 a BE-16 | Backend y contratos | Parcial | Sección 5.3 | H-005, H-007, H-008, H-011, H-016 | Corrida limpia y triage |
| DB-01 a DB-10 | Base de datos | Parcial | Sección 5.4 | H-004, H-006 | Inventario, defaults y constraints |
| MIG-01 a MIG-08 | Migraciones | Parcial | Sección 5.4 | H-004, H-010 | Ruta histórica y comparación |
| SEC-01 a SEC-12 | Seguridad | Parcial, riesgo crítico | Sección 5.5 | H-001 | Matriz negativa y prueba contra app completa |
| TST-01 a TST-10 | Pruebas | Parcial, no admisible como evidencia limpia | Secciones 5.6 y 5.8 | H-002, H-014, H-015 | Arnés limpio y repetición |
| CI-01 a CI-11 | CI/CD | Parcial, estático | Sección 5.6 | — | Ejecución remota autorizada |
| ECO-01 a ECO-40 | Integridad económica | Pendiente | Sin evidencia | — | Autorizar matriz |
| INT-01 a INT-10 | Integración y recuperación | Pendiente | Solo mensajería unitaria | — | Entorno de recuperación |
| TST-F45 | Suite histórica permitida | Observación histórica | Sección 5.8; 558 casos | H-002 | Reejecutar sin hook global |
| TST-F31 | Subconjunto de contenido limpio | Observación histórica | 307 casos | H-002 | Reejecutar sin hook global |
| TST-F14 | Subconjunto de contenido mixto | Observación histórica | 251 casos | H-002 | Separar casos fuera de alcance |
| TST-ETL | ETL | Excluido por alcance | Sin evidencia usada | — | Demostrar independencia y autorizar |
| LIQ-PER | Liquidaciones y personas | Excluido por alcance | Sin evidencia usada | — | Demostrar independencia y autorizar |

**Sin evidencia:** no existe evidencia de ejecución para ECO-01 a ECO-40, INT-01 a INT-10, SEC-02 a SEC-12, CI-02 a CI-11, DB-04 a DB-10, MIG-03 y MIG-05 a MIG-08, TST-06, TST-07 y TST-08. Estas pruebas se declaran no ejecutadas o bloqueadas; no se aprueban por inferencia.

## 7. Hallazgos por severidad

| ID | Severidad | Tipo | Descripción | Evidencia | Impacto | Recomendación | Estado |
|---|---|---|---|---|---|---|---|
| H-001 | Crítica | Defecto confirmado (inspección estática y prueba aislada) | Las rutas `POST /pagos`, `GET /pagos/factura/{id}` y `DELETE /pagos/{id}` no declaran ni ejecutan autenticación. La prueba aislada del router confirmó que las tres alcanzan el manejador sin auth. | `backend/src/routes/pagos.py:12,26,38`; rutas sin dependencia de auth ni `verify_auth`; prueba aislada 3/3 con 418 centinela. | Creación, consulta o borrado de pagos sin identidad; alteración de saldos y trazabilidad. | Probar contra app completa en entorno desechable; proteger con auth y permiso granular. | Abierto; confirmado en aislamiento; falta prueba contra app completa |
| H-002 | Alta | Limitación de método/entorno | La suite histórica usó un `conftest.py` cuyo hook final opera tablas fuera de alcance; los resultados no son evidencia limpia. | `backend/tests/conftest.py:94` y siguientes; logs históricos. | No se puede aprobar ningún bloque con esa corrida; riesgo de tocar datos fuera de alcance. | Crear un arnés y una selección RRHH-free; reejecutar. | Bloqueado |
| H-003 | Alta | Riesgo de seguridad de pruebas | Dos pruebas de registro codifican nombre de base, host y puerto, y usan conexión directa con limpieza. | `backend/tests/test_register.py:33,65-70`; `backend/tests/test_register_grupo.py:14,19-23`. | Sin aislamiento estricto pueden apuntar a una base real. | Parametrizar; prohibir nombres reales; usar base desechable. | Abierto |
| H-004 | Alta | Deuda técnica / riesgo de deriva | La ruta de base nueva crea tablas desde los modelos y marca la cabeza de Alembic, sin recorrer la cadena histórica. | `backend/alembic/env.py:340-351`. | Defaults de servidor y constraints pueden diferir del esquema migrado. | Verificar ruta histórica, comparar esquemas y decidir política. | Abierto |
| H-005 | Media | Defecto confirmado | El preview de movimientos calcula `total_entradas` y `total_salidas`, pero no los incluye en la respuesta. | `backend/src/routes/reportes_router.py:733-744` frente a `759-765`; fallo histórico de `test_reportes`. | Reporte inconsistente; totales no disponibles para conciliación. | Incluir las claves o eliminar el cálculo y ajustar el contrato. | Abierto |
| H-006 | Media | Defecto de fixture/arnés | Prefacturas y ofertas fallan al insertar `convenio` sin `estado`; eliminaciones fallan al insertar `factura` sin `estado` y `proyectos_servicio` sin `estado_por_revisar`. La base nueva desde metadata no tiene default de servidor para esos campos. | Logs de prefacturas, ofertas y eliminaciones; `backend/src/models/convenio.py:30`; `backend/src/models/contrato.py:119`; `backend/src/models/servicio.py:54`; `backend/alembic/env.py:340-351`. | Fallos que no son defecto funcional y que ocultan diferencias de esquema. | Usar ORM/fixtures con defaults o agregar `server_default`; alinear el arnés. | Abierto |
| H-007 | Media | Prueba desactualizada | `test_dto_model_contract` espera `Decimal` para `TipoMovimiento.factor`; DTO y modelo usan `int`, la política numérica lo trata como entero discreto y no se localizó una definición de columna `factor` como Decimal en las migraciones incluidas. | `backend/tests/test_dto_model_contract.py:105`; `backend/src/dto/movimientos_dto.py:14-29`; `backend/src/models/movimiento.py:14-23`; `backend/src/core/numeric_policy.py:24`. | Falso positivo; no hay desalineación DTO/modelo. | Corregir la expectativa o documentar la política. | Abierto |
| H-008 | Media | Prueba desactualizada | `test_solicitudes_total_header` importa `solicitud_servicio_repo`, símbolo inexistente; el route usa `servicio_repo`. | `backend/tests/test_solicitudes_total_header.py:17,50`; `backend/src/repository/servicio_repo.py:51`; `backend/src/routes/servicios.py:24-27,89`. | Fallo de importación, no defecto del endpoint. | Actualizar la importación y la prueba. | Abierto |
| H-009 | Media | Prueba/fixture desactualizada | `test_reporte_buscar_productos_item_anexo` llama la función sin `id_dependencia` y el fixture SQLite no crea `movimiento`. | `backend/tests/test_reporte_buscar_productos_item_anexo.py:66-100`; `backend/src/services/reportes_service.py:666-677`. | Fallos de firma y esquema, no del servicio. | Actualizar firma y esquema del fixture. | Abierto |
| H-010 | Media | Prueba desactualizada / dependencia técnica | Dos pruebas de migraciones esperan una cabeza distinta de la vigente; los identificadores corresponden a revisiones fuera de alcance y no se reproducen. | `backend/tests/test_migration_heads.py:51`; `backend/tests/test_mensajeria_migration_graph.py:18`; log histórico. | Falso positivo de coherencia; no se evaluó la cadena completa. | Actualizar la expectativa o documentar la cabeza; revisar el grafo sin contenido excluido. | Abierto |
| H-011 | Baja | Expectativa de prueba incorrecta | `PATCH /api/v1/anexos/1` devuelve 405 porque el método no está implementado; la prueba espera 401. | `backend/tests/test_auth_endpoints.py:159-164`; `backend/src/routes/anexos.py` solo define POST y DELETE. | No demuestra fallo de autorización; 405 es semánticamente válido. | Ajustar la prueba o implementar PATCH con auth si se requiere. | Abierto |
| H-012 | Baja | Desalineación prueba/API | `test_clientes_crud` espera el mensaje "solicitudes de servicio" y `limit=10000`; la API responde otro mensaje y limita a 1000. | `backend/tests/test_clientes_crud.py:147,186`; log histórico. | Expectativas desactualizadas; no hay defecto funcional confirmado. | Decidir el contrato y actualizar prueba o API. | Abierto |
| H-013 | Baja | Dependencia de datos/fixture | `test_venta_efectivo_correcciones` usa el producto 1 sin sembrar stock y recibe 400 "Stock insuficiente". | `backend/tests/test_venta_efectivo_correcciones.py:165-185`; log histórico. | Fallo de fixture, no de la validación de stock. | Sembrar stock/movimiento o aislar el caso. | Abierto |
| H-014 | Alta | Limitación de entorno | La suite completa en un proceso perdió el postmaster de PostgreSQL; la ejecución por archivo con memoria reducida completó. | Logs históricos; informe previo. | No hay línea base de suite completa; riesgo de resultados no reproducibles. | Ejecutar en CI con PostgreSQL de servicio o recursos adecuados. | Abierto |
| H-015 | Media | Evidencia faltante | No se ejecutaron frontend, Android, cobertura, CI remoto, restauración ni matriz ECO/INT; no hay repetibilidad completa. | Secciones 5.6 y 5.7; ausencia de logs. | La Fase 1 no puede cerrarse. | Planificar una ronda dedicada con autorización. | Abierto |
| H-016 | Alta | Riesgo de integridad | `PagoService.create` valida monto y pendiente, pero no bloquea la fila ni valida moneda o estado de la factura; `delete` borra físicamente y recalcula el saldo. | `backend/src/services/pago_service.py:11-31,63-77`. | Concurrencia o borrado pueden producir sobrepago o pérdida de trazabilidad. | Bloqueo, validaciones, borrado lógico/auditoría y pruebas de concurrencia. | Abierto |
| H-017 | Media | Riesgo de seguridad/operación | El registro acepta `base_datos` y resuelve una conexión dinámica; las pruebas usan nombres codificados. Requiere verificar validación o lista permitida. | `backend/tests/test_register.py`; log de `auth_service` sin reproducir credenciales. | Posible conexión a bases no previstas si no se valida. | Validar o usar lista permitida de bases y permisos mínimos. | Abierto |

## 8. Limitaciones y pruebas bloqueadas

| Prueba o bloque | Estado | Motivo | Condición para desbloquear |
|---|---|---|---|
| SEC-01, prueba aislada de las rutas de pagos | Ejecutada | Router real en app FastAPI mínima; sin DB ni módulos fuera de alcance; 3/3 devolvieron 418 centinela | Ya confirmada; no requiere más entorno |
| SEC-01, prueba HTTP negativa contra app completa | Bloqueada | La prueba aislada no carga `main.py` ni la base; falta entorno desechable RRHH-free y autorización | Autorizar base desechable y arnés aislado |
| TST-05, suite backend completa | Bloqueada | El `conftest.py` ejecuta un hook final fuera de alcance | Sustituir el hook o usar una selección aislada |
| MIG-03, MIG-05 a MIG-07 | No ejecutadas / bloqueadas | Requieren base temporal y la cadena incluye revisiones fuera de alcance | Autorizar y definir estrategia de aislamiento |
| ECO-01 a ECO-40 | Pendiente | Sin datos sintéticos ni matriz económica | Autorizar entorno y dataset |
| INT-01 a INT-10 | Pendiente | Sin entorno de restauración ni pruebas de fallo | Autorizar instancia temporal |
| TST-06, frontend | No ejecutada | Sin corrida en esta revisión | Autorizar y verificar dependencias |
| TST-07, Android | Bloqueada | Java, Gradle y SDK ausentes | CI o instalación autorizada |
| CI-02 a CI-11 | Bloqueadas | Sin acceso ni autorización a GitHub Actions | Autorizar consulta/ejecución |
| ETL | Excluido | Depende de liquidaciones o personas | Demostrar independencia y autorizar |
| Liquidaciones y personas | Excluido | Falta independencia y autorización | Demostrar independencia y autorizar |

## 9. Riesgos contables

- **Crítico — pagos sin autenticación:** cualquier cliente podría crear, consultar o borrar pagos; la prueba aislada confirmó que las tres rutas alcanzan el manejador sin token. Afecta saldos, cobros y trazabilidad.
- **Alto — integridad transaccional de pagos:** no hay bloqueo de fila, validación de moneda/estado ni borrado lógico. Dos pagos concurrentes o un borrado pueden dejar el saldo inconsistente.
- **Alto — deriva de esquema:** una base creada desde modelos y marcada a la cabeza puede no tener los mismos defaults, constraints o triggers que una base migrada. Afecta la confiabilidad de saldos y reportes.
- **Alto — pruebas con destino codificado:** dos pruebas pueden conectarse a una base real si se ejecutan sin aislamiento. Riesgo directo sobre datos.
- **Medio — totales de reporte incompletos:** el preview de movimientos no devuelve entradas y salidas, lo que impide conciliar ese reporte.
- **Alto — Bloque 7 no ejecutado:** no hay evidencia de integridad de facturación, pagos, compras, inventario, tesorería ni conciliación.
- **Alto — Bloque 8 no ejecutado:** no hay evidencia de recuperación, idempotencia, orden de eventos ni restauración.
- **Medio — repetibilidad y cobertura:** no se demostró que dos corridas equivalentes produzcan el mismo resultado ni se midió cobertura.
- **Medio — señal de pruebas degradada:** varios fallos son de prueba o fixture; si se interpretan como defectos funcionales, se prioriza mal.
- **Decisiones pendientes:** contrato de totales del reporte, política de `factor`, límite y mensaje de clientes, y expectativa de la cabeza de migraciones.

## 10. Investigaciones y decisiones pendientes

1. **Autorizar un entorno desechable RRHH-free** con PostgreSQL temporal, variables de prueba y un arnés que no ejecute hooks fuera de alcance.
2. **Sustituir o desactivar el hook global** del `conftest.py` para la selección de pruebas incluidas, o crear un `conftest` específico.
3. **Prueba aislada de pagos ya ejecutada:** las tres rutas alcanzaron el manejador sin token. **Falta** repetirla contra la app completa y, después, probar concurrencia y borrado.
4. **Verificar el esquema real** contra la cadena de migraciones: defaults de servidor, constraints, triggers y tipos.
5. **Corregir el contrato del preview de movimientos** para incluir `total_entradas` y `total_salidas`, o eliminar el cálculo y ajustar la prueba.
6. **Triage de pruebas desactualizadas:** solicitudes, búsqueda de productos, `factor`, `PATCH` de anexos, clientes y registro de grupos.
7. **Ejecutar la matriz ECO** con datos sintéticos y la matriz INT con un entorno de recuperación.
8. **Ejecutar frontend, Android y CI** cuando existan herramientas y autorización.
9. **Decidir** si liquidaciones y personas son independientes de RRHH; sin esa decisión y autorización, siguen excluidas.
10. **Actualizar este informe** solo con evidencia nueva y verificable; no convertir observaciones históricas en aprobaciones.

## 11. Conclusión real de la Fase 1

La Fase 1 **no está cerrada**. El diagnóstico es parcial:

- El Bloque 1 está aprobado.
- Los Bloques 2 a 6 tienen evidencia parcial, pero no cumplen los criterios de cierre.
- Los Bloques 7 y 8 no tienen evidencia de ejecución.
- Existe un hallazgo crítico de autenticación en pagos y riesgos altos de integridad y de esquema.
- No hay una corrida dinámica limpia, RRHH-free, que sustituya la observación histórica; la única prueba dinámica nueva fue aislada y sin base de datos.
- No se demostró recuperación, idempotencia, concurrencia ni conciliación económica.

Por los criterios de la guía, no se declara la Fase 1 cerrada. Se emite un diagnóstico parcial con condiciones pendientes.

## 12. Siguiente paso recomendado

Orden sugerido:

1. Obtener autorización para el entorno desechable y para el arnés RRHH-free.
2. Mantener el aislamiento de pruebas; repetir la prueba negativa de pagos contra la app completa y luego probar concurrencia y borrado.
3. Verificar la ruta histórica de migraciones y comparar esquemas.
4. Corregir el defecto confirmado del reporte de movimientos.
5. Hacer el triage de las pruebas desactualizadas y de los fixtures.
6. Ejecutar ECO e INT con datos sintéticos.
7. Ejecutar frontend, Android y CI cuando el entorno lo permita.
8. Revisar el diff y actualizar este informe con la evidencia nueva.

No se realizó commit ni push. El único cambio de esta revisión es este documento, que queda sin confirmar hasta la revisión del responsable.
