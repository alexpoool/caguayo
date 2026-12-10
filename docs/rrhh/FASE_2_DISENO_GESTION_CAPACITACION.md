# RRHH — Fase 2: diseño de Gestión de Capacitación

> **Estado: propuesta técnica para revisión.** Este documento define el alcance y el modelo conceptual de la Fase 2. No crea tablas ni migraciones. El diseño físico definitivo depende de cerrar los pendientes de Fase 0, comprobar el grafo Alembic y validar permisos/alcance organizativo.

## 1. Objetivo

Gestionar el ciclo de capacitación desde la detección de una necesidad hasta el resultado y su evidencia, conectándolo con las competencias y brechas de la Fase 1.

Flujo principal:

1. Identificar una necesidad desde una brecha, evaluación autorizada, requisito del puesto o solicitud justificada.
2. Seleccionar un curso que desarrolle las competencias requeridas.
3. Crear una convocatoria y programar sus sesiones.
4. Proponer participantes y tramitar aprobaciones.
5. Registrar asistencia por sesión.
6. Evaluar aprendizaje y resultado.
7. Emitir/registrar certificación cuando corresponda.
8. Consultar el historial del empleado y actualizar su PDI.
9. Si existe evidencia suficiente, iniciar una valoración de competencia independiente; nunca cambiarla automáticamente por aprobar un curso.

## 2. Alcance incluido

### 2.1 Catálogo de cursos

- Código único, nombre, descripción, objetivos y estado.
- Modalidad permitida: PRESENCIAL, DISTANCIA o MIXTA.
- Duración estimada y unidad (horas).
- Requisitos previos y vigencia del curso.
- Competencias relacionadas y nivel objetivo por escala.
- Materiales/recursos referenciales.
- Desactivación lógica; no borrar cursos usados en convocatorias.

El curso es una definición reutilizable. Una convocatoria es una ejecución concreta del curso, con fechas, instructor, cupos, participantes y estado propios.

### 2.2 Instructores y proveedores

- Instructor interno: referencia obligatoria a `empleados.id`; no copiar nombre, departamento ni datos laborales.
- Instructor externo: identidad y contacto propios, con vínculo opcional a `clientes.id_cliente` cuando pertenezca a un proveedor registrado.
- Proveedor: reutilizar `clientes` cuando `tipo_relacion` sea PROVEEDOR o AMBAS y el registro esté activo. No crear una segunda tabla de proveedores.
- Una convocatoria puede tener uno o varios instructores.
- El vínculo a un proveedor no convierte automáticamente a todos sus contactos en instructores.

### 2.3 Convocatorias y sesiones

- Convocatoria vinculada a un curso, con código, estado, fechas, cupo, modalidad, lugar/enlace, costo previsto y responsable.
- Sesiones con fecha/hora de inicio y fin, local o enlace, instructor/es y recursos.
- Validar que las fechas sean coherentes con la convocatoria.
- Estados propuestos: BORRADOR, PENDIENTE_APROBACION, APROBADA, ABIERTA, EN_CURSO, FINALIZADA, CANCELADA.
- No editar datos críticos de una convocatoria finalizada; las correcciones deben quedar auditadas.

### 2.4 Inscripción y aprobación

- Inscripción vinculada a `empleados.id` y convocatoria.
- Origen: BRECHA, PDI, SOLICITUD, PLAN_ANUAL o ASIGNACION.
- Justificación, solicitante, aprobador, fechas y estado.
- Estados propuestos: PROPUESTA, PENDIENTE_APROBACION, APROBADA, RECHAZADA, CONFIRMADA, RETIRADA, COMPLETADA.
- Restricción única por convocatoria y empleado, con reactivación trazable en lugar de duplicar inscripciones.
- Validar cupos y evitar sobreinscripción concurrente.

### 2.5 Asistencia y resultados

- Asistencia por sesión e inscripción, no reutilizar `rrhh_asistencia`, que representa asistencia laboral.
- Estados de asistencia: PRESENTE, AUSENTE, JUSTIFICADO, TARDANZA.
- Resultado separado de asistencia: PENDIENTE, APROBADO, DESAPROBADO, NO_EVALUADO.
- Evaluación del aprendizaje con método, puntuación/escala y observaciones; no imponer una escala universal sin definición aprobada.
- Evaluación de aplicación práctica/transferencia puede registrarse después de la capacitación, con fecha y responsable.
- La finalización debe comprobar sesiones y reglas de aprobación configuradas para el curso.

### 2.6 Certificaciones y evidencias

- Certificación vinculada al empleado y a la inscripción/resultado.
- Emisor, número/código, fecha de emisión, vencimiento, estado y observaciones.
- Evidencia documental vinculada al servicio seguro de archivos cuando sea identificado y aprobado.
- Mientras el almacenamiento documental no esté verificado, solo se permite registrar metadatos; no se debe simular una carga con rutas locales ni URLs arbitrarias.

### 2.7 PDI e integración con competencias

