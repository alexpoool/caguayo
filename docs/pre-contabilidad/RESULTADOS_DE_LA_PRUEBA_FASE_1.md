# Resultados de la prueba — Fase 1 (revisión corregida)

- **Proyecto:** ERP Caguayo / ITEMLI
- **Rama:** `pre-contabilidad`
- **HEAD al iniciar esta revisión:** `392eb448c40f2f690f2d31aba81098a092b0a71e`
- **Commit de código de aplicación probado históricamente:** `9fdd46f21a4a2b8d3b68998bcb06f8a84066a665`
- **Verificación de cambios de código:** `git diff --stat 9fdd46f2..HEAD -- . ':(exclude)docs/**'` no produjo salida; los commits posteriores son documentales.
- **Fecha de esta revisión:** 2026-12-17 (UTC-05:00)
- **Entorno:** Android 12, Termux, `arm64-v8a`; PostgreSQL 18.2; Python 3.13; Git 2.54.
- **Estado del árbol al iniciar la revisión:** limpio y sincronizado con `origin/pre-contabilidad`.
- **Naturaleza de esta revisión:** auditoría documental y estática, más ejecución dinámica aislada RRHH-free en PostgreSQL 18.2 desechable, prueba HTTP aislada de pagos y verificación parcial de integridad económica y recuperación. No se cargó la aplicación completa ni se ejecutó la suite global.
- **Archivos modificados:** 9 archivos de backend (2 de código y 7 de pruebas, incluido `conftest.py`) y este documento. Todos los cambios están sin commit.

Esta versión sustituye el contenido anterior de este mismo archivo. Los resultados históricos que se conservan se identifican expresamente como observaciones y no se presentan como evidencia limpia de la Fase 1. No se incorporaron resultados, estadísticas, inventarios ni conclusiones de RRHH.

## 1. Ficha de ejecución y commit

| Campo | Valor |
|---|---|
| Bloque auditado | Fase 1 completa, con evidencia histórica parcial |
| Rama | `pre-contabilidad` |
| HEAD al iniciar esta revisión | `392eb448c40f2f690f2d31aba81098a092b0a71e` |
| Código de aplicación probado históricamente | `9fdd46f21a4a2b8d3b68998bcb06f8a84066a665` |
| Diferencia de código desde el commit probado | Sin cambios fuera de `docs/`; verificado con `git diff --stat` |
| Fecha histórica de ejecución | 2026-12-16, Bloque 1 a las 12:08; ronda 2 entre 12:25 y 14:03 (UTC-05:00) |
| Pruebas dinámicas nuevas | Selección aislada RRHH-free: 100 passed (11 archivos) y 27 passed (3 archivos); H-009 aislado: 7 passed; regresión de preview: rojo y luego verde (1 passed); scripts ECO de pagos e inventario; respaldo/restauración parcial |
| Alcance de la prueba aislada | PostgreSQL 18.2 desechable en socket Unix temporal; arnés que bloquea imports fuera de alcance; router real de pagos en app FastAPI mínima; la app completa no se cargó |
| Pruebas dinámicas históricas | Backend por archivos, migraciones y ETL en PostgreSQL desechable; validez parcial |
| Base de datos | PostgreSQL 18.2 desechable en `/data/data/com.termux/files/usr/tmp/opencode/fase1-rrhh-free/`, puerto 55432; no se usó la base real |
| Autorización para entorno aislado | Entorno temporal usado solo bajo `/data/data/com.termux/files/usr/tmp/opencode/`; sin base real ni secretos |
| Resultado global | Fase 1 **no cerrada**; diagnóstico parcial con avances verificables |
| Archivos de aplicación, tests, configuración o workflows modificados | 2 de código (`reportes_router.py`, `cliente_service.py`) y 7 de pruebas (`conftest.py` y 6 archivos de test) |
| Archivo documental modificado | Este informe |
| Verificación de totales históricos | 45 archivos y 558 casos; 513 aprobadas, 43 fallidas y 2 omitidas; sumas coherentes |

La revisión actual combinó inspección estática con ejecución aislada en base desechable. No se cargó `backend/main.py`, no se abrió la base real y no se ejecutó el hook global eliminado del `conftest.py`. La aplicación completa sigue bloqueada por imports fuera de alcance.

## 2. Alcance y exclusiones

### 2.1 Exclusión absoluta de RRHH

RRHH está fuera del alcance de esta fase. En esta revisión **no se inspeccionó ni evaluó** RRHH, no se usaron sus datos, pruebas, reglas ni resultados, y no se incorporaron sus estadísticas, inventarios ni conclusiones. Tampoco se abrió ningún log de archivos excluidos.

La corrida histórica utilizó un hook global que opera tablas fuera de alcance. Por ese motivo, sus resultados se descartan como evidencia limpia y no se usan para calificar la preparación contable. Como mitigación, el hook global fue eliminado de `backend/tests/conftest.py` en esta revisión (cambio sin commit). La selección aislada se ejecutó con `--noconftest` y un arnés que bloquea imports fuera de alcance. No se reprodujo el hook ni se ejecutaron procesos de RRHH.

### 2.2 Exclusión de liquidaciones, personas y nómina

Los flujos de liquidaciones y personas quedan **excluidos por alcance** mientras no se demuestre técnicamente su independencia de RRHH y el usuario autorice expresamente su evaluación. La nómina queda excluida en todos los casos.

En consecuencia:

- No se usan los resultados de los archivos dedicados a liquidaciones o personas: `tests/test_liquidacion_validation.py`, `tests/test_persona_liquidacion_numero.py` y `tests/test_productos_liquidacion_codigo.py`.
- Los archivos mixtos que contienen casos de esos flujos se conservan solo como observación histórica. Sus casos no se separaron uno por uno y sus totales no se computan como estadística válida.
- No se ejecutó ni se reproduce el ETL vinculado a liquidaciones o personas.
- No se investigaron reglas, fórmulas, datos ni procesos de esos flujos.

### 2.3 Otras exclusiones y bloqueos

| Elemento | Tratamiento | Motivo |
|---|---|---|
| RRHH | Excluido absolutamente | Fuera del alcance de la preparación contable |
| Liquidaciones y personas | Excluido por alcance | Falta demostrar independencia y obtener autorización |
| Nómina | Excluido absolutamente | Fuera del alcance |
| ETL de liquidaciones o personas | Excluido | Depende de flujos excluidos |
| Suite global de pytest | Bloqueada | La app completa no se puede importar sin módulos fuera de alcance; selección aislada sí ejecutada |
| Selección aislada de pruebas sin cliente | Ejecutada | 127 passed en 14 archivos, sin hook global y con imports fuera de alcance bloqueados |
| Prueba HTTP aislada de pagos | Ejecutada sin base de datos | Router real en app FastAPI mínima; `get_session` sustituido por 418 centinela |
| Prueba negativa contra la app completa | Bloqueada | `main.py`, `routes/api.py`, `models/__init__.py` y `reportes_service.py` importan módulos fuera de alcance |
| Frontend | No ejecutado | Excluido por instrucción (punto 8) |
| Android | Bloqueado | Excluido por instrucción (punto 8); Java, Gradle y SDK ausentes en Termux |
| CI remoto | Bloqueado | Sin acceso ni autorización a GitHub Actions |
| Restauración y recuperación | Parcial | Respaldo y restauración de tabla sintética en PostgreSQL desechable; base completa pendiente |
| Estadística válida de Fase 1 | No disponible | Existe selección aislada parcial, pero no una corrida global limpia de toda la Fase 1 |

### 2.4 Tratamiento del historial

La tabla histórica por archivo incluía archivos fuera de alcance. Esos archivos se eliminaron de este informe y no se contabilizan. Los archivos dedicados a liquidaciones o personas también se excluyeron. Lo que queda se presenta en la sección 5.8 como observación histórica y se recalcula en la sección 6, sin presentarlo como estadística válida de la Fase 1.

