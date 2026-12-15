# Plan de trabajo previo al módulo de contabilidad

## Propósito

Definir y ejecutar las adaptaciones necesarias en Caguayo antes de implementar el módulo de contabilidad. Este plan no diseña todavía el plan de cuentas ni los asientos contables: prepara las fuentes operacionales y financieras para que contabilidad reciba información íntegra, trazable y verificable.

## Principios obligatorios

1. Reutilizar y ampliar modelos existentes cuando sea correcto; no duplicar entidades por comodidad.
2. No confundir factura, obligación, cobro/pago y movimiento de tesorería: son hechos relacionados, pero diferentes.
3. No confundir cuenta bancaria/caja con cuenta contable.
4. No confundir movimiento de inventario con movimiento de dinero.
5. Una operación confirmada no se elimina ni se sobrescribe sin rastro; se anula, rectifica o revierte conservando historia.
6. Guardar importes con Decimal y moneda explícita; nunca sumar monedas distintas sin conversión documentada.
7. Los datos históricos incompletos se identifican; no se inventan ni se completan mediante suposiciones.
8. Toda integración debe ser idempotente y trazable hasta el documento y módulo de origen.
9. Respetar la separación por dependencia/entidad y los permisos del ERP.
10. Antes de migrar datos, revisar impacto multi-tenant, bases centrales/tenants y estrategia Alembic.

## Fases y tareas

### Fase 0 — Cerrar el diagnóstico funcional y técnico

- [ ] Inventariar todos los modelos SQLModel y sus tablas reales.
- [ ] Inventariar rutas/endpoints, servicios, repositorios, esquemas Pydantic y tareas asíncronas relacionados con dinero.
- [ ] Inventariar formularios, vistas, reportes y acciones del frontend para facturas, pagos, compras, ventas, servicios, liquidaciones, cuentas y movimientos.
- [ ] Revisar permisos por grupo/funcionalidad y determinar quién crea, revisa, confirma, anula y consulta.
- [ ] Revisar migraciones Alembic, creación de esquemas nuevos, seeds y diferencias entre bases centrales y tenants.
- [ ] Identificar reglas actuales de cálculo de saldos, pagado, pendiente, anticipos, inventario y liquidaciones.
- [ ] Ejecutar consultas de calidad sobre datos reales: nulos, duplicados, importes negativos, monedas faltantes, estados desconocidos, relaciones huérfanas y diferencias entre acumulados y detalles.
- [ ] Elaborar matriz de trazabilidad: pantalla → endpoint → servicio → modelo → tabla → migración → permisos.
- [ ] Clasificar cada hallazgo: reutilizar, ampliar, crear, unificar o retirar.
- [ ] Aprobar el diagnóstico detallado antes de tocar el esquema.

**Salida:** inventario completo validado y backlog técnico priorizado.

### Fase 1 — Reglas comunes de documentos y trazabilidad

- [ ] Definir estados y transiciones para borrador, revisión, aprobado/emitido, parcialmente satisfecho, satisfecho, vencido, anulado y rectificado, según el tipo documental.
- [ ] Definir numeración/series por entidad, dependencia, tipo y período cuando corresponda; impedir duplicados y saltos no justificados.
- [ ] Definir fechas diferenciadas: creación, emisión, vencimiento, operación y fecha efectiva.
- [ ] Definir responsable de creación, revisión y autorización.
- [ ] Crear historial auditable de cambios sensibles, con actor, fecha, motivo y valores anteriores/nuevos.
- [ ] Definir conservación de documentos adjuntos, comprobantes y referencias externas.
- [ ] Definir política de borrado: no borrar físicamente documentos o movimientos confirmados; usar anulación/reversión.
- [ ] Conservar snapshots de descripción, unidad, precio, moneda y demás datos relevantes al emitir documentos.
- [ ] Definir reglas de redondeo y precisión por moneda.
- [ ] Definir controles de concurrencia e idempotencia para evitar documentos duplicados.

**Salida:** política documental transversal y auditoría funcional.

### Fase 2 — Facturación general y de servicios

- [ ] Documentar diferencias funcionales entre `factura` y `factura_servicio`.
- [ ] Decidir si compartirán una abstracción de documento o conservarán modelos separados con integración común.
- [ ] Definir ciclo de prefactura y emisión definitiva; aclarar cuándo afecta inventario y cuándo genera obligación.
- [ ] Incorporar/definir fecha de emisión y vencimiento.
- [ ] Definir moneda de cabecera y reglas si las líneas usan monedas distintas; preferir una moneda por documento salvo regla explícita.
- [ ] Conservar snapshot de concepto, descripción, unidad, cantidad, precio y moneda en cada línea.
- [ ] Definir subtotales, descuentos, impuestos, retenciones, ajustes, total y reglas de redondeo.
- [ ] Definir notas de crédito/débito, relación obligatoria con documento original, motivos y límites.
- [ ] Definir anulación y reapertura excepcional, con autorización y auditoría.
- [ ] Definir estados financieros derivados de aplicaciones y vencimientos sin depender de edición manual de acumulados.
- [ ] Probar facturas sin pago, parciales, totalmente pagadas, vencidas, rectificadas y anuladas.