- Un Plan de Desarrollo Individual (PDI) se vincula a empleado y, cuando corresponda, a una versión concreta del perfil del puesto.
- Acciones del PDI pueden apuntar a un curso o convocatoria, además de acciones no formativas.
- Una brecha puede originar una propuesta de acción; no debe inscribir automáticamente al empleado ni aprobar gastos.
- La aprobación del curso no eleva por sí sola el nivel de competencia.
- Una valoración posterior requiere responsable, fecha, fuente, evidencia verificable y el flujo de valoración de Fase 1, conservando su historial.
- Los análisis históricos deben conservar la versión de perfil usada y no recalcularse silenciosamente al cambiar el perfil vigente.

## 3. Modelo de datos conceptual propuesto

Los nombres siguientes son nombres físicos candidatos, sujetos a la revisión de convenciones y migraciones del repositorio.

| Tabla candidata | Responsabilidad | Relaciones principales |
|---|---|---|
| `rrhh_cursos` | Catálogo de cursos | — |
| `rrhh_cursos_competencias` | Competencias y nivel objetivo que desarrolla el curso | Curso → competencia, escala y nivel de Fase 1 |
| `rrhh_instructores` | Identidad de instructores externos y referencia de internos | Opcional empleado; opcional proveedor en `clientes` |
| `rrhh_convocatorias` | Edición/ejecución de un curso | Curso; responsable |
| `rrhh_convocatorias_instructores` | Instructores asignados a la convocatoria/sesión | Convocatoria/sesión → instructor |
| `rrhh_sesiones_capacitacion` | Calendario y recursos de cada sesión | Convocatoria |
| `rrhh_inscripciones_capacitacion` | Participación, origen y aprobación | Convocatoria → empleado |
| `rrhh_asistencias_capacitacion` | Asistencia por sesión | Inscripción → sesión |
| `rrhh_resultados_capacitacion` | Evaluación y resultado final | Inscripción |
| `rrhh_certificaciones_empleado` | Certificados emitidos/registrados | Empleado; inscripción/resultado |
| `rrhh_planes_desarrollo` | PDI del empleado | Empleado; versión de perfil opcional |
| `rrhh_acciones_desarrollo` | Acciones de desarrollo del PDI | PDI; curso/convocatoria opcional |
| `rrhh_costos_capacitacion` | Costos presupuestados y reales por convocatoria | Convocatoria; `moneda` |

### Reglas relacionales

