# Pruebas de la fase 1 — Diagnóstico integral

- **Proyecto:** ERP Caguayo / ITEMLI
- **Rama:** `pre-contabilidad`
- **Fase:** 1 — Diagnóstico integral del sistema
- **Estado inicial:** pendiente de ejecución por bloques
- **Responsable de ejecución:** usuario del proyecto
- **Análisis de resultados:** revisión técnica conjunta
- **Entorno de ejecución local:** Termux (Android), shell Fish
- **Objetivo:** obtener una línea base reproducible del código, arquitectura, base de datos, seguridad, pruebas, integridad económica y CI/CD antes de proponer cambios funcionales.

> **Importante sobre la numeración:** este documento llama «fase 1» a la etapa de diagnóstico acordada en el trabajo actual. No debe confundirse con la fase de facturación del Plan Maestro, que comenzará después de cerrar el diagnóstico.

---

## Exclusión expresa: módulo RRHH

**RRHH está en desarrollo y queda fuera del proyecto de preparación contable actual.** No se utilizará ninguna información procedente de ese módulo.

Quedan excluidos de este diagnóstico y de las fases posteriores, mientras no exista una autorización expresa de cambio de alcance:

- Datos, tablas, modelos, DTO, endpoints, servicios, pantallas y reportes de RRHH.
- Trabajadores, expedientes, contratos laborales, nóminas, períodos de nómina y cálculos asociados.
- Pruebas unitarias, de integración, de aceptación y resultados de CI que correspondan exclusivamente a RRHH.
- Relaciones, importaciones, ETL, eventos e integraciones cuyo origen o destino sea RRHH.
- Suposiciones sobre reglas, estados, importes o procesos que todavía estén en desarrollo en RRHH.
- Cualquier cifra o indicador consolidado que incorpore datos de RRHH.

Si una prueba global falla exclusivamente por RRHH, se registrará como **fuera de alcance** y no se utilizará para calificar la preparación de los módulos incluidos. Si un componente compartido depende técnicamente de RRHH, se documentará esa dependencia sin incorporar datos ni reglas de RRHH al análisis contable.

La exclusión no significa borrar, modificar, desactivar ni corregir RRHH. El módulo continúa su desarrollo de forma independiente y no se realizarán cambios sobre él como parte de este trabajo.

## 1. Objetivo y reglas de ejecución

Este documento es el protocolo de pruebas y recolección de evidencias. No es una afirmación de que las pruebas estén aprobadas ni de que el sistema cumpla los criterios.

Durante esta fase:

1. El usuario ejecuta los comandos y procedimientos desde su entorno Termux.
2. Los resultados se envían por bloques, sin necesidad de ejecutar todo de una vez.
3. Se registra el commit exacto sobre el que se hizo cada prueba.
4. Se distinguen los resultados observados de las hipótesis y de los hallazgos del diagnóstico estático.
5. No se modifica código, configuración, datos ni esquema para «hacer pasar» una prueba.
6. Cualquier prueba que necesite escribir datos, enviar solicitudes mutantes o ejecutar migraciones se realiza únicamente en una base desechable y aislada.
7. No se comparten contraseñas, tokens, claves privadas, cadenas de conexión completas ni datos personales o financieros reales. Se deben censurar antes de enviar salidas.

### 1.1 Estados permitidos para cada prueba

| Estado | Significado |
|---|---|
| Pendiente | Todavía no se ha ejecutado. |
| En ejecución | Se está realizando y aún no hay conclusión. |
| Aprobada | El resultado coincide con el comportamiento esperado y existe evidencia. |
| Fallida | Se reprodujo un comportamiento contrario al esperado. |
| Bloqueada | No se pudo ejecutar por una dependencia, permiso o entorno. |
| No aplica | Se justificó que la prueba no corresponde al sistema o entorno. |
| Requiere análisis | El resultado existe, pero necesita inspección adicional. |

**Una prueba no se considera aprobada por el mero hecho de que el comando termine con código cero.** Debe comprobarse el resultado funcional y conservarse la evidencia.

### 1.2 Ficha obligatoria de cada ejecución

Para cada bloque se debe conservar:

- Fecha y hora, con zona horaria si está disponible.
- Rama y commit exacto.
- Nombre del bloque y pruebas ejecutadas.
- Comando o procedimiento utilizado.
- Código de salida, cuando corresponda.
- Salida completa o extracto suficiente, censurando secretos.
- Resultado observado.
- Estado propuesto.
- Incidencias, limitaciones y pruebas no ejecutadas.

