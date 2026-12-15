# Preparación de Caguayo para el módulo de contabilidad

## Objetivo

Este documento organiza el diagnóstico del ERP y el trabajo previo necesario para implementar un módulo de contabilidad. La regla arquitectónica es que contabilidad no debe reconstruir ni corregir operaciones incompletas de los módulos operacionales: debe recibir operaciones económicas identificables, consistentes, autorizadas y trazables.

## Alcance y método

Diagnóstico documental realizado sobre la rama `feat/modulo-contabilidad`, mediante revisión de los modelos SQLModel disponibles y del README del repositorio. Se revisaron, entre otros, los modelos de contratos/facturas, pagos, clientes, cuentas, movimientos, monedas, productos, compras/ventas, detalles y servicios/liquidaciones.

**Límite del diagnóstico:** esta revisión no equivale todavía a una auditoría funcional completa. No se inspeccionaron exhaustivamente todas las rutas/API, servicios, formularios del frontend, permisos efectivos, migraciones históricas ni datos reales de cada base de datos/tenant. Por tanto, «no localizado en los modelos revisados» no significa necesariamente «no existe en ninguna parte del sistema». Cada hallazgo debe validarse contra el resto del código y el comportamiento real antes de diseñar migraciones.

## Resumen ejecutivo

Caguayo ya dispone de una base operacional significativa:

- Terceros unificados en `clientes`, con relación `CLIENTE`, `PROVEEDOR` o `AMBAS`.
- Contratos, suplementos, facturas y ventas en efectivo.
- Compras y ventas con sus detalles.
- Productos, monedas y movimientos de inventario.
- Cuentas bancarias asociadas a clientes o dependencias.
- Facturación de servicios, etapas, certificaciones, pagos y liquidaciones.
- Usuarios, grupos y funcionalidades para control de acceso.

La principal brecha no es la ausencia total de datos económicos, sino la falta de un ciclo financiero transversal y consistente: documentos confirmados, obligaciones, cobros/pagos aplicados, tesorería, rectificaciones, tipos de cambio, gastos/costos, trazabilidad y una interfaz de integración estable para contabilidad.

## Inventario: existente, parcial y pendiente

