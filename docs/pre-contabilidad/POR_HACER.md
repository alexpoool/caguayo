# Por hacer — Evolución del módulo de facturación

> **Proyecto:** Caguayo  
> **Ámbito:** Fase 2 — análisis, especificación y planificación  
> **Estado:** Diagnóstico inicial en curso; propuesta pendiente de especificación y aprobación  
> **Documento de referencia:** `Propuesta_funcional_facturacion_Caguayo.pdf`, versión 1.0, diciembre de 2026  
> **Rama de trabajo:** `pre-contabilidad`

---

## 1. Propósito

Organizar las actividades necesarias para convertir la propuesta funcional de facturación en una especificación funcional y técnica suficientemente precisa, verificable y aprobada antes de iniciar su implementación.

Este documento es una lista de trabajo de la Fase 2. No representa una autorización para modificar el código, ejecutar migraciones ni cambiar bases de datos.

## 2. Criterio general de trabajo

La propuesta se considera una **base favorable con condiciones**, no un diseño definitivo. Se conservarán sus principios útiles y se completarán las reglas que todavía están abiertas.

Principios que orientarán el análisis:

- Los documentos emitidos deben conservar su integridad e historial.
- Los cobros recibidos deben distinguirse de sus aplicaciones a facturas.
- Los anticipos deben poder identificarse y controlarse por separado.
- Las correcciones deben quedar documentadas y vinculadas al documento original.
- Los saldos deben poder reconstruirse a partir de movimientos válidos.
- La numeración debe ser segura ante operaciones concurrentes.
- Los cálculos monetarios deben ser reproducibles y explícitos.
- Los permisos y controles deben aplicarse en el backend.
- Las integraciones deben utilizar contratos definidos, evitando modificaciones directas de tablas ajenas.
- La evolución debe ser incremental; no se presupone una reescritura completa.

## 3. Trabajo pendiente

### 3.1. Consolidar el diagnóstico del módulo

- [ ] Identificar las funciones y responsabilidades actuales del módulo de facturación en la rama `pre-contabilidad`.
- [ ] Inventariar los documentos, estados, operaciones y relaciones existentes.
- [ ] Identificar qué partes de la propuesta ya están cubiertas por el sistema.
- [ ] Clasificar cada diferencia como existente, incompleta, ausente, contradictoria o pendiente de evidencia.
- [ ] Separar los problemas demostrados de las hipótesis de diseño.
- [ ] Documentar las dependencias relevantes sin investigar ni incorporar componentes excluidos del alcance.
- [ ] Elaborar una matriz de brechas entre situación actual y situación objetivo.

**Resultado esperado:** diagnóstico del módulo sustentado en evidencia de la rama de trabajo.

### 3.2. Definir el ciclo de vida documental

- [ ] Definir los estados documentales y sus transiciones permitidas.
- [ ] Precisar qué operaciones se permiten mientras la factura está en borrador.
- [ ] Definir las condiciones y validaciones para emitir una factura.
- [ ] Establecer qué datos quedan congelados al emitir.
- [ ] Definir el procedimiento de anulación y sus restricciones.
- [ ] Determinar si existe reapertura excepcional y, de existir, limitarla mediante autorización, motivo y auditoría.
- [ ] Diferenciar anulación, rectificación y reverso de cobro.
- [ ] Definir cómo se conserva la relación entre factura original y documentos posteriores.

**Resultado esperado:** tabla de estados, transiciones, permisos, validaciones y efectos de cada operación.

### 3.3. Especificar cobros, aplicaciones y anticipos

- [ ] Definir el registro del cobro recibido como operación independiente.
- [ ] Definir la aplicación total o parcial de un cobro a una o varias facturas.
- [ ] Definir el tratamiento del importe recibido que todavía no se ha aplicado.
- [ ] Precisar cómo se crea, consume, consulta y devuelve un anticipo.
- [ ] Definir reversos totales y parciales sin borrar el movimiento original.
- [ ] Establecer controles para impedir aplicaciones superiores al importe disponible.
- [ ] Definir el tratamiento de cobros duplicados y operaciones repetidas.
- [ ] Definir cómo se gestionan devoluciones y diferencias entre importe recibido e importe aplicado.
- [ ] Establecer la trazabilidad entre cobro, aplicaciones, factura y anticipo.

