# Guía de ejecución autónoma de la fase 1 con OpenCode

- **Proyecto:** ERP Caguayo / ITEMLI
- **Rama objetivo:** `pre-contabilidad`
- **Documento de referencia:** [PRUEBAS_DE_FASE_1.md](PRUEBAS_DE_FASE_1.md)
- **Documento que debe generar OpenCode:** `INFORME_DIAGNOSTICO_FASE_1_OPENCode.md`
- **Responsable de ejecución técnica:** OpenCode, bajo supervisión del usuario.
- **Objetivo:** ejecutar de forma ordenada y segura las investigaciones aplicables de la fase 1, conservar evidencias y producir un informe verificable que permita evaluar la preparación del ERP para la futura integración contable.

> Esta guía es una instrucción operativa para un agente de programación. Debe leerse completa antes de ejecutar comandos. No autoriza cambios funcionales ni operaciones destructivas.

---

# 1. Instrucción principal para OpenCode

Actúa como auditor técnico del repositorio Caguayo. Tu tarea es **investigar, inspeccionar y probar**, no corregir ni desarrollar.

Debes recorrer los ocho bloques descritos en este documento, realizar todas las comprobaciones aplicables, guardar los resultados en el documento de salida indicado y entregar un resumen final al usuario.

Para cada prueba:

1. Identifica qué se pretende comprobar.
2. Localiza primero el código, configuración, documentación o prueba relevante.
3. Explica brevemente el procedimiento que vas a utilizar.
4. Clasifica el riesgo del procedimiento antes de ejecutarlo.
5. Ejecuta únicamente procedimientos permitidos por esta guía.
6. Conserva el comando, archivo/ruta inspeccionada, commit, salida relevante y código de salida.
7. Compara el resultado observado con el resultado esperado.
8. Asigna un estado y una conclusión sustentada.
9. Registra limitaciones y pruebas relacionadas que no pudieron ejecutarse.
10. No conviertas una inferencia estática en un defecto confirmado sin evidencia suficiente.

No basta con enumerar archivos ni repetir resultados de pruebas anteriores. Comprueba el estado actual de la rama y diferencia claramente:
- evidencia nueva obtenida en esta ejecución;
- evidencia histórica recuperada de documentos anteriores;
- inferencias;
- cuestiones que siguen pendientes.

Si una prueba no se puede ejecutar, realiza la inspección estática segura que sí sea posible y marca la parte dinámica como bloqueada o no ejecutada. No inventes resultados.

# 2. Exclusión absoluta de RRHH

**RRHH está fuera del alcance completo de esta fase y de este trabajo de preparación contable. No investigues RRHH.**

No inspecciones, ejecutes, consultes, midas, pruebes ni utilices:
- datos, tablas, vistas o registros de RRHH;
- modelos, DTO, rutas, endpoints, servicios, repositorios, pantallas o reportes de RRHH;
- trabajadores, expedientes, contratos laborales, nóminas, períodos de nómina o cálculos laborales;
- pruebas unitarias, de integración, aceptación o CI exclusivas de RRHH;
- workflows exclusivos de RRHH;
- ETL, eventos, importaciones o exportaciones cuyo origen o destino sea RRHH;
- reglas, estados, fórmulas o importes de RRHH.

No incluyas RRHH en inventarios funcionales, conteos de módulos, estadísticas de cobertura, totales de pruebas ni conclusiones sobre la preparación del ERP.

No ejecutes la suite completa si incluye pruebas o hooks de RRHH. No ejecutes selectores amplios que puedan cargar fixtures, hooks o procesos de RRHH.

Si una herramienta o prueba compartida ejecuta automáticamente operaciones sobre RRHH, **no la ejecutes**. Documenta que está excluida y busca una alternativa aislada que no toque ese módulo.

Si aparece una dependencia técnica inevitable con RRHH (por ejemplo, una referencia de migración o un componente compartido), limita el registro a una nota de dependencia técnica fuera de alcance. No abras ni analices el contenido funcional, datos o reglas de RRHH.

### Flujos ambiguos

Liquidaciones, pagos, ETL o procesos vinculados a personas no se investigan ni ejecutan hasta demostrar, mediante evidencia técnica no procedente de RRHH, que son independientes de RRHH y obtener autorización expresa del usuario. En esta ejecución, si no existe esa autorización, se clasifican como **excluidos por alcance**, no como fallidos.

La nómina queda excluida en todos los casos.

La exclusión no autoriza a modificar, borrar, desactivar, corregir ni detener el desarrollo de RRHH.

# 3. Salvaguardas obligatorias

## 3.1 Acciones permitidas

- Lectura de archivos y documentación.
- Inspección de Git y del historial.
- Búsqueda estática de símbolos, rutas, dependencias y referencias.
- Comandos de versión y diagnóstico del entorno.
- Validaciones estáticas que no escriban en el repositorio.
- Importaciones o arranque únicamente si se ha verificado que no ejecutan migraciones, escrituras, inicializaciones ni procesos fuera de alcance.
- Pruebas unitarias muy selectivas, solo después de inspeccionar sus fixtures, hooks y dependencias.
- Pruebas dinámicas contra una base de datos temporal y desechable, creada y aislada para este diagnóstico, una vez que el usuario haya autorizado expresamente ese entorno.

## 3.2 Acciones prohibidas sin autorización explícita

