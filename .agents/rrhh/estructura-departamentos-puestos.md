# RRHH: departamentos, puestos y competencias

## Navegación
- Departamentos y Puestos pertenecen al módulo RRHH, no a Administración.
- Administración conserva los catálogos generales de RRHH.
- Las rutas canónicas son `/rrhh/departamentos` y `/rrhh/puestos`.
- Los accesos heredados de configuración redirigen a las rutas de RRHH.

## Pantallas
- Departamentos conserva el patrón título, buscador, filtros, Nuevo y tabla.
- La columna Puestos abre `/rrhh/puestos?departamento_id=<id>`.
- Puestos conserva el patrón título, buscador, filtros, Nuevo y tabla.
- La columna Competencias abre `/rrhh/puestos/<id>/competencias`.
- Al crear un puesto desde un departamento filtrado, se preselecciona ese departamento.
- El perfil de competencias reutiliza versiones, requisitos, escalas y publicación existentes.
- El catálogo general de competencias permanece independiente de los perfiles por puesto.

## Compatibilidad
- No se modifican tablas ni migraciones.
- No se alteran valoraciones, brechas, PDI ni expediente individual.
- Se conservan permisos funcionales existentes: `rrhh_departamentos`, `rrhh_puestos` y `rrhh_competencias`.