**Salida:** documentos emitidos inmutables en su contenido económico, rectificables con trazabilidad.

### Fase 3 — Cobros, pagos, anticipos y obligaciones

- [ ] Definir un concepto común de movimiento de cobro/pago sin borrar particularidades de pagos de servicios.
- [ ] Separar cabecera del cobro/pago de su aplicación a facturas u obligaciones.
- [ ] Permitir un pago aplicado a varias facturas y varios pagos aplicados a una factura.
- [ ] Permitir cobros/pagos no aplicados temporalmente.
- [ ] Definir anticipos de clientes y proveedores, disponibilidad y aplicación posterior.
- [ ] Definir pagos parciales y saldo pendiente por documento.
- [ ] Definir reversión/anulación de cobros y pagos conservando el original y su motivo.
- [ ] Registrar medio de pago, referencia, fecha, moneda, importe, responsable y comprobante.
- [ ] Definir validaciones contra duplicados (referencia bancaria, identificador externo, combinación de datos).
- [ ] Revisar y corregir políticas FK/ondelete que puedan borrar movimientos financieros al borrar documentos.
- [ ] Definir cómo se integran `pago`, `pago_factura_servicio` y las liquidaciones sin duplicar el mismo dinero.
- [ ] Definir conciliación de los importes aplicados con los importes originales y disponibles.

**Salida:** cuentas por cobrar/pagar operacionales con aplicaciones y anticipos fiables.

### Fase 4 — Tesorería: caja y bancos

- [ ] Distinguir catálogo de cuentas bancarias/cajas de las cuentas contables.
- [ ] Inventariar cuentas `cuenta` y `cuenta_dependencias`, titulares, moneda, dependencia, tipo y vigencia.
- [ ] Definir entidades de caja y cuenta bancaria, si la estructura actual no cubre ambos casos.
- [ ] Diseñar movimientos financieros de entrada, salida y transferencia entre cuentas propias.
- [ ] Relacionar cobros y pagos con la cuenta/caja real de origen o destino.
- [ ] Registrar saldos iniciales con fecha, moneda, documento de respaldo y autorización.
- [ ] Definir arqueo/cierre de caja y diferencias.
- [ ] Definir importación/registro de extractos y conciliación bancaria.
- [ ] Definir estados pendiente, confirmado, conciliado, anulado/revertido.
- [ ] No reutilizar `movimiento` de inventario como libro de tesorería.
- [ ] Probar que las transferencias no se contabilicen como ingreso ni gasto y que no creen dinero.

**Salida:** trazabilidad de cada entrada/salida y saldos conciliables de caja y bancos.

### Fase 5 — Compras, proveedores y gastos

- [ ] Determinar el significado actual de `compras`: solicitud, orden, recepción o factura de proveedor.
- [ ] Documentar relación entre compras, detalle, inventario, documentos de proveedor y pagos.
- [ ] Definir registro de factura/documento recibido, número externo, fecha, vencimiento, moneda, importe y proveedor.
- [ ] Definir recepción parcial/total y diferencias entre orden, recepción y factura.
- [ ] Definir obligaciones a proveedores y aplicaciones de pagos.
- [ ] Definir anticipos a proveedores, devoluciones y rectificaciones.
- [ ] Inventariar gastos ya registrados en liquidaciones y otros módulos.
- [ ] Definir registro de gastos no vinculados a compra de inventario: concepto, tercero, fecha, documento, importe, moneda, dependencia, responsable y clasificación.
- [ ] Definir costos directos/indirectos y asignación a proyecto, servicio, etapa, producto o centro de costo.
- [ ] Evitar duplicar gasto cuando una liquidación o compra ya representa el mismo hecho económico.

**Salida:** fuentes completas de obligaciones, compras y gastos.

### Fase 6 — Inventario y costo

- [ ] Documentar entradas, salidas, devoluciones, transferencias, ajustes, mermas y bajas.
- [ ] Determinar método de valoración de inventario y política de costo.
- [ ] Conservar costo histórico por movimiento; no recalcular movimientos antiguos usando el precio actual del producto.
- [ ] Definir cómo una compra recibida incrementa existencias y cómo una venta/factura descuenta existencias.
- [ ] Evitar dobles movimientos por la transición de prefactura a factura.
- [ ] Definir tratamiento de diferencias, faltantes y ajustes autorizados.
- [ ] Probar trazabilidad desde movimiento hasta documento fuente, producto, dependencia y moneda.

**Salida:** cantidades y costos de inventario reproducibles y auditables.

### Fase 7 — Monedas, impuestos y dimensiones analíticas

