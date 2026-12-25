# Suite de validación contable

Los tests de esta carpeta son pruebas de integración PostgreSQL aisladas:
cada fixture abre una transacción externa y la revierte al terminar. Solo
admiten `caguayo_documental_test`.

Cobertura añadida:
- Versionado documental: secuencia por documento, snapshots, unicidad y
  protección append-only.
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