- Modificar código, tests, configuración, workflows o documentación existente, salvo crear el informe de salida solicitado.
- Corregir errores automáticamente o aplicar autofixes.
- Instalar, actualizar o desinstalar dependencias.
- Hacer commit, push, pull, merge, rebase, cherry-pick o cambiar de rama.
- Ejecutar migraciones, inicializaciones o scripts que escriban en una base antes de confirmar que es desechable y está aislada.
- Ejecutar pruebas que creen, modifiquen, eliminen o confirmen facturas, pagos, compras, movimientos o cualquier dato persistente en una base real/compartida.
- Ejecutar la suite completa o cualquier prueba cuyo alcance no esté claro.
- Ejecutar comandos de limpieza, reset, DROP, DELETE, TRUNCATE, downgrade o restauración sobre bases existentes.
- Desplegar, iniciar servicios externos o enviar mensajes reales.
- Imprimir o copiar secretos, tokens, contraseñas, datos personales o información económica real.

**No asumas que una base es de prueba por el nombre.** Comprueba host, puerto, base, usuario y proceso servidor sin revelar credenciales. Si no puedes demostrar aislamiento, no escribas en ella.

## 3.3 Protección de archivos y recursos

- No sobrescribas el informe previo `RESULTADOS_DE_LA_PRUEBA_FASE_1.md`.
- Genera el nuevo informe en `docs/pre-contabilidad/INFORME_DIAGNOSTICO_FASE_1_OPENCode.md`.
- No guardes volcados de bases de datos ni archivos grandes en el repositorio.
- Usa profundidad limitada en inventarios.
- Evita escaneos recursivos de carpetas enormes si una búsqueda dirigida es suficiente.
- No ejecutes procesos paralelos pesados en Termux.
- Si el espacio libre o memoria no permiten una prueba, detente y registra el bloqueo.
- No incluyas valores de variables secretas; solo sus nombres, presencia/ausencia y origen de configuración.

# 4. Protocolo de evidencia y clasificación

Cada comprobación debe registrar como mínimo:

| Campo | Información requerida |
|---|---|
| ID | Identificador exacto de esta guía. |
| Nombre | Qué se investigó. |
| Estado | Aprobada, fallida, parcial, bloqueada, no ejecutada, excluida por alcance o no aplica. |
| Método | Inspección estática, consulta de solo lectura, prueba dinámica o revisión documental. |
| Alcance | Archivos, componentes o rutas examinados. |
| Comando | Comando exacto, si se ejecutó. |
| Evidencia | Salida relevante, referencia a archivo y líneas, log o resultado. |
| Esperado | Resultado que se buscaba. |
| Observado | Resultado real. |
| Conclusión | Qué se puede afirmar y qué no. |
| Riesgo | Crítico, alto, medio, bajo o informativo. |
| Pendiente | Qué falta para cerrar la comprobación. |

### Estados

- **Aprobada:** evidencia suficiente y resultado conforme.
- **Fallida:** evidencia reproducible que contradice el resultado esperado.
- **Parcial:** solo se completó una parte de la investigación.
- **Bloqueada:** no se pudo ejecutar por entorno, permisos, recursos o dependencia.
- **No ejecutada:** no se intentó.
- **Excluida por alcance:** expresamente fuera del trabajo, especialmente RRHH y flujos ambiguos.
- **No aplica:** justificación técnica concreta.

No marques una prueba como aprobada solo porque el comando devolvió código cero. Comprueba el contenido del resultado. No marques como defecto confirmado un fallo de test sin determinar si falla el código, la prueba, el fixture o el entorno.

# 5. Ejecución por bloques

## Bloque 1 — Entorno, repositorio y línea base

**Objetivo:** identificar el entorno y fijar la versión exacta del código inspeccionado.

| ID | Qué hacer y cómo | Resultado que se necesita |
|---|---|---|
| ENV-01 | Consultar sistema operativo, versión de Android si aplica, arquitectura, kernel, shell y directorio actual. Usar comandos de solo lectura como `uname -a`, `getprop ro.build.version.release`, `getprop ro.product.cpu.abi`, `echo $SHELL` y `pwd`. | Sistema, versión, arquitectura, shell y ruta del repositorio. |
| ENV-02 | Consultar espacio libre del volumen que contiene el repo y memoria disponible. Usar `df -h` y lectura de `/proc/meminfo`. | Espacio y memoria disponibles; advertir si limitan las pruebas. |
| ENV-03 | Consultar versiones y disponibilidad de Git, Python, pip/uv, Node/npm/pnpm/Bun, PostgreSQL cliente/servidor, Java/Gradle y herramientas realmente declaradas por el proyecto. | Tabla de herramienta, versión, disponibilidad y requisito del proyecto. No instalar nada. |
| ENV-04 | Ejecutar `git status --short --branch`, `git diff --stat` y `git diff --cached --stat`. | Rama, limpieza del árbol y cambios preexistentes. No descartar cambios del usuario. |
| ENV-05 | Consultar `git remote -v`; censurar cualquier credencial que aparezca en URL. | Remotos y URLs sin secretos. |
| ENV-06 | Consultar ramas locales y remotas con `git branch -vv` y `git branch -r`. | Ramas existentes y seguimiento. |
| ENV-07 | Consultar `git rev-parse HEAD`, `git log -n 15 --oneline --decorate` y fecha del commit. | SHA completo, historial y fecha. |
| ENV-08 | Comparar referencias existentes de `pre-contabilidad`, `dev` y `master` (locales/remotas) con `git rev-list --left-right --count` y `git diff --stat`. | Adelantos/atrasos y resumen de diferencias. No hacer merge ni actualizar ramas. |
| ENV-09 | Inventariar directorios de primer nivel y componentes esperados con `find` limitado. Excluir directorios generados como `.git`, `.venv`, `node_modules`, `build`, `dist` y caches. | Presencia/ausencia de backend, frontend, mobile, ETL, docs, scripts, deploy y workflows. |