**Resultado esperado:** reglas de negocio y ejemplos numéricos para cobros, aplicaciones, anticipos y reversos.

### 3.4. Definir el cálculo de saldos y vencimientos

- [ ] Establecer la fórmula oficial del saldo de cada factura.
- [ ] Determinar los efectos de cobros aplicados y documentos rectificativos sobre el saldo.
- [ ] Definir los estados financieros derivados: pendiente, parcialmente pagada, pagada y vencida, según corresponda.
- [ ] Definir fechas de emisión, vencimiento y condiciones de pago.
- [ ] Precisar cómo se calculan los importes vencidos y los días de atraso.
- [ ] Establecer un mecanismo de conciliación entre documentos, movimientos y saldos calculados.
- [ ] Definir cómo detectar y tratar diferencias sin alterar el historial.

**Resultado esperado:** reglas y fórmulas verificables para saldos y vencimientos.

### 3.5. Especificar notas de crédito y débito y otros rectificativos

- [ ] Definir los tipos de documentos rectificativos admitidos.
- [ ] Establecer numeración propia y vínculo obligatorio con el documento original, cuando corresponda.
- [ ] Definir motivos obligatorios y datos que deben conservarse.
- [ ] Establecer límites para rectificaciones parciales y totales.
- [ ] Definir el efecto de cada tipo de rectificación sobre importes, impuestos y saldos.
- [ ] Precisar cuándo corresponde rectificar y cuándo anular.
- [ ] Definir restricciones para evitar rectificar más importe del permitido.
- [ ] Establecer el historial completo de rectificaciones.

**Resultado esperado:** especificación de tipos, reglas, límites y efectos de los documentos rectificativos.

### 3.6. Formalizar reglas monetarias y de cálculo

- [ ] Definir precisión interna para cantidades, precios, bases e importes.
- [ ] Definir decimales permitidos por moneda.
- [ ] Establecer el método de redondeo.
- [ ] Determinar si el redondeo se realiza por línea, por concepto o al total del documento.
- [ ] Definir el orden de aplicación de descuentos, impuestos y retenciones.
- [ ] Precisar bases imponibles, exenciones y tratamientos especiales aplicables.
- [ ] Definir reglas para operaciones en monedas diferentes.
- [ ] Establecer cómo se registra y conserva el tipo de cambio utilizado, cuando proceda.
- [ ] Definir cómo se tratan las diferencias de redondeo.
- [ ] Validar las reglas fiscales y documentales con las disposiciones y políticas aplicables a la organización.

**Resultado esperado:** catálogo de reglas monetarias, fórmulas y ejemplos de cálculo aprobados.

### 3.7. Diseñar numeración y concurrencia

- [ ] Definir series documentales y su ámbito de aplicación.
- [ ] Establecer cuándo se asigna el número definitivo.
- [ ] Definir unicidad y restricciones de numeración.
- [ ] Diseñar la asignación segura ante emisiones concurrentes.
- [ ] Definir el tratamiento de intentos fallidos y números reservados.
- [ ] Establecer controles para impedir duplicidades.

**Resultado esperado:** especificación de series y numeración, incluidos escenarios concurrentes.

### 3.8. Diseñar el modelo de datos objetivo

Evaluar las entidades conceptuales propuestas, sin asumir que todas deban convertirse en tablas nuevas:

- [ ] Factura.
- [ ] ItemFactura.
- [ ] Pago o registro de cobro.
- [ ] AplicacionPago.
- [ ] AnticipoCliente o mecanismo equivalente.
- [ ] DocumentoRectificativo.
- [ ] ItemRectificativo.
- [ ] SerieDocumental.
- [ ] AuditoriaDocumental.
- [ ] EventoOutbox.
- [ ] ArchivoDocumental.

Para cada entidad:

- [ ] Comparar con las estructuras existentes.
- [ ] Definir atributos, tipos, precisión y nulabilidad.
- [ ] Definir claves, relaciones y restricciones.
- [ ] Definir índices necesarios.
- [ ] Definir reglas de conservación e integridad histórica.
- [ ] Identificar migraciones necesarias y sus dependencias.
- [ ] Evaluar riesgos de compatibilidad y reversibilidad.

