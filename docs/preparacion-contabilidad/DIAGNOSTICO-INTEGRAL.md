# Preparación de Caguayo para el módulo de contabilidad

## Objetivo

Este documento organiza el diagnóstico del ERP y el trabajo previo necesario para implementar un módulo de contabilidad. La regla arquitectónica es que contabilidad no debe reconstruir ni corregir operaciones incompletas de los módulos operacionales: debe recibir operaciones económicas identificables, consistentes, autorizadas y trazables.

## Alcance y método

Diagnóstico inicial realizado sobre la rama `feat/modulo-contabilidad`, mediante revisión de modelos SQLModel y README. Posteriormente se amplió con una auditoría estática de rutas FastAPI, servicios, utilidades de autenticación, configuración de Alembic, esquema SQL y configuración de pruebas. El detalle, evidencias y backlog se encuentran en [AUDITORIA-FUNCIONAL-TECNICA.md](./AUDITORIA-FUNCIONAL-TECNICA.md).

**Límite:** no se ejecutaron pruebas ni consultas sobre bases reales, ni se verificó el comportamiento de cada tenant en ejecución. Tampoco se completó el inventario exhaustivo de cada pantalla/componente frontend. Por tanto, la fase 0 queda cerrada como inspección estática, pero no como certificación de producción.

## Resumen ejecutivo

Caguayo dispone de fuentes operacionales relevantes: terceros, contratos, facturación general, pagos, compras, ventas, cuentas de dependencias, monedas, inventario, servicios, certificaciones y liquidaciones.

La brecha principal es la falta de un ciclo financiero transversal y consistente: obligaciones, aplicaciones de cobros/pagos, anticipos, tesorería, reversos, conciliación, tasas de cambio, trazabilidad y contrato idempotente de integración.

La auditoría estática detectó riesgos prioritarios:
- Endpoints financieros con controles de autenticación/autorización inconsistentes; el router `/pagos` no aplica validación explícita en sus operaciones revisadas.
- Pagos generales ligados a una sola factura y FK con borrado en cascada.
- Acumulados de pago duplicados en cabeceras y registros de pagos.
- Dos modelos de facturación con ciclos distintos.
- Cuentas bancarias registradas, pero sin evidencia suficiente de libro de tesorería.
- Estrategia de bootstrap Alembic que crea tablas desde metadata y marca revisiones como aplicadas en bases nuevas; requiere controles de consistencia entre instalaciones.
- Calidad de datos reales, aislamiento efectivo y pruebas aún no verificados.

## Inventario general

| Área | Elementos localizados | Evaluación |
|---|---|---|
| Terceros | `clientes`, datos naturales/jurídicos/TCP y relación CLIENTE/PROVEEDOR/AMBAS | Existe |
| Contratos | `contrato`, `suplemento`, estados, moneda y monto | Existe |
| Facturación general | `factura`, `item_factura`, FACTURA/PREFACTURA | Parcial |
| Facturación de servicios | `factura_servicio`, items, etapas y certificaciones | Existe, separada |
| Cobros generales | `pago` ligado obligatoriamente a factura | Parcial |
| Pagos de servicios | `pago_factura_servicio` y relación con liquidaciones | Existe, reglas por validar |
| Compras/ventas | Cabeceras, detalles, rutas y servicios CRUD | Existe, ciclo financiero incompleto por verificar |
| Tesorería | `cuenta`, `cuenta_dependencias`, tipos y monedas | Catálogo existente; movimientos y conciliación no demostrados |
| Inventario | `movimiento`, productos, anexos y referencias operacionales | Existe; no es tesorería |
| Servicios/liquidaciones | Proyectos, etapas, tareas, certificaciones y `persona_liquidacion` | Existe, especializada |
| Monedas | Catálogo `moneda` | Existe; tasas y moneda funcional no demostradas |
| Auditoría | Usuarios, grupos, funcionalidades y logs | Parcial; auditoría económica completa por verificar |
| Integración contable | Relaciones entre módulos | No existe evidencia de contrato común idempotente |

## Hallazgos que condicionan el diseño

1. No contabilizar venta, factura y cobro como ingresos independientes sin identificar el hecho económico.
2. Preservar documentos y movimientos confirmados; anular/revertir en lugar de borrar evidencia.
3. Separar obligación, aplicación de pago y movimiento real de dinero.
4. No sumar monedas distintas sin conversión fechada y documentada.
5. No inferir datos históricos faltantes.
6. Evitar duplicidad entre facturación general y facturación de servicios.
7. Conservar snapshots de los datos que sustentan documentos emitidos.
8. Atribuir cada operación a entidad/dependencia y respetar permisos.
9. Definir devengo y desembolso de liquidaciones como eventos distintos.
10. Conciliar los acumulados de cabecera con sus movimientos de detalle.

## Criterios para preparar cada fuente contable

- Ciclo de vida y estados documentados.
- Identificador estable, fecha efectiva, moneda e importe verificables.
- Documento y detalle histórico conservados.
- Obligaciones separadas de aplicaciones y movimientos de dinero.
- Responsable, autorización e historial auditable.
- Origen reconstruible e integración idempotente.
- Pruebas de casos normales, parciales, duplicados, anulaciones y reversos.
- Históricos incompletos identificados y excluidos de automatización hasta su regularización.

## Estado

La inspección estática y el backlog de preparación están documentados. No se modificaron modelos, lógica de negocio, API, interfaz, datos ni migraciones. La auditoría y el backlog detallados están en [AUDITORIA-FUNCIONAL-TECNICA.md](./AUDITORIA-FUNCIONAL-TECNICA.md).
