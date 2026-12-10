# RRHH — Gestión de Competencias: cierre de Fase 1

## Alcance funcional entregado

1. Catálogo de competencias técnicas y conductuales.
2. Escalas numéricas, cualitativas y binarias, con niveles ordenados.
3. Versiones de perfil de puesto con requisitos, peso, obligatoriedad y criticidad.
4. Valoraciones individuales por empleado, con estado explícito y nivel compatible con la escala.
5. Evidencias documentales como metadatos vinculados a una valoración.
6. Historial de cambios de valoraciones.
7. Consulta de brechas del empleado frente a la versión vigente del perfil asociado a su puesto.
8. Interfaz para administrar perfiles, valorar empleados, revisar evidencias e identificar brechas.

## Reglas de integridad

- No se crean copias de empleados, puestos ni departamentos: se usan los registros RRHH existentes.
- Los niveles deben pertenecer a la escala asociada a la valoración o al requisito.
- Solo una valoración `VIGENTE` admite nivel. `NO_EVALUADO`, `SIN_EVIDENCIA` y `PENDIENTE_VALIDACION` permanecen como estados distintos y nunca equivalen a cero.
- Cada edición de una valoración agrega un evento al historial; no sustituye los eventos previos.
- Una versión de perfil publicada no se edita. Los cambios se realizan creando una versión nueva.
- La publicación requiere requisitos y fecha de inicio no futura; la versión vigente anterior se cierra el día previo.
- Las brechas numéricas solo se calculan cuando ambos niveles tienen valor numérico y pertenecen a la misma escala. En otro caso se devuelve un estado no comparable o sin valoración.
- Las evidencias comienzan como no validadas y requieren acción explícita de validación.

## Límite documental importante

La Fase 1 registra tipo, nombre, referencia, descripción y fechas de evidencia, pero no sube ni almacena bytes de archivos. No se identificó un servicio backend común de documentos seguro y verificable para reutilizar. No se debe presentar `referencia_documento` como una carga real ni almacenar rutas locales arbitrarias como sustituto de almacenamiento.

## Datos y migraciones

Esta consolidación no crea tablas ni una migración adicional: utiliza las tablas introducidas por `rrhh_competencias_fase1`. Por ello no requiere cambiar el grafo de Alembic. La migración original crea las tablas de catálogo, escalas, perfiles, valoraciones, evidencias e historial y registra el permiso `rrhh_competencias`.

## Verificación antes de fusionar

- Ejecutar pruebas backend en una base de datos de pruebas desechable.
- Ejecutar typecheck y build frontend.
- Comprobar que Alembic mantiene un único head y que la base de datos de pruebas puede actualizarse desde su revisión inicial.
- Probar permisos de lectura y escritura con perfiles RRHH reales, no solo ADMINISTRADOR.
- Validar concurrencia al publicar perfiles para un mismo puesto.

La fase queda funcionalmente cubierta por API e interfaz, pero la aceptación técnica final depende de CI y de las pruebas aisladas anteriores.