**Resultado esperado:** modelo lógico y físico propuesto, acompañado de una matriz de correspondencia con el modelo existente.

### 3.9. Definir arquitectura y casos de uso

- [ ] Precisar responsabilidades de presentación, aplicación, dominio e infraestructura.
- [ ] Identificar los casos de uso necesarios: crear borrador, emitir, anular, registrar cobro, aplicar cobro, reversar, gestionar anticipos y emitir rectificativos, entre otros.
- [ ] Definir límites transaccionales y reglas de consistencia.
- [ ] Determinar dónde se necesitan repositorios y unidad de trabajo.
- [ ] Definir validaciones de dominio y errores esperados.
- [ ] Evaluar objetos de valor para importes, monedas, estados y numeración.
- [ ] Diseñar una evolución incremental compatible con el código que se decida conservar.

**Resultado esperado:** arquitectura objetivo y catálogo de casos de uso con responsabilidades y contratos.

### 3.10. Seguridad, permisos y auditoría

- [ ] Definir permisos diferenciados para crear, emitir, anular, rectificar, registrar cobros, aplicar y reversar.
- [ ] Establecer controles de autorización en el backend.
- [ ] Definir operaciones que requieren autorización adicional.
- [ ] Establecer segregación de funciones cuando sea necesaria.
- [ ] Definir los datos mínimos de auditoría: actor, fecha, operación, documento, motivo y resultado.
- [ ] Definir protección contra modificaciones o eliminaciones indebidas del historial.
- [ ] Especificar idempotencia para operaciones sensibles.
- [ ] Definir controles de concurrencia y conflictos de actualización.
- [ ] Especificar protección, acceso y conservación de archivos adjuntos.

**Resultado esperado:** matriz de permisos, controles y eventos auditables.

### 3.11. Definir contratos de integración

- [ ] Identificar qué información debe ofrecer facturación a otros módulos.
- [ ] Definir contratos de consulta y comandos permitidos.
- [ ] Definir eventos de dominio o integración necesarios.
- [ ] Evaluar eventos como FacturaEmitida, FacturaAnulada, CobroRegistrado, CobroAplicado, CobroReversado y DocumentoRectificativoEmitido.
- [ ] Definir contenido, versión, identificador y garantías de entrega de cada evento.
- [ ] Especificar el patrón Outbox si el diagnóstico confirma que es necesario.
- [ ] Definir idempotencia y tratamiento de reintentos.
- [ ] Evitar que otros módulos modifiquen directamente las tablas internas de facturación.
- [ ] Limitar esta actividad al diseño de contratos; no desarrollar ahora todos los consumidores.

**Resultado esperado:** catálogo de contratos y eventos, con reglas de publicación y consumo.

### 3.12. Reportes, consultas y conciliación

- [ ] Identificar consultas operativas necesarias.
- [ ] Definir reportes de facturación, cobros, anticipos y saldos.
- [ ] Definir criterios de filtros, fechas, monedas y estados.
- [ ] Establecer cómo se concilian los saldos con los movimientos.
- [ ] Definir indicadores y totales, con fórmulas y fuentes identificadas.
- [ ] Garantizar que los reportes no alteren los documentos ni los movimientos.

**Resultado esperado:** catálogo de reportes e indicadores con definiciones verificables.

### 3.13. Diseñar el plan de pruebas y aceptación

- [ ] Crear escenarios sintéticos para emisión, anulación y rectificación.
- [ ] Crear escenarios de cobros parciales, múltiples aplicaciones y anticipos.
- [ ] Probar reversos totales y parciales.
- [ ] Probar límites, duplicidades e idempotencia.
- [ ] Probar monedas, precisión y redondeos.
- [ ] Probar numeración concurrente.
- [ ] Probar permisos y trazabilidad.
- [ ] Probar reconstrucción y conciliación de saldos.
- [ ] Definir pruebas de migración sobre una base temporal desechable.
- [ ] Definir resultados esperados y criterios objetivos de aprobación.
- [ ] Asegurar que las pruebas no utilicen datos reales ni servicios externos reales.

**Resultado esperado:** matriz de pruebas con entradas, resultados esperados, entorno, evidencias y criterios de aceptación.

### 3.14. Elaborar el plan de implementación