## 3. Resumen ejecutivo

**La Fase 1 no está cerrada.** Se ejecutó una selección aislada RRHH-free y evidencia dinámica parcial sobre PostgreSQL desechable; la aplicación completa y las pruebas globales siguen bloqueadas.

Estado resumido:

- **Bloque 1:** aprobado. El repositorio, la rama y el commit están identificados; el árbol estaba limpio al iniciar.
- **Bloques 2 a 6:** parciales. Se eliminó el hook global del `conftest.py` y hay selección aislada limpia parcial, pero faltan pruebas de la app completa y la comparación completa de migraciones.
- **Bloque 7:** parcial. Se probaron pagos e inventario con datos sintéticos; el resto de ECO sigue pendiente.
- **Bloque 8:** parcial. Hay respaldo/restauración de una tabla sintética y unitarias de mensajería; faltan integración, fallos de consumidor, orden e idempotencia.

Hallazgos principales:

1. **Crítico:** las tres rutas de pagos no declaran autenticación en el router. La prueba aislada confirmó que las tres alcanzan el manejador sin token. La verificación contra la aplicación completa sigue bloqueada.
2. **Alto y confirmado dinámicamente:** el servicio de pagos aceptó pagos concurrentes que sumaron 1200.00 sobre una factura de 1000.00 y dejaron `pago_actual=600.00`; aceptó moneda distinta, pago sobre factura `ANULADA`, duplicado y borrado físico; además, un fallo en el segundo `commit` dejó pago persistido sin actualizar la factura.
3. **Alto:** la ruta de base nueva crea las tablas desde los modelos y marca la cabeza de Alembic. En muestra, `pago.monto` quedó `numeric` sin escala frente a `numeric(15,2)` de la migración y no había triggers en las cinco tablas examinadas.
4. **Alto:** dos pruebas de registro codifican nombre de base, host y puerto, y usan conexión directa. Sin aislamiento estricto pueden apuntar a una base real.
5. **Corregido con regresión verde:** el preview de movimientos ya devuelve `total_entradas` y `total_salidas`; la prueba de regresión pasó de rojo a verde.
6. **Medio:** varios fallos históricos eran de prueba o fixture. Se corrigieron expectativas e importaciones de H-007, H-008, H-009, H-011, H-012 y H-013; su validación completa en la app sigue bloqueada.

Estadística:

- **No hay una estadística válida para toda la Fase 1.**
- Ejecución nueva aislada: 127 passed en 14 archivos sin cliente; H-009 aislado: 7 passed; regresión de preview: 1 passed tras 1 fallo inicial.
- La tabla histórica conserva 45 archivos y 558 casos: 513 aprobadas, 43 fallidas y 2 omitidas. Es una observación, no una aprobación.
- El subconjunto de contenido limpio histórico tiene 31 archivos y 307 casos: 278 aprobadas, 27 fallidas y 2 omitidas. Sigue contaminado por el hook global histórico.
- El subconjunto mixto histórico tiene 14 archivos y 251 casos: 235 aprobadas y 16 fallidas. Incluye casos fuera de alcance no separables.

Correcciones relevantes frente al informe anterior:

- No se presentan estadísticas ni inventarios de RRHH.
- El hook global fue eliminado del `conftest.py` para las pruebas incluidas.
- El defecto del preview de movimientos quedó corregido en código y cubierto por regresión verde.
- `TipoMovimiento.factor` se confirma como entero en DTO, modelo y política numérica; la prueba fue corregida.
- La importación obsoleta de `test_solicitudes_total_header`, la expectativa de `PATCH /anexos/1` (405), el mensaje y límite de clientes y el fixture de venta en efectivo fueron corregidos.
- El fallo de `test_reporte_buscar_productos_item_anexo` quedó corregido y pasó 7/7 en arnés aislado.
- La integridad de pagos ya no es solo sospecha estática: hay evidencia dinámica de sobrepago concurrente, moneda/estado no validados, duplicado, borrado físico y atomicidad rota.

## 4. Estado de los ocho bloques

| Bloque | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|
| 1. Entorno y repositorio | Aprobado | ENV-01 a ENV-09; HEAD y árbol verificados | — | Repetir ficha si cambia el entorno |
| 2. Arquitectura | Parcial | Inventario y tecnologías inspeccionados | ARC-06 y ARC-10 sin completar | Auditoría de dependencias y documentación |
| 3. Backend | Parcial, con correcciones | Compilación de archivos modificados; selección aislada 127 passed; H-009 7 passed | Varios fallos eran de prueba/fixture; H-016 confirmado dinámicamente | Corrida con app completa y triage definitivo |
| 4. Base de datos y migraciones | Parcial | PostgreSQL 18.2 desechable; muestra de esquema metadata vs migración; H-010 bloqueado | H-004: `pago.monto` sin escala y sin triggers en muestra metadata | Ruta histórica completa, comparación y constraints |
| 5. Seguridad | Parcial, riesgo crítico | Inspección de rutas y prueba HTTP aislada (3/3 sin auth en el router) | H-001: pagos sin autenticación en el router | Prueba contra app completa y matriz negativa |
| 6. Pruebas y CI/CD | Parcial, con selección limpia parcial | Hook eliminado; 127 passed aislados; regresión preview verde | H-002 mitigado parcialmente; suite global bloqueada por imports | Suite limpia completa, frontend, Android y CI |
| 7. Integridad económica | Parcial | Scripts sintéticos de pagos e inventario | H-016 confirmado; saldos recalculados en muestra | Ampliar matriz ECO |
| 8. Integración y recuperación | Parcial | Respaldo/restauración de tabla sintética; unitarias de mensajería | No hay prueba de base completa ni idempotencia de integración | Entorno de restauración y fallos |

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
| ENV-07 | Historial | Aprobada | Código probado históricamente `9fdd46f2`; HEAD al iniciar esta revisión `392eb448` | Los commits posteriores son documentales | — |
| ENV-08 | Diferencias | Aprobada | Comparaciones contra `dev` y `origin/dev` registradas | `dev` local desactualizada | Actualizar antes de integrar |
| ENV-09 | Árbol | Aprobada | `backend`, `frontend`, `mobile`, `docs`, `etl`, `scripts`, `deploy` y workflows presentes | — | — |

### 5.2 Bloque 2 — ARC-01 a ARC-10