- Todas las tablas nuevas usan prefijo `rrhh_`.
- FK a empleados usa `empleados.id`; a puestos `puestos.id_puesto`; a proveedores `clientes.id_cliente); a monedas la PK real de `moneda`, por confirmar al preparar la migración.
- Curso–competencia debe guardar la escala y el nivel objetivo, verificando que el nivel pertenezca a esa escala, igual que en Fase 1.
- Las relaciones históricas no deben depender de datos descriptivos que puedan cambiar en empleados, proveedores o cursos. Guardar snapshots solo cuando sea necesario para documentos/certificados emitidos y reportes históricos.
- Costos y puntuaciones monetarias usan DECIMAL con dos posiciones; no usar FLOAT.
- Borrado lógico para catálogos referenciados; no cascadas destructivas sobre inscripciones, asistencias, resultados o certificados.

## 4. Diagrama conceptual

```mermaid
erDiagram
  EMPLEADOS ||--o{ INSCRIPCIONES_CAPACITACION : participa
  CLIENTES o|--o{ INSTRUCTORES : proveedor
  EMPLEADOS o|--o{ INSTRUCTORES : instructor_interno
  CURSOS ||--o{ CURSOS_COMPETENCIAS : desarrolla
  COMPETENCIAS ||--o{ CURSOS_COMPETENCIAS : objetivo
  CURSOS ||--o{ CONVOCATORIAS : se_imparte
  CONVOCATORIAS ||--o{ SESIONES_CAPACITACION : programa
  CONVOCATORIAS ||--o{ INSCRIPCIONES_CAPACITACION : recibe
  SESIONES_CAPACITACION ||--o{ ASISTENCIAS_CAPACITACION : registra
  INSCRIPCIONES_CAPACITACION ||--o{ ASISTENCIAS_CAPACITACION : tiene
  INSCRIPCIONES_CAPACITACION ||--o| RESULTADOS_CAPACITACION : obtiene
  INSCRIPCIONES_CAPACITACION ||--o{ CERTIFICACIONES_EMPLEADO : acredita
  EMPLEADOS ||--o{ PLANES_DESARROLLO : tiene
  PLANES_DESARROLLO ||--o{ ACCIONES_DESARROLLO : contiene
  CONVOCATORIAS o|--o{ ACCIONES_DESARROLLO : satisface
```

El diagrama es conceptual. La implementación debe resolver cardinalidades exactas, unicidad, borrado, estados y restricciones en el modelo físico.

## 5. Permisos propuestos

No reutilizar `rrhh_competencias` como permiso general para capacitación. Propuesta de códigos estables:

- `rrhh_cursos`: consultar catálogo.
- `rrhh_cursos_admin`: crear/editar/desactivar cursos y relaciones con competencias.
- `rrhh_capacitacion`: consultar convocatorias, sesiones e historial.
- `rrhh_capacitacion_admin`: crear y administrar convocatorias, sesiones, instructores y recursos.
- `rrhh_capacitacion_aprobar`: aprobar/rechazar solicitudes e inscripciones.
- `rrhh_capacitacion_impartir`: registrar asistencia y resultados como instructor autorizado.
- `rrhh_pdi`: consultar PDI.
- `rrhh_pdi_admin`: crear/administrar PDI y acciones.
- `rrhh_certificaciones`: consultar certificados.
- `rrhh_certificaciones_admin`: registrar/validar certificados y evidencias.

Los permisos deben incorporarse tanto en `backend/src/core/funcionalidades.py` como en `frontend/src/config/rutas.ts`, y validarse en backend con `require_funcionalidad`. Además, definir ámbito de datos (propio, departamento o global) por operación; el permiso de módulo por sí solo no autoriza a consultar expedientes de toda la empresa.

## 6. API propuesta

Prefijo: `/rrhh/capacitacion`.

- `GET/POST /cursos`; `GET/PUT /cursos/{id}`; `POST /cursos/{id}/desactivar`.
- `GET/POST /cursos/{id}/competencias`; `DELETE /cursos/{id}/competencias/{relacion_id}`.
- `GET/POST /instructores`; `GET/PUT /instructores/{id}`.
- `GET/POST /convocatorias`; `GET/PUT /convocatorias/{id}`; acciones de aprobar, abrir, finalizar y cancelar.
- `GET/POST /convocatorias/{id}/sesiones`; actualización y cancelación de sesión.
- `GET/POST /convocatorias/{id}/inscripciones`; aprobar/rechazar/retirar.
- `PUT /inscripciones/{id}/asistencia` y consulta de asistencia por sesión.
- `PUT /inscripciones/{id}/resultado`.
- `GET/POST /empleados/{empleado_id}/pdi`; gestión de acciones.
- `GET /empleados/{empleado_id}/historial-capacitacion`.
- `GET/POST /inscripciones/{id}/certificaciones`; validar y consultar vigencia.

Son rutas objetivo, no contratos API existentes. DTO, paginación, filtros, códigos de respuesta e idempotencia se definirán durante implementación.

## 7. Interfaz funcional propuesta

Menú RR.HH.:

- Capacitación
  - Panel / indicadores
  - Cursos
  - Instructores
  - Convocatorias
  - Calendario y sesiones
  - Inscripciones y aprobaciones
  - Asistencia y resultados
  - Certificaciones
  - Planes de desarrollo (PDI)
  - Reportes e historial

La interfaz debe seguir los patrones existentes de RR.HH., con búsqueda, filtros, estados visibles, permisos por acción, diseño adaptable y tema claro/oscuro. El empleado debe poder consultar su propio historial sin recibir permisos de administración.

## 8. Entregas de implementación

1. **Fase 2.0 — Cierre de diseño:** cerrar pendientes de Fase 0; confirmar almacenamiento documental, permisos/ámbitos, proveedor, estados y Alembic.
2. **Fase 2.1 — Catálogo:** cursos, relación curso–competencia, instructores y proveedores reutilizados.
3. **Fase 2.2 — Operación:** convocatorias, sesiones, inscripciones, aprobación y cupos.
4. **Fase 2.3 — Ejecución:** asistencia, resultados y finalización.
5. **Fase 2.4 — Expediente:** certificaciones, evidencias y costos.
6. **Fase 2.5 — Integración:** PDI, recomendaciones desde brechas e historial consolidado.

Cada entrega incluye modelos, DTO, servicios, rutas, permisos backend/frontend, UI, pruebas, documentación espejo y migración revisada. No se deben agrupar todas las tablas en una única entrega grande.

## 9. Pendientes que bloquean el modelo físico

- Inspeccionar la configuración/servicio real de almacenamiento documental y su control de acceso.
- Confirmar la PK y el esquema real de `moneda`, y la política de costos con Compras/Finanzas.
- Confirmar el catálogo de proveedores y la calidad de los datos de contacto externos.
- Definir quién solicita, aprueba, imparte, valida resultados y consulta expedientes.
- Definir alcance organizativo de jefes y responsables RR.HH.
- Definir política de cupos, ausencias, reprogramaciones, aprobación y evaluación de cursos.
- Definir la escala/método de evaluación de aprendizaje y los requisitos para emitir certificados.
- Verificar `alembic heads`, `alembic current` y `alembic history --verbose` en checkout actualizado y base desechable.
- Ejecutar pruebas en entorno aislado; nunca ejecutar la limpieza de `backend/tests/conftest.py` contra producción.

## 10. Criterio de aceptación del diseño

La Fase 2 puede pasar a implementación cuando estén aprobados: alcance funcional, modelo físico, matriz de permisos y ámbitos, política documental, reglas de estados/aprobación, integración con competencias y estrategia Alembic. Este documento es una propuesta inicial y no declara resueltos los pendientes de Fase 0.
