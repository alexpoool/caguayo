# Pruebas: estructura organizativa RRHH

## Navegación
- Verificar que Departamentos y Puestos aparecen en el sidebar RRHH.
- Verificar que ya no aparecen como opciones de estructura dentro de Administración.
- Verificar que las rutas antiguas de configuración redirigen a RRHH.
- Verificar autorización con `rrhh_departamentos`, `rrhh_puestos` y `rrhh_competencias`.

## Departamentos
- Buscar y crear/editar departamentos.
- La columna Puestos abre el listado filtrado por departamento.
- En móvil, la acción Ver puestos conserva el filtro.

## Puestos
- Abrir el listado desde el menú y desde un departamento.
- Crear un puesto desde un listado filtrado y comprobar que conserva el departamento.
- La columna Competencias abre el perfil del puesto correcto.
- El perfil permite crear versiones, añadir requisitos, publicar y consultar versiones.

## Regresión
- El catálogo global de competencias sigue disponible.
- La valoración individual, brechas y PDI siguen funcionando desde el flujo existente.
- No se requieren migraciones ni cambios en datos históricos.