**Cierre del bloque:** identificar inequívocamente rama, commit y estado local. Si no es `pre-contabilidad`, no cambies de rama: informa y solicita intervención.

## Bloque 2 — Arquitectura y estructura

**Objetivo:** describir arquitectura real, límites entre módulos, dependencias y discrepancias documentales, sin incluir RRHH.

| ID | Qué hacer y cómo | Resultado que se necesita |
|---|---|---|
| ARC-01 | Crear inventario de directorios y archivos por componente, con conteos por tipo y profundidad limitada. Excluir rutas y nombres exclusivos de RRHH de los inventarios funcionales. | Árbol resumido, conteos reproducibles y lista de carpetas relevantes, sin estadísticas de RRHH. |
| ARC-02 | Leer manifiestos y lockfiles del backend, frontend, mobile y ETL: `pyproject.toml`, archivos package/lock, Gradle y configuración. No resolver ni instalar dependencias. | Lenguajes, frameworks, versiones declaradas, versiones fijadas y discrepancias. |
| ARC-03 | Localizar punto de entrada de cada aplicación, creación de app, routers raíz, configuración de servidor y arranque móvil. Inspeccionar archivos concretos. | Flujo de arranque y rutas de entrada con referencias de archivo/línea. |
| ARC-04 | Muestrear y rastrear flujos de módulos incluidos desde router → DTO → servicio → repositorio/modelo → DB. No asumir que la estructura de carpetas garantiza separación real. | Mapa de capas, responsabilidades y excepciones detectadas. |
| ARC-05 | Identificar exclusivamente módulos funcionales dentro del alcance: ventas, facturación/prefacturas, pagos/cobros, compras/proveedores, productos/inventario/movimientos, contratos/servicios cuando tengan efecto económico, tesorería y reportes económicos. | Catálogo de módulos incluidos, responsabilidad y evidencia. No enumerar RRHH ni contar sus rutas. |
| ARC-06 | Buscar importaciones, llamadas de servicios, repositorios compartidos, consultas SQL y escrituras cruzadas entre los módulos incluidos. Seguir referencias concretas, no basarse solo en nombres. | Matriz origen → destino → mecanismo → datos afectados → evidencia → riesgo. Marcar dependencias no verificadas. |
| ARC-07 | Buscar nombres de variables de entorno en código y ejemplos. Comprobar validación, obligatoriedad y valores por defecto sin imprimir valores secretos. | Catálogo de variables, componente, obligatoriedad, origen y riesgo. |
| ARC-08 | Inspeccionar dependencias de PostgreSQL, mensajería, Outbox, WebSocket, Kafka, almacenamiento, APIs y servicios externos. No conectar ni enviar datos. | Servicio, propósito, configuración, modo de fallo y si es obligatorio u opcional. |
| ARC-09 | Revisar Docker/Compose, scripts de despliegue, systemd/nginx, workflows y documentación operativa. No desplegar ni iniciar contenedores. | Arquitectura de ejecución por entorno y pasos de despliegue documentados. |
| ARC-10 | Comparar documentación de arquitectura y operación con código/configuración actuales. | Matriz documento → afirmación → evidencia de código → coincidencia/discrepancia → actualización necesaria. |

**Cierre del bloque:** entregar mapa de arquitectura y dependencias. ARC-06 y ARC-10 requieren evidencia concreta, no conclusiones generales.

## Bloque 3 — Backend, API y reglas

**Objetivo:** revisar calidad, contratos y comportamiento del backend para operaciones incluidas.

| ID | Qué hacer y cómo | Resultado que se necesita |
|---|---|---|
| BE-01 | Ejecutar compilación sintáctica Python sobre carpetas del backend incluidas, sin ejecutar inicializadores ni tests. Excluir rutas/código exclusivos de RRHH. Si compileall escribe `__pycache__`, usar una copia temporal o deshabilitar escritura de bytecode. | Archivos con errores de sintaxis y código de salida. |
| BE-02 | Ejecutar Ruff en rutas incluidas y configuración declarada, sin `--fix`. Excluir RRHH por ruta y revisar reglas globales solo si no inspeccionan código RRHH. | Conteo por regla/archivo y errores relevantes. |
| BE-03 | Revisar importaciones de módulos incluidos. Probar importaciones selectivas solo tras verificar efectos secundarios. No importar módulos RRHH. | Importaciones rotas, dependencias ausentes y riesgos de importación. |
| BE-04 | Inspeccionar configuración y carga de variables en entorno sin secretos. No volcar entorno completo. | Variables obligatorias, validaciones, defaults y fallos previsibles. |
| BE-05 | Revisar si la app puede arrancar en modo de prueba. Antes de importarla, inspeccionar startup/lifespan, eventos de arranque, inicialización DB, migraciones y seeds. Ejecutar solo si se demuestra que no escribe ni inicia procesos externos. | Arranque, rutas montadas, errores y efectos secundarios comprobados. Si no es seguro, bloqueada. |
| BE-06 | Inspeccionar handlers y respuestas ante errores de validación, no encontrado, conflicto y excepción interna. Probar solo en entorno aislado si está autorizado. | Matriz de error, códigos HTTP y ausencia de filtración de detalles internos. |
| BE-07 | Seguir transacciones de operaciones económicas: sesión, begin/commit/rollback, límites y excepciones. | Matriz operación → límites transaccionales → riesgo de escritura parcial. |
| BE-08 | Comparar validaciones de DTO, dominio, servicio y DB para importes, cantidades, IDs, moneda y estados. | Reglas duplicadas, ausentes o contradictorias, con rutas de evidencia. |
| BE-09 | Probar entrada válida de cada operación crítica solo con fixtures sintéticos y DB desechable autorizada. | Respuesta y persistencia esperadas frente a observadas. |
| BE-10 | Probar omisión de campos obligatorios en operaciones críticas aisladas. | Rechazo controlado y ausencia de persistencia parcial. |
| BE-11 | Probar tipos incorrectos, límites, negativos y precisión excesiva según reglas ya definidas. | Validación consistente en backend/DB y mensajes de error. |
| BE-12 | Probar IDs inexistentes en operaciones de consulta/modificación aisladas. | Código HTTP esperado, sin error interno ni cambios. |
| BE-13 | Investigar restricciones de unicidad e idempotencia; probar duplicados solo en DB desechable. | Regla aplicada y evidencia de que no se duplica el hecho. |
| BE-14 | Simular fallo entre pasos de una operación transaccional en DB desechable, solo con autorización. | Rollback completo o evidencia de escritura parcial. |
| BE-15 | Inspeccionar transiciones de estados y probar transiciones prohibidas en DB desechable. | Tabla de estados/transiciones permitidas y rechazadas. |
| BE-16 | Seleccionar pruebas de regresión existentes de módulos incluidos, inspeccionar fixtures/hooks y ejecutarlas individualmente. | Resultado por archivo/caso, sin ejecutar pruebas de RRHH o ambiguas. |

