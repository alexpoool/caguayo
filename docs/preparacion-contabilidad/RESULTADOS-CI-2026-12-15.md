# Resultados de CI para la preparación contable

## Alcance

Este documento complementa la auditoría estática. Registra una ejecución real de GitHub Actions en una base efímera; no equivale a una auditoría de producción ni demuestra el estado de bases centrales o tenants reales.

## Ejecución revisada

- Workflow: `CI - Preparación del módulo de contabilidad`.
- Rama: `feat/modulo-contabilidad`.
- Run: [#10](https://github.com/alexpoool/caguayo/actions/runs/49597561798).
- Commit: `c021c7621e23019c9196340d289f5fcf242c8f9c`.
- Resultado general: **failure**.

### Backend

| Resultado | Cantidad |
|---|---:|
| Total | 990 |
| Passed | 851 |
| Failed | 135 |
| Skipped | 4 |

Pasaron las etapas de migraciones Alembic en PostgreSQL efímero, inicialización mediante el script oficial de oficina/administrador, comprobación de relaciones del administrador y compilación Python.

Familias de errores observadas en los logs:
- `KeyError: 'Formal'` en pruebas de evaluación de RRHH: revisar seed, catálogo y fixture.
- Importación/repositorio de solicitudes de servicio: comprobar módulo y contrato real.
- Prueba de venta con stock insuficiente: preparar inventario en el escenario sin debilitar la regla de stock.
- Inserciones de facturas, convenios, empleados y otras entidades que incumplen campos/constraints: corregir factories y fixtures conforme al modelo.

Estas son categorías de investigación, no una afirmación de que todas las 135 fallas tengan una única causa.

### Frontend

| Comprobación | Resultado |
|---|---|
| TypeScript | Passed |
| ESLint | Passed |
| Arquitectura | Failed |
| Controles UI | Passed |
| Paleta | Failed |
| Unit tests | Failed (5) |
| Build | Passed |
| Bundle size | Passed |
| Medición de carga | Failed |
| Playwright | Failed |

Hallazgos:
- Arquitectura: dependencia desde application hacia infraestructura en el flujo de competencias.
- Paleta: colores fuera de los tokens establecidos en HomeDashboardPreview, HomePage y ProyectosPage.
- Unit tests: fallos en delegación de operaciones de ventas, CreateButton, PageHeader y useInfiniteList.
- Medición de carga: investigar script, condiciones del entorno y baseline antes de cambiar umbrales.
- Playwright: el comando Bash de detección de configuración contiene escapes incorrectos de paréntesis. El package declara `e2e: playwright test`, por lo que hay que ejecutar E2E y no omitirlo.

## Conclusión

La ejecución valida que el workflow ya puede preparar PostgreSQL efímero, aplicar migraciones e inicializar el administrador de pruebas. También identifica trabajo pendiente en backend y frontend. No permite declarar el ERP preparado para contabilidad.

La matriz [MATRIZ-TRABAJO-Y-CRITERIOS-ACEPTACION.md](./MATRIZ-TRABAJO-Y-CRITERIOS-ACEPTACION.md) convierte estos hallazgos y los riesgos funcionales de la auditoría en tareas con pruebas y criterios de aceptación.

## Próximas evidencias requeridas

- Nueva ejecución completa después de corregir las causas, no solo el workflow.
- Reportes de pruebas backend por caso fallido.
- Ejecución efectiva de Playwright.
- Pruebas API de autenticación, autorización y aislamiento tenant.
- Comparación de esquemas en bases representativas y perfilado autorizado de datos.