- [ ] Ordenar las correcciones por prioridad y dependencia.
- [ ] Separar cambios de modelo de datos, backend, interfaz e integración.
- [ ] Identificar riesgos y posibles incompatibilidades.
- [ ] Definir entregables por etapa.
- [ ] Definir estrategia de migración, respaldo y recuperación.
- [ ] Establecer criterios para detener o revertir una etapa.
- [ ] Establecer cómo se documentará y verificará cada cambio.

**Resultado esperado:** plan incremental de implementación, todavía sin ejecutar.

## 4. Prioridades iniciales

La siguiente priorización es provisional y deberá confirmarse después de contrastar la propuesta con el diagnóstico de `pre-contabilidad`.

| Prioridad | Área | Motivo |
|---|---|---|
| P0 | Diagnóstico y reglas de saldos, cobros y anticipos | Son la base de la integridad financiera. |
| P0 | Ciclo de vida documental y numeración | Protege la validez e integridad de las facturas. |
| P0 | Reglas monetarias y rectificaciones | Evita inconsistencias en importes y documentos. |
| P1 | Modelo de datos y transacciones | Permite materializar las reglas de forma consistente. |
| P1 | Seguridad, permisos y auditoría | Protege operaciones y trazabilidad. |
| P1 | Pruebas y criterios de aceptación | Permite demostrar que el diseño funciona. |
| P2 | Contratos de integración y Outbox | Prepara la interoperabilidad sin acoplamiento indebido. |
| P2 | Reportes y analítica | Se apoya en datos y reglas previamente consolidados. |

## 5. Decisiones que requieren aprobación

No deben darse por decididos hasta documentar su justificación y obtener aprobación:

1. Estados definitivos de factura y sus transiciones.
2. Política de anulación, reapertura y rectificación.
3. Fórmula oficial del saldo.
4. Modelo de cobros, aplicaciones y anticipos.
5. Tratamiento de devoluciones y reversos parciales.
6. Monedas admitidas, tipos de cambio y redondeos.
7. Series, numeración y concurrencia.
8. Reglas fiscales y documentales aplicables.
9. Entidades nuevas frente a reutilización de estructuras existentes.
10. Permisos y autorizaciones adicionales.
11. Contratos y eventos de integración.
12. Estrategia de migración y compatibilidad.

## 6. Entregables para dar por terminada esta planificación

La preparación del módulo de facturación estará lista para pasar a implementación cuando existan y estén revisados:

- [ ] Diagnóstico del módulo sustentado en la rama `pre-contabilidad`.
- [ ] Matriz de brechas.
- [ ] Especificación funcional aprobada.
- [ ] Catálogo de estados y transiciones.
- [ ] Reglas de cálculo, saldos, cobros y anticipos.
- [ ] Especificación de rectificaciones y numeración.
- [ ] Modelo de datos objetivo y correspondencia con el actual.
- [ ] Arquitectura y casos de uso.
- [ ] Matriz de permisos y auditoría.
- [ ] Contratos de integración.
- [ ] Matriz de pruebas y criterios de aceptación.
- [ ] Plan incremental de implementación y recuperación.

## 7. Límites y salvaguardas

- El trabajo se realiza exclusivamente sobre la rama `pre-contabilidad`.
- Esta lista corresponde a análisis, especificación y planificación; no autoriza cambios funcionales.
- No se ejecutarán migraciones ni SQL mutante sobre bases reales o compartidas.
- Las pruebas que impliquen escritura, concurrencia o transacciones utilizarán exclusivamente bases temporales verificadas como desechables.
- No se utilizarán datos reales ni se enviarán comunicaciones externas.
- Se respetarán todas las exclusiones de alcance establecidas para el proyecto.
- No se ejecutará el script de migración/ETL potencialmente destructivo.
- No se harán commits, publicaciones ni merges adicionales sin la autorización correspondiente.

## 8. Registro de avance

| Fecha | Actividad | Estado | Evidencia / observaciones |
|---|---|---|---|
| 2026-12-17 | Revisión de la propuesta funcional de facturación | Análisis inicial realizado | Evaluación conversacional; pendiente contraste con el código de `pre-contabilidad`. |
| 2026-12-17 | Organización de actividades de Fase 2 | Documento creado | Esta lista constituye el punto de partida; tareas aún pendientes de ejecución y aprobación. |
| 2026-12-17 | Inventario estático inicial del backend de facturación y pagos | Parcial | Revisión dirigida de modelos, DTO, rutas, servicios, repositorios y migraciones de facturación. No se inspeccionaron módulos excluidos ni se ejecutó código. |