| ID | Prueba | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|---|
| ARC-01 | Inventario de carpetas | Parcial | Estructura de componentes verificada | No se reproducen conteos globales que incluyan módulos fuera de alcance | Inventario solo de módulos incluidos |
| ARC-02 | Tecnologías | Aprobada | FastAPI, SQLModel, SQLAlchemy, Alembic, React, Vite, Kotlin y Compose | Ruff local menor que el requisito declarado | Alinear versión de Ruff |
| ARC-03 | Puntos de entrada | Aprobada, histórica | `backend/main.py` monta la API y CORS; importación histórica | No se repitió el arranque en esta revisión | Prueba de arranque aislada |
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
| BE-01 | Sintaxis Python | Parcial | `py_compile` OK en 9 archivos modificados | No se recompiló toda la selección incluida | Compilación masiva incluida |
| BE-02 | Linter | No admisible como evidencia limpia | Ruff histórico global | Los conteos incluyen rutas fuera de alcance | Reejecutar sobre archivos incluidos |
| BE-03 | Importaciones | Parcial, corregida estáticamente | H-008: símbolo `proyecto_servicio_repo` verificado; importación obsoleta ausente; `py_compile` OK | La app completa sigue bloqueada por imports fuera de alcance | Probar endpoint en app completa |
| BE-04 | Configuración | Aprobada, prueba aislada | Carga con variables de prueba | — | — |
| BE-05 | Arranque | Parcial | App y cliente de pruebas arrancaron históricamente | Sin servidor independiente ni repetición | Prueba de arranque dedicada |
| BE-06 | Manejo de errores | Parcial, expectativa corregida | `PATCH /api/v1/anexos/1` aislado devolvió 405; prueba ajustada a 405 | H-011 corregido; app completa pendiente | Probar contra app completa |
| BE-07 | Transacciones | Confirmado parcialmente en aislado | Script de pagos en PostgreSQL desechable: sobrepago concurrente, moneda/estado inválidos y borrado físico | H-016 confirmado; no se probó HTTP completo | Corregir y ampliar pruebas |
| BE-08 | Validación | Parcial, expectativa corregida | DTO/modelo/política: `factor` es `int`; expectativa `Decimal` eliminada | H-007 corregido en prueba | Correr archivo completo cuando se aíslen imports |
| BE-09 | Entrada válida | Parcial | Selección aislada 127 passed; suite global histórica no limpia | Sin corrida global | Reejecutar suite incluida |
| BE-10 | Campos obligatorios | Parcial | 127 passed aislados; históricos | Sin corrida global | Reejecutar suite incluida |
| BE-11 | Tipos y límites | No ejecutada | Sin prueba específica | — | Autorizar entorno |
| BE-12 | Recurso inexistente | No ejecutada | Sin prueba específica | — | Autorizar entorno |
| BE-13 | Duplicados | Parcial, pagos | Script de pagos aceptó dos pagos con misma referencia | H-016: duplicado no rechazado | Definir idempotencia |
| BE-14 | Error intermedio y rollback | Parcial, pagos | Fallo simulado en segundo `commit` dejó pago persistido y factura sin actualizar | Atomicidad rota en `PagoService.create` | Corregir transacción |
| BE-15 | Estados terminales | Parcial, pagos e inventario | Pago aceptado en factura `ANULADA`; cancelación de movimiento recalcula saldos en muestra | H-016 y ECO parciales | Cubrir matriz de estados |
| BE-16 | Regresión | Parcial, con selección limpia | 127 passed en 14 archivos; H-009 7 passed; preview rojo→verde | H-002 mitigado; app completa bloqueada | Corrida global limpia |

### 5.4 Bloque 4 — DB-01 a DB-10 y MIG-01 a MIG-08

| ID | Prueba | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|---|
| DB-01 | Motor y versión | Aprobada | PostgreSQL 18.2 cliente y servidor | — | — |
| DB-02 | Conexión | Aprobada | Conexión a base desechable temporal | Sin credenciales divulgadas | — |
| DB-03 | Esquemas y tablas | Parcial, muestra | Metadata creó 5 tablas incluidas en PostgreSQL desechable; inventario global histórico no se reproduce | `pago.monto` quedó `numeric` sin escala frente a `numeric(15,2)` migrada; sin triggers en muestra | Inventario completo incluido y comparación con migraciones |
| DB-04 | Relaciones | Parcial, muestra | Se inspeccionaron PK e índices de 5 tablas incluidas; constraints únicos/check sin inventario completo | Cobertura insuficiente | Inventariar PK/FK/UNIQUE/CHECK incluidos |
| DB-05 | Índices | Parcial, muestra | Índices presentes en `pago`, `mensajeria_outbox`, `item_anexo`, `movimiento` y `saldos` | Sin comparación completa contra ruta migrada | Comparar todas las tablas incluidas |
| DB-06 | Nulabilidad/defaults | Parcial, muestra | `item_anexo.vendido` tiene default `0.00`; columnas revisadas de otras tablas sin defaults en metadata | H-004 y H-006 parcialmente confirmados; defaults de `convenio`/`factura`/`proyectos_servicio` no se reejecutaron | Verificar defaults incluidos contra migraciones |
| DB-07 | Tipos numéricos | Parcial | Política numérica y modelos revisados; DTO/modelo `factor` INTEGER; muestras `numeric(15,2)` | `factor` es entero discreto; expectativa de prueba corregida | Validar todos los tipos incluidos |
| DB-08 | Auditoría temporal | No ejecutada | Sin revisión | — | Definir alcance |
| DB-09 | Borrados | Parcial, pagos | Borrado físico de pago confirmado en PostgreSQL desechable; fila eliminada (`ROW_COUNT_AFTER 0`) | H-016 confirmado | Inventariar cascadas y definir borrado lógico |
| DB-10 | Datos huérfanos | No ejecutada | Sin consultas | — | Autorizar copia o dataset |
| MIG-01 | Heads | Parcial, bloqueado | Una sola cabeza; pruebas de cabeza no ejecutadas porque inspeccionan grafo con revisiones fuera de alcance | H-010 sigue bloqueado; no se reproducen identificadores excluidos | Definir verificación aislada de cabeza |
| MIG-02 | Historial | Parcial | Grafo revisado parcialmente | No se aisló la cadena completa incluida | Revisar sin contenido excluido |
| MIG-03 | Revisión actual | No ejecutada | Solo base nueva temporal | — | Consultar base autorizada |
| MIG-04 | Base nueva | Parcial, con reserva | `upgrade heads` histórico terminó con código 0; muestra metadata vs migración evidencia deriva | H-004 confirmado en `pago.monto` y ausencia de triggers en muestra | Verificar ruta histórica |
| MIG-05 | Ruta histórica | No ejecutada | Sin base temporal completa autorizada | — | Autorizar y aislar cadena incluida |
| MIG-06 | Comparación | No ejecutada | Sin comparación completa de esquemas | Muestra parcial evidencia deriva | Comparar rutas |
| MIG-07 | Repetibilidad | No ejecutada | Sin repetición | — | Repetir dos veces |
| MIG-08 | Operaciones destructivas | Parcial | Revisadas migraciones incluidas de pagos, outbox, inventario y trigger no-op | Auditoría completa pendiente | Revisar migraciones incluidas |

### 5.5 Bloque 5 — SEC-01 a SEC-12

| ID | Prueba | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|---|
| SEC-01 | Endpoints sin token | Parcial, fallo en aislamiento | Inspección de `pagos.py`; prueba aislada: las 3 rutas devolvieron 418 centinela (manejador alcanzado sin auth) | H-001: tres rutas de pagos sin autenticación en el router | Prueba contra app completa y matriz negativa |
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

La prueba aislada no sustituye la matriz de autorización ni la prueba contra la aplicación completa. Solo demuestra que el router de pagos no exige autenticación por sí mismo.

### 5.6 Bloque 6 — TST-01 a TST-10 y CI-01 a CI-11

