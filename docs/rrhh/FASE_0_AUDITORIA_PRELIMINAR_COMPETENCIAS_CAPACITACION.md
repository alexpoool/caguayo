# Fase 0 — Auditoría preliminar de Competencias y Capacitación

> **Estado: BORRADOR.** Este documento registra hallazgos comprobados en la rama `dev` y decisiones de diseño preliminares. No declara cerrada la Fase 0. La arquitectura definitiva, el diagrama físico y el plan ejecutable de migraciones quedan sujetos a la validación del almacenamiento documental, del grafo completo de Alembic y del estado real de la base de datos.

## 1. Alcance y reglas no negociables

La ampliación incorpora dos capacidades conectadas, no un subsistema aislado:

1. **Gestión de Competencias:** catálogo, escalas, perfiles versionados por puesto, valoraciones de empleados con evidencia, matriz, brechas y Planes de Desarrollo Individual (PDI).
2. **Gestión de Capacitación:** cursos, competencias desarrolladas, instructores/proveedores, convocatorias, sesiones, inscripciones, aprobaciones, asistencia, resultados, certificaciones y costos.

Reglas tomadas del informe funcional:

- No duplicar empleados, puestos, departamentos, proveedores ni monedas existentes.
- Una valoración debe conservar origen, fecha, responsable y evidencia.
- No convertir «no evaluado» o «sin evidencia» en nivel cero.
- Comparar únicamente escalas iguales o explícitamente normalizadas.
- Versionar perfiles de puesto y preservar la versión usada por cada análisis.
- No sobrescribir valoraciones históricas.
- Una capacitación aprobada solo podrá proponer o aplicar una nueva valoración cuando la regla esté definida y la evidencia sea suficiente.
- No automatizar decisiones de promoción, contratación o sanción.
- El LMS completo y el ROI financiero probado quedan fuera del alcance inicial.

## 2. Hallazgos comprobados en `dev`

### 2.1 Entidades reutilizables

| Entidad / tabla | Uso actual | Decisión preliminar |
|---|---|---|
| `empleados` — `RrhhEmpleado` | Identidad laboral, puesto, departamento, contrato, supervisor, salario y estado | Reutilizar como entidad central; no crear otra tabla de personas |
| `departamentos` — `RrhhDepartamento` | Estructura departamental y responsable | Reutilizar |
| `puestos` — `RrhhPuesto` | Denominación, departamento y rango salarial | Reutilizar; asociar perfiles de competencias mediante versiones |
| `evaluaciones` — `RrhhEvaluacion` | Evaluación por empleado/evaluador, período y tipo | Reutilizar como fuente de necesidades; no convertirla en una tabla de competencias |
| `objetivos` — `RrhhObjetivo` | Objetivos por empleado, rango temporal y peso | Mantener su semántica actual; no reutilizar como competencias |
| `evaluaciones_objetivos` — `RrhhEvaluacionObjetivo` | Relación N:M entre evaluación y objetivo; peso, resultado 0–5 y textos | Preservar; no sustituye el historial de competencias |
| `tipos_evaluaciones`, `periodo_evaluaciones` | Catálogos usados por evaluaciones | Reutilizar donde corresponda, sin asumir que son escalas de competencias |
| `tipos_contrato` | Tipo de contrato del empleado | Reutilizar |
| `tipos_deducciones`, `tipos_bonificaciones`, `tipos_pago` | Catálogos de nómina | Mantener independientes de los nuevos catálogos formativos |
| `asistencia`, `solicitudes`, `nomina`, `nomina_empleados`, `pago_x_resultado`, `pago_x_resultado_empleado` | Procesos laborales existentes | No duplicar; integrar solo cuando haya un caso funcional concreto |
| `clientes` — `Cliente` | Terceros con `tipo_relacion` CLIENTE/PROVEEDOR/AMBAS | Candidato a reutilización para proveedores formativos, sujeto a validar datos y reglas de terceros |
| `moneda` — `Moneda` | Catálogo monetario común | Reutilizar para costos |
| `log` — `LogEntry` | Registro técnico de usuario, timestamp, tipo, mensaje, endpoint y estado HTTP | No sustituye el historial de negocio de competencias, perfiles o certificaciones |

Los modelos RR.HH. examinados declaran las relaciones principales mediante claves foráneas. No se observó una capa completa de relaciones ORM para todos los vínculos.

### 2.2 Relaciones actuales verificadas