Plantilla para reportar:

```text
BLOQUE:
FECHA:
RAMA:
COMMIT:
PRUEBAS EJECUTADAS:
RESULTADO:
ERRORES O ADVERTENCIAS:
PRUEBAS OMITIDAS Y MOTIVO:
EVIDENCIA ADJUNTA:
```

---

## 2. Condiciones de seguridad antes de probar

### 2.1 Prohibiciones durante el diagnóstico inicial

No ejecutar contra una base de datos real o compartida:

- La suite completa de pytest sin verificar antes sus fixtures y su destino.
- Scripts de limpieza, reinicio o carga masiva.
- `alembic upgrade`, `downgrade`, `stamp` o `revision`.
- Pruebas de eliminación, anulación, modificación o creación de pagos/facturas.
- Pruebas de concurrencia que escriban datos.
- Pruebas de restauración sobre la base original.
- Comandos que borren tablas, registros, archivos o volúmenes.

El diagnóstico estático y las consultas de solo lectura pueden realizarse primero. Las pruebas de escritura se diseñarán después para una base PostgreSQL temporal.

### 2.2 Protección de información

Antes de compartir resultados:

- Sustituir usuarios, correos, teléfonos, identificadores personales y datos de clientes por valores ficticios.
- Ocultar `DATABASE_URL`, tokens, claves, contraseñas, secretos de GitHub Actions y variables de entorno sensibles.
- No adjuntar volcados de bases de datos reales.
- Si una salida imprime una URL con credenciales, eliminarla completa y conservar solo el host/base anonimizado.

### 2.3 Requisitos mínimos para pruebas con base de datos

- PostgreSQL desechable, no productivo.
- Base creada exclusivamente para diagnóstico.
- Usuario y credenciales temporales.
- Copia o fixtures sintéticos, nunca datos personales reales.
- Confirmación explícita del destino antes de ejecutar una prueba de escritura.
- Posibilidad de eliminar el entorno completo al terminar, sin afectar otros entornos.

---

## 3. Bloque 1 — Entorno, repositorio y línea base

**Objetivo:** identificar el entorno real, el estado de la copia local y la versión exacta del código.

### Pruebas

| ID | Prueba | Qué se debe comprobar |
|---|---|---|
| ENV-01 | Sistema y arquitectura | Android/Termux, arquitectura y shell utilizados. |
| ENV-02 | Recursos | Espacio disponible y memoria; identificar límites que condicionen las pruebas. |
| ENV-03 | Herramientas | Versiones de Git, Python, Node, Bun y PostgreSQL cliente, si están instaladas. |
| ENV-04 | Estado Git | Rama actual, archivos modificados/no rastreados y ausencia de cambios inesperados. |
| ENV-05 | Remotos | URL/nombre de los remotos, sin credenciales embebidas. |
| ENV-06 | Ramas | Existencia y relación de `pre-contabilidad`, `dev` y sus referencias remotas. |
| ENV-07 | Historial | Últimos commits y commit exacto de HEAD. |
| ENV-08 | Diferencias | Resumen de diferencias entre las ramas de referencia. |
| ENV-09 | Árbol | Estructura de primer nivel y presencia de backend, frontend, mobile, docs y workflows. |

### Evidencia que necesito

- Salida completa del bloque de entorno/repositorio.
- SHA completo de HEAD.
- Nombre de la rama actual.
- Resultado de `git status`.
- Resumen de diferencias entre `dev` y `pre-contabilidad`.
- Espacio libre disponible.

### Criterios de aceptación

- Se identifica sin ambigüedad el repositorio y el commit.
- Se confirma que el trabajo se está realizando en `pre-contabilidad`.
- Se conocen las modificaciones locales antes de continuar.
- No se ejecuta ninguna actualización o instalación como parte de este bloque.

---

## 4. Bloque 2 — Arquitectura y estructura del sistema

**Objetivo:** reconstruir la arquitectura efectiva y localizar los componentes que participan en las operaciones económicas.

### Pruebas