### Inventario obligatorio de API

Para cada ruta incluida, construir una fila con:
- método y path;
- módulo y operación;
- DTO de entrada/salida;
- servicio/repositorio/modelo;
- autenticación y permiso;
- entidad/tenant;
- tablas consultadas y modificadas;
- efecto secundario;
- prueba existente;
- resultado de revisión.

No enumerar rutas de RRHH. No usar el total global de rutas si incluye RRHH.

## Bloque 4 — Base de datos e historial de migraciones

**Objetivo:** verificar estructura, integridad y reproducibilidad del esquema sin consultar ni analizar objetos de RRHH.

| ID | Qué hacer y cómo | Resultado que se necesita |
|---|---|---|
| DB-01 | Obtener versión del cliente/servidor PostgreSQL mediante comandos de versión o conexión de solo lectura autorizada. | Motor y versión exactos. |
| DB-02 | Verificar conexión solo después de identificar y confirmar el destino. Primera conexión de diagnóstico: solo lectura. | Host/puerto/base anonimizados, usuario técnico y resultado. Nunca guardar contraseña. |
| DB-03 | Inventariar únicamente esquemas/tablas/vistas/secuencias que pertenezcan a módulos incluidos. Excluir objetos de RRHH. | Inventario funcional sin objetos de RRHH. |
| DB-04 | Inspeccionar PK, FK, UNIQUE, CHECK y reglas ON DELETE/UPDATE de tablas incluidas. | Matriz de relaciones y restricciones, destacando relaciones ausentes o peligrosas. |
| DB-05 | Revisar índices de tablas incluidas y consultas críticas. | Índices existentes y posibles ausencias/duplicados justificados. |
| DB-06 | Comparar nullability/defaults de columnas con modelos y DTO de módulos incluidos. | Desalineaciones y campos que pueden producir fallos. |
| DB-07 | Clasificar tipos numéricos de importes, cantidades, porcentajes, tasas y saldos. | Matriz campo → tipo DB → tipo Python/DTO → precisión/escala → discrepancia. |
| DB-08 | Revisar timestamps, actor, creación, modificación, confirmación y auditoría de documentos incluidos. | Trazabilidad temporal disponible y faltante. |
| DB-09 | Buscar cascadas y borrados físicos que afecten documentos económicos incluidos. | Riesgo de pérdida de historia y entidades afectadas. |
| DB-10 | Diseñar consultas de solo lectura para detectar huérfanos en relaciones incluidas. Ejecutarlas solo contra una copia/dataset autorizado; no mostrar filas personales. | Conteos agregados de inconsistencias y consulta reproducible. |
| MIG-01 | Ejecutar `alembic heads` y revisar configuración/árbol de revisiones. Si el grafo incluye revisiones de RRHH, registrar únicamente que hay una dependencia técnica fuera de alcance; no inspeccionar su contenido. | Número de heads y si la cadena de migración puede aislarse sin analizar RRHH. |
| MIG-02 | Revisar historial y dependencias de migraciones relacionadas con módulos incluidos. No leer el contenido funcional de migraciones RRHH. | Cadena de revisiones de alcance y dependencias técnicas externas. |
| MIG-03 | Consultar `alembic current` solo contra base temporal o conexión expresamente autorizada de solo lectura. | Revisión registrada y coherencia con el código. |
| MIG-04 | Inicializar base vacía solo tras autorización explícita y confirmación de que es desechable. No ejecutar scripts que inicialicen RRHH como parte de esta evaluación. | Esquema generado para componentes incluidos; registrar bloqueos si la migración global exige RRHH. |
| MIG-05 | Aplicar ruta histórica en otra base temporal aislada, solo con autorización. Excluir migraciones funcionales de RRHH; si no pueden separarse, no ejecutar. | Viabilidad de ruta histórica y bloqueos por dependencias técnicas. |
| MIG-06 | Comparar esquemas de las bases temporales para tablas incluidas: columnas, tipos, defaults, constraints, índices y FK. | Diferencias entre ruta nueva e histórica, sin inspección de objetos RRHH. |
| MIG-07 | Repetir inicialización/migración solo en bases desechables independientes. | Repetibilidad y ausencia de duplicaciones/errores. |
| MIG-08 | Buscar operaciones destructivas en migraciones de módulos incluidos: DROP, DELETE, cambios de tipo, backfills y pérdida potencial. | Lista de operaciones de riesgo con archivo/revisión y análisis. |

