# Suite de validación contable

Los tests de esta carpeta son pruebas de integración PostgreSQL aisladas:
cada fixture abre una transacción externa y la revierte al terminar. Solo
admiten `caguayo_documental_test`.

Cobertura añadida:
- Versionado documental: secuencia por documento, snapshots, unicidad y
  protección append-only.
- Rectificación de facturas de servicio: validación, idempotencia, conflicto de
  claves, auditoría, generación de versión y reversión del cobro indebido.
- Prefacturas de servicios: cobro previo, conversión al concluir el trabajo,
  conservación del importe pagado y rechazo de conversiones repetidas o
  prematuras.
- Seguridad del router de pagos: ausencia de token, token inválido, usuario
  sin grupo, permisos de consulta/registro/anulación/devolución y rutas expuestas.
- Movimientos monetarios: permanencia de pendientes antiguos, idempotencia,
  importe positivo, tipo/estado admitidos y factura obligatoria para entradas.

Limitaciones funcionales detectadas durante la inspección:
- El modelo y la migración de movimientos monetarios existen, pero no se
  encontró un servicio CRUD/ciclo de vida para crear, editar, confirmar,
  rechazar, anular o auditar esos movimientos. La ruta visible en
  `/pagos/movimientos-cliente` solo consulta. No se inventan tests de API
  para operaciones que no están implementadas.
- No se encontró un servicio de estado de cuenta consolidado con reglas de
  composición, filtros y saldos. Ese bloque queda pendiente de implementación.
- Las pruebas de ofertas/pre-facturas existentes corresponden al circuito de
  tienda y a facturas generales; no demuestran por sí solas todo el flujo de
  facturación de servicios.

RRHH queda fuera de esta suite y de su ejecución.
