# Preparación del ERP para contabilidad

Esta carpeta contiene el diagnóstico, la auditoría funcional/técnica y el plan de adaptaciones que deben realizarse antes de implementar el módulo de contabilidad.

## Documentos

1. [Diagnóstico integral](./DIAGNOSTICO-INTEGRAL.md): inventario de capacidades existentes, carencias y riesgos iniciales.
2. [Auditoría funcional y técnica](./AUDITORIA-FUNCIONAL-TECNICA.md): revisión estática de modelos, API, servicios, autenticación/permisos, Alembic, pruebas y riesgos priorizados.
3. [Plan de trabajo previo a contabilidad](./PLAN-TRABAJO-PREVIO-CONTABILIDAD.md): fases, tareas, entregables y condiciones de entrada al módulo contable.
4. [Matriz de trabajo y criterios de aceptación](./MATRIZ-TRABAJO-Y-CRITERIOS-ACEPTACION.md): backlog accionable, prioridades, pruebas exigidas y condiciones globales para aprobar la preparación.
5. [Resultados de CI del 15-12-2026](./RESULTADOS-CI-2026-12-15.md): evidencia de las ejecuciones #10 y #11, con clasificación de fallos y próximos pasos.

## Estado

La inspección estática y dos ejecuciones de CI están documentadas, pero la preparación contable **no está aprobada**. La ejecución #11 (commit `a0976295`) también fue fallida: backend 851 passed, 135 failed y 4 skipped; frontend pasó TypeScript, ESLint, controles UI, build y bundle, pero falló arquitectura, paleta, cinco pruebas unitarias, medición de carga y Playwright (6 passed, 12 failed). La corrección del workflow permitió ejecutar Playwright realmente. PostgreSQL efímero, migraciones e inicialización del administrador pasaron.

Quedan pendientes las correcciones de fixtures y contratos backend (especialmente RRHH), el entorno reproducible de API para E2E, arquitectura y paleta frontend, cinco tests unitarios, regresiones de carga, seguridad y aislamiento, integridad documental/financiera, tesorería, monedas, migraciones entre bases reales/tenants, perfilado autorizado de datos y pruebas de integración idempotente. No se han modificado modelos, lógica de negocio, datos ni migraciones como parte de esta actualización documental.