**Regla crítica:** si el grafo Alembic requiere ejecutar migraciones de RRHH para construir la base, no ejecutes la cadena completa. Registra la limitación técnica y solicita una estrategia aprobada de aislamiento. No se permite inspeccionar ni ejecutar lógica RRHH para desbloquear esta prueba.

## Bloque 5 — Seguridad

**Objetivo:** verificar controles de acceso en las operaciones económicas incluidas.

| ID | Qué hacer y cómo | Resultado que se necesita |
|---|---|---|
| SEC-01 | Inventariar rutas privadas incluidas y localizar Depends, middleware, decoradores y verificaciones internas. Probar sin token solo en entorno aislado. | Rutas que rechazan acceso anónimo y excepciones justificadas. |
| SEC-02 | Probar token inválido en endpoints críticos aislados. | Denegación correcta, sin efecto en datos. |
| SEC-03 | Probar token expirado usando credenciales de prueba. | Denegación correcta. |
| SEC-04 | Probar usuario autenticado sin permiso. | 403/denegación contractual y cero cambios. |
| SEC-05 | Revisar permisos por rol y posibles rutas de escalamiento. | Matriz rol → acción permitida/denegada. |
| SEC-06 | Si hay multi-tenancy, probar aislamiento con dos entidades sintéticas. | Imposibilidad de leer o modificar datos ajenos. |
| SEC-07 | Cambiar IDs de recursos sintéticos en peticiones de prueba. | No existe acceso horizontal/IDOR. |
| SEC-08 | Revisar permisos para crear, confirmar, anular, reversar y eliminar operaciones económicas. | Matriz de permisos por acción sensible. |
| SEC-09 | Usar un escáner local de secretos solo si ya está instalado y puede limitarse a rutas incluidas; no instalar herramientas. Revisar también logs y ejemplos sin mostrar valores. | Secretos potenciales por ruta y tipo, con valores ocultos. |
| SEC-10 | Inspeccionar CORS, cookies, cabeceras y configuración de despliegue. No probar contra servicios ajenos. | Orígenes permitidos, credenciales, métodos y riesgos. |
| SEC-11 | Revisar respuestas y logs de endpoints incluidos para detectar datos personales o financieros innecesarios. Usar ejemplos sintéticos. | Campos sensibles expuestos y minimización necesaria. |
| SEC-12 | Rastrear auditoría de operaciones económicas: actor, fecha, acción, motivo, entidad y documento relacionado. | Operaciones con auditoría completa/incompleta y evidencia. |

No realices escaneos ofensivos ni pruebas contra servidores de producción. No generes ni uses datos reales.

## Bloque 6 — Pruebas automatizadas y CI/CD

**Objetivo:** determinar qué pruebas aplicables existen y si pueden ejecutarse de forma segura y repetible.

| ID | Qué hacer y cómo | Resultado que se necesita |
|---|---|---|
| TST-01 | Inventariar archivos y frameworks de tests solo de módulos incluidos. Excluir tests y fixtures RRHH. | Matriz de pruebas por módulo y tipo. |
| TST-02 | Leer configuración pytest, conftest, fixtures, autouse, hooks y scripts invocados antes de ejecutar. No ejecutar nada durante esta revisión. | Mapa de efectos secundarios y dependencias de DB/servicios. |
| TST-03 | Demostrar destino seguro: revisar DATABASE_URL, variables, conexiones hardcodeadas, puertos y nombres de DB. No imprimir secretos. | Evidencia de aislamiento. Si no se puede demostrar, bloquear ejecución. |
| TST-04 | Ejecutar pruebas unitarias seleccionadas de módulos incluidos, una por una y tras revisar dependencias. | Conteos passed/failed/skipped y causa de cada fallo. |
| TST-05 | Ejecutar pruebas de integración solo con DB desechable autorizada. Excluir suites mixtas que incluyan hooks RRHH. | Resultado reproducible y evidencia del estado de DB antes/después. |
| TST-06 | Revisar scripts del frontend y ejecutar typecheck/lint/tests/build solo si dependencias ya están instaladas y no se modifica lockfile. Excluir pantallas/funcionalidad RRHH. | Resultado por comando, errores y módulos afectados. |
| TST-07 | Revisar tests y configuración Android. Compilar solo si SDK/JDK ya existen y no se necesita instalar nada. Excluir funcionalidad RRHH. | Estado de compilación/tests y bloqueos del entorno. |
| TST-08 | Obtener cobertura solo de tests de módulos incluidos, con configuración existente y sin ejecutar tests excluidos. | Cobertura por módulo/archivo y límites de medición. |
| TST-09 | Repetir un subconjunto representativo y seguro en las mismas condiciones. | Comparación de resultados y detección de inestabilidad. |
| TST-10 | Clasificar fallos como código, expectativa obsoleta, fixture, entorno, dependencia externa o prueba inestable. | Triage de cada fallo; no mezclar causas. |
| CI-01 | Inventariar workflows que construyen/prueban componentes incluidos. Ignorar workflows exclusivos RRHH. | Workflow, propósito, triggers, jobs y componentes. |
| CI-02 | Validar YAML con parser ya instalado o revisión estática. No instalar actionlint. | Errores sintácticos y referencias inválidas. |
| CI-03 | Revisar triggers y ramas objetivo. No disparar workflows ni hacer push. | Eventos configurados y posibles ejecuciones no deseadas. |
| CI-04 | Comparar versiones de runtime/dependencias con manifiestos y lockfiles. | Incompatibilidades y diferencias local/CI. |
| CI-05 | Revisar configuración del servicio PostgreSQL de CI, healthchecks y aislamiento. | Versión, usuario/base de prueba, lifecycle y riesgos. |
| CI-06 | Leer pasos del job backend y verificar cobertura de pruebas incluidas. No ejecutar CI remoto. | Pasos, comandos, artefactos y brechas. |
| CI-07 | Leer pasos del job frontend. | Typecheck/lint/tests/build esperados y brechas. |
| CI-08 | Leer pasos del job Android. | Compilación/tests esperados y brechas. |
| CI-09 | Verificar configuración de artefactos/logs/cobertura. | Qué se conserva, cuánto tiempo y en qué condiciones. |
| CI-10 | Revisar permisos GITHUB_TOKEN y referencias a secretos sin consultar valores. | Principio de mínimo privilegio y secretos necesarios. |
| CI-11 | Consultar ejecuciones existentes de CI solo si la integración GitHub ya está disponible y el usuario lo permite. No activar ejecuciones. Excluir workflows RRHH. | SHA, fecha, estado por job y logs pertinentes de componentes incluidos. |