| ID | Prueba | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|---|
| TST-01 | Inventario de pruebas | Aprobada, inventario | Archivos de backend y frontend identificados; ETL excluido | — | Mantener actualizado |
| TST-02 | Configuración pytest | Parcial, mitigado | Hook global que operaba tablas fuera de alcance eliminado de `conftest.py` (sin commit); selección ejecutada con `--noconftest` | H-002 mitigado; falta validar suite global incluida | Revisar cambio y ejecutar suite aislada |
| TST-03 | Seguridad de destino | Parcial, riesgo alto | Base desechable; dos pruebas de registro siguen con conexión codificada | H-003: configuración codificada | Parametrizar |
| TST-04 | Backend unitario | Parcial, selección limpia | 100 passed en 11 archivos + 27 passed en 3 archivos, sin hook global; H-009 7 passed en arnés aislado | Cobertura parcial; app completa bloqueada | Ampliar selección |
| TST-05 | Backend integración | Parcial | Scripts sintéticos en PostgreSQL 18.2 desechable (pagos, inventario, respaldo); históricos no limpios | H-002 y H-014; app completa bloqueada | Corrida limpia en CI |
| TST-06 | Frontend | No ejecutada | Excluido por instrucción (punto 8) | — | Autorizar y ejecutar |
| TST-07 | Android | Bloqueada | Excluido por instrucción (punto 8); Java, Gradle y SDK ausentes | — | CI o instalación autorizada |
| TST-08 | Cobertura | No ejecutada | Sin medición | — | Definir alcance incluido |
| TST-09 | Repetibilidad | Parcial | Regresión de preview repetida rojo→verde; selección aislada ejecutada una vez | Sin dos corridas equivalentes de suite | Repetir |
| TST-10 | Fallos, flaky y omitidas | Parcial, con triage | 2 omitidas históricas; H-007, H-008, H-009, H-011, H-012 y H-013 corregidos estáticamente o en aislado; H-010 bloqueado | Triage definitivo pendiente en app completa | Reejecutar |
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
| ECO-07, ECO-09 a ECO-13, ECO-15, ECO-16, ECO-18, ECO-38 | Pagos: parcial, total, sobrepago, cero/negativo, moneda, duplicado, atomicidad, concurrencia y borrado | Parcial, ejecutada en PostgreSQL desechable | Script sintético: parcial y total aceptados; sobrepago, cero y negativo rechazados; moneda distinta aceptada; duplicado aceptado; pago en `ANULADA` aceptado; borrado físico; fallo de segundo `commit` dejó pago sin actualizar factura; concurrencia dejó suma 1200.00 y `pago_actual` 600.00 | H-016 confirmado: sobrepago concurrente, moneda/estado no validados, duplicado y borrado físico | Corregir servicio y ampliar prueba HTTP |
| ECO-23, ECO-24, ECO-25 | Inventario, existencias y saldos | Parcial, ejecutada en PostgreSQL desechable | Stock 7.00 con entradas 10.00 y salidas 3.00; saldos 10.00→7.00; confirmación fuera de orden reconstruyó 4.00→14.00→11.00; cancelación dejó 4.00→14.00 y stock 14.00 | Comportamiento consistente en muestra; cobertura limitada | Ampliar a compras, ventas y tesorería |
| ECO-01 a ECO-06, ECO-08, ECO-14, ECO-17, ECO-19 a ECO-22, ECO-26, ECO-31 a ECO-40 | Resto de integridad económica | Pendiente | Sin ejecución en esta revisión | Sin evidencia de facturación completa, compras, tesorería, conciliación y redondeo integral | Ejecutar matriz con datos sintéticos |
| ECO-27 a ECO-29 | Liquidaciones y personas | Excluido por alcance | No evaluado | — | Demostrar independencia y autorizar |
| ECO-30 | Nómina | Excluido absolutamente | No evaluado | — | No aplica; fuera de alcance |
| INT-08 a INT-10 | Respaldo y restauración | Parcial | `pg_dump` de tabla sintética (1369 bytes); restauración en base separada devolvió 3 filas y suma 30.75 | Solo tabla sintética; no se restauró base completa ni se probó recuperación | Probar restauración integral y fallos |
| INT-01 a INT-07 | Integración, eventos, orden e idempotencia | Pendiente | Solo unitarias de mensajería/outbox | Sin prueba de fallo de consumidor, orden, duplicados ni recuperación integral | Entorno temporal dedicado |

Las pruebas unitarias de mensajería (Outbox, servicio, WebSocket y contratos) no sustituyen la validación de integración ni de recuperación del Bloque 8. La selección aislada de 127 passed incluye unitarias de mensajería y contratos, pero no integración real.

### 5.8 Suite backend histórica — archivos conservados

Ejecución histórica: copia aislada del backend, PostgreSQL 18.2 desechable, base recreada por archivo con `alembic upgrade heads` e inicialización, y `pytest` por archivo. **Todos estos archivos se ejecutaron con el `conftest.py` del repositorio, cuyo hook final opera tablas fuera de alcance.** Por eso la tabla es una observación histórica, no evidencia limpia de Fase 1.

La tabla incluye 14 archivos mixtos con casos fuera de alcance que no se separaron uno por uno. Por tanto, el total de 558 casos **no es una estadística válida de Fase 1**.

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

**Totales de la tabla (histórico, no admisible como evidencia limpia):** 45 archivos, 513 aprobadas, 43 fallidas, 2 omitidas; 558 casos.

### 5.9 Evidencia dinámica nueva — 2026-12-17

Entorno: PostgreSQL 18.2 desechable en socket Unix temporal, base `caguayo_test`; arnés que bloquea imports fuera de alcance y no ejecuta el hook global; la app completa no se cargó.

| Prueba nueva | Comando o escenario | Resultado observado |
|---|---|---|
| Selección aislada, lote 1 | `pytest --noconftest` sobre 11 archivos incluidos sin cliente | 100 passed en 10.84 s |
| Selección aislada, lote 2 | `pytest --noconftest` sobre `test_numeric_policy.py`, `test_mensajeria_service.py`, `test_mensajeria_persistencia.py` | 27 passed en 5.61 s |
| H-009 | `pytest --noconftest tests/test_reporte_buscar_productos_item_anexo.py` con arnés aislado | 7 passed en 0.85 s |
| Preview de movimientos | Regresión con dos movimientos sintéticos: 30 entradas, 15 salidas | Primero rojo (`KeyError: 'total_entradas'`); tras corregir `reportes_router.py`, 1 passed |
| Router de pagos aislado | App FastAPI mínima con router real; `get_session` sustituido por 418 | Las 3 rutas alcanzaron el manejador sin token; 0 módulos fuera de alcance cargados |
| ECO pagos | Script con factura de 1000.00 en PostgreSQL desechable | Parcial 400.00 OK; total 600.00 OK; sobrepago 0.01 rechazado; cero y negativo rechazados; moneda distinta aceptada; duplicado aceptado; pago en `ANULADA` aceptado; borrado físico OK; fallo simulado de segundo `commit` dejó pago sin actualizar factura; dos pagos concurrentes de 600.00 sumaron 1200.00 con `pago_actual=600.00` |
| ECO inventario | Movimientos confirmados, pendientes y cancelados; confirmación fuera de orden y cancelación | Stock 7.00; saldos 10.00→7.00; fuera de orden 4.00→14.00→11.00; cancelación 4.00→14.00 y stock 14.00 |
| Esquema metadata vs migración | `SQLModel.metadata.create_all` de 5 tablas incluidas y consulta a `information_schema`/`pg_indexes`/`pg_trigger` | `pago.monto` `numeric` sin precisión/escala; migración define `numeric(15,2)`; sin triggers en las 5 tablas muestreadas |
| Respaldo/restauración | `pg_dump -t eco_restore_sample` y restauración en base separada | Respaldo de 1369 bytes; 3 filas restauradas, suma 30.75 |
| Compilación y controles estáticos | `py_compile` de 9 archivos modificados; inspección de DTO/modelo/política y símbolo de repositorio | Compilación OK; `factor` es `int`/INTEGER; `proyecto_servicio_repo` presente y símbolo obsoleto ausente; mensaje "proyectos de servicio" presente; límite de clientes `le=1000` |

## 6. Estadísticas recalculadas y verificables

### 6.1 Método de recálculo

Para el histórico se partió de la tabla por archivo, se eliminaron los archivos fuera de alcance y los dedicados a liquidaciones o personas, y se sumaron los conteos restantes. No se reejecutó la tabla histórica. La ejecución nueva se contabiliza aparte, solo para los comandos y archivos efectivamente ejecutados en entorno aislado.

La clasificación `Limpio` o `Mixto` del histórico proviene de la revisión anterior; el histórico sigue contaminado por el hook global. Los archivos mixtos no se separaron caso por caso.

Verificación aritmética histórica:

- 513 + 43 + 2 = 558.
- 278 + 27 + 2 = 307.
- 235 + 16 = 251.
- 307 + 251 = 558.
- 31 + 14 = 45.

Verificación aritmética nueva:

- 100 + 27 = 127 passed en 14 archivos de selección aislada sin cliente.
- 127 + 7 = 134 passed contando H-009 en arnés aislado.
- Regresión de preview: 1 fallo inicial y 1 passed posterior; no se suma como suite.