- [ ] Definir moneda funcional y monedas de operación por entidad/dependencia.
- [ ] Diseñar tasas de cambio fechadas con fuente, vigencia, tipo y autorización.
- [ ] Conservar importe y moneda originales junto al importe convertido y tasa aplicada.
- [ ] Definir diferencias cambiarias y tratamiento de saldos en moneda extranjera.
- [ ] Inventariar impuestos/retenciones actualmente presentes en liquidaciones y certificaciones.
- [ ] Definir catálogo de impuestos/retenciones con base, tasa, vigencia, ámbito y documento legal de referencia.
- [ ] No codificar porcentajes tributarios fijos en reglas generales sin validar normativa aplicable.
- [ ] Definir centros de costo y dimensiones: dependencia, proyecto, servicio, etapa, actividad u otras que se aprueben.
- [ ] Definir reglas de distribución de costos/gastos y conservar criterios de cálculo.

**Salida:** valores comparables y clasificables sin pérdida de moneda ni base de cálculo.

### Fase 8 — Integración preparada para contabilidad

- [ ] Definir contrato de operación económica exportable por cada módulo.
- [ ] Incluir identificador de origen, tipo, módulo, dependencia, tercero, documento, fecha efectiva, moneda, importe, estado y auditoría.
- [ ] Definir estados elegibles: solo operaciones autorizadas/confirmadas pasan a la cola contable, según reglas aprobadas.
- [ ] Definir mecanismo de entrega idempotente y registro de acuse/resultado.
- [ ] Evitar contabilizar simultáneamente venta, factura y cobro como ingresos distintos.
- [ ] Separar devengo de cobro/pago y documentar el momento económico de cada evento.
- [ ] Definir gestión de errores, reintentos y operaciones rechazadas sin perder el origen.
- [ ] Definir bloqueo de cambios después de integrar; las correcciones deben producir eventos de reversión/rectificación.
- [ ] Definir reconciliaciones entre saldos de módulos fuente y operaciones enviadas a contabilidad.
- [ ] Crear pruebas contractuales por módulo y escenarios de duplicación/reintento.

**Salida:** interfaz estable y verificable para el futuro módulo contable.

### Fase 9 — Calidad de datos, migración y preparación operativa

- [ ] Medir calidad de datos existentes por entidad/dependencia y período.
- [ ] Identificar facturas/pagos sin moneda, terceros, documento o fechas suficientes.
- [ ] Detectar diferencias entre total de cabecera, suma de líneas, pago acumulado y pagos registrados.
- [ ] Detectar referencias duplicadas, huérfanas o inconsistentes.
- [ ] Clasificar registros históricos: completos, corregibles con evidencia, incompletos y no utilizables para automatización.
- [ ] Diseñar regularización aprobada para datos incompletos; conservar valor original y evidencia.
- [ ] Preparar migraciones Alembic reversibles cuando sea viable y respaldos verificados.
- [ ] Probar migraciones en una copia representativa de cada tipo de base de datos/tenant.
- [ ] Crear pruebas unitarias, integración, API y UI para los flujos económicos.
- [ ] Validar permisos, auditoría, concurrencia y seguridad.
- [ ] Documentar procedimientos operativos y capacitación de usuarios.

**Salida:** datos existentes evaluados, migraciones probadas y procesos aceptados.

## Condiciones de entrada al módulo de contabilidad

El desarrollo contable puede comenzar cuando se cumpla todo lo siguiente:

- [ ] Diagnóstico técnico-funcional cerrado y aprobado.
- [ ] Fuentes de facturas, compras, gastos, cobros, pagos, inventario y liquidaciones documentadas.
- [ ] Estados, fechas y reglas de reconocimiento definidos por operación.
- [ ] Tesorería distingue cuentas bancarias/cajas y movimientos reales de dinero.
- [ ] Aplicaciones, anticipos y reversiones están implementados o existe un alcance aprobado y bloqueante para completarlos antes de contabilizar.
- [ ] Monedas, tasas y reglas de conversión están definidas.
- [ ] Auditoría y conservación histórica verificadas.
- [ ] Datos históricos clasificados y política de apertura/saldos iniciales aprobada.
- [ ] Contrato de integración idempotente probado.
- [ ] Pruebas y conciliaciones de los módulos fuente superadas.

## Fuera del alcance de este plan

Este plan no implementa todavía:

- Plan de cuentas.
- Comprobantes/asientos contables.
- Débitos y créditos.
- Libros diario y mayor.
- Balance de comprobación.
- Estados financieros.
- Cierres contables ni reglas de contabilización específicas.

Estos elementos pertenecen al módulo de contabilidad y se diseñarán después de preparar sus fuentes.

## Forma de ejecución

- Trabajar por fases y pull requests pequeños.
- Antes de cada cambio, analizar modelos, API, frontend, datos y migraciones afectados.
- No modificar datos de producción ni aplicar migraciones sin respaldo y aprobación.
- Mantener este plan actualizado marcando tareas completadas con evidencia: PR/commit, pruebas y migración correspondiente.
- No abrir ni fusionar un PR final hasta que se solicite expresamente.

## Referencia principal

El diagnóstico relacionado está en [DIAGNOSTICO-INTEGRAL.md](./DIAGNOSTICO-INTEGRAL.md).
