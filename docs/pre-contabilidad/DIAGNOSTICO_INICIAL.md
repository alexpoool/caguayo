# Diagnóstico inicial del ERP Caguayo

- **Rama:** `pre-contabilidad`
- **Commit inspeccionado:** `d7b39753a0d2ae80b428bf313326ef63d18157e9`
- **Fecha:** 15 de diciembre de 2026
- **Estado:** revisión estática inicial; ejecución integral pendiente
- **Alcance:** backend, modelos, servicios, rutas, pruebas, migraciones, CI, frontend y mobile a nivel de estructura.

## 1. Alcance y método

Se inspeccionaron instrucciones del repositorio, árbol completo de archivos, estructura de backend/frontend/mobile, workflows existentes y código de las áreas de facturación, pagos, ventas, compras, inventario, migraciones y mensajería.

Este documento separa:
- **Hallazgo confirmado por código:** el comportamiento está expresado directamente en los archivos revisados.
- **Riesgo:** consecuencia posible que debe reproducirse o analizarse en ejecución.
- **Pendiente:** no se ha comprobado todavía.

No se ejecutó todavía la suite completa ni se consultó una base de datos real. No se realizaron cambios funcionales.

## 2. Hallazgos prioritarios

### D-01 — Endpoints de pagos sin dependencia de autenticación

**Prioridad:** crítica  
**Estado:** confirmado por inspección estática; falta prueba HTTP en CI.

Archivos:
- `backend/src/routes/pagos.py`
- `backend/src/routes/api.py`
- `backend/main.py`

El router de pagos está incluido en el router principal de la API. Sus operaciones `POST /pagos`, `GET /pagos/factura/{factura_id}` y `DELETE /pagos/{pago_id}` solo declaran la dependencia de sesión de base de datos; no declaran `require_auth`, `verify_auth` ni otra dependencia de autenticación. En `main.py` se incluye el router principal y no se encontró un middleware global de autenticación que compense esa ausencia.

**Impacto potencial:** un cliente que alcance la API podría registrar, consultar o eliminar pagos sin autenticarse. Esto compromete confidencialidad e integridad de información financiera.

**Acción requerida:** reproducir con solicitudes sin token en un PostgreSQL desechable; revisar si existe algún control externo de red/proxy; proteger cada operación en backend con autenticación y autorización granular, y agregar pruebas negativas (401/403). No aplicar el arreglo dentro de este diagnóstico sin revisar el patrón de autorización del resto de módulos.

### D-02 — Eliminación física de pagos y cascada desde factura

**Prioridad:** alta  
**Estado:** confirmado por código.

Archivos:
- `backend/src/models/pago.py`
- `backend/src/services/pago_service.py`
- `backend/src/repository/pago_repo.py`
- `backend/src/routes/pagos.py`

El modelo `Pago` define `id_factura` con FK `ON DELETE CASCADE`. El servicio ofrece `delete`, el repositorio ejecuta `db.delete(pago)` y la API publica un endpoint DELETE. Por tanto, el flujo permite eliminar físicamente un pago; además, una eliminación física de la factura en base de datos podría arrastrar pagos por la FK.

Existe una prueba previa que comprueba que la eliminación lógica de una factura con pagos conserva los pagos. Esto demuestra una protección en ese flujo concreto, pero no elimina el riesgo de otras rutas, SQL directo, cascadas o procesos administrativos.

**Impacto:** pérdida de historia de cobros y alteración retrospectiva de saldos.

**Acción requerida:** inventariar todos los caminos de eliminación de facturas/pagos; decidir el modelo de reversión; bloquear borrado físico de pagos confirmados y conservar auditoría.

### D-03 — Doble persistencia del total pagado y transacción dividida

**Prioridad:** alta  
**Estado:** confirmado por código.

Archivos:
- `backend/src/services/pago_service.py`
- `backend/src/repository/pago_repo.py`
- `backend/src/models/contrato.py`

El repositorio `create_pago` inserta y hace `commit`. Después, el servicio actualiza `factura.pago_actual` y hace otro `commit`. El total pagado también se reconstruye sumando los registros de `pago`.

**Riesgo:** si falla la segunda confirmación, el pago puede quedar persistido mientras `pago_actual` conserva un valor anterior. Además, mantener un acumulado persistido y una suma derivada permite divergencias.

**Acción requerida:** una sola transacción atómica en el caso de uso; definir una fuente de verdad y una conciliación/reconstrucción para datos históricos.

### D-04 — Falta validación explícita de moneda del pago

**Prioridad:** alta  
**Estado:** confirmado parcialmente por código.

Archivos:
- `backend/src/models/pago.py`
- `backend/src/dto/pago_dto.py`
- `backend/src/services/pago_service.py`

`Pago.id_moneda` y el campo equivalente del DTO son opcionales. El servicio compara el monto del pago con el pendiente de la factura, pero en el flujo inspeccionado no comprueba explícitamente que ambas monedas coincidan ni aplica una conversión con tasa y fecha.

**Impacto:** posible comparación o suma de importes de monedas diferentes como si fueran equivalentes.

