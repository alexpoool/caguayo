# Auditoría funcional y técnica previa al módulo de contabilidad

## 1. Identificación y alcance

- Repositorio: `alexpoool/caguayo`.
- Rama auditada: `feat/modulo-contabilidad`.
- Fecha de revisión: 15 de diciembre de 2026.
- Tipo: revisión estática del código y de la documentación versionada.
- Objetivo: completar la fase 0 del plan previo a contabilidad, identificando qué fuentes económicas existen, cómo se exponen y qué riesgos bloquean una integración contable fiable.

Esta auditoría amplía el diagnóstico inicial. Se inspeccionaron modelos SQLModel, rutas FastAPI, servicios, utilidades de autenticación, configuración de Alembic, esquema SQL, configuración de pruebas y frontend. No se tuvo acceso directo a una base de datos operativa ni se ejecutaron los comandos de pruebas del proyecto. Por tanto, los hallazgos de datos reales, permisos efectivos en cada instalación, estado de migraciones por tenant y comportamiento runtime quedan pendientes de validación.

## 2. Resumen ejecutivo

**Resultado: la fase 0 queda completada a nivel de inspección estática, pero no aprobada como auditoría integral de producción. El sistema todavía no está preparado para contabilizar automáticamente.**

Se confirma que existen fuentes económicas importantes: clientes/proveedores, contratos, facturas y prefacturas, pagos, compras, ventas, cuentas de dependencias, monedas, proyectos/etapas, facturas y pagos de servicios, liquidaciones y movimientos de inventario.

Los bloqueos más importantes detectados son:

1. Los endpoints financieros no aplican una política homogénea de autenticación y autorización. En particular, el router `/pagos` no contiene validación explícita de autenticación en sus operaciones de alta, consulta y eliminación.
2. Los pagos generales están ligados obligatoriamente a una sola factura; no existe una entidad de aplicación que permita distribuir un pago entre varias facturas, registrar anticipos o conservar importes no aplicados.
3. `Pago` tiene FK a `Factura` con `ON DELETE CASCADE`, incompatible con conservar evidencia financiera si se elimina físicamente la factura.
4. Los importes pagados se mantienen duplicados en campos acumulados (`factura.pago_actual`, `factura_servicio.pagado`) además de los registros de pagos. Debe verificarse y garantizarse la conciliación transaccional en todos los caminos de escritura.
5. La facturación general y la de servicios tienen estructuras distintas y no se ha verificado un contrato de integración común.
6. Las cuentas bancarias/dependencia no son un libro de caja y bancos: no se encontró un modelo de movimientos de tesorería en los archivos revisados.
7. El arranque de Alembic trata las bases detectadas como nuevas mediante `metadata.create_all`, carga seeds y marca directamente las revisiones como aplicadas. Esto evita ejecutar la cadena histórica en una base vacía; exige una política estricta para que los cambios futuros de modelos no queden fuera de las migraciones de bases ya inicializadas.
8. No se pudo contrastar el esquema versionado con las bases centrales y tenants reales ni validar calidad de datos.

## 3. Inventario funcional comprobado

| Área | Elementos comprobados | Evaluación para contabilidad |
|---|---|---|
| Terceros | `clientes`, tipo de persona, NIT, relación CLIENTE/PROVEEDOR/AMBAS y datos de contacto | Fuente existente; revisar integridad y tratamiento de terceros históricos |
| Contratos | Contrato, suplemento, estado, moneda, monto y vínculo con cliente | Fuente contractual; no equivale por sí sola a ingreso devengado |
| Facturación general | `factura`, `item_factura`, prefactura y aprobación | Existe, pero faltan campos y ciclo documental comunes por validar |
| Pagos generales | `pago` vinculado a factura, fecha, monto, moneda, tipo y referencia | Parcial; sin aplicaciones múltiples ni anticipos |
| Compras | Rutas y servicios CRUD de compras y detalles | Existe; significado económico exacto y relación con recepción/proveedor deben confirmarse |
| Ventas | Rutas y servicios de ventas y venta en efectivo | Existe; evitar reconocer dos veces venta, factura y cobro |
| Tesorería | `cuenta` y `cuenta_dependencias` con banco, titular, número, moneda y tipo | Catálogo de cuentas; no se identificó registro de entradas/salidas ni conciliación |
| Inventario | `movimiento`, tipo, cantidad, producto, dependencia, referencias a documentos | Movimiento operacional de existencias, no movimiento de dinero |
| Servicios | Proyecto, etapa, tareas, certificación, oferta, factura de servicio, pago y liquidación | Fuente económica rica, pero separada de facturación general |
| Liquidaciones | `persona_liquidacion` con importes, porcentajes, impuestos/retenciones, comisión, neto, referencia y confirmación | Fuente importante; semántica y momento de devengo/pago deben formalizarse |
| Monedas | Catálogo `moneda` y referencias desde documentos | Existe catálogo; no se verificó tasa de cambio fechada ni moneda funcional |
| Auditoría | Utilidades y rutas de registro/log en el proyecto | No se comprobó historial económico inmutable completo para facturas, pagos y liquidaciones |