| ID | Prueba | Qué se debe comprobar |
|---|---|---|
| ARC-01 | Inventario de carpetas | Estructura real de backend, frontend, mobile, scripts, infraestructura y documentación. |
| ARC-02 | Tecnologías | Frameworks, versiones y gestores de dependencias declarados. |
| ARC-03 | Puntos de entrada | Aplicación backend, routers, frontend y aplicación Android. |
| ARC-04 | Capas backend | Separación entre rutas, DTO/esquemas, servicios, repositorios, modelos y dominio. |
| ARC-05 | Módulos de negocio | Facturación, ventas, contratos, pagos, compras, inventario y tesorería. **RRHH queda expresamente fuera del alcance.** |
| ARC-06 | Dependencias cruzadas | Accesos directos de un módulo a tablas/repositorios de otro. |
| ARC-07 | Configuración | Variables de entorno requeridas y valores por defecto, sin revelar secretos. |
| ARC-08 | Servicios externos | PostgreSQL, colas, mensajería, almacenamiento, APIs y servicios de terceros. |
| ARC-09 | Ejecución y despliegue | Docker/Podman, scripts, workflows y configuración de entornos. |
| ARC-10 | Documentación | Diferencias entre arquitectura documentada y arquitectura presente en el código. |

### Evidencia que necesito

- Árbol de directorios con profundidad limitada.
- Archivos de dependencias y configuración relevantes.
- Lista de módulos y puntos de entrada.
- Diagrama o descripción de flujo de una petición desde API hasta persistencia.
- Lista de integraciones externas y variables requeridas, con valores sensibles censurados.
- Componentes que no puedan inspeccionarse desde Termux y motivo.

### Criterios de aceptación

- Se puede explicar cómo se inicia cada aplicación.
- Se identifican los límites reales entre módulos.
- Se conocen las dependencias necesarias para ejecutar pruebas.
- Las conclusiones están respaldadas por rutas y archivos concretos.

---

## 5. Bloque 3 — Backend: calidad, API y reglas de negocio

**Objetivo:** verificar la estructura ejecutable del backend y documentar sus contratos y comportamientos sin alterar datos reales.

### 5.1 Inspección estática y calidad

| ID | Prueba | Resultado requerido |
|---|---|---|
| BE-01 | Sintaxis Python | Compilación/validación sintáctica sin errores. |
| BE-02 | Linter | Resultado de Ruff u otra herramienta configurada; errores y advertencias. |
| BE-03 | Importaciones | Identificar módulos que no pueden importarse y dependencias faltantes. |
| BE-04 | Configuración | Validar carga de configuración sin exponer secretos. |
| BE-05 | Arranque | Determinar si la aplicación inicia en entorno de prueba aislado. |
| BE-06 | Manejo de errores | Respuestas coherentes ante datos inválidos, recursos inexistentes y errores internos. |
| BE-07 | Transacciones | Identificar dónde comienzan, confirman y revierten las transacciones. |
| BE-08 | Validación | Comprobar validaciones en DTO, dominio y servicio, no solo en frontend. |

### 5.2 Inventario de API

Se debe generar una matriz con:

- Método HTTP y ruta.
- Módulo responsable.
- Operación (consultar, crear, modificar, confirmar, anular, eliminar, exportar).
- Esquema de entrada y salida.
- Autenticación requerida.
- Permiso funcional requerido.
- Dependencias de base de datos.
- Efectos secundarios.
- Prueba existente y resultado.

Priorizar endpoints de facturas, prefacturas, contratos, pagos, compras, inventario, liquidaciones, nómina y administración.

### 5.3 Pruebas de comportamiento (solo en entorno aislado)

| ID | Prueba | Resultado requerido |
|---|---|---|
| BE-09 | Entrada válida | La operación acepta datos válidos y devuelve respuesta contractual. |
| BE-10 | Campos obligatorios | Datos incompletos se rechazan sin persistencia parcial. |
| BE-11 | Tipos y límites | Tipos incorrectos, importes negativos no permitidos y límites inválidos se rechazan. |
| BE-12 | Recurso inexistente | Respuesta controlada, sin error interno ni modificación. |
| BE-13 | Duplicados | Se aplica la regla de unicidad o idempotencia definida. |
| BE-14 | Error intermedio | La transacción revierte todos los cambios que debían ser atómicos. |
| BE-15 | Estados terminales | No se permiten cambios incompatibles con el estado confirmado/anulado/cerrado. |
| BE-16 | Regresión | Las operaciones válidas previas siguen funcionando. |

### Evidencia que necesito

- Comandos ejecutados y sus códigos de salida.
- Salida de sintaxis, linter y pruebas.
- Inventario de rutas.
- Para cada prueba HTTP: método, ruta, tipo de usuario/token (nunca el token), código HTTP y cuerpo censurado.
- Consultas antes/después en la base desechable para confirmar persistencia o ausencia de cambios.
- Trazas de error relevantes, sin secretos.