**Acción requerida:** definir regla de moneda y conversión antes de modificar el servicio; agregar pruebas para misma moneda, moneda distinta, moneda nula y tipo de cambio documentado.

### D-05 — Riesgo de sobrepago bajo concurrencia

**Prioridad:** alta  
**Estado:** riesgo inferido de la implementación; falta reproducción.

Archivo:
- `backend/src/services/pago_service.py`

El servicio consulta el total pagado y calcula el pendiente antes de insertar el nuevo pago. No se observó bloqueo de la factura ni mecanismo de serialización/idempotencia en ese flujo.

**Impacto potencial:** dos solicitudes concurrentes podrían leer el mismo pendiente y ambas aprobar importes que, sumados, excedan el saldo.

**Acción requerida:** prueba concurrente en PostgreSQL; después decidir bloqueo de fila, actualización condicional o mecanismo equivalente, con transacción única.

### D-06 — Ruta especial de Alembic omite la cadena de migraciones en bases nuevas

**Prioridad:** crítica para reproducibilidad de esquema  
**Estado:** confirmado por código.

Archivo:
- `backend/alembic/env.py`

Cuando la base se considera nueva, `do_run_migrations` ejecuta `target_metadata.create_all`, carga datos genéricos y llama a `_stamp_to_head`. Esa operación escribe todas las revisiones actuales en `alembic_version`, sin ejecutar cada migración histórica.

El propio código explica que se hace para evitar conflictos entre migraciones bootstrap e incrementales. Esto puede ser una estrategia intencional, pero implica que una base nueva se construye de forma distinta a una base que recorre la historia de migraciones.

**Impacto:** diferencias entre esquema creado desde modelos y esquema producido por migraciones, especialmente cuando las migraciones contienen defaults, constraints, índices, transformaciones o backfills que no están reflejados en metadata. El comentario del modelo `Cliente.valido` documenta un caso histórico en que se necesitó un `server_default` porque el ALTER de una migración no se ejecutaba en instalaciones nuevas.

**Acción requerida:** diseñar una prueba comparativa en dos bases temporales: (A) bootstrap actual desde metadata y (B) recorrido real de migraciones desde una revisión base válida. Comparar columnas, tipos, nulabilidad, defaults, índices, constraints, FKs y datos de catálogo. No cambiar este mecanismo hasta conocer la historia legacy y la estrategia de instalación.

### D-07 — La suite de pruebas puede modificar y limpiar la base configurada

**Prioridad:** crítica para seguridad de pruebas  
**Estado:** confirmado por código.

Archivo:
- `backend/tests/conftest.py`

Los fixtures conectan directamente a `DATABASE_URL`. El hook `pytest_sessionfinish` abre conexión PostgreSQL y ejecuta múltiples `UPDATE` y `DELETE` para limpiar registros de prueba. Algunos tests de integración también realizan SQL directo y borran registros al terminar.

**Impacto:** ejecutar la suite contra una base compartida o productiva puede modificar datos ajenos o eliminar registros que coincidan con los patrones de limpieza.

**Acción requerida:** ejecutar la suite solo contra una base efímera de CI o entorno aislado, validar explícitamente el nombre/host de la base y separar pruebas unitarias de integración. No reutilizar secretos de producción.

### D-08 — El catálogo de funcionalidades y las rutas necesitan una auditoría de autorización

**Prioridad:** alta  
**Estado:** pendiente de auditoría transversal.

El backend contiene un catálogo de funcionalidades por módulo y una dependencia `require_auth`, pero los routers no siguen necesariamente un patrón uniforme: pagos no usa la dependencia; ventas valida mediante `verify_auth`; los GET de ventas/compras están descritos como públicos. La existencia de un catálogo no demuestra que cada operación lo aplique.

**Acción requerida:** construir matriz endpoint → autenticación → permiso funcional → alcance de dependencia/tenant → prueba negativa. Auditar especialmente lecturas financieras, escrituras, exportaciones, reportes y endpoints administrativos.

## 3. Hallazgos positivos y capacidades existentes

- El backend tiene capas reconocibles de rutas, servicios, repositorios, DTO, modelos, dominio, mensajería y utilidades; sus propias instrucciones advierten que los módulos históricos no son uniformes y que no se debe imponer una reescritura global.
- La lógica de compras y ventas usa `Decimal` para subtotales y mantiene transiciones de estado explícitas (`PENDIENTE → COMPLETADA/ANULADA`); debe comprobarse si las operaciones posteriores impiden modificar documentos terminales.
- El módulo de inventario usa `movimiento` como fuente de verdad y `saldos` como snapshot derivado; el servicio reconstruye la cadena al cancelar o registrar movimientos fuera de orden.
- Existe un Outbox para eventos de mensajería con reintentos y publicación al menos una vez. No equivale todavía a un contrato de eventos económicos para integrar facturas, cobros, compras, inventario y nómina con contabilidad.
- Hay pruebas específicas para prefacturas: no deben afectar stock antes de aprobación; al aprobarse la fila cambia de `PREFACTURA` a `FACTURA`, se renumera y se crean movimientos. La decisión de conservar este diseño requiere validación funcional, no reescritura automática.
- Existe política central de normalización numérica con exclusión explícita de Ficha de Costo y pruebas unitarias para Decimal y política numérica.