- Departamento → puestos y empleados.
- Puesto → empleados.
- Departamento → empleado responsable.
- Empleado → supervisor (autorreferencia).
- Empleado → evaluaciones, objetivos, asistencia y solicitudes.
- Evaluación ↔ objetivos mediante `evaluaciones_objetivos`, con unicidad por pareja.
- Evaluación → tipo de evaluación y período.
- Nómina ↔ empleados mediante `nomina_empleados`.
- Pago por resultado → período, nómina opcional, empleado y evaluación.

El servicio de evaluaciones describe el proceso actual como editable; no existe un evento formal de cierre/finalización que pueda usarse todavía como disparador confiable para actualizar competencias. La evaluación tiene estado de anulación, pero eso no equivale a un ciclo aprobado/cerrado.

### 2.3 Expediente y documentos

En los modelos `rrhh_empleado.py`, `rrhh_asistencia.py`, `rrhh_solicitud.py`, `rrhh_nomina.py`, `rrhh_pago_resultado.py` y DTO/rutas de empleados inspeccionados no aparece una entidad de expediente documental ni campos de adjuntos para el empleado. Tampoco se localizaron endpoints documentales en el router `rrhh_empleados.py`.

**Pendiente:** inspeccionar el mecanismo común de archivos/adjuntos del ERP antes de decidir si las evidencias y certificados se enlazarán a un servicio existente o requieren una entidad nueva. No asumir que `LogEntry` o un campo de texto resuelven almacenamiento documental.

### 2.4 Evaluaciones y objetivos

- `RrhhEvaluacion` enlaza empleado, evaluador, tipo y período.
- `RrhhObjetivo` pertenece a un empleado y tiene período y peso.
- `RrhhEvaluacionObjetivo` guarda la selección y calificación de cada objetivo.
- La calificación actual es de 0 a 5 y el promedio es ponderado sobre filas puntuadas.
- Los objetivos seleccionados conservan el peso aplicado en esa evaluación.
- No hay estado de evaluación finalizada ni endpoint de cierre en el servicio actual.

La integración deberá consumir las evaluaciones como una posible fuente de valoración/necesidad, con reglas de aprobación explícitas. No debe inferir que cada objetivo es una competencia ni reutilizar su tabla puente.

## 3. Arquitectura objetivo preliminar

### 3.1 Competencias

- Catálogo de competencias y clasificación técnica/conductual.
- Escalas configurables y niveles verificables.
- Perfiles de puesto versionados, con competencia, nivel requerido, obligatoriedad, peso/criticidad y vigencia.
- Valoraciones de empleados con escala, nivel, fuente, fecha, responsable y evidencia.
- Historial inmutable de cambios y evidencias.
- Matriz y análisis de brechas por empleado, puesto y departamento.
- PDI con objetivos, acciones, responsables, fechas, estados y vínculo opcional a una convocatoria/curso.

### 3.2 Capacitación

- Cursos y relación N:M curso–competencia, indicando nivel que puede aportar.
- Instructor interno vinculado a empleado o instructor externo con datos propios/proveedor.
- Convocatorias/ediciones y sesiones.
- Inscripciones con origen, aprobación y decisión trazable.
- Asistencia por sesión, separada de la asistencia laboral existente.
- Resultados, satisfacción y evaluación de aplicación práctica.
- Certificaciones con emisor, número, fecha, vigencia y evidencia.
- Costos desglosados y presupuesto; reutilizar moneda y evaluar integración con Compras/Finanzas sin duplicar contabilidad.

### 3.3 Entidades conceptuales a validar

Los nombres son conceptos, no nombres físicos aprobados:

- Competencia, FamiliaCompetencia.
- EscalaCompetencia, NivelEscalaCompetencia.
- PerfilPuestoVersion, PerfilPuestoCompetencia.
- ValoracionCompetenciaEmpleado, HistorialCompetencia, EvidenciaCompetencia.
- AnalisisBrecha (preferiblemente con snapshot para conservar el resultado histórico).
- PlanDesarrollo, AccionDesarrollo.
- Curso, CursoCompetencia, Instructor.
- Convocatoria, SesionCapacitacion, InscripcionCapacitacion.
- AsistenciaCapacitacion, ResultadoCapacitacion.
- CertificacionEmpleado, CostoCapacitacion, PresupuestoCapacitacion.

### 3.4 Diagrama conceptual de integración