### 6.2 Totales históricos y subconjuntos

| Subconjunto | Archivos | Passed | Failed | Skipped | Total |
|---|---:|---:|---:|---:|---:|
| Archivos conservados, incluidos los mixtos (histórico) | 45 | 513 | 43 | 2 | 558 |
| Contenido limpio dentro de esos 45 (histórico, aún contaminado por el hook) | 31 | 278 | 27 | 2 | 307 |
| Contenido mixto dentro de esos 45 (histórico, no separable) | 14 | 235 | 16 | 0 | 251 |
| Archivos dedicados a liquidaciones o personas | 3 | No computado | No computado | No computado | No computado |
| RRHH | Excluido | No computado | No computado | No computado | No computado |

### 6.2.1 Ejecución nueva aislada

| Ejecución nueva | Archivos | Passed | Failed | Skipped | Total |
|---|---:|---:|---:|---:|---:|
| Selección aislada sin cliente, lote 1 | 11 | 100 | 0 | 0 | 100 |
| Selección aislada sin cliente, lote 2 | 3 | 27 | 0 | 0 | 27 |
| Total selección aislada sin cliente | 14 | 127 | 0 | 0 | 127 |
| H-009 en arnés aislado con stubs de imports excluidos | 1 | 7 | 0 | 0 | 7 |
| Regresión de preview de movimientos | 1 | 1 | 0 | 0 | 1 (con 1 fallo previo corregido) |

**Validez:** la corrida histórica usó el `conftest.py` del repositorio, cuyo `pytest_sessionfinish` operaba tablas fuera de alcance. Por tanto:

- Los 45 archivos son admisibles solo como **observación histórica**.
- Los 31 archivos de contenido limpio no constituyen una corrida limpia de Fase 1, porque el hook global se ejecutó igualmente.
- Los 14 archivos mixtos incluyen casos fuera de alcance no separables; sus 251 casos no son una base válida.
- La ejecución nueva aislada es evidencia parcial válida solo para los 127 passed ejecutados sin hook global y con imports fuera de alcance bloqueados.
- H-009 requirió stubs mínimos para imports excluidos no ejercitados; su resultado es evidencia aislada de la función, no de la app completa.
- **No hay una estadística válida de toda la Fase 1.** La selección aislada no cubre la app completa ni sustituye la suite global.

### 6.3 Tabla consolidada

| ID | Prueba | Estado | Evidencia | Hallazgo | Pendiente |
|---|---|---|---|---|---|
| ENV-01 a ENV-09 | Entorno y repositorio | Aprobado | Sección 5.1; HEAD `392eb448` | — | Repetir si cambia el entorno |
| ARC-01 a ARC-10 | Arquitectura | Parcial | Sección 5.2 | ARC-06 y ARC-10 incompletos | Auditoría de dependencias y documentación |
| BE-01 a BE-16 | Backend y contratos | Parcial, con correcciones | Sección 5.3; 127 passed aislados; H-016 confirmado | H-007, H-008, H-011, H-012, H-013 corregidos; H-016 abierto | Corrida con app completa y triage definitivo |
| DB-01 a DB-10 | Base de datos | Parcial, muestra | Sección 5.4; muestra PostgreSQL desechable | H-004 confirmado en `pago.monto` y ausencia de triggers en muestra; H-006 parcial | Inventario, defaults y constraints incluidos |
| MIG-01 a MIG-08 | Migraciones | Parcial, H-010 bloqueado | Sección 5.4 | H-004; H-010 bloqueado por grafo fuera de alcance | Ruta histórica aislada y comparación |
| SEC-01 a SEC-12 | Seguridad | Parcial, riesgo crítico | Sección 5.5 | H-001 | Matriz negativa y prueba contra app completa |
| SEC-01-R | Prueba aislada del router de pagos | Ejecutada | 3/3 rutas devolvieron 418 centinela; sin DB ni imports fuera de alcance | H-001 | Repetir contra app completa |
| TST-01 a TST-10 | Pruebas | Parcial, con selección limpia parcial | Secciones 5.6 y 5.9 | H-002 mitigado; H-014, H-015 | Arnés, suite global y repetición |
| CI-01 a CI-11 | CI/CD | Parcial, estático | Sección 5.6 | — | Ejecución remota autorizada |
| ECO-07, ECO-09 a ECO-13, ECO-15, ECO-16, ECO-18, ECO-38 | Pagos | Parcial, ejecutada | Script sintético en PostgreSQL desechable | H-016 confirmado: concurrencia, moneda, estado, duplicado, borrado y atomicidad | Corregir y ampliar |
| ECO-23 a ECO-25 | Inventario y saldos | Parcial, ejecutada | Script sintético en PostgreSQL desechable | Consistente en muestra | Ampliar cobertura |
| ECO-01 a ECO-06, ECO-08, ECO-14, ECO-17, ECO-19 a ECO-22, ECO-26, ECO-31 a ECO-40 | Resto de integridad económica | Pendiente | Sin evidencia | — | Ejecutar matriz |
| ECO-27 a ECO-29 | Liquidaciones y personas | Excluido por alcance | Sin evidencia usada | — | Demostrar independencia y autorizar |
| ECO-30 | Nómina | Excluido absolutamente | Sin evidencia usada | — | No aplica |
| INT-08 a INT-10 | Respaldo y restauración | Parcial | Tabla sintética respaldada y restaurada: 3 filas, suma 30.75 | Base completa pendiente | Probar restauración integral |
| INT-01 a INT-07 | Integración e idempotencia | Pendiente | Solo unitarias de mensajería/outbox | — | Entorno de recuperación |
| TST-F45 | Suite histórica conservada | Observación histórica, no admisible | Sección 5.8; 558 casos | H-002 | Reejecutar sin hook global |
| TST-F31 | Subconjunto de contenido limpio | Observación histórica, no admisible | 307 casos | H-002 | Reejecutar sin hook global |
| TST-F14 | Subconjunto de contenido mixto | Observación histórica, no separable | 251 casos | H-002 | Separar casos fuera de alcance |
| TST-A14 | Selección aislada nueva sin cliente | Ejecutada parcialmente | 14 archivos; 127 passed | H-002 mitigado | Ampliar cobertura |
| TST-ETL | ETL | Excluido por alcance | Sin evidencia usada | — | Demostrar independencia y autorizar |
| LIQ-PER | Liquidaciones y personas | Excluido por alcance | Sin evidencia usada | — | Demostrar independencia y autorizar |
| EST-01 | Estadística válida de Fase 1 | No disponible | Solo selección aislada parcial; sin suite global limpia | H-002 | Ejecutar suite aislada completa |

**Sin evidencia:** no existe evidencia de ejecución completa para el resto de ECO, INT-01 a INT-07, SEC-02 a SEC-08, SEC-11 y SEC-12, CI-02, CI-03, CI-05 a CI-09 y CI-11, DB-08 y DB-10, MIG-03 y MIG-05 a MIG-07, TST-06, TST-07 y TST-08. SEC-09, SEC-10, CI-04 y CI-10 son parciales. DB-03 a DB-07, DB-09, MIG-01, MIG-02, MIG-04, MIG-08 y TST-09 son parciales. Estas pruebas no se aprueban por inferencia.

## 7. Hallazgos por severidad

