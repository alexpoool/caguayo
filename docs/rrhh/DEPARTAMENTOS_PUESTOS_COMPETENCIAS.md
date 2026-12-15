# Organización de departamentos, puestos y competencias

La estructura organizativa se administra desde RRHH. Departamentos y Puestos dejan de ser entradas de la navegación de Administración. Administración conserva los catálogos generales del módulo.

## Navegación
- RRHH → Departamentos: listado estándar con título, búsqueda, creación y tabla.
- La columna Puestos navega al listado general de puestos con filtro por departamento.
- RRHH → Puestos: listado estándar con título, búsqueda, creación y tabla.
- La columna Competencias abre el perfil de competencias del puesto.
- El perfil reutiliza el versionado y las operaciones de requisitos ya existentes.

## Rutas
- `/rrhh/departamentos`
- `/rrhh/puestos`
- `/rrhh/puestos/:puestoId/competencias`

Las rutas históricas bajo `/configuracion/rrhh` para departamentos y puestos se conservan como redirecciones.

## Datos y compatibilidad
No se crean tablas ni migraciones. Se reutilizan departamentos, puestos, catálogo de competencias, versiones de perfiles, escalas y niveles. Las competencias demostradas de los empleados, sus acreditaciones, brechas y PDI no cambian.