```mermaid
erDiagram
  DEPARTAMENTOS ||--o{ PUESTOS : organiza
  DEPARTAMENTOS ||--o{ EMPLEADOS : agrupa
  PUESTOS ||--o{ EMPLEADOS : asigna
  EMPLEADOS ||--o{ EVALUACIONES : recibe
  EMPLEADOS ||--o{ OBJETIVOS : define
  EVALUACIONES ||--o{ EVALUACIONES_OBJETIVOS : contiene
  OBJETIVOS ||--o{ EVALUACIONES_OBJETIVOS : selecciona

  PUESTOS ||--o{ PERFIL_PUESTO_VERSION : versiona
  PERFIL_PUESTO_VERSION ||--o{ PERFIL_PUESTO_COMPETENCIA : requiere
  COMPETENCIAS ||--o{ PERFIL_PUESTO_COMPETENCIA : clasifica
  EMPLEADOS ||--o{ VALORACION_COMPETENCIA : demuestra
  COMPETENCIAS ||--o{ VALORACION_COMPETENCIA : valora
  VALORACION_COMPETENCIA ||--o{ EVIDENCIA_COMPETENCIA : acredita
  EMPLEADOS ||--o{ ANALISIS_BRECHA : analiza
  ANALISIS_BRECHA ||--o{ PLAN_DESARROLLO : origina
  PLAN_DESARROLLO ||--o{ ACCION_DESARROLLO : contiene

  CURSOS ||--o{ CURSO_COMPETENCIA : desarrolla
  COMPETENCIAS ||--o{ CURSO_COMPETENCIA : objetivo
  CURSOS ||--o{ CONVOCATORIAS : ofrece
  CONVOCATORIAS ||--o{ SESIONES : programa
  CONVOCATORIAS ||--o{ INSCRIPCIONES : recibe
  INSCRIPCIONES ||--o{ ASISTENCIAS_CAPACITACION : registra
  INSCRIPCIONES ||--o| RESULTADOS_CAPACITACION : evalua
  INSCRIPCIONES ||--o{ CERTIFICACIONES : puede_emitir
```

El diagrama combina entidades actuales y conceptuales. No representa todavía restricciones físicas, cardinalidades opcionales definitivas ni nombres finales de columnas.

## 4. Inventario preliminar de endpoints RR.HH.

| Área | Prefijo / endpoints observados | Uso para la integración |
|---|---|---|
| Información | `/rrhh/info` | Metadatos del módulo |
| Empleados | `/rrhh/empleados`, `/buscar`, `/{id}` | Maestro de empleados y búsqueda |
| Departamentos | `/rrhh/departamentos` | Estructura y responsables |
| Puestos | `/rrhh/puestos`, `/{id}/empleados` | Perfil requerido y asignaciones |
| Catálogos | `/rrhh/catalogos/tipos-contrato`, `tipos-deducciones`, `tipos-bonificaciones`, `tipos-pago`, `tipos-evaluacion`, `periodos-evaluacion`, `calificaciones` | Consultas existentes para formularios |
| Asistencia laboral | `/rrhh/asistencia` | Contexto laboral, no asistencia formativa |
| Deducciones/bonificaciones | `/rrhh/deducciones`, `/rrhh/bonificaciones`, `/rrhh/movimientos` | Nómina; no reutilizar como costos de cursos |
| Nómina | `/rrhh/nomina` y subrutas de costo, pagos, candidatos, empleados y recibo | Integración futura, sin duplicar nómina |
| Solicitudes | `/rrhh/solicitudes` y acciones aprobar/rechazar/cancelar | Patrón de aprobación existente |
| Evaluaciones | `/rrhh/evaluaciones`, reporte y subrutas de objetivos | Fuente potencial de necesidades/valoraciones |
| Objetivos | `/rrhh/objetivos` | PDI es distinto de objetivos actuales de desempeño |
| Pago por resultado | `/rrhh/pagos-resultado` y documento | No modificar para implementar capacitación |
| Auditoría | `/rrhh/auditoria`, tipos y niveles | Consulta del log técnico actual |

La lista exacta de métodos, DTO por operación y permisos endpoint a endpoint requiere una pasada final de verificación contra cada router y sus casos de uso antes de aprobar el inventario definitivo.

## 5. Permisos y autorización

El catálogo oficial está definido en `backend/src/core/funcionalidades.py` y replicado en `frontend/src/config/rutas.ts`. El backend expone sincronización controlada del catálogo en `/administracion/funcionalidades/catalogo` y `/administracion/funcionalidades/asegurar`.

Los routers RR.HH. examinados usan autenticación `verify_auth`; el control de acceso funcional se aplica principalmente en la protección de rutas frontend. Las nuevas operaciones de administración de catálogos se están protegiendo además en backend con `require_funcionalidad("rrhh_catalogos")`.