### Criterios de aceptación

- Backend arranca en el entorno aislado.
- No hay errores de sintaxis ni importaciones sin explicar.
- Las rutas críticas tienen contrato y autorización identificados.
- Los fallos no dejan operaciones parciales.
- Se dispone de evidencia para cada operación crítica.

---

## 6. Bloque 4 — Base de datos, esquema y migraciones

**Objetivo:** comprobar la reproducibilidad del esquema, la integridad referencial y la seguridad de los procesos de migración.

### 6.1 Inventario

| ID | Prueba | Resultado requerido |
|---|---|---|
| DB-01 | Motor y versión | Motor PostgreSQL y versión utilizada. |
| DB-02 | Conexión | Conexión desde entorno aislado, sin divulgar credenciales. |
| DB-03 | Esquemas y tablas | Inventario de esquemas, tablas, vistas y secuencias. |
| DB-04 | Relaciones | PK, FK, UNIQUE, CHECK y reglas ON DELETE/ON UPDATE. |
| DB-05 | Índices | Índices existentes y posibles duplicados/ausencias relevantes. |
| DB-06 | Nulabilidad/defaults | Columnas nullable, defaults y diferencias con modelos. |
| DB-07 | Tipos numéricos | Tipos usados en cantidades, importes, porcentajes y tasas. |
| DB-08 | Auditoría temporal | Campos de creación, actualización, confirmación y actor. |
| DB-09 | Borrados | Identificar cascadas y borrados físicos en entidades económicas. |
| DB-10 | Datos huérfanos | Detectar referencias inválidas y registros sin documento fuente. |

### 6.2 Alembic y reproducibilidad

| ID | Prueba | Resultado requerido |
|---|---|---|
| MIG-01 | Heads | Número de heads y explicación de ramas de migración. |
| MIG-02 | Historial | Cadena completa de revisiones y dependencias. |
| MIG-03 | Revisión actual | Versión registrada en una base de prueba existente. |
| MIG-04 | Base nueva | Resultado de inicializar una base vacía por el mecanismo previsto. |
| MIG-05 | Ruta histórica | Resultado de aplicar migraciones desde una revisión base válida en otra base temporal. |
| MIG-06 | Comparación | Diferencias de columnas, tipos, defaults, constraints, índices, FK y catálogos entre ambas rutas. |
| MIG-07 | Repetibilidad | Determinar si el proceso puede repetirse sin errores ni efectos duplicados. |
| MIG-08 | Operaciones destructivas | Identificar DROP, DELETE, cambios de tipo, backfills y pérdida potencial de datos. |

**No ejecutar MIG-04 a MIG-08 hasta que se haya preparado una base temporal desechable y revisado el procedimiento exacto.** No ejecutar downgrade en una base con información que se quiera conservar.

### 6.3 Integridad relacional y consistencia

Comprobar, como mínimo:

- Factura e ítems.
- Factura y contrato/cliente.
- Factura y pagos.
- Pago y moneda.
- Compra y proveedor.
- Movimiento y producto/almacén.
- Liquidación y persona/período.
- Nómina y trabajador/período.
- Documentos y archivos/comprobantes.
- Entidad/tenant y todos los documentos asociados, si existe multi-tenancy.

### Evidencia que necesito

- Versión de PostgreSQL y Alembic.
- Salida de `alembic heads` y `alembic history`.
- Inventario de tablas y constraints.
- Esquema de ambas bases temporales o comparación automatizada.
- Conteos agregados y consultas de inconsistencias, nunca filas con datos personales reales.
- Log de migración y código de salida.

### Criterios de aceptación

- Se conoce el esquema efectivo.
- La historia de migraciones es comprensible.
- Las rutas de inicialización producen esquemas equivalentes o las diferencias están justificadas.
- No existen huérfanos ni inconsistencias sin registrar.
- Las operaciones destructivas están identificadas y protegidas.

---

## 7. Bloque 5 — Seguridad, autenticación y autorización

**Objetivo:** comprobar que el servidor protege los datos y las operaciones económicas independientemente de la interfaz.

### 7.1 Matriz de autorización

Para cada endpoint crítico registrar:

| Campo | Contenido |
|---|---|
| Endpoint | Método y ruta. |
| Sin autenticar | Código y resultado. |
| Usuario autenticado sin permiso | Código y resultado. |
| Usuario con permiso | Código y resultado. |
| Usuario de otra entidad/tenant | Código y resultado, si aplica. |
| Efecto sobre datos | Confirmar que una petición denegada no cambia datos. |
| Evidencia | ID de prueba, log o consulta en base desechable. |

