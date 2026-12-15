# Preparación del ERP para contabilidad

Esta carpeta contiene el diagnóstico, la auditoría funcional/técnica y el plan de adaptaciones que deben realizarse antes de implementar el módulo de contabilidad.

## Documentos

1. [Diagnóstico integral](./DIAGNOSTICO-INTEGRAL.md): inventario de capacidades existentes, carencias y riesgos iniciales.
2. [Auditoría funcional y técnica](./AUDITORIA-FUNCIONAL-TECNICA.md): revisión estática de modelos, API, servicios, autenticación/permisos, Alembic, pruebas y riesgos priorizados.
3. [Plan de trabajo previo a contabilidad](./PLAN-TRABAJO-PREVIO-CONTABILIDAD.md): fases, tareas, entregables y condiciones de entrada al módulo contable.

## Estado

La fase 0 está completada en su componente de inspección estática y backlog técnico. La auditoría no se considera cerrada en producción: quedan por ejecutar pruebas, revisar bases de datos reales/tenants, validar aislamiento y permisos mediante peticiones y completar el mapa de frontend. No se modificó código de aplicación, modelos, datos ni migraciones.