Para las funcionalidades nuevas se deberá definir una matriz independiente de consulta, administración, aprobación, impartición y auditoría, respetando el alcance organizativo y la confidencialidad de evaluaciones. Los códigos finales de permiso no se fijan en este borrador.

## 6. Alembic y base de datos

- No se crea ninguna migración para mover la navegación de catálogos.
- En `backend/alembic/env.py`, una base vacía se crea desde metadata y se marca con todas las revisiones devueltas por `ScriptDirectory.get_heads()`. Por tanto, ese mecanismo no demuestra que exista una única cadena.
- En `dev` se localizó `backend/alembic/versions/add_codigo_tarea_etapa_20261207.py`, con `down_revision = "68c2fe94bc8f"`.
- En una ejecución local anterior se habían reportado dos heads: `add_codigo_tarea_etapa_20261207` y `bc6ea6c190fd`. Ese dato debe reconfirmarse en el checkout actual y contra la base objetivo.

**No se aprueba todavía un plan de migración ejecutable.** Antes se necesita obtener, desde el mismo checkout y entorno de la base:

```bash
cd backend
uv run alembic heads
uv run alembic current
uv run alembic history --verbose
```

La validación debe hacerse primero con una base desechable y una copia compatible de una base existente. No ejecutar pruebas ni limpieza contra producción. Si se confirma más de un head, se deberá revisar el grafo completo y crear una revisión de merge adecuada antes de añadir migraciones de Competencias/Capacitación.

## 7. Plan de pruebas

### Backend
- CRUD y restricciones de competencias, escalas y niveles.
- Rechazar comparaciones entre escalas incompatibles.
- Diferenciar no evaluado, sin evidencia y nivel cero.
- Versionar perfiles sin alterar comparaciones históricas.
- Conservar origen, usuario, fecha y evidencia de cada valoración.
- Calcular brechas por empleado/puesto/departamento y conservar snapshots.
- Validar estados y aprobaciones del PDI.
- Curso–competencia, cupos, sesiones, inscripciones y aprobaciones.
- Asistencia por sesión, resultados, certificaciones y vencimientos.
- Validar autorización por rol y ámbito organizativo.
- Migraciones en base vacía y base existente, con una sola cadena de heads.

### Frontend
- Acceso visible a catálogos desde Administración y ausencia en navegación RR.HH.
- Redirecciones de rutas antiguas conservando la pestaña solicitada.
- Formularios actuales de RR.HH. siguen cargando tipos de contrato, departamentos, puestos, períodos y tipos de evaluación.
- Visibilidad de acciones según permisos.
- Matriz, brechas, PDI, convocatorias, sesiones y expedientes responsivos.
- Pruebas E2E del flujo completo desde brecha hasta resultado/certificación.

### Comandos disponibles
- Backend: `uv sync --group dev` y `uv run pytest`.
- Frontend: `pnpm typecheck`, `pnpm lint`, `pnpm test`, `pnpm build`.

**Advertencia de seguridad:** `backend/tests/conftest.py` usa `DATABASE_URL` y contiene limpieza SQL destructiva de datos de prueba RR.HH. Nunca ejecutar pytest con la conexión de producción; utilizar una base desechable y credenciales aisladas.

## 8. Pendientes que impiden cerrar la Fase 0

1. Inspeccionar el servicio común de archivos/adjuntos y confirmar cómo almacenar evidencias y certificados.
2. Completar el inventario de DTO, servicios, métodos HTTP y permisos por endpoint.
3. Reconstruir el grafo completo de revisiones Alembic en el checkout actual y verificar heads/current en una base desechable.
4. Confirmar el alcance organizativo real de empleados, departamentos y puestos.
5. Acordar precedencia de fuentes de competencia y qué resultados pueden actualizar un perfil.
6. Acordar aprobaciones, estados, privacidad y responsables de gobernanza.
7. Ejecutar pruebas backend/frontend en entorno aislado.

**Criterio de cierre:** solo después de resolver estos puntos se publicará la arquitectura definitiva, el ER físico, la matriz final de reutilización, el inventario completo de API/permisos y el plan Alembic de una sola cadena.


## 9. Verificación adicional del repositorio — 9 de diciembre de 2026

Esta revisión se realizó sobre la rama remota `dev`, cuyo árbol inspeccionado corresponde al SHA `cc3582bb5c7d91463e79f5943a63c8286421c540`. Es una inspección estática del repositorio; no equivale a ejecutar el backend ni consultar una base de datos viva.