### 7.2 Pruebas

| ID | Prueba | Resultado requerido |
|---|---|---|
| SEC-01 | Endpoints sin token | Operaciones privadas responden 401/403 según contrato. |
| SEC-02 | Token inválido | Acceso denegado. |
| SEC-03 | Token expirado | Acceso denegado. |
| SEC-04 | Usuario sin permiso | Acceso denegado, sin cambio de datos. |
| SEC-05 | Escalamiento de privilegios | Un rol no puede ejecutar funciones de rol superior. |
| SEC-06 | Aislamiento entre entidades | No se consultan ni modifican datos de otra entidad/tenant. |
| SEC-07 | Acceso directo a recursos | No se puede cambiar el ID de factura/pago para acceder a recursos ajenos. |
| SEC-08 | Operaciones sensibles | Crear, confirmar, anular, reversar y eliminar exigen permiso específico. |
| SEC-09 | Secretos | No hay claves o contraseñas en código, logs o respuestas. |
| SEC-10 | CORS y configuración | Orígenes y cabeceras configurados de acuerdo con el despliegue. |
| SEC-11 | Datos personales | API y logs exponen solo lo necesario. |
| SEC-12 | Auditoría | Actor, fecha, acción, motivo y referencia quedan registrados en operaciones sensibles. |

Las pruebas de SEC-01 a SEC-08 deben realizarse con datos sintéticos y autorización del responsable del entorno. No se deben realizar pruebas de intrusión contra servicios ajenos.

### Hallazgos que requieren especial atención

El diagnóstico estático anterior señaló que el router de pagos no mostraba una dependencia de autenticación explícita. Esta observación debe verificarse en ejecución y contra cualquier middleware o protección externa existente. No debe considerarse resuelta ni confirmada solo por el resultado de una llamada aislada.

### Evidencia que necesito

- Matriz endpoint/rol/resultado.
- Códigos HTTP y respuestas censuradas.
- Prueba de que una solicitud denegada no modificó la base.
- Configuración de CORS y middleware sin secretos.
- Ejemplos de eventos de auditoría anonimizados.

### Criterios de aceptación

- Todas las operaciones privadas están protegidas en backend.
- Los permisos son granulares y se verifican en el servidor.
- No existe acceso cruzado entre entidades.
- Las operaciones sensibles dejan trazabilidad.
- No se exponen secretos ni información innecesaria.

---

## 8. Bloque 6 — Suite de pruebas y CI/CD

**Objetivo:** conocer qué pruebas existen, qué ejecutan realmente y si el pipeline ofrece evidencia reproducible.

### 8.1 Pruebas locales y automatizadas

| ID | Prueba | Resultado requerido |
|---|---|---|
| TST-01 | Inventario | Identificar pruebas unitarias, integración, API, frontend y Android. |
| TST-02 | Configuración pytest | Revisar fixtures, variables de entorno y hooks de limpieza. |
| TST-03 | Seguridad de destino | Demostrar que pytest no apunta a producción ni a una base compartida. |
| TST-04 | Backend unitario | Resultado de pruebas unitarias aisladas. |
| TST-05 | Backend integración | Resultado contra PostgreSQL desechable. |
| TST-06 | Frontend | Typecheck, lint, tests y build. |
| TST-07 | Android | Tests unitarios y compilación debug. |
| TST-08 | Cobertura | Cobertura por módulo y reglas de exclusión. |
| TST-09 | Repetibilidad | Comparar resultados de dos ejecuciones equivalentes. |
| TST-10 | Fallos | Identificar pruebas flaky, omitidas o dependientes de servicios externos. |

**No ejecutar pytest hasta completar TST-02 y TST-03.** El diagnóstico previo detectó un hook de limpieza en `backend/tests/conftest.py`; es obligatorio comprobar el destino de la conexión antes de ejecutar.

### 8.2 GitHub Actions