No ejecutes `pytest` global ni una suite que incluya hooks de RRHH. Si no se puede construir una selección de pruebas sin riesgo de ejecutar RRHH, deja la prueba bloqueada y documenta el motivo.

## Bloque 7 — Integridad económica y reglas de negocio

**Objetivo:** comprobar que los documentos y movimientos económicos incluidos son trazables, consistentes y permiten reconstruir saldos.

Este bloque prioriza inspección de código, modelos, restricciones y pruebas existentes. Las pruebas dinámicas solo se permiten con datos sintéticos y base desechable autorizada.

### Facturación y prefacturas

| ID | Qué hacer y cómo | Resultado que se necesita |
|---|---|---|
| ECO-01 | Rastrear estados y transiciones de prefactura/factura en rutas, servicios, modelos y DB. | Diagrama de estados y transiciones, incluyendo quién puede ejecutarlas. |
| ECO-02 | Identificar efectos de aprobar/convertir: numeración, documento, ítems, stock, contrato y otros efectos. | Lista de efectos, orden y atomicidad. |
| ECO-03 | Revisar generación de números, constraints únicos y concurrencia. | Garantía de unicidad, huecos permitidos y riesgos. |
| ECO-04 | Reconstruir fórmulas de ítems, descuentos, impuestos, subtotales y total. Probar con ejemplos ficticios si está autorizado. | Fórmula, precisión, redondeo y ejemplo esperado/obtenido. |
| ECO-05 | Rastrear moneda en cabecera, ítems, pagos y saldos. | Moneda explícita y coherente en todo el flujo. |
| ECO-06 | Identificar restricciones de edición después de emitir/confirmar. | Campos editables y bloqueados por estado. |
| ECO-07 | Rastrear anulación, reversión y conservación de documento original. | Historia y efectos compensatorios, sin borrado silencioso. |
| ECO-08 | Comparar datos persistidos con PDF/documento generado usando datos sintéticos. | Coincidencia de importes, moneda, fecha, número e ítems. |

### Pagos y cobros

| ID | Qué hacer y cómo | Resultado que se necesita |
|---|---|---|
| ECO-09 | Revisar cálculo de saldo tras pagos parciales; probar con factura sintética si autorizado. | Saldo pendiente reconstruible. |
| ECO-10 | Comprobar pago total y saldo cero. | Ausencia de diferencias por precisión/redondeo. |
| ECO-11 | Revisar regla de sobrepago y probar límite en DB temporal. | Rechazo o tratamiento explícito y documentado. |
| ECO-12 | Rastrear validación de moneda entre pago y documento. | No comparar monedas distintas sin conversión definida. |
| ECO-13 | Revisar idempotencia, claves únicas y detección de pagos duplicados. | Duplicados prevenidos o detectados. |
| ECO-14 | Rastrear reversión de pago y efectos sobre saldo. | Registro original conservado y saldo recalculado. |
| ECO-15 | Revisar límites transaccionales de crear pago y actualizar estado/saldo. | Atomicidad del hecho económico. |
| ECO-16 | Diseñar y, solo con autorización, ejecutar prueba de concurrencia en DB desechable. | Dos operaciones concurrentes no generan sobrepago ni saldo inconsistente. |
| ECO-17 | Comparar saldo/total pagado almacenado o calculado con suma de pagos válidos aplicados. | Fórmula de reconstrucción y diferencias. |
| ECO-18 | Revisar rutas de eliminación de pagos y restricciones/auditoría. | Imposibilidad de borrar silenciosamente pagos confirmados. |

### Cuentas por cobrar, compras e inventario

| ID | Qué hacer y cómo | Resultado que se necesita |
|---|---|---|
| ECO-19 | Reconstruir saldo por factura/cliente a partir de documentos y cobros válidos. | Fórmula, fuente de verdad y conciliación. |
| ECO-20 | Rastrear estado de cuenta y comparar movimientos con saldo final. | Saldo inicial + movimientos = saldo final, según reglas. |
| ECO-21 | Seguir compra → proveedor → recepción → documento → pago. | Trazabilidad de extremo a extremo. |
| ECO-22 | Reconstruir saldo por proveedor desde compras y pagos válidos. | Cuentas por pagar verificables. |
| ECO-23 | Reconstruir existencias desde movimientos confirmados y comparar con saldo de inventario. | Fuente de verdad y diferencias. |
| ECO-24 | Rastrear anulación/reversión de movimiento de inventario. | Movimiento original preservado y contramovimiento trazable. |
| ECO-25 | Revisar recalculo/reordenamiento temporal de movimientos. | Saldos consistentes ante movimientos fuera de orden. |
| ECO-26 | Revisar unicidad/idempotencia de documentos y movimientos. | Duplicidad detectada o impedida. |