| ID | Severidad | Tipo | Descripción | Evidencia | Impacto | Recomendación | Estado |
|---|---|---|---|---|---|---|---|
| H-001 | Crítica | Defecto confirmado en el router; app completa pendiente | Las rutas `POST /pagos`, `GET /pagos/factura/{id}` y `DELETE /pagos/{id}` no declaran ni ejecutan autenticación. La prueba aislada confirmó que las tres alcanzan el manejador sin token. | `backend/src/routes/pagos.py:12,26,38`; rutas sin dependencia de auth ni `verify_auth`; `backend/src/routes/api.py:89,119`; prueba aislada 3/3 con 418 centinela. | Creación, consulta o borrado de pagos sin identidad; alteración de saldos y trazabilidad. | Probar contra app completa en entorno desechable; proteger con auth y permiso granular. | Abierto; router confirmado; app completa pendiente |
| H-002 | Alta | Limitación de método/entorno | La suite histórica usó un `conftest.py` cuyo hook final operaba tablas fuera de alcance. El hook fue eliminado en esta revisión (sin commit) y se ejecutó selección aislada, pero la suite global sigue bloqueada por imports fuera de alcance. | `backend/tests/conftest.py`; selección aislada: 127 passed; logs históricos. | El histórico no es evidencia limpia; la selección nueva cubre solo 14 archivos sin cliente. | Validar el cambio y ejecutar suite incluida completa. | Parcialmente mitigado |
| H-003 | Alta | Riesgo de seguridad de pruebas | Dos pruebas de registro codifican nombre de base, host y puerto, y usan conexión directa con limpieza. | `backend/tests/test_register.py:33,65-70`; `backend/tests/test_register_grupo.py:14,19-23`. | Sin aislamiento estricto pueden apuntar a una base real. | Parametrizar; prohibir nombres reales; usar base desechable. | Abierto |
| H-004 | Alta | Deuda técnica / desviación de esquema confirmada en muestra | La ruta de base nueva crea tablas desde los modelos y marca la cabeza de Alembic. En muestra de 5 tablas incluidas, `pago.monto` quedó `numeric` sin escala frente a `numeric(15,2)` de la migración y no había triggers; la migración de inventario define un trigger no-op. | `backend/alembic/env.py:340-350`; `backend/alembic/versions/add_pago_table.py`; salida de inspección en PostgreSQL desechable. | Defaults de servidor, precisión numérica, constraints o triggers pueden diferir del esquema migrado. | Verificar ruta histórica, comparar esquemas y decidir política de arranque. | Abierto, evidencia parcial nueva |
| H-005 | Media | Defecto corregido en código, integración pendiente | El preview calculaba `total_entradas` y `total_salidas` pero no los incluía en la respuesta. Se añadieron ambas claves y la regresión pasó de rojo a verde. | `backend/src/routes/reportes_router.py:767-768`; regresión aislada: fallo inicial `KeyError: 'total_entradas'`, luego 1 passed. | Reporte inconsistente corregido en aislamiento. | Probar en la app completa y con contrato de reportes. | Corregido parcialmente |
| H-006 | Media | Defecto de fixture/arnés parcialmente verificado | Prefacturas y ofertas fallan al insertar `convenio` sin `estado`; eliminaciones fallan al insertar `factura` sin `estado` y `proyectos_servicio` sin `estado_por_revisar`. En muestra metadata, `item_anexo.vendido` sí tiene default `0.00`; no se reejecutaron esos tres modelos. | Logs históricos; `backend/src/models/convenio.py:30`; `backend/src/models/contrato.py:119`; `backend/src/models/servicio.py:54`; salida de esquema. | Fallos de fixture que ocultan diferencias de esquema; falta verificación dirigida. | Reejecutar inserción directa de `convenio`, `factura` y `proyectos_servicio` contra metadata y migración. | Abierto, parcial |
| H-007 | Media | Prueba desactualizada corregida | `test_dto_model_contract` esperaba `Decimal` para `TipoMovimiento.factor`; DTO, modelo y política numérica lo definen como entero discreto. La expectativa falsa fue eliminada. | `backend/tests/test_dto_model_contract.py`; verificación aislada: DTO `int`/`Optional[int]`, columna INTEGER, política no normaliza. | Falso positivo corregido. | Ejecutar archivo completo cuando se aíslen imports fuera de alcance. | Corregido estáticamente |
| H-008 | Media | Prueba desactualizada corregida | `test_solicitudes_total_header` importaba un símbolo inexistente y llamaba el repositorio de solicitudes; se corrigió a `proyecto_servicio_repo`, símbolo presente en `servicio_repo.py`. | `backend/tests/test_solicitudes_total_header.py:17,19,50,52`; `backend/src/repository/servicio_repo.py:173`; `py_compile` OK. | Fallo de importación corregido; runtime HTTP bloqueado por la app completa. | Probar endpoint en app completa. | Corregido estáticamente |
| H-009 | Media | Prueba/fixture desactualizada corregida | `test_reporte_buscar_productos_item_anexo` llamaba la función sin `id_dependencia` y su fixture SQLite no creaba `Movimiento` ni contemplaba FKs. Se actualizaron firma, fixture y datos. | `backend/tests/test_reporte_buscar_productos_item_anexo.py`; arnés aislado: 7 passed. | Fallos de firma y esquema corregidos en aislamiento. | Repetir en entorno con imports incluidos completos. | Corregido en arnés aislado |
| H-010 | Media | Prueba desactualizada / dependencia técnica | Dos pruebas de migraciones esperan una cabeza distinta de la vigente; los identificadores esperados corresponden a revisiones fuera de alcance y no se reproducen. No se ejecutaron. | `backend/tests/test_migration_heads.py:51`; `backend/tests/test_mensajeria_migration_graph.py:18`; log histórico. | Falso positivo de coherencia; la cadena completa no se evaluó. | Definir verificación aislada de cabeza y documentar la dependencia. | Abierto y bloqueado |
| H-011 | Baja | Expectativa de prueba corregida | `PATCH /api/v1/anexos/1` devuelve 405 porque el método no está implementado; la prueba esperaba 401. Se ajustó a 405 y se verificó en router aislado. | `backend/tests/test_auth_endpoints.py:159-165`; `backend/src/routes/anexos.py`; router aislado devolvió 405. | No hay fallo de autorización; 405 es semánticamente válido. | Implementar PATCH con auth si se requiere y probar en app completa. | Corregido parcialmente |
| H-012 | Baja | Contrato decidido y alineado | Se decidió el mensaje "proyectos de servicio" y mantener el máximo de `limit=1000`; se actualizaron servicio y prueba. Verificación aislada: mensaje presente y límite `le=1000`. | `backend/src/services/cliente_service.py:503`; `backend/src/routes/clientes.py:18`; `backend/tests/test_clientes_crud.py:147,184,205`; verificación aislada. | Expectativas alineadas; HTTP completo bloqueado por app. | Probar en app completa. | Corregido parcialmente |
| H-013 | Baja | Dependencia de datos/fixture corregida en código | `test_venta_efectivo_correcciones` usaba producto 1 sin stock; se añadió siembra y limpieza sintética de `item_anexo` con IDs dinámicos. Solo se verificó compilación. | `backend/tests/test_venta_efectivo_correcciones.py`; `py_compile` OK. | Fallo de fixture corregido estáticamente; ejecución HTTP bloqueada por app completa. | Ejecutar en entorno aislado con app incluida. | Corregido estáticamente |
| H-014 | Alta | Limitación de entorno | La suite completa en un proceso perdió el postmaster de PostgreSQL; la ejecución por archivo con memoria reducida completó. La selección nueva se ejecutó con PostgreSQL desechable estable. | Logs históricos; ejecución aislada de hoy sin incidente. | No hay línea base de suite completa; riesgo de resultados no reproducibles. | Ejecutar en CI con PostgreSQL de servicio o recursos adecuados. | Abierto |
| H-015 | Media | Evidencia faltante parcial | Se avanzó en entorno aislado, pagos, inventario, H-009 y respaldo de tabla; siguen sin ejecutarse frontend, Android, cobertura, CI remoto, matriz ECO completa, integración ni restauración integral. | Secciones 5.6, 5.7 y 5.9. | La Fase 1 no puede cerrarse. | Completar matriz y entorno de recuperación. | Abierto, parcial |
| H-016 | Alta | Defecto confirmado dinámicamente | `PagoService.create` no bloquea la fila ni valida moneda o estado de la factura; `delete` borra físicamente. Script en PostgreSQL desechable confirmó dos pagos concurrentes de 600.00 sobre factura de 1000.00 con suma 1200.00 y `pago_actual=600.00`; moneda distinta aceptada; pago sobre `ANULADA` aceptado; duplicado aceptado; borrado físico; fallo de segundo `commit` dejó pago sin actualizar factura. | `backend/src/services/pago_service.py:11-31,63-77`; `backend/src/repository/pago_repo.py:41-47`; script ECO sintético. | Sobrepago, inconsistencias de saldo, pérdida de trazabilidad y atomicidad rota. | Bloqueo de fila, validaciones de moneda/estado, idempotencia, borrado lógico/auditoría y transacción única; pruebas de regresión. | Confirmado y abierto |
| H-017 | Media | Riesgo de seguridad/operación | El registro acepta `base_datos` y resuelve una conexión dinámica; si no encuentra una conexión configurada, usa valores locales por defecto. No se localizó lista permitida ni validación del nombre. | `backend/src/services/auth_service.py:578-610`; `backend/tests/test_register.py:33,65-70`. | Posible conexión a bases no previstas si no se valida. | Validar o usar lista permitida de bases y permisos mínimos. | Abierto; requiere análisis |