## 9. Diagnóstico inicial del código — 2026-12-17

### 9.1. Alcance y limitaciones de esta revisión

La revisión se realizó sobre la rama `pre-contabilidad` del repositorio `alexpoool/caguayo`, a través de lectura estática de archivos seleccionados del backend.

No se importó ni ejecutó la aplicación, no se conectó a ninguna base de datos, no se ejecutaron pruebas ni migraciones y no se modificó código funcional.

**Límite importante:** el modelo principal `Factura` aparece referenciado desde `src/models/contrato.py`. Ese archivo no se inspeccionó porque comparte ámbito con componentes excluidos. Por tanto, este diagnóstico no afirma haber revisado íntegramente el modelo ni todas las relaciones de factura. Tampoco se inspeccionaron archivos mixtos que pudieran contener lógica de áreas excluidas.

### 9.2. Archivos revisados

- [Modelo ItemFactura](https://github.com/alexpoool/caguayo/blob/pre-contabilidad/backend/src/models/item_factura.py).
- [Modelo Pago](https://github.com/alexpoool/caguayo/blob/pre-contabilidad/backend/src/models/pago.py).
- [DTO de pagos](https://github.com/alexpoool/caguayo/blob/pre-contabilidad/backend/src/dto/pago_dto.py).
- [Ruta de pagos](https://github.com/alexpoool/caguayo/blob/pre-contabilidad/backend/src/routes/pagos.py).
- [Servicio de pagos](https://github.com/alexpoool/caguayo/blob/pre-contabilidad/backend/src/services/pago_service.py).
- [Repositorio de pagos](https://github.com/alexpoool/caguayo/blob/pre-contabilidad/backend/src/repository/pago_repo.py).
- [Servicio de ventas](https://github.com/alexpoool/caguayo/blob/pre-contabilidad/backend/src/services/venta_service.py).
- [Ruta de ventas](https://github.com/alexpoool/caguayo/blob/pre-contabilidad/backend/src/routes/ventas.py).
- [DTO de ventas](https://github.com/alexpoool/caguayo/blob/pre-contabilidad/backend/src/dto/ventas_dto.py).
- [Migración de estado de factura](https://github.com/alexpoool/caguayo/blob/pre-contabilidad/backend/alembic/versions/add_estado_anulada_factura.py).
- [Migración del tipo de factura de venta](https://github.com/alexpoool/caguayo/blob/pre-contabilidad/backend/alembic/versions/add_tipo_factura_venta.py).
- [Migración de ofertas y estado de factura de servicio](https://github.com/alexpoool/caguayo/blob/pre-contabilidad/backend/alembic/versions/8504e8479caf_add_oferta_tables_and_estado_to_factura_.py).
- [Migración del tipo de factura de servicio](https://github.com/alexpoool/caguayo/blob/pre-contabilidad/backend/alembic/versions/add_tipo_to_factura_servicio.py).
- [Migración del monto de factura de servicio](https://github.com/alexpoool/caguayo/blob/pre-contabilidad/backend/alembic/versions/add_monto_factura_servicio.py).

### 9.3. Estructura funcional localizada

La evidencia revisada muestra responsabilidades distribuidas:

| Área | Archivos / componentes localizados | Responsabilidad observable |
|---|---|---|
| Detalles de factura | `models/item_factura.py` | Persistir líneas vinculadas a factura, producto, moneda y, opcionalmente, anexo. |
| Pagos | `models/pago.py`, `dto/pago_dto.py` | Representar pagos asociados a una factura, con fecha, monto, moneda, tipo, referencia y observaciones. |
| API de pagos | `routes/pagos.py` | Crear, consultar por factura y eliminar pagos. |
| Lógica de pagos | `services/pago_service.py` | Validar existencia de factura, monto positivo y límite respecto al pendiente; actualizar el acumulado pagado. |
| Persistencia de pagos | `repository/pago_repo.py` | Consultar pagos, sumar importes, crear y eliminar registros. |
| Ventas | `routes/ventas.py`, `services/venta_service.py`, `dto/ventas_dto.py` | Crear, listar, consultar, actualizar y eliminar ventas con detalles y estados propios. |
| Factura de servicio | Migraciones seleccionadas | Mantener campos de estado, tipo y monto en una estructura documental distinta denominada `factura_servicio`. |
| Ofertas | Migración seleccionada | Crear estructuras de oferta e items de oferta; su relación funcional completa con facturación requiere revisión separada. |

**Conclusión estructural provisional:** en el código revisado coexisten al menos los conceptos de `factura`, `factura_servicio` y `venta`. No deben tratarse como sinónimos ni unificarse sin estudiar sus reglas y uso real.

### 9.4. Hallazgos sobre líneas de factura

En `ItemFactura` se observan:

- Identificador propio y referencia obligatoria a factura.
- Referencias a producto y moneda.
- Cantidad con tipo `Decimal`, precisión declarada de dos decimales.
- Precio de compra y precio de venta, también declarados con dos decimales.
- Código opcional y referencia opcional a anexo.
- Índices declarados para factura y producto.

No se observan en este modelo de línea campos explícitos para descuento, impuesto, retención, subtotal calculado o precio histórico separado por emisión. Esto solo describe el archivo revisado; no demuestra que esas funciones no existan en otras capas o estructuras.

### 9.5. Hallazgos sobre pagos y saldos

En los archivos revisados:

1. Cada `Pago` está asociado directamente a un único `id_factura`.
2. El DTO de creación exige `id_factura` y permite fecha, monto, moneda, tipo, referencia y observaciones.
3. El servicio calcula el pendiente como `factura.monto - total_pagado`.
4. El total pagado se obtiene sumando los registros de pago asociados a esa factura.
5. Al registrar un pago, el servicio actualiza `factura.pago_actual`.
6. Existe una operación de eliminación física de pagos.
7. La clave foránea de `Pago.id_factura` declara `ON DELETE CASCADE`.
8. El servicio y el repositorio realizan confirmaciones de transacción dentro del flujo de creación; el repositorio confirma antes de que el servicio actualice `factura.pago_actual`.
9. En el código revisado no se observa validación explícita de que la moneda del pago coincida con la moneda de la factura, ni conversión de moneda en el cálculo del pendiente.
10. El servicio no muestra una operación de aplicación de un cobro a varias facturas, ni un registro de anticipo no aplicado.

**Brecha relevante frente a la propuesta:** el diseño actual visible acopla el pago a una factura concreta. No se evidencia el concepto separado de cobro recibido, aplicaciones de cobro y saldo disponible como anticipo.

**Riesgos que requieren verificación y diseño:**

- La eliminación física de un pago puede borrar el rastro de una operación financiera.
- La cascada desde factura hacia pagos puede provocar pérdida de registros relacionados si se elimina físicamente una factura.
- La confirmación de transacción dentro del repositorio, antes de actualizar el acumulado en factura desde el servicio, deja esas dos modificaciones fuera de una única transacción atómica.
- Sin control de concurrencia demostrado en los archivos revisados, dos registros simultáneos podrían calcular el mismo pendiente antes de persistir.
- La suma de pagos sin normalización monetaria puede producir saldos incorrectos si se admiten monedas distintas.

Estos puntos son hallazgos de lectura estática; no se han reproducido mediante pruebas y no deben considerarse fallos dinámicos confirmados.

### 9.6. Estados y ciclo de vida observables

- Una migración añade a `factura` un campo `estado` con valor predeterminado `ACTIVA`.
- Otra migración añade `tipo` a `factura`, con valor predeterminado `FACTURA`, y documenta la existencia del tipo `PREFACTURA`.
- Para `factura_servicio`, las migraciones revisadas añaden `estado` con valor predeterminado `APROBADA` y un campo `tipo` con valor predeterminado `FACTURA`.
- En el flujo de ventas se define una máquina de estados `PENDIENTE → COMPLETADA/ANULADA`; COMPLETADA y ANULADA son terminales.
- El servicio de ventas impide eliminar una venta completada, pero permite la eliminación física de ventas en otros estados, junto con sus detalles.

No se ha demostrado que los estados de factura, factura de servicio y venta estén coordinados ni que compartan una única máquina de estados.

### 9.7. Seguridad observable y límites

La ruta `/pagos` revisada no declara en sus propias operaciones una llamada explícita a `verify_auth` ni un parámetro de autorización. Esto **no permite concluir** que el endpoint sea público: podrían existir controles globales, middleware o dependencias en el montaje de rutas que no se han revisado.

La ruta de ventas sí llama explícitamente a `verify_auth` en creación, actualización y eliminación; las consultas GET están documentadas en el código como acceso público.

La autorización efectiva de pagos queda **pendiente de análisis**, sin ampliar la inspección a módulos excluidos.

### 9.8. Matriz preliminar de brechas

| Tema de la propuesta | Evidencia actual revisada | Evaluación provisional |
|---|---|---|
| Líneas de factura | Existe `ItemFactura` con producto, cantidad, precios y moneda. | Parcial; falta validar cálculo completo y datos históricos. |
| Registro de pagos | Existe `Pago` vinculado directamente a factura. | Existe, pero no cubre el modelo de cobro independiente. |
| Aplicación de cobros | No aparece en los archivos revisados. | No evidenciada; requiere búsqueda delimitada adicional. |
| Anticipos | No aparecen en los archivos revisados. | No evidenciados; requiere búsqueda delimitada adicional. |
| Reversos y anulaciones de pagos | El servicio expone eliminación física. | Brecha respecto a trazabilidad; requiere definir reversos. |
| Saldos | Pendiente = monto de factura menos suma de pagos; se actualiza `pago_actual`. | Parcial; requiere fórmula oficial y consistencia transaccional. |
| Multimoneda | Pago y línea tienen referencia a moneda. | Parcial; no se observó conversión ni control de coincidencia. |
| Estado documental | Migración incorpora `ACTIVA`; tipo `FACTURA/PREFACTURA`. | Parcial; faltan transiciones y reglas completas. |
| Rectificativos | No aparecen en los archivos revisados. | No evidenciados. |
| Numeración y series | No se revisó una implementación específica de series en los archivos seleccionados. | Pendiente de evidencia. |
| Auditoría documental | No aparece en el flujo de pagos revisado. | No evidenciada en el alcance revisado. |
| Permisos | La ruta de pagos no declara verificación local explícita. | Pendiente; no equivale a ausencia confirmada de control global. |
| Factura de servicio | Tiene migraciones propias para estado, tipo y monto. | Debe analizarse como concepto separado antes de decidir unificación. |

### 9.9. Próximas acciones para cerrar el punto 3.1

- [ ] Localizar, dentro de los límites permitidos, los puntos de entrada y usos de facturación que no estén en archivos mixtos con componentes excluidos.
- [ ] Determinar cómo se genera y consulta una factura y cómo se relaciona con ventas, ofertas y factura de servicio, sin inspeccionar lógica excluida.
- [ ] Verificar dónde se registra el importe total de factura y cómo se calcula.
- [ ] Identificar si existen consultas, reportes o procesos de cobro independientes del flujo revisado.
- [ ] Completar el inventario de estados, numeración, permisos y auditoría solo con evidencia accesible y permitida.
- [ ] Registrar expresamente como no verificadas las áreas que dependan de archivos excluidos.
- [ ] Completar la matriz de brechas con rutas, líneas o referencias concretas.

**Estado del punto 3.1: PARCIAL.** Se ha identificado una parte del backend de pagos, líneas de factura y ventas, pero falta evidencia para describir de forma completa el ciclo de vida y la generación de facturas.

## 10. Registro de avance

| Fecha | Actividad | Estado | Evidencia / observaciones |
|---|---|---|---|
| 2026-12-17 | Revisión de la propuesta funcional de facturación | Análisis inicial realizado | Evaluación documental; pendiente aprobación de especificación. |
| 2026-12-17 | Organización de actividades de Fase 2 | Documento creado | Lista de trabajo inicial. |
| 2026-12-17 | Inventario estático inicial del backend de facturación y pagos | Parcial | Lectura dirigida de archivos enumerados en 9.2; sin ejecución ni modificaciones funcionales. |

---

**Regla de actualización:** cada tarea deberá pasar a completada únicamente cuando exista evidencia revisable y, cuando corresponda, una decisión aprobada. La existencia de código o de un script de prueba no constituye por sí sola evidencia de aceptación.