## 4. Hallazgos técnicos y funcionales

### H-01. Control de acceso inconsistente en operaciones económicas — CRÍTICO

**Evidencia revisada:**
- `backend/src/routes/pagos.py`: los endpoints POST `/pagos`, GET `/pagos/factura/{factura_id}` y DELETE `/pagos/{pago_id}` reciben sesión de base de datos, pero no declaran `verify_auth` ni `require_funcionalidad`.
- `backend/src/routes/compras.py`: los GET de consulta están descritos como acceso público; las operaciones de creación, actualización y eliminación llaman a `verify_auth`.
- `backend/src/routes/ventas_operaciones.py`: en facturas, el GET de listado y el GET individual no muestran dependencia de autenticación; aprobación, actualización y eliminación sí verifican autenticación. La creación obtiene datos desde el token mediante helpers, pero no llama directamente a `verify_auth`.
- `require_funcionalidad` existe en `backend/src/utils/auth.py`; la búsqueda de usos del repositorio solo localizó su aplicación en el router de backups. No se encontró su aplicación en los routers financieros revisados.
- El modelo `Grupo` se relaciona con `Funcionalidad` mediante `GrupoFuncionalidad`, pero la existencia del modelo no garantiza que cada operación sensible compruebe el permiso concreto.

**Riesgo:** usuarios no autorizados podrían consultar, crear o eliminar datos económicos si no existe otra protección global no visible en los archivos inspeccionados. La exposición de pagos y la falta de autorización granular impiden considerar segura la futura contabilización.

**Acciones previas:**
1. Definir matriz de permisos por operación y dependencia: consultar, crear, editar, confirmar, anular/revertir, conciliar y exportar.
2. Aplicar dependencias de autenticación y funcionalidad a todos los endpoints económicos.
3. Validar aislamiento por tenant/dependencia en cada consulta y mutación.
4. Añadir pruebas API que demuestren respuestas 401/403 y aislamiento entre dependencias.

### H-02. Pago general acoplado a una factura — CRÍTICO

**Evidencia:** `Pago.id_factura` es obligatorio. `PagoService.create` busca una factura, calcula pendiente como `factura.monto - total_pagado`, rechaza pagos superiores al pendiente y menores o iguales a cero, crea el pago y actualiza `factura.pago_actual`. La consulta obtiene pagos por factura y la eliminación borra el pago y recalcula el acumulado.

**Limitaciones del modelo actual:**
- Un pago solo puede pertenecer a una factura.
- No se representa un pago recibido aún no aplicado.
- No se representa un anticipo de cliente o proveedor.
- No se distribuye un pago entre varias facturas.
- No se identifica cuenta bancaria/caja de destino ni conciliación.
- No se documenta una reversión con conservación del registro original.

**Acciones previas:** separar el hecho de recibir/emitir dinero de su aplicación a una o varias obligaciones; diseñar aplicación parcial, anticipos, saldo disponible, reversión y conciliación.

### H-03. Eliminación en cascada de pagos — CRÍTICO

**Evidencia:** `Pago.id_factura` declara FK a `factura.id_factura` con `ondelete="CASCADE"`. El endpoint de pagos permite eliminar un pago y la factura tiene un endpoint DELETE.

**Riesgo:** una eliminación física de factura puede borrar evidencia de pagos asociada. Aunque el servicio de factura pueda contener validaciones adicionales, la FK en base de datos permite cascada si la eliminación alcanza la tabla padre.