| Área | Elementos localizados | Evaluación | Trabajo previo |
|---|---|---|---|
| Terceros | `clientes`, datos de persona natural/jurídica/TCP; tipo_relacion incluye cliente/proveedor/ambas | Existe; cobertura por validar | Revisar datos fiscales, domicilios, identificación, contactos y validaciones por tipo de tercero. Evitar crear otra entidad de terceros sin necesidad. |
| Contratos | `contrato`, `suplemento`, estados, tipo, moneda, monto, vigencia y documento | Existe | Definir qué eventos contractuales generan derechos/obligaciones y cómo se relacionan con facturación y reconocimiento económico. |
| Facturación general | `factura`: contrato, código único, fecha, monto, pago_actual, estado y tipo FACTURA/PREFACTURA; `item_factura`: producto, cantidad, precios compra/venta, moneda, código y anexo | Parcial | Completar ciclo borrador/emisión/anulación, vencimiento, snapshot de conceptos/precios, desglose, descuentos/impuestos/retenciones cuando apliquen, totales verificables y auditoría. Revisar la transición PREFACTURA→FACTURA y su impacto en stock. |
| Facturación de servicios | `factura_servicio`, `items_factura_servicio`, `oferta`, `certificacion`, `etapas`, tareas | Existe, con ciclo propio | Comparar semántica y estados con facturación general. Definir si se mantiene separado o se integra mediante una capa documental común sin perder particularidades. |
| Cobros generales | `pago`: factura obligatoria, fecha, monto, moneda, tipo, referencia y observaciones | Parcial | Separar el movimiento de cobro de su aplicación. Permitir anticipo, aplicación parcial/múltiple, reversión y trazabilidad. Revisar FK con borrado en cascada hacia factura: los movimientos financieros no deben desaparecer por borrar un documento. |
| Pagos de servicios | `pago_factura_servicio`: factura opcional, monto, monto_disponible, moneda, fecha y doc_traza; relación con liquidaciones | Existe, con reglas específicas | Definir disponibilidad, aplicación, reversión y relación con tesorería. No asumir que equivale al pago general. |
| Compras | `compras` y `detalle_compras`, tercero, fecha, total, estado, observación, producto, cantidad, precio unitario y subtotal | Parcial | Verificar si representa orden de compra, compra recibida o factura de proveedor. Incorporar documento externo, vencimiento, obligaciones, pagos y rectificaciones según el proceso real. |
| Ventas | `ventas` y `detalle_ventas` | Parcial | Definir relación con facturas/cobros y evitar duplicar ingresos cuando una venta se factura. Verificar estados y flujo real. |
| Venta en efectivo | `venta_efectivo` y sus detalles: dependencia, fecha, cajero, monto, slip | Parcial | Relacionar el cobro con caja/medio de pago, cierre de caja, comprobante y reversión. |
| Tesorería | `cuenta`, `cuenta_dependencias`, `tipo_cuenta`, `moneda`; `movimiento` es de inventario | Parcial | Las cuentas registradas no constituyen por sí solas un libro de movimientos de caja/banco. Diseñar ingresos, egresos, transferencias, saldos, conciliación y cierres. No reutilizar `movimiento` de inventario como movimiento financiero. |
| Inventario | `productos`, `movimiento`, anexos, items y precios | Existe | Determinar valoración de inventario, costo de salida, ajustes, devoluciones, mermas y el vínculo con compras/ventas. Evitar que contabilidad calcule costos desde datos actuales mutables del producto. |
| Servicios y liquidaciones | `servicios`, `proyectos_servicio`, `etapas`, `tareas_etapa`, `persona_etapa`, `persona_liquidacion`, certificaciones | Existe, especializada | Documentar el ciclo económico de cada etapa; separar importes calculados, obligaciones, pagos reales y gastos. Conservar fórmulas y bases de cálculo, pero no confundir porcentajes con importes. |
| Monedas | `moneda` y referencias en varias entidades | Existe parcialmente | Añadir política de moneda funcional/de presentación, tasas fechadas, fuente, importe original y convertido, y diferencias cambiarias. |
| Impuestos/retenciones | Campos tributarios en liquidaciones y certificaciones | Parcial y específico | Inventariar reglas por operación y normativa aplicable. Configurar conceptos, bases, tasas, vigencias y evidencias; no generalizar los campos particulares. |
| Costos/gastos | precios de compra, gastos de liquidación, costos implícitos en operaciones | Parcial | Definir registro general de gastos y clasificación, centros de costo y asignación a actividad/dependencia/proyecto. |
| Auditoría | usuarios, grupos, funcionalidades y logs generales | Parcial | Confirmar auditoría de negocio inmutable para emisión, aprobación, reversión, cambios sensibles y cierres; registrar actor, fecha, motivo y valores anteriores/nuevos. |
| Períodos y cierres | No identificados en los modelos revisados como ciclo contable transversal | Pendiente por confirmar | Definir períodos operacionales/financieros, fechas de bloqueo, cierres y reaperturas autorizadas antes de contabilidad. |
| Integración | Relaciones FK entre módulos | Parcial | Crear contrato de integración: evento/operación de origen, estado elegible, identificador idempotente, fecha efectiva, tercero, moneda, importe, documento, dependencia y trazabilidad. |

## Hallazgos técnicos concretos

### 1. Factura general

El modelo `Factura` contiene identificador, contrato, código único, descripción, observaciones, fecha, monto, pago_actual, estado y tipo. No se observan campos explícitos para fecha de emisión, vencimiento, moneda del encabezado, base imponible, impuestos, descuentos ni fecha/usuario de autorización. La moneda sí aparece en `item_factura`, lo que exige aclarar cómo se calcula el total si hay más de una moneda en las líneas.

### 2. Detalles de factura

`ItemFactura` referencia al producto y conserva cantidad, precio_compra, precio_venta, moneda, código y anexo. No se observan snapshots completos de descripción/unidad ni desglose de descuento/impuesto/importe de línea. La información histórica no debe depender de que el catálogo del producto permanezca inalterado.

### 3. Pago general

`Pago` exige `id_factura` y tiene FK con `ondelete=CASCADE`. Esto impide modelar limpiamente pagos no aplicados/anticipos y pagos repartidos entre facturas. Además, eliminar una factura podría arrastrar el pago, riesgo incompatible con la conservación de evidencia financiera. La política objetivo debe ser anulación/reversión lógica y conservación histórica, no borrado físico de movimientos confirmados.

### 4. Compras y ventas

Ambas tienen cabecera, tercero, fecha, total, estado y detalles. En los modelos inspeccionados no aparecen relaciones de pagos ni documentos externos, vencimientos o aplicaciones. Debe verificarse si otras capas completan el flujo antes de cambiar el esquema.

### 5. Cuentas y movimientos