| ID | Prueba | Resultado requerido |
|---|---|---|
| CI-01 | Inventario de workflows | Nombre, triggers, ramas, permisos y jobs. |
| CI-02 | Sintaxis YAML | Workflow válido. |
| CI-03 | Triggers | Se activa en los eventos y ramas previstos. |
| CI-04 | Dependencias | Versiones de runtimes y gestores coherentes con lockfiles. |
| CI-05 | PostgreSQL de CI | Servicio temporal saludable y aislado. |
| CI-06 | Backend | Instalación, lint, migraciones y tests ejecutados. |
| CI-07 | Frontend | Instalación congelada, typecheck, lint, tests y build. |
| CI-08 | Android | Compilación y pruebas ejecutadas. |
| CI-09 | Artefactos | Informes y logs se cargan incluso cuando fallan los jobs. |
| CI-10 | Secretos/permisos | El workflow usa permisos mínimos y no requiere secretos productivos. |
| CI-11 | Resultado integral | Estado final de cada job y causa real de fallos. |

### Evidencia que necesito

- Lista de workflows.
- Enlace o identificador de cada ejecución.
- SHA del commit probado.
- Estado de cada job y paso.
- Logs de pasos fallidos.
- Artefactos JUnit, cobertura y APK si corresponden.
- Pruebas omitidas y razón.
- Confirmación de que el workflow no utiliza bases productivas.

### Criterios de aceptación

- El pipeline se ejecuta sobre el commit esperado.
- Los componentes incluidos en el alcance (backend, frontend y Android, cuando corresponda) reportan estado real. Las pruebas, datos, dependencias o resultados exclusivos de RRHH no se consideran.
- Las pruebas usan dependencias y bases aisladas.
- Los artefactos y logs permiten reproducir y analizar los fallos.
- Las versiones de herramientas son coherentes y están justificadas.

---

## 9. Bloque 7 — Integridad económica y reglas de negocio

**Objetivo:** comprobar que los hechos económicos pueden reconstruirse y conciliarse desde documentos y movimientos, y que no se alteran silenciosamente.

Las pruebas de este bloque son principalmente de inspección y diseño. Las que creen o modifiquen operaciones se ejecutarán más adelante en una base desechable.

### 9.1 Facturación y prefacturas

| ID | Prueba | Resultado requerido |
|---|---|---|
| ECO-01 | Ciclo de prefactura | Estados y transiciones reales documentados. |
| ECO-02 | Aprobación | Efectos de aprobar: numeración, stock, contrato y documento. |
| ECO-03 | Numeración | Unicidad, secuencia y comportamiento concurrente. |
| ECO-04 | Ítems | Subtotales, descuentos, impuestos, cantidades y total reconstruibles. |
| ECO-05 | Moneda | Moneda explícita en documento, ítems y cálculos. |
| ECO-06 | Edición | Restricciones tras emitir/confirmar. |
| ECO-07 | Anulación | Historia conservada y efectos compensatorios definidos. |
| ECO-08 | Documento impreso/PDF | Coincidencia con los datos persistidos. |

### 9.2 Pagos y cobros

| ID | Prueba | Resultado requerido |
|---|---|---|
| ECO-09 | Pago parcial | Pendiente correcto tras cada pago. |
| ECO-10 | Pago total | Saldo cero sin diferencias de redondeo. |
| ECO-11 | Sobrepago | Se rechaza o gestiona según regla aprobada. |
| ECO-12 | Moneda distinta | No se comparan monedas distintas sin conversión documentada. |
| ECO-13 | Pago duplicado | Idempotencia o detección de duplicado. |
| ECO-14 | Reversión | Pago revertido deja historia y saldo correcto. |
| ECO-15 | Atomicidad | Registro de pago y actualización derivada ocurren en una transacción coherente. |
| ECO-16 | Concurrencia | Dos pagos simultáneos no generan sobrepago ni saldo inconsistente. |
| ECO-17 | Reconstrucción | Total pagado derivado coincide con suma de pagos válidos/aplicados. |
| ECO-18 | Eliminación | No se pierde historia de cobros confirmados por borrado ordinario. |

### 9.3 Saldos, compras e inventario

| ID | Prueba | Resultado requerido |
|---|---|---|
| ECO-19 | Cuentas por cobrar | Saldo por factura y cliente reconstruible. |
| ECO-20 | Estado de cuenta | Movimientos y saldo final concilian. |
| ECO-21 | Compras | Documento, proveedor, recepción y pago relacionados. |
| ECO-22 | Cuentas por pagar | Saldo por proveedor reconstruible. |
| ECO-23 | Inventario | Existencias coinciden con movimientos válidos. |
| ECO-24 | Cancelación de movimiento | La reversión mantiene historia y saldo. |
| ECO-25 | Movimiento fuera de orden | Recalcular saldos no produce divergencias. |
| ECO-26 | Duplicidad | No se aplican dos veces movimientos o documentos. |

