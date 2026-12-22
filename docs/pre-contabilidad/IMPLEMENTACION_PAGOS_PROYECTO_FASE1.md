# Implementación de pagos de proyectos — Fase 1

- **Rama:** pre-contabilidad
- **Estado:** código inicial incorporado; pendiente de validación en PostgreSQL desechable y despliegue controlado.
- **Migración:** pagos_proyecto_fase1
- **Alcance:** pagos de facturas generales vinculadas a proyectos mediante proyectos_servicio.id_contrato. No sustituye ni mezcla el circuito factura_servicio.

## 1. Persistencia

### pago_proyecto

Registra la recepción del dinero: cliente, moneda, fecha de negocio, importe, método, referencia original y normalizada, clave de idempotencia, estado, usuario responsable y fecha/hora técnica.

Estados de esta fase:

- PENDIENTE_DISTRIBUCION: el importe aún no se ha aplicado por completo.
- APLICADO: el importe recibido quedó distribuido íntegramente.
- ANULADO: reservado para el ciclo de anulación que se implementará en una fase posterior.

### distribucion_pago

Conserva cada aplicación individual: pago, factura, importe aplicado, fecha de aplicación, clave idempotente, usuario y fecha/hora técnica.

### auditoria_pago_proyecto

Registra los eventos de recepción y distribución dentro de la misma transacción financiera. La tabla tiene protección en PostgreSQL contra UPDATE y DELETE.

## 2. Cliente de la factura

Se incorpora factura.id_cliente, derivado de contrato.id_cliente. La migración rellena las facturas existentes y crea una protección para que nuevas facturas o cambios de contrato mantengan la correspondencia.

El modelo ORM registra la columna y sincroniza el cliente durante la creación/actualización de facturas.

## 3. Reglas aplicadas

- Solo se consideran facturas FACTURA, activas, con saldo positivo y vinculadas a un contrato que aparece en proyectos_servicio.
- La moneda de la factura se obtiene del contrato.
- Un pago pertenece a un cliente y una moneda.
- No se permite superar el pendiente elegible del cliente.
- Los importes reservados en pagos todavía pendientes de distribución se descuentan del máximo para registrar nuevos pagos.
- Las prefacturas no son elegibles.
- Cada aplicación debe ser positiva, no superar el saldo de su factura ni el pendiente del pago.
- El backend vuelve a comprobar cliente, proyecto, moneda, estado y saldo bajo bloqueo transaccional.
- Se permiten distribuciones parciales sucesivas. El pago solo pasa a APLICADO cuando el importe completo queda distribuido.
- La referencia se recorta en los extremos, se normaliza a mayúsculas y es única dentro de pago_proyecto.
- Las claves de idempotencia protegen el registro del pago y cada operación de distribución.
- Las fechas de recepción y aplicación no pueden ser futuras.
- Las cantidades se almacenan como NUMERIC(15,2).

## 4. API y pantalla

Rutas API bajo /api/v1/proyecto/pagos:

- GET /clientes
- GET /monedas
- GET /pendientes?id_cliente=...&id_moneda=...
- GET /
- POST /
- POST /{id_pago_proyecto}/distribuciones

La pantalla se abre desde el listado del módulo Proyectos mediante el acceso “Pagos de proyectos” en /proyectos/proyectos?vista=pagos. El flujo antiguo de pagos de facturas de servicios se conserva en su ruta anterior.

Permisos backend nuevos:

- pagos_consultar
- pagos_registrar

La migración registra las funcionalidades, pero no las asigna automáticamente a grupos. Deben concederse desde Administración a los grupos autorizados.

## 5. Pendiente para fases siguientes

- Unicidad global de referencias coordinada con los otros circuitos de pagos; en esta fase la restricción se aplica a pago_proyecto.
- Detección heurística de posibles pagos duplicados y justificación auditada para continuar.
- Anulación, reversión de aplicaciones, devoluciones y entregas parciales.
- Cierre de períodos y permisos independientes de anulación/devolución.
- Traza financiera consolidada y conciliación.
- Validación de escritura, concurrencia y rollback en una base PostgreSQL desechable.

La migración no se ha ejecutado sobre la base de datos real. Se añadieron pruebas aisladas de DTO, metadata y cabeza de Alembic, pero todavía no se han ejecutado.