### 7.1 Reproducción, resultado esperado y observado

| ID | Reproducción | Esperado | Observado |
|---|---|---|---|
| H-001 | Montar el router real de pagos en una app FastAPI mínima, sustituir `get_session` por un 418 centinela y llamar las tres rutas sin `Authorization`. Para la app completa, levantar la aplicación con DB desechable y repetir sin token. | 401/403 sin token en todas las rutas. | En aislamiento, las tres rutas alcanzaron el manejador y devolvieron 418 centinela. La app completa no se ejecutó. |
| H-002 | Ejecutar `pytest` con el `conftest.py` histórico y luego con selección `--noconftest` tras eliminar el hook. | Ninguna operación sobre tablas fuera de alcance. | El hook histórico operaba tablas fuera de alcance; fue eliminado y la selección aislada ejecutó 127 passed sin él. La suite global sigue bloqueada por imports fuera de alcance. |
| H-003 | Ejecutar `test_register` o `test_register_grupo` sin variables de entorno de aislamiento. | Conexión a una base desechable y parametrizada. | Usa `caguayo_sa`, `localhost` y puerto 5432 por defecto; una prueba abre conexión directa. |
| H-004 | Comparar base creada desde metadata con migración de pagos y crear base vacía con `alembic upgrade heads`. | Recorrer la cadena histórica con el mismo esquema. | En muestra metadata, `pago.monto` quedó `numeric` sin escala frente a `numeric(15,2)` migrada; sin triggers en 5 tablas. `create_all_and_seed` usa metadata y `stamp`. |
| H-005 | Llamar al preview de movimientos por dependencia con 30 de entradas y 15 de salidas. | Respuesta con `total_entradas=30` y `total_salidas=15`. | Antes faltaban las claves (`KeyError`); tras añadirlas, regresión 1 passed. |
| H-006 | Insertar por SQL directo un `convenio`, una `factura` o un `proyectos_servicio` sin los campos de estado en una base creada desde metadata. | Defaults de servidor o inserción válida. | Muestra inspeccionada: `item_anexo.vendido` tiene default `0.00`, pero no se reejecutó la inserción directa de los tres modelos; H-006 sigue parcial. |
| H-007 | Verificar `TipoMovimiento.factor` en DTO, modelo y política; caso de `test_campo_dto_es_decimal`. | `factor` tipado como `Decimal`. | DTO `int`/`Optional[int]`, columna INTEGER, política no normaliza; expectativa `Decimal` eliminada de la prueba. |
| H-008 | Importar el símbolo usado por `test_solicitudes_total_header`. | Símbolo de repositorio disponible. | `proyecto_servicio_repo` existe en `servicio_repo.py`; símbolo obsoleto ausente; prueba corregida y `py_compile` OK. |
| H-009 | Ejecutar la prueba corregida de `buscar_productos_item_anexo` en arnés aislado. | Firma con `id_dependencia` y fixture con `Movimiento`. | Prueba y fixture corregidos; 7 passed en arnés aislado con stubs de imports excluidos no ejercitados. |
| H-010 | Ejecutar las dos pruebas de migraciones. | Cabeza vigente del grafo. | No ejecutadas: esperan una cabeza distinta y el grafo contiene revisiones fuera de alcance; H-010 bloqueado. |
| H-011 | `PATCH /api/v1/anexos/1` sin token. | 401. | 405 en router aislado, porque el método no está implementado; expectativa de prueba ajustada a 405. |
| H-012 | Eliminar un cliente con proyectos de servicio y consultar con `limit=1000`/`10000`. | Contrato decidido: mensaje "proyectos de servicio" y máximo 1000. | Servicio y prueba actualizados: mensaje "proyectos de servicio" presente; API declara `le=1000`; HTTP completo pendiente. |
| H-013 | Crear una venta del producto 1 con stock sintético sembrado por fixture. | Fixture con stock suficiente y limpieza final. | Fixture actualizado con `item_anexo` sintético, IDs dinámicos y limpieza; solo `py_compile` verificado. |
| H-014 | Ejecutar la suite completa en un proceso en Termux. | PostgreSQL estable durante toda la corrida. | Pérdida histórica del postmaster; la selección aislada de hoy usó PostgreSQL desechable sin incidente; suite completa sigue bloqueada. |
| H-015 | Ejecutar frontend, Android, cobertura, CI, restauración y matrices ECO/INT. | Evidencia de cada componente. | Avances parciales en pagos, inventario, H-009 y respaldo de tabla; resto pendiente o bloqueado. |
| H-016 | Crear pagos concurrentes, duplicados, de otra moneda, sobre factura anulada, simular fallo intermedio y borrar un pago. | Bloqueo de fila, validaciones, atomicidad e idempotencia; borrado trazable. | Dos pagos concurrentes de 600.00 sobre factura de 1000.00 se aceptaron (suma 1200.00, `pago_actual=600.00`); moneda distinta, duplicado y factura `ANULADA` aceptados; borrado físico; fallo de segundo `commit` dejó pago sin actualizar factura. |
| H-017 | Enviar un registro con un `base_datos` arbitrario. | Validación o lista permitida. | Se busca una conexión configurada; si no existe, se usan valores locales por defecto. |

## 8. Limitaciones y pruebas bloqueadas