### 9.4 Tesorería y flujos económicos incluidos

| ID | Prueba | Resultado requerido |
|---|---|---|
| ECO-27 | Liquidaciones | Fórmulas, porcentajes, importes y saldos reproducibles. |
| ECO-28 | Reejecución ETL | No duplica registros ni importes. |
| ECO-29 | Conciliación ETL | Totales de origen y destino explicables. |
| ECO-30 | Nómina | Período, aprobación, cierre, reliquidación y pago trazables. |
| ECO-31 | Tesorería | Cajas, bancos, ingresos, egresos y transferencias identificados. |
| ECO-32 | Conciliación bancaria | Saldo del sistema conciliable con extracto. |
| ECO-33 | Doble contabilización operativa | Un mismo cobro no se registra dos veces en módulos distintos. |

### 9.5 Política numérica y monedas

| ID | Prueba | Resultado requerido |
|---|---|---|
| ECO-34 | Precisión | Tipos decimales adecuados para importes y cantidades. |
| ECO-35 | Redondeo | Regla central aplicada consistentemente, incluyendo ROUND_HALF_UP donde corresponda. |
| ECO-36 | Dos decimales | Aplicación de política del proyecto en campos dentro de su alcance. |
| ECO-37 | Excepción Ficha de Costo | La exclusión acordada se conserva. |
| ECO-38 | Límites | Cero, negativos, valores máximos y precisión excesiva gestionados. |
| ECO-39 | Conversión | Tasa, fecha, origen y destino de moneda documentados. |
| ECO-40 | Reconciliación | Diferencias de redondeo explicadas y reproducibles. |

### Reglas conocidas que deben respetarse al analizar

- La política de dos decimales se aplica a los campos de negocio incluidos en su alcance; **Ficha de Costo está excluida**.
- En el ETL de liquidaciones, `persona_liquidacion.importe` corresponde al importe bruto del dump.
- El campo «porciento caguayo» corresponde a «porciento gestion».
- El monto Caguayo se calcula a partir del importe y el porcentaje de gestión.
- El monto tributario se calcula sobre el devengado, conforme a la regla documentada.
- El diagnóstico debe volver a comprobar estas reglas en el código y datos de prueba; no se deben asumir correctas por estar documentadas.

### Evidencia que necesito

- Fórmulas identificadas con archivo y función.
- Datos sintéticos de entrada y resultado esperado/obtenido.
- Diferencias de conciliación, con importes ficticios.
- Consultas agregadas antes/después.
- Casos de redondeo y moneda.
- Identificación de la fuente de verdad de cada saldo.

### Criterios de aceptación

- Cada importe se puede explicar desde sus documentos fuente.
- No se mezclan monedas sin conversión.
- Los saldos se reconstruyen a partir de movimientos válidos.
- Los procesos repetidos no duplican hechos económicos.
- Las operaciones confirmadas se corrigen con reversión trazable.
- Las reglas numéricas acordadas se aplican de manera consistente.

---

## 10. Bloque 8 — Integración, observabilidad y recuperación

**Objetivo:** conocer cómo se propagan los cambios entre módulos y cómo se recupera el sistema ante fallos.

### Pruebas

| ID | Prueba | Resultado requerido |
|---|---|---|
| INT-01 | Integraciones directas | Inventario de llamadas entre módulos y escrituras cruzadas. |
| INT-02 | Eventos | Eventos existentes, esquema, versión y productor/consumidor. |
| INT-03 | Outbox | Persistencia, reintentos y estado de publicación. |
| INT-04 | Idempotencia | Un mismo evento/comando no produce efectos duplicados. |
| INT-05 | Orden | Eventos fuera de orden no corrompen saldos/estados. |
| INT-06 | Fallo de consumidor | Reintento o cola de error sin perder el evento. |
| INT-07 | Observabilidad | Logs correlacionables por operación, sin datos sensibles. |
| INT-08 | Backup | Procedimiento, frecuencia, ubicación y retención documentados. |
| INT-09 | Restauración | Restauración comprobada en entorno temporal. |
| INT-10 | Recuperación | Procedimiento para recuperar servicios y verificar consistencia. |

### Evidencia que necesito

- Diagrama productor → evento → consumidor.
- Configuración relevante censurada.
- Logs de una operación sintética correlacionada.
- Resultado de reintentos y duplicados.
- Evidencia de restauración en una base temporal.
- Tiempo y pasos necesarios para recuperar el entorno.

