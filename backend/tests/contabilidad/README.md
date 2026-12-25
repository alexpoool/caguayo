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

## Cobertura pendiente / límites de certificación

La suite no debe interpretarse como certificación completa del módulo. La
inspección de la rama encontró estos puntos que no se pueden validar como
flujos funcionales completos con el código actual:

1. **Ciclo de vida de movimientos monetarios:** existe modelo, tabla,
   restricciones, catálogo de permisos y una ruta GET de consulta; no se
   encontró servicio/rutas para crear, editar, confirmar, rechazar, anular,
   revertir o consultar auditoría. Las pruebas cubren únicamente integridad
   del modelo y persistencia.
2. **Estado de cuenta consolidado:** no se encontró un servicio/router
   específico que calcule el estado de cuenta con facturas, pagos,
   devoluciones, movimientos, monedas y filtros. No se inventó una API
   hipotética para probarla.
3. **Concurrencia real:** no se ha añadido todavía una prueba con dos
   conexiones PostgreSQL independientes que compitan por el saldo de una
   misma factura. Las pruebas secuenciales no sustituyen esa validación.
4. **Facturas generales:** hay pruebas unitarias de creación y contratos de
   rutas/versionado, pero falta una batería PostgreSQL equivalente a la de
   facturas de servicios para rectificación, cobros y conversiones.
5. **Ofertas de servicios:** las pruebas de ofertas existentes cubren
   `ofertas-tienda`; no cubren de forma exhaustiva la oferta del circuito
   de servicios y todas sus versiones/conversiones.
6. **Migración desde base completamente vacía:** la prueba existente de
   cadena completa ejecuta también revisiones de RRHH. Se excluye del
   ejecutor contable para respetar el alcance acordado; la suite comprueba
   las tablas/restricciones documentales en la base de pruebas ya migrada.
7. **Interfaz:** los flujos de usuario requieren pruebas frontend/E2E
   separadas; este ejecutor valida backend y PostgreSQL.

Por tanto, un resultado verde certificará solo los escenarios incluidos.
Los puntos anteriores permanecen como pendientes explícitos, no como
pruebas aprobadas ni como funcionalidades presumidas.
