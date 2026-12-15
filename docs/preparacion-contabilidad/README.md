# Preparación del ERP para contabilidad

Esta carpeta contiene el diagnóstico, la auditoría funcional/técnica y el plan de adaptaciones que deben realizarse antes de implementar el módulo de contabilidad.

## Documentos

1. [Diagnóstico integral](./DIAGNOSTICO-INTEGRAL.md): inventario de capacidades existentes, carencias y riesgos iniciales.
2. [Auditoría funcional y técnica](./AUDITORIA-FUNCIONAL-TECNICA.md): revisión estática de modelos, API, servicios, autenticación/permisos, Alembic, pruebas y riesgos priorizados.
3. [Plan de trabajo previo a contabilidad](./PLAN-TRABAJO-PREVIO-CONTABILIDAD.md): fases, tareas, entregables y condiciones de entrada al módulo contable.
4. [Matriz de trabajo y criterios de aceptación](./MATRIZ-TRABAJO-Y-CRITERIOS-ACEPTACION.md): backlog accionable, prioridades, pruebas exigidas y condiciones globales para aprobar la preparación.
5. [Resultados de CI del 15-12-2026](./RESULTADOS-CI-2026-12-15.md): evidencia de la ejecución #10 y clasificación de los fallos observados.

## Estado

La inspección estática está documentada, pero la preparación contable **no está aprobada**. La ejecución CI #10 fue fallida: el backend obtuvo 851 pruebas correctas de 990 (135 fallidas y 4 omitidas); en frontend fallaron arquitectura, paleta, cinco pruebas unitarias, medición de carga y Playwright. La ejecución sí verificó migraciones en PostgreSQL efímero e inicialización del administrador de pruebas.

Quedan pendientes la estabilización de CI, seguridad y aislamiento, integridad documental/financiera, tesorería, monedas, migraciones entre bases reales/tenants, perfilado autorizado de datos y pruebas de integración idempotente. No se han modificado modelos, lógica de negocio, datos ni migraciones como parte de esta actualización documental.