### Criterios de aceptación

- Los eventos no se pierden silenciosamente.
- Los consumidores son idempotentes o documentan sus límites.
- Se puede seguir una operación entre módulos.
- Existe una estrategia de backup y una restauración demostrada.

---

## 11. Orden de ejecución y entregas

La ejecución será progresiva. No es necesario completar todos los bloques en una sola sesión.

| Orden | Bloque | Dependencia | Entrega |
|---:|---|---|---|
| 1 | Entorno y repositorio | Ninguna | Línea base de Git y Termux. |
| 2 | Arquitectura | Bloque 1 | Inventario de componentes y módulos. |
| 3 | Backend | Bloque 2 | Calidad, rutas y contratos. |
| 4 | Base de datos | Bloques 2 y 3 | Esquema, migraciones e integridad. |
| 5 | Seguridad | Bloques 3 y 4 | Matriz de autorización y resultados. |
| 6 | Pruebas y CI/CD | Bloques 1–4 | Resultados automatizados reproducibles. |
| 7 | Integridad económica | Bloques 3–6 | Conciliaciones y reglas verificadas. |
| 8 | Integración y recuperación | Bloques 2–7 | Eventos, trazabilidad y restauración. |

**Primera entrega solicitada:** completar únicamente el Bloque 1. No avanzar al siguiente bloque hasta revisar sus resultados y decidir los comandos siguientes.

---

## 12. Registro consolidado de resultados

Esta tabla se actualizará conforme se reciban evidencias. No marcar como aprobada una prueba que no se haya ejecutado.

| Bloque | Estado | Fecha | Commit | Resumen / referencia de evidencia |
|---|---|---|---|---|
| 1. Entorno y repositorio | Pendiente | — | — | — |
| 2. Arquitectura | Pendiente | — | — | — |
| 3. Backend | Pendiente | — | — | — |
| 4. Base de datos y migraciones | Pendiente | — | — | — |
| 5. Seguridad | Pendiente | — | — | — |
| 6. Pruebas y CI/CD | Pendiente | — | — | — |
| 7. Integridad económica | Pendiente | — | — | — |
| 8. Integración y recuperación | Pendiente | — | — | — |

### 12.1 Registro de hallazgos

Cada hallazgo tendrá un identificador y contendrá:

- **ID:** por ejemplo, `H-001`.
- **Prueba relacionada:** ID de la prueba que lo detectó.
- **Severidad:** crítica, alta, media o baja.
- **Tipo:** defecto confirmado, riesgo, deuda técnica, decisión pendiente o limitación de entorno.
- **Descripción:** comportamiento observado, sin especulación.
- **Evidencia:** commit, ruta, log, consulta o captura.
- **Impacto:** efecto funcional, económico, de seguridad o de operación.
- **Reproducción:** pasos mínimos en entorno aislado.
- **Recomendación:** posible solución, todavía no implementada.
- **Estado:** abierto, en análisis, aceptado, corregido o verificado.

### 12.2 Resumen de salida de la fase

El diagnóstico se considerará cerrado cuando:

- Los ocho bloques tengan resultado o justificación documentada de bloqueo/no aplicación.
- Los riesgos críticos y altos estén reproducidos o descartados con evidencia.
- Se conozca el estado real de las pruebas y del pipeline.
- Se haya verificado la seguridad de ejecución de las pruebas.
- Exista un inventario de brechas por módulo.
- Se hayan identificado las decisiones de negocio y normativas aún pendientes.
- Se presente un informe de diagnóstico con prioridades y plan de corrección aprobado.

Cerrar el diagnóstico **no significa** que todos los defectos estén corregidos. Significa que existe evidencia suficiente para decidir, priorizar y comenzar las fases de preparación funcional sin trabajar sobre suposiciones.

---

## 13. Referencias internas

- [Plan maestro de preparación para contabilidad](PLAN_MAESTRO_PRECONTABILIDAD.md)
- [Diagnóstico inicial del ERP](DIAGNOSTICO_INICIAL.md)
- [Workflow de diagnóstico integral](../../.github/workflows/pre-contabilidad-diagnostico.yml)
- [Índice de preparación para contabilidad](README.md)

---

**Regla final:** durante esta fase el usuario ejecuta y entrega resultados; el análisis determina qué se aprueba, qué debe repetirse y qué requiere una prueba adicional. No se realizan cambios funcionales ni se alteran datos reales como parte del diagnóstico.