### Tesorería y procesos económicos no relacionados con RRHH

| ID | Qué hacer y cómo | Resultado que se necesita |
|---|---|---|
| ECO-27 | **Solo si el usuario autoriza y se demuestra independencia de RRHH:** investigar fórmulas y trazabilidad de una liquidación no laboral. De lo contrario, no inspeccionar ni ejecutar. | Si queda excluida, registrar expresamente “excluida por alcance; no evaluada”. |
| ECO-28 | **Misma condición que ECO-27:** revisar reejecución de ETL no laboral y duplicados. | Si no se demuestra independencia, excluida sin ejecutar. |
| ECO-29 | **Misma condición que ECO-27:** comparar totales agregados de origen/destino no laboral. | Si no se demuestra independencia, excluida sin consultar datos. |
| ECO-30 | Nómina y cálculos laborales: **excluidos absolutamente**. No inspeccionar, probar ni documentar sus reglas. | No se produce resultado funcional. Registrar solo que está fuera de alcance, sin análisis. |
| ECO-31 | Identificar cajas, bancos, ingresos, egresos y transferencias que pertenezcan a módulos incluidos. | Catálogo de operaciones de tesorería y sus fuentes. |
| ECO-32 | Revisar mecanismos de conciliación bancaria en módulos incluidos. No usar extractos reales. | Correspondencia entre movimientos del sistema y extracto sintético. |
| ECO-33 | Rastrear posibles duplicaciones de un mismo cobro entre módulos incluidos. | Fuente única del hecho y prevención de doble registro. |

### Precisión numérica y monedas

| ID | Qué hacer y cómo | Resultado que se necesita |
|---|---|---|
| ECO-34 | Comparar Decimal/Numeric frente a float/int en campos económicos incluidos. | Matriz de tipos y campos de riesgo. |
| ECO-35 | Rastrear política de redondeo en Python, SQL y frontend. Comprobar ROUND_HALF_UP cuando corresponda. | Regla real aplicada por operación y discrepancias. |
| ECO-36 | Verificar política de dos decimales en campos incluidos. | Campos conformes/no conformes y evidencia. |
| ECO-37 | Verificar que Ficha de Costo permanece excluida de la política acordada de dos decimales. | Confirmación de que no se extiende indebidamente la regla. |
| ECO-38 | Revisar validación de cero, negativos, máximos y escalas excesivas. | Límites definidos y tratamiento. |
| ECO-39 | Rastrear conversión de moneda: tasa, fecha, fuente, moneda origen/destino y persistencia. | Conversión reproducible o brecha documentada. |
| ECO-40 | Preparar casos sintéticos de redondeo y conciliar cálculos entre capas. | Diferencias explicadas y resultados reproducibles. |

### Resultado global del bloque 7

Entregar un mapa por hecho económico:
- documento fuente;
- entidad responsable;
- campos que determinan el importe;
- fórmula;
- moneda;
- reglas de redondeo;
- estado y transiciones;
- movimientos asociados;
- forma de reconstruir el saldo;
- mecanismo de corrección/reversión;
- auditoría disponible;
- pruebas y evidencia.

No diseñar asientos contables ni un libro diario en esta fase.

## Bloque 8 — Integración, observabilidad y recuperación

**Objetivo:** determinar cómo se propagan los hechos entre componentes y cómo se recupera el sistema ante fallos.

| ID | Qué hacer y cómo | Resultado que se necesita |
|---|---|---|
| INT-01 | Rastrear llamadas directas y escrituras cruzadas entre módulos incluidos. | Matriz origen/destino, datos y mecanismo. |
| INT-02 | Inspeccionar eventos de módulos incluidos: productor, consumidor, esquema, versión y momento de emisión. | Catálogo de eventos y flujo. |
| INT-03 | Revisar Outbox: transacción de escritura, publicación, estados y reintentos. | Garantías y riesgos de pérdida/duplicación. |
| INT-04 | Revisar claves idempotentes y deduplicación de consumidores. | Comportamiento ante repetición. |
| INT-05 | Revisar orden/versionado de eventos y efectos sobre estados/saldos. | Riesgo de eventos fuera de orden. |
| INT-06 | Inspeccionar política de reintento, dead-letter y recuperación de consumidores. No detener servicios reales. | Procedimiento y límites de recuperación. |
| INT-07 | Revisar logs y correlación por operación, sin reproducir datos sensibles. | Capacidad de seguir una operación de extremo a extremo. |
| INT-08 | Documentar mecanismo, frecuencia, ubicación y retención de backups. No crear ni borrar copias. | Política de backup y riesgos. |
| INT-09 | Restaurar solo en una instancia temporal autorizada, nunca sobre la original. Si no existe entorno seguro, no ejecutar. | Evidencia de restauración y consistencia. |
| INT-10 | Revisar procedimiento de recuperación y pasos de verificación posteriores. | Runbook, responsables, comprobaciones y brechas. |

# 6. Investigación documental y normativa complementaria

Además de las pruebas técnicas, identifica qué reglas externas o decisiones internas necesitan validación antes de preparar la integración contable. No inventes requisitos legales ni declares cumplimiento normativo sin fuente oficial vigente.