**Acciones previas:** sustituir borrado físico por anulación/reversión para documentos con efecto económico; revisar FK y relaciones ORM; agregar pruebas de integridad referencial y conservación histórica. No aplicar cambios sin inventario de registros existentes.

### H-04. Acumulados financieros duplicados — ALTO

**Evidencia:** `factura` almacena `monto` y `pago_actual`, mientras los pagos se almacenan también en `pago`. En servicios, `factura_servicio` almacena `importe` y `pagado`, y además existen filas en `pago_factura_servicio` con `monto` y `monto_disponible`.

**Riesgo:** divergencias si una ruta modifica el acumulado sin actualizar pagos, si un borrado falla parcialmente o si hay concurrencia. Los acumulados pueden ser útiles como caché, pero deben derivarse o reconciliarse de forma transaccional.

**Acciones previas:** definir una fuente de verdad; recalcular saldos desde aplicaciones/movimientos o mantener acumulados con restricciones, bloqueo transaccional y procesos de conciliación; probar concurrencia, reintentos y reversos.

### H-05. Dos modelos de facturación — ALTO

**Evidencia:** la factura general se vincula a contrato y tiene código único, monto, pago acumulado, estado y tipo FACTURA/PREFACTURA. La factura de servicios se vincula opcionalmente a etapa/certificación y tiene código, moneda, fecha, importe, pagado, estado y tipo. Sus pagos se modelan aparte.

**Riesgo:** reglas distintas de emisión, estado, detalle, moneda, pagos y anulación. La integración contable podría duplicar o interpretar de manera distinta el mismo hecho económico.

**Acciones previas:** documentar las diferencias reales; decidir si se mantienen modelos separados con adaptadores comunes o se introduce una abstracción documental; establecer identificador de origen y regla única de reconocimiento.

### H-06. Semántica de compra y proveedor incompleta — ALTO

**Evidencia:** existen rutas CRUD `/compras` y servicios de compra. El modelo de terceros admite relación PROVEEDOR, pero en lo inspeccionado no quedó demostrado que cada compra sea una factura de proveedor, que cree una obligación, que registre recepción separada ni que se relacione con pagos a proveedor.

**Acciones previas:** trazar compra → detalle → recepción/inventario → documento del proveedor → obligación → pago. Definir qué estados representan solicitud, orden, recepción y factura.

### H-07. Tesorería no demostrada — ALTO

**Evidencia:** `Cuenta` y `CuentaDependencia` guardan datos de cuenta bancaria, tipo y moneda. `Movimiento` guarda cantidades, producto, tipo de movimiento, dependencia y referencias operacionales a factura/venta/contrato; su estructura corresponde a inventario/operación.

**Riesgo:** no hay evidencia suficiente de un libro de movimientos de caja/banco, transferencias, saldo inicial, arqueo o conciliación bancaria.

**Acciones previas:** inventariar cualquier flujo alternativo existente; si no existe, diseñar tesorería separada de inventario y enlazada a cobros/pagos.

### H-08. Liquidaciones: fuente económica no equivale a pago bancario — ALTO

**Evidencia:** `PersonaLiquidacion` contiene `importe`, `porciento_gestion`, `caguayo_monto`, `porciento_empresa`, `devengado`, `tributario`, `tributario_monto`, `comision_bancaria`, `neto_pagar`, `confirmado`, referencia bancaria y vínculo opcional a `PagoFacturaServicio`.

**Riesgo:** confirmación de una liquidación, cálculo del neto y pago efectivo son eventos distintos. No debe contabilizarse como salida de banco solo por existir o confirmarse la liquidación. Debe aclararse también la relación con el pago de factura de servicio para evitar doble reconocimiento.

**Acciones previas:** definir evento de devengo, obligación al beneficiario, aprobación, orden de pago y evidencia de desembolso; conservar bases y porcentajes usados en cada cálculo.

### H-09. Inicialización de bases y Alembic — ALTO

**Evidencia:** `backend/alembic/env.py` detecta una base nueva cuando no existe `alembic_version` o no tiene filas. En ese caso ejecuta `SQLModel.metadata.create_all`, carga datos semilla y escribe directamente las revisiones actuales en `alembic_version`. Las bases existentes siguen la cadena normal de migraciones.