| Prueba o bloque | Estado | Motivo | Condición para desbloquear |
|---|---|---|---|
| SEC-01, prueba aislada de las rutas de pagos | Ejecutada | Router real en app FastAPI mínima; sin DB ni módulos fuera de alcance; 3/3 devolvieron 418 centinela | No aplica para el router; falta la app completa |
| SEC-01, prueba HTTP negativa contra app completa | Bloqueada | `main.py`, `routes/api.py`, `models/__init__.py` y `reportes_service.py` importan módulos fuera de alcance | Aislar imports de la app o ejecutar en entorno controlado que no los cargue |
| TST-05, integración backend y suite completa | Parcial / bloqueada | Hook global eliminado; selección aislada ejecutó 127 passed; la app completa sigue bloqueada por imports fuera de alcance | Aislar imports y ejecutar suite incluida completa |
| MIG-03, MIG-05 a MIG-07 | No ejecutadas / bloqueadas | Requieren base temporal completa y la cadena incluye revisiones fuera de alcance; H-010 bloquea pruebas de cabeza | Definir estrategia de aislamiento del grafo |
| MIG-08 | Parcial | Revisadas migraciones incluidas de pagos, outbox, inventario y trigger; falta auditoría completa de DROP/DELETE/backfills | Completar revisión de migraciones incluidas |
| DB-04 a DB-06 y DB-08 a DB-10 | Parcial / no ejecutadas | Muestra de 5 tablas en PostgreSQL desechable; faltan constraints completos, defaults dirigidos, auditoría temporal y huérfanos | Ampliar inventario incluido |
| ECO-01 a ECO-26 y ECO-31 a ECO-40 | Parcial | Ejecutados pagos e inventario/saldos en PostgreSQL desechable; resto sin ejecutar | Completar matriz con datos sintéticos |
| INT-01 a INT-10 | Parcial | Respaldo/restauración de tabla sintética ejecutado; integración, idempotencia, orden y restauración integral pendientes | Completar entorno de recuperación |
| TST-06, frontend | No ejecutada | Excluida por instrucción (punto 8) | Autorizar y verificar dependencias |
| TST-07, Android | Bloqueada | Excluido por instrucción (punto 8); Java, Gradle y SDK ausentes | CI o instalación autorizada |
| CI-02, CI-03, CI-05 a CI-09 y CI-11 | Bloqueadas / no ejecutadas | Sin acceso ni autorización a GitHub Actions | Autorizar consulta/ejecución |
| ETL | Excluido | Depende de liquidaciones o personas | Demostrar independencia y autorizar |
| Liquidaciones y personas | Excluido | Falta independencia y autorización | Demostrar independencia y autorizar |
| Estadística válida de Fase 1 | No disponible | Existe selección aislada parcial de 127 passed, pero no una corrida global limpia | Aislar app y ejecutar suite completa |

## 9. Riesgos para la preparación contable

- **Crítico — pagos sin autenticación:** el router de pagos no exige token; la prueba aislada confirmó que las tres rutas alcanzan el manejador sin identidad. Afecta saldos, cobros y trazabilidad. La app completa sigue pendiente.
- **Alto y confirmado — integridad transaccional de pagos:** no hay bloqueo de fila, validación de moneda/estado ni borrado lógico. El script sintético confirmó sobrepago concurrente (1200.00 sobre factura de 1000.00 con `pago_actual=600.00`), moneda distinta, pago en factura `ANULADA`, duplicado, borrado físico y atomicidad rota.
- **Alto y confirmado en muestra — deriva de esquema:** metadata difiere de migración en `pago.monto` (`numeric` sin escala frente a `numeric(15,2)`) y no crea triggers en las 5 tablas examinadas. Afecta confiabilidad de saldos y reportes.
- **Alto — pruebas con destino codificado:** dos pruebas pueden conectarse a una base real si se ejecutan sin aislamiento. Riesgo directo sobre datos.
- **Medio — reporte de movimientos corregido en aislamiento:** la regresión verde cubre el router aislado; falta validación en app completa.
- **Alto — Bloque 7 parcial:** pagos e inventario/saldos tienen evidencia; facturación completa, compras, tesorería y conciliación siguen sin evidencia.
- **Alto — Bloque 8 parcial:** hay respaldo/restauración de tabla sintética y unitarias; no hay evidencia de recuperación integral, idempotencia ni orden de eventos.
- **Medio — repetibilidad y cobertura:** solo se repitió la regresión de preview; no hay dos corridas equivalentes de suite ni cobertura medida.
- **Medio — señal de pruebas degradada:** varios fallos eran de prueba o fixture y fueron corregidos; H-010 sigue bloqueado y la app completa no se validó.
- **Medio — estadística no válida para toda la Fase 1:** hay selección aislada de 127 passed, pero no una corrida global limpia; los totales históricos no deben usarse como cierre.
- **Decisiones pendientes:** política de derivación de esquema en `create_all`, tratamiento de H-010 y alcance completo de ECO/INT.

## 10. Investigaciones y decisiones pendientes

1. **Entorno desechable RRHH-free:** ejecutado bajo `/data/data/com.termux/files/usr/tmp/opencode/`; repetir con base nueva para cada ronda.
2. **Hook global:** eliminado de `backend/tests/conftest.py` (cambio sin commit); revisar el diff y mantener la selección aislada.
3. **Pagos contra app completa:** bloqueado por imports fuera de alcance; en aislado ya se probaron concurrencia, moneda, estado, duplicado, borrado y atomicidad. Corregir el servicio y luego probar HTTP completo y autenticación.
4. **Esquema real:** muestra metadata vs migración ya ejecutada; H-004 confirmado en `pago.monto` y ausencia de triggers en muestra. Falta comparar la cadena completa incluida y defaults de H-006.
5. **Preview de movimientos:** corregido en código y con regresión rojo→verde; falta validación en app completa.
6. **Triage de pruebas:** corregidos H-007, H-008, H-009, H-011, H-012 y H-013. H-010 sigue bloqueado; faltan `test_register`, `test_register_grupo` y las pruebas HTTP dependientes de la app.
7. **Matriz ECO/INT:** pagos e inventario/saldos ejecutados en PostgreSQL desechable; respaldo/restauración de tabla sintética ejecutado. Falta el resto de ECO e INT.
8. **Frontend, Android y CI:** excluidos por instrucción (punto 8).
9. **Liquidaciones y personas:** sin cambio; siguen excluidas hasta demostrar independencia y obtener autorización.
10. **No usar los totales históricos 558, 307 o 251 como estadística válida** ni como criterio de cierre. La selección nueva de 127 passed es evidencia parcial, no cierre.
11. **Actualizar este informe** solo con evidencia nueva y verificable; no convertir observaciones históricas en aprobaciones.

## 11. Conclusión real de la Fase 1

La Fase 1 **no está cerrada**. El diagnóstico es parcial con avances verificables:

- El Bloque 1 está aprobado.
- Los Bloques 2 a 6 tienen evidencia parcial; el hook global fue eliminado y hay 127 passed aislados, pero la app completa sigue bloqueada.
- El Bloque 7 es parcial: pagos e inventario/saldos tienen evidencia sintética; el resto de ECO sigue pendiente.
- El Bloque 8 es parcial: respaldo/restauración de tabla sintética y unitarias de mensajería; falta recuperación integral e idempotencia.
- Existe un hallazgo crítico de autenticación en el router de pagos; la app completa sigue pendiente.
- La integridad de pagos está confirmada dinámicamente como defectuosa en concurrencia, moneda/estado, duplicado, borrado y atomicidad.
- La deriva de esquema está confirmada en muestra (`pago.monto` sin escala y ausencia de triggers en metadata).
- El defecto del preview de movimientos quedó corregido y con regresión verde.
- Varias pruebas desactualizadas fueron corregidas; H-010 y la suite global siguen bloqueados.
- No existe una estadística válida de toda la Fase 1.

Por los criterios de la guía, no se declara la Fase 1 cerrada. Se emite un diagnóstico parcial con condiciones pendientes.

## 12. Siguiente paso recomendado

Orden sugerido:

1. Revisar el diff actual (9 archivos de backend más este informe) y decidir si se conservan los cambios.
2. Aislar los imports fuera de alcance de la app para poder ejecutar la suite incluida completa y la prueba HTTP negativa de pagos.
3. Corregir H-016 en pagos: bloqueo de fila, validación de moneda/estado, idempotencia, transacción única y borrado lógico/auditado; añadir pruebas de regresión.
4. Completar la verificación de esquema incluido (defaults de H-006, constraints, triggers y tipos) y definir política para H-004 y H-010.
5. Ampliar ECO a compras, ventas, facturación, tesorería y conciliación; ampliar INT a restauración integral, fallos de consumidor, orden e idempotencia.
6. Mantener excluidos frontend y Android (punto 8) y no ejecutar CI remoto sin autorización.
7. Actualizar este informe solo con evidencia nueva verificable.

No se realizó commit ni push. Los cambios de código y pruebas quedan sin confirmar hasta la revisión del responsable.