`Cuenta` y `CuentaDependencia` describen titular, banco, sucursal, número, dirección, moneda y tipo. `Movimiento` registra cantidades y referencias a producto, anexo, factura, venta en efectivo, contrato y dependencia; por sus campos y relaciones es un movimiento operacional/de inventario, no un libro de tesorería. Se requiere distinguir explícitamente cuenta bancaria/caja, cuenta contable y movimiento financiero.

### 6. Servicios y liquidaciones

`PersonaLiquidacion` contiene numerosos importes, porcentajes, datos tributarios y bancarios, confirmación y vínculo a `PagoFacturaServicio`. Es una fuente relevante para el futuro módulo, pero su granularidad y reglas pertenecen al proceso de liquidación. Se debe documentar la semántica de cada campo, el momento de devengo, la obligación generada y el pago efectivo.

### 7. Terceros y multi-dependencia

El ERP contempla dependencias y usuarios asociados a ellas. El diseño financiero debe identificar la entidad/dependencia propietaria de cada operación, su moneda y sus permisos. No se debe asumir que un saldo agregado entre dependencias o monedas tiene significado contable sin reglas explícitas.

## Modelo conceptual de información que debe quedar disponible

Cada operación económica elegible para integración contable debe poder proporcionar, directamente o mediante relaciones inequívocas:

- Identificador único de origen y tipo de operación.
- Módulo y entidad/dependencia de origen.
- Tercero relacionado, cuando corresponda.
- Documento soporte y sus líneas/conceptos.
- Fecha de operación, fecha de emisión y fecha efectiva, según el caso.
- Importe, moneda original y precisión/redondeo.
- Estado, aprobación, anulación/reversión y motivo.
- Condición y vencimiento de pago, cuando aplique.
- Aplicaciones a documentos/obligaciones.
- Cuenta de caja/banco y medio de pago, para movimientos monetarios.
- Usuario responsable, autorizador y marcas de tiempo.
- Historial de cambios y referencias a archivos/comprobantes.
- Identificador idempotente para impedir doble contabilización.

No se propone almacenar toda esta información en una única tabla genérica. Cada módulo conserva su modelo de negocio; la integración expone un contrato uniforme.

## Riesgos que deben resolverse antes de contabilizar

1. Doble reconocimiento: venta, factura y cobro podrían representar etapas distintas de una misma operación y no deben contabilizarse como tres ingresos.
2. Borrado de evidencia: relaciones en cascada o eliminaciones físicas pueden destruir la trazabilidad.
3. Monedas mezcladas: importes de distintas monedas no se pueden sumar sin conversión documentada.
4. Estados ambiguos: pendiente, completada, aprobada, pagada y confirmada deben tener semántica precisa por proceso.
5. Datos históricos incompletos: no completar por inferencia datos que nunca se registraron; marcarlos y definir regularización.
6. Duplicidad entre facturación general y facturación de servicios.
7. Dependencia de catálogos mutables: conservar snapshots de los valores que sustentan documentos emitidos.
8. Falta de separación entre registro de obligación y movimiento de dinero.
9. Operaciones multi-dependencia sin atribución inequívoca.
10. Cambios retroactivos después de cerrar un período.

## Criterios de aceptación para declarar preparada una fuente contable

- Su ciclo de vida y sus estados están documentados.
- La operación confirmada no puede cambiar silenciosamente; los cambios se rectifican o revierten.
- Tiene identificador estable, fecha efectiva, moneda e importe verificables.
- Conserva el documento y el detalle histórico relevante.
- Las obligaciones y sus aplicaciones están separadas de los movimientos de dinero.
- Tiene responsable, autorizaciones y auditoría.
- Se puede consultar su origen y reconstruir su historial.
- Puede integrarse una sola vez, de forma idempotente.
- Existen pruebas de casos normales, parciales, duplicados, anulaciones y reversos.
- Los datos históricos incompletos están identificados y no se contabilizan automáticamente sin tratamiento definido.

## Documentos relacionados

- [Plan de trabajo previo a contabilidad](./PLAN-TRABAJO-PREVIO-CONTABILIDAD.md)
- [Propuesta de evolución del módulo de facturación](../) — incorporar aquí el enlace/ruta exacta del documento fuente cuando quede localizado en el repositorio.

## Estado

Diagnóstico inicial documentado. No se modificaron modelos, lógica de negocio, API, interfaz ni migraciones. Las conclusiones marcadas como pendientes de confirmar requieren una auditoría posterior de rutas, servicios, frontend, permisos, migraciones y datos reales.