**Riesgo:** una base inicializada desde metadata puede no haber ejecutado el contenido histórico de las migraciones. En el futuro, modificar modelos sin una migración nueva puede producir diferencias entre instalaciones nuevas y existentes; el `stamp` no demuestra que todas las transformaciones históricas hayan ocurrido. También deben verificarse múltiples heads y consistencia del esquema central/tenants.

**Acciones previas:**
1. Documentar y congelar el procedimiento de bootstrap.
2. Comparar esquema real de base nueva, base migrada y cada tenant.
3. Comprobar `alembic heads`, grafo de revisiones y tests de migraciones.
4. Toda nueva modificación de esquema debe tener migración explícita y pruebas de upgrade/downgrade cuando sea viable.
5. No ejecutar `stamp` ni `create_all` sobre bases existentes como sustituto de reconciliación.

### H-10. Multi-tenant y atribución — ALTO

**Evidencia:** el sistema selecciona bases de datos por dependencia/tenant y contiene referencias a `id_dependencia` en entidades como cuentas, movimientos, usuarios y ventas en efectivo. Los helpers de autenticación también recuperan dependencia del usuario.

**Riesgo:** una operación económica debe pertenecer a una entidad/dependencia y no debe consultarse ni acumularse entre bases o dependencias sin reglas expresas. En los endpoints financieros revisados no se observó una política uniforme y explícita de filtrado por dependencia.

**Acciones previas:** matriz de alcance de datos por tenant y dependencia; pruebas de aislamiento; atribución obligatoria en operaciones económicas; moneda y período por entidad.

### H-11. Moneda y precisión — ALTO

**Evidencia:** existe catálogo de monedas y varios modelos financieros usan `Decimal`; en facturación general algunos campos usan `Decimal` sin una declaración uniforme de precisión/escala y los pagos aceptan moneda opcional. En servicios hay campos de moneda opcionales.

**Riesgo:** no se ha demostrado que cada importe tenga moneda obligatoria, que pago y factura sean de la misma moneda o que exista tasa fechada y registro de conversión. Tampoco se comprobó política uniforme de redondeo.

**Acciones previas:** definir moneda obligatoria por documento/movimiento, escala y redondeo; validar compatibilidad de monedas; diseñar tasa fechada y conservar importe original, importe convertido y tasa aplicada.

### H-12. Fechas, estados y snapshots documentales — MEDIO/ALTO

**Evidencia:** factura general usa fecha y estado, pero no muestra vencimiento ni fecha efectiva diferenciada. Factura de servicios tiene fecha opcional. Los detalles de facturas de servicios conservan algunos datos de línea, pero se debe verificar qué campos se copian como snapshot y cuáles dependen de catálogos mutables.

**Acciones previas:** definir fechas de creación, emisión, operación, vencimiento y efecto; catálogo/transiciones por tipo documental; snapshot de concepto, precio, unidad, moneda, tercero y datos fiscales al emitir.

### H-13. Pruebas — PENDIENTE DE EJECUCIÓN

**Evidencia:** el backend configura pytest y tests; el frontend declara scripts para typecheck, lint, Vitest, Playwright y verificaciones arquitectónicas/UI/build. Se encontraron pruebas específicas de revisión de heads de Alembic, pero no se ejecutaron suites en esta auditoría.

**Acciones previas:** ejecutar pruebas de backend y frontend en CI; añadir cobertura para autenticación/roles, aislamiento tenant, pagos, saldos, concurrencia, anulaciones, monedas, migraciones y trazabilidad contable.

## 5. Trazabilidad pantalla → API → servicio → modelo → tabla

La revisión estática permitió identificar estas cadenas parciales:

| Proceso | API | Servicio | Modelo/tabla | Observación |
|---|---|---|---|---|
| Facturación general | `/facturas` en `ventas_operaciones.py` | `FacturaService` | `Factura` / `factura`, `ItemFactura` / `item_factura` | Crear usa helpers de token; aprobación/edición/borrado verifican autenticación; lecturas no muestran dependencia |
| Pagos generales | `/pagos` | `PagoService` | `Pago` / `pago` | No se observó verificación de autenticación en los tres endpoints |
| Compras | `/compras` | `CompraService` | `Compra` y detalle | Lecturas documentadas como públicas; mutaciones verifican autenticación |
| Facturación de servicios | `/facturas-servicio` | `FacturaServicioService` | `FacturaServicio` / `factura_servicio` | Router extenso; requiere matriz endpoint-permiso completa |
| Pagos de servicios | `/pagos-factura-servicio` | `PagoFacturaServicioService` | `PagoFacturaServicio` / `pago_factura_servicio` | Requiere confirmar aplicaciones, disponibilidad y autorización |
| Liquidaciones | `/persona-liquidacion` | `PersonaLiquidacionService` | `PersonaLiquidacion` / `persona_liquidacion` | Incluye cálculos y confirmación; no confundir con desembolso |
| Cuentas | rutas de cuentas y dependencias | servicios CRUD de cuentas | `Cuenta`, `CuentaDependencia` | Catálogo, no tesorería demostrada |
| Inventario | `/movimientos` y operaciones relacionadas | servicios operacionales | `Movimiento` / `movimiento` | Existencias, no libro bancario |

La trazabilidad de frontend a cada endpoint y de cada endpoint a las migraciones exactas debe completarse con una matriz automatizada o revisión de todos los componentes; no se declara cerrada en esta versión.

## 6. Priorización del backlog previo

### P0 — Bloqueantes de seguridad e integridad
- [ ] Revisar y cerrar autorización de todos los endpoints económicos.
- [ ] Corregir la política de borrado de factura/pago y preservar evidencia.
- [ ] Definir fuente de verdad para saldos y asegurar atomicidad/concurrencia.
- [ ] Verificar aislamiento multi-tenant y por dependencia.
- [ ] Verificar bootstrap Alembic contra esquemas reales.

### P1 — Bloqueantes funcionales
- [ ] Diseñar pagos y aplicaciones múltiples, anticipos, saldos no aplicados y reversiones.
- [ ] Definir tesorería y conciliación de caja/bancos.
- [ ] Unificar reglas de integración de facturación general y de servicios.
- [ ] Formalizar ciclo compra/recepción/factura proveedor/obligación/pago.
- [ ] Formalizar liquidación, devengo, obligación y desembolso.
- [ ] Hacer obligatorias y coherentes moneda, fechas y estados.

### P2 — Calidad y preparación
- [ ] Completar mapa de frontend y permisos por pantalla/acción.
- [ ] Ejecutar tests completos y ampliar escenarios financieros.
- [ ] Ejecutar perfilado de datos reales en cada tenant.
- [ ] Preparar conciliaciones y regularización de históricos.
- [ ] Aprobar contrato de integración idempotente.

## 7. Verificaciones pendientes para declarar la auditoría totalmente cerrada

Estas actividades requieren acceso a entorno y/o datos que no se pudieron ejecutar en esta revisión:

- [ ] Ejecutar pruebas backend: `cd backend && uv run pytest`.
- [ ] Ejecutar verificación frontend: `cd frontend && pnpm check`; E2E con Chromium si el entorno lo permite.
- [ ] Ejecutar `alembic heads`, `alembic history` y comparar metadata con bases centrales y tenants.
- [ ] Obtener inventario de tablas/columnas/FK/índices de todas las bases activas.
- [ ] Consultar datos reales para nulos, huérfanos, duplicados, importes no positivos, moneda faltante, diferencias cabecera/detalle/pagos y estados desconocidos.
- [ ] Probar endpoints sin token, con token válido sin permiso y con usuario de otra dependencia.
- [ ] Confirmar rutas, pantallas y permisos de todos los procesos financieros.
- [ ] Revisar backups y ejecutar pruebas de restauración en entorno controlado.

## 8. Decisión

La inspección estática confirma que Caguayo dispone de varias fuentes operacionales y financieras reutilizables, pero **no debe iniciarse todavía la contabilización automática ni diseñarse el asiento definitivo sobre los datos actuales sin resolver los bloqueos P0 y P1**.

El siguiente trabajo técnico recomendado es abordar primero el control de acceso y la integridad de pagos/documentos, en cambios pequeños y con pruebas. No se modificó código de aplicación, modelos, datos ni migraciones durante esta auditoría.