### 9.1 Confirmaciones adicionales

- `RrhhEmpleado` mantiene las relaciones directas con `puestos`, `departamentos`, `tipos_contrato` y la autorreferencia de supervisor.
- `Usuario` y `RrhhEmpleado` no tienen FK directa entre sí en los modelos inspeccionados. El servicio de empleados documenta la vinculación por coincidencia de `usuarios.ci` con `empleados.carnet_identidad`. La nueva funcionalidad debe usar `empleado_id` como relación laboral y no crear una segunda identidad de usuario.
- Las rutas de empleados y evaluaciones aplican `verify_auth`; las rutas de catálogos y los CRUD de departamentos/puestos aplican además `require_funcionalidad("rrhh_catalogos")` en operaciones de escritura.
- El catálogo oficial de permisos está en `backend/src/core/funcionalidades.py` y se replica en `frontend/src/config/rutas.ts`. El grupo RR.HH. actual contiene permisos de empleados, departamentos, puestos, asistencia, solicitudes, nómina, evaluaciones, reportes y auditoría. No existen todavía permisos específicos para competencias, PDI, cursos, convocatorias, certificaciones o aprobaciones formativas.
- La autorización funcional por grupo no demuestra por sí sola un filtro de filas por ámbito organizativo. Antes de exponer datos de equipo o área a jefaturas debe definirse y probarse ese alcance en los servicios.
- La inspección del árbol del repositorio no localizó un módulo backend inequívoco de almacenamiento documental común ni rutas de adjuntos de RR.HH. Esto queda como pendiente de inspección de implementación y configuración, no como afirmación de inexistencia absoluta.
- La tabla `log` contiene usuario, timestamp, endpoint, método, estado HTTP y detalles acotados. No tiene estructura suficiente para representar por sí sola la historia de una valoración, versión de perfil, evidencia, aprobación o certificación.

### 9.2 Evaluación de desempeño: límite de integración

El servicio y las rutas actuales describen evaluaciones editables y no exponen un evento formal de cierre. La entidad tiene estado de anulación para proteger registros usados en pagos, pero anular no equivale a validar o cerrar una evaluación. La integración de competencias deberá esperar una decisión funcional explícita sobre el cierre, sus responsables y si las valoraciones resultantes se consideran evidencia válida.

### 9.3 Alembic: evidencia disponible y límite de verificación

En el árbol de `dev` se encontró:

- `add_codigo_tarea_etapa_20261207`, cuya revisión padre es `68c2fe94bc8f`.
- `bc6ea6c190fd`, que combina `68c2fe94bc8f` con `add_tipo_cuenta_catalog`.
- `3bbc39942fa3`, que combina `add_codigo_tarea_etapa_20261207` con `bc6ea6c190fd`.

Por tanto, el merge `3bbc39942fa3` resuelve las dos ramas que se habían reportado anteriormente como heads separados. Sin ejecutar Alembic en el checkout completo no se certifica aquí que sea el único head de todo el grafo. Tampoco se conoce el valor de `alembic_version` de la base de datos que se vaya a actualizar.

La verificación de cierre sigue requiriendo, desde el checkout actualizado de `dev` y una base de pruebas aislada:

```bash
cd backend
uv run alembic heads
uv run alembic current
uv run alembic history --verbose
```

Se debe comprobar un único head y que la base de pruebas pueda actualizarse hasta él sin operaciones destructivas ni pérdida de datos.

### 9.4 Navegación de catálogos

En la rama `dev` inspeccionada, `frontend/src/App.tsx` todavía muestra una única entrada genérica «Catálogos» dentro de Administración → RR.HH. La PR #137 (`fix/rrhh-catalogos-sidebar-admin`) está abierta contra `dev`, pero no está fusionada en la revisión inspeccionada. Esa PR cubre exclusivamente navegación de los nueve catálogos existentes; no implementa Competencias ni Capacitación.

### 9.5 Decisiones que siguen bloqueando el cierre

1. Confirmar el mecanismo documental común y la política de acceso/retención de evidencias.
2. Definir permisos por operación y alcance organizativo, con validación en backend.
3. Definir el evento formal de cierre de evaluación y las fuentes autorizadas de evidencia.
4. Ejecutar los comandos Alembic indicados en el entorno local de pruebas y verificar la versión de la base de datos objetivo.
5. Completar el inventario endpoint/DTO/servicio de las áreas que se integrarán y validar el ER físico contra las relaciones reales.