Investiga y documenta como pendientes de validación:
- marco contable y financiero aplicable a la entidad y actividad de Caguayo;
- normas cubanas vigentes sobre contabilidad, documentos justificantes, conservación y control interno;
- tratamiento fiscal e impuestos aplicables a las operaciones incluidas;
- reglas sobre facturación, numeración, anulaciones y rectificaciones;
- tratamiento de pagos, bancos, caja y conciliaciones;
- monedas, tasas de cambio y fechas de reconocimiento;
- compras, proveedores, inventarios y costo, cuando correspondan;
- requisitos de auditoría, trazabilidad y conservación documental;
- requisitos de protección de datos y seguridad aplicables.

Para cada tema, indicar:
1. pregunta normativa concreta;
2. fuente oficial que debe consultarse;
3. norma, resolución o disposición y fecha, si se ha verificado;
4. artículo/apartado relevante;
5. regla del sistema que podría verse afectada;
6. estado: verificado, pendiente o requiere asesoramiento especializado.

No uses fuentes no oficiales como prueba definitiva de una obligación legal. Si no puedes consultar fuentes oficiales actuales, deja la cuestión pendiente. No inspecciones documentación ni procesos de RRHH.

# 7. Informe que OpenCode debe crear

Crear el archivo:

`docs/pre-contabilidad/INFORME_DIAGNOSTICO_FASE_1_OPENCode.md`

El documento debe ser completo y autosuficiente, en español, con esta estructura:

1. Portada: proyecto, rama, SHA probado, fecha/hora y entorno.
2. Resumen ejecutivo: estado de cada bloque, riesgos principales y limitaciones.
3. Alcance y exclusiones: dejar constancia expresa de que RRHH no fue investigado ni evaluado.
4. Método de trabajo y salvaguardas aplicadas.
5. Tabla maestra de todas las pruebas: ID, nombre, estado, método, resultado breve y referencia a evidencia.
6. Resultados detallados de ENV-01 a ENV-09.
7. Resultados detallados de ARC-01 a ARC-10.
8. Resultados detallados de BE-01 a BE-16 e inventario de API incluido.
9. Resultados detallados de DB-01 a DB-10 y MIG-01 a MIG-08.
10. Resultados detallados de SEC-01 a SEC-12.
11. Resultados detallados de TST-01 a TST-10 y CI-01 a CI-11.
12. Resultados detallados de ECO-01 a ECO-40, marcando claramente los IDs excluidos o bloqueados.
13. Resultados detallados de INT-01 a INT-10.
14. Investigación normativa: fuentes oficiales verificadas y preguntas pendientes.
15. Hallazgos: ID, severidad, categoría, evidencia, impacto, reproducción y recomendación.
16. Riesgos y dependencias que impiden cerrar pruebas.
17. Pruebas no ejecutadas, con motivo concreto.
18. Conclusión de preparación por módulo incluido.
19. Plan de siguientes investigaciones y decisiones que requieren al usuario.
20. Anexo de comandos y salidas relevantes, censuradas.

### Plantilla por prueba

Usa este formato repetidamente:

```markdown
### [ID] Nombre de la prueba

- **Estado:**
- **Método:**
- **Alcance inspeccionado:**
- **Commit probado:**
- **Comando/procedimiento:**
- **Resultado esperado:**
- **Resultado observado:**
- **Evidencia:**
- **Conclusión:**
- **Riesgo:**
- **Pendiente/bloqueo:**
```

### Registro de hallazgos

Usar identificadores consecutivos H-001, H-002, etc. Cada hallazgo debe distinguir:
- defecto confirmado;
- riesgo;
- deuda técnica;
- prueba defectuosa/desactualizada;
- limitación de entorno;
- decisión funcional pendiente;
- requisito normativo pendiente.

No presentar un test fallido automáticamente como defecto funcional. Explicar la causa con evidencia.

### Conclusión por módulo

Para cada módulo incluido, indicar:
- integridad de datos;
- trazabilidad;
- reglas de negocio;
- seguridad;
- pruebas;
- dependencias;
- preparación para futura integración contable;
- bloqueos y evidencias faltantes.

No emitir una conclusión sobre RRHH.

# 8. Criterios para considerar la fase 1 cerrada

La fase solo podrá declararse cerrada si:
- todos los IDs aplicables tienen estado y evidencia o una justificación precisa de bloqueo/no ejecución;
- los resultados históricos se distinguen de los resultados nuevos;
- las pruebas críticas de operaciones económicas se han validado o tienen un bloqueo explícito;
- se conoce el estado real de seguridad de los endpoints económicos;
- las migraciones y la integridad de las tablas incluidas están suficientemente caracterizadas;
- las pruebas automatizadas se han ejecutado sin activar RRHH;
- se han investigado las dependencias entre módulos;
- los riesgos críticos/altos están reproducidos o claramente pendientes de verificación;
- existe un mapa de fuentes de verdad y reconstrucción de saldos;
- se identificaron las cuestiones normativas sin inventar cumplimiento;
- el informe contiene evidencias y no solo opiniones.

**No declares la fase cerrada si quedan pruebas críticas bloqueadas.** Puede emitirse un diagnóstico parcial con una lista de condiciones pendientes.

# 9. Entrega final de OpenCode

Al terminar:
1. Guarda el informe en la ruta indicada.
2. Verifica que el archivo existe y que no está vacío.
3. Comprueba que no incluiste información de RRHH ni secretos.
4. Comprueba que no modificaste archivos de aplicación, configuración, tests o workflows.
5. Informa al usuario del SHA probado, bloques completados, bloqueados y hallazgos principales.
6. Enumera cualquier acción que requiera autorización antes de continuar.
7. No hagas commit ni push. El usuario decidirá cómo incorporar el informe al repositorio.

**Prioridad absoluta:** proteger los datos, excluir RRHH y producir evidencia reproducible. Ante cualquier duda sobre el alcance o el destino de una operación, detenerse y solicitar autorización.