## 4. Observaciones sobre CI y reproducibilidad

Workflows encontrados antes de esta auditoría:
- `alembic-heads.yml`: exige un único head y se activa en `dev`.
- `frontend-build.yml`: usa Node 22 y pnpm 10.
- `frontend-check.yml`: usa Node 24 y pnpm 12.23.0.
- `react-build.yml`: usa Node 22 y pnpm 10.
- `android-build.yml`: se activa para la rama `podman`.
- Hay workflows específicos de RRHH; no se identificó un workflow único de diagnóstico integral del backend, frontend y mobile.

El `package.json` del frontend declara `pnpm@12.23.0`, mientras algunos workflows usan pnpm 10. Esto es una inconsistencia de configuración que debe verificarse en ejecución y unificarse deliberadamente, no asumir que causa fallo sin evidencia.

Se añadió `.github/workflows/pre-contabilidad-diagnostico.yml` para ejecutar en CI:
1. backend: instalación congelada, compilación sintáctica, Ruff, inspección Alembic, inicialización de PostgreSQL desechable y suite pytest;
2. frontend: instalación congelada, typecheck, lint, tests y build;
3. Android: tests unitarios y build debug.

**Resultado de la primera activación:** GitHub registró la ejecución [#1](https://github.com/alexpoool/caguayo/actions/runs/49617261664) sobre el commit `d7b39753a0d2ae80b428bf313326ef63d18157e9`, con conclusión `failure`, pero devolvió cero jobs y no expuso logs de ejecución. Por tanto, no hay evidencia de que backend, frontend o Android hayan comenzado a ejecutarse. Se ajustaron los nombres de los jobs en el YAML y se verificó que la versión corregida está en la rama actual. **Pendiente:** obtener una ejecución del commit corregido `0a11bb8b99a3fc0ef4270aca03ba5bcbbd5cf9f0`. La herramienta disponible permite consultar runs y logs, pero no ofrece una acción de dispatch manual; si no se activa automáticamente, debe iniciarse desde Actions seleccionando `pre-contabilidad`.

## 5. Plan de verificación siguiente

### Prioridad 0 — Seguridad y datos financieros
- [ ] Ejecutar pruebas HTTP de pagos sin token y con token.
- [ ] Auditar autorización de todos los endpoints financieros.
- [ ] Reproducir eliminación de pago y eliminación/anulación de factura.
- [ ] Probar pago concurrente que compita por el mismo saldo.
- [ ] Comprobar atomicidad de inserción de pago y actualización de factura.
- [ ] Verificar moneda nula y moneda diferente.

### Prioridad 1 — Base de datos y migraciones
- [ ] Ejecutar el workflow integral sobre entorno efímero.
- [ ] Comparar esquema bootstrap vs migraciones reales.
- [ ] Inventariar heads, revisiones, operaciones destructivas y backfills.
- [ ] Probar backup/restauración sin datos reales.
- [ ] Revisar FK CASCADE en documentos económicos y clientes/proveedores.

### Prioridad 2 — Funcionamiento de módulos
- [ ] Facturas y prefacturas: ciclo completo, anulación, aprobación, pagos y stock.
- [ ] Ventas y compras: transiciones, edición, eliminación y efectos en inventario.
- [ ] Inventario: confirmación, cancelación, cronología, concurrencia y conciliación de saldos.
- [ ] Liquidaciones/ETL: cálculos, duplicados, reejecución e integridad histórica.
- [ ] RRHH/nómina: cierres, reliquidación, pagos, permisos y auditoría.
- [ ] Tesorería: inventario de alcance real y brechas (no se identificó un módulo de tesorería claramente delimitado en la estructura revisada).

### Prioridad 3 — Arquitectura y contratos
- [ ] Documentar límites reales entre módulos.
- [ ] Inventariar integraciones directas y dependencias cruzadas.
- [ ] Definir eventos económicos versionados e idempotentes.
- [ ] Evaluar Outbox económico separado o extensión del mecanismo existente.
- [ ] Definir conciliaciones y criterios de aceptación por módulo.

## 6. Conclusión provisional

El sistema tiene una base funcional amplia y mecanismos útiles (Decimal, estados, snapshots de inventario, pruebas, Alembic y Outbox), pero **todavía no hay evidencia suficiente para declararlo preparado para contabilidad**.

Los bloqueos más importantes detectados en la inspección estática son:
1. endpoints de pagos sin autenticación visible;
2. borrado físico de pagos;
3. posible inconsistencia entre pagos y `pago_actual` por transacciones separadas;
4. ruta de bootstrap que salta la cadena de migraciones;
5. suite de pruebas capaz de modificar la base configurada;
6. falta de verificación de concurrencia y moneda en pagos.

La siguiente decisión no es crear tablas contables: es ejecutar el workflow en un entorno aislado, completar las pruebas de seguridad/finanzas y comparar los dos caminos de construcción del esquema. Los cambios funcionales deben venir después de esos resultados y de las decisiones de negocio pendientes.
