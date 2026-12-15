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


## Segunda ejecución revisada: #11

- Run: [Actions #11](https://github.com/alexpoool/caguayo/actions/runs/49601128985).
- Commit probado: `a0976295e6fa18c0911eb038c2f57b61029ace0f`.
- Resultado general: **failure**.
- La corrección del comando `find` permitió detectar `frontend/playwright.config.ts` y ejecutar `pnpm e2e`. La prueba ya no se omite por error de shell.

### Backend: 135 fallos confirmados

| Grupo de evidencia | Hallazgo en logs | Interpretación y siguiente comprobación |
|---|---|---|
| Catálogo de evaluación RRHH | `KeyError: 'Formal'` en `test_rrhh_fase8.py` y `test_rrhh_pago_resultado.py` | El catálogo/fixture no ofrece la clave que esperan los tests. Contrastar seed vigente, contrato API y datos de prueba antes de cambiar el catálogo. |
| Solicitudes RRHH (fase 7) | Numerosas respuestas `Solo puedes crear solicitudes para ti` | El fixture de autenticación/empleado no representa el rol esperado o la regla de autorización cambió. Verificar identidad y vínculo empleado de cada escenario; no relajar autorización. |
| Campos obligatorios | `empleados.estado`, `tipos_pago.activo`, `convenio.estado` y `proyectos_servicio.estado_por_revisar` reciben NULL | Las factories/inserciones de tests no cumplen el esquema actual. Completar datos válidos en fixtures conforme al modelo y reglas del dominio. |
| Claves foráneas | `contrato.id_estado=34` no existe en `estado_contrato` | Los tests usan un ID arbitrario o seed incompleto. Obtener el estado válido del catálogo/fixture. |
| Repositorio de solicitudes de servicio | No se puede importar `solicitud_servicio_repo` desde `servicio_repo.py` | Resolver el contrato real entre router/servicio/repositorio; no crear alias ficticios sin revisar consumidores. |
| Reporte de movimientos | Test espera `total_entradas`, pero la respuesta contiene otras claves agregadas | Aclarar contrato esperado y compatibilidad de API; determinar si falla implementación o test obsoleto. |
| Búsqueda de productos de anexo | Falta argumento `id_dependencia` y en SQLite falta tabla `movimiento` | Alinear firma y setup de base de pruebas con el contrato multi-dependencia. |
| Venta en efectivo | Caso de creación/edición rechaza por stock disponible 0 | Preparar stock válido en fixture para el caso positivo y conservar prueba negativa de stock insuficiente. |
| Validaciones RRHH | Horarios invertidos, marcaciones y correcciones devuelven códigos distintos a los esperados | Revisar validaciones de dominio y fixtures temporales; confirmar si son regresiones reales. |
| Registro de grupos | Test espera endpoint por base de datos y recibe 404 | Revisar ruta/contrato vigente y alcance real del endpoint. |

Las categorías anteriores explican patrones observados; no se atribuyen todas las 135 fallas a una sola causa. La salida completa de pytest contabilizó **851 passed, 135 failed y 4 skipped**.

### Frontend

| Comprobación | Resultado y evidencia |
|---|---|
| TypeScript / ESLint | Passed |
| Arquitectura | Failed: `rrhh/application/competencias-api.ts` importa directamente `../infrastructure/competencias-api`. |
| Controles UI | Passed |
| Paleta | Failed: hex en `HomeDashboardPreview.tsx` y `HomePage.tsx`; teal/cyan en `ProyectosPage.tsx`. |
| Unit tests | 5 fallos: delegación de actualización de proyecto de servicio en ventas; expectativas de accesibilidad/nombre en `CreateButton` y `PageHeader`; reinicio/paginación de `useInfiniteList`. Revisar el detalle de cada test antes de decidir si cambia implementación o expectativa. |
| Build / bundle | Passed |
| Medición de carga | Failed: baseline excedido por compra (47,29 vs 46,1 kB), dashboard (5,75 vs 5,48), DJ08 (17,52 vs 16,26), inventario (30,33 vs 29,42), proyectos (30,34 vs 25,76), reportes (24,77 vs 21,63), RRHH (25,60 vs 23,54), terceros (30,36 vs 27,02) y ventas (52,92 vs 49,75). La carga inicial medida fue 161,84 kB gzip. No se debe elevar el baseline sin justificar la regresión. |
| Playwright | Ejecutado: **6 passed, 12 failed**. Fallan casos de dashboard/responsive, navegación a DJ08, sidebar y persistencia del token en login. Los logs muestran además errores `ECONNREFUSED` del proxy Vite hacia `/api/v1/conexiones`; hay que determinar si E2E necesita backend de prueba o mocks de red completos. |

### Conclusión de la segunda ejecución

La infraestructura CI funciona mejor: PostgreSQL, migraciones, inicialización, TypeScript, ESLint, controles UI, build y bundle pasan; Playwright ahora corre efectivamente. Sin embargo, ambos jobs siguen fallando por problemas reales de fixtures/contratos, arquitectura, diseño, rendimiento y comportamiento E2E. No se aprueba la entrada al desarrollo contable.

### Próximo orden de corrección

1. Backend: aislar primero los fallos repetidos de RRHH (catálogo `Formal`, identidad/vínculo de empleado y factories con campos obligatorios); luego contratos de repositorio/API, stock y fixtures de reportes.
2. E2E: definir entorno reproducible para API (servicio backend o mocks explícitos), corregir navegación/sesión/sidebar y conservar cobertura móvil y Chromium.
3. Frontend: invertir dependencia de competencias, corregir paleta y los cinco tests unitarios.
4. Rendimiento: analizar importaciones/chunks de los módulos que exceden baseline y reducir carga; mantener el umbral vigente hasta justificar cambios.
5. Ejecutar nuevamente el workflow completo y registrar resultados por commit.
