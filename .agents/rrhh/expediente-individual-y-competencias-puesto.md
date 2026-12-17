# Expediente individual y competencias del puesto

## Competencias del puesto
- Se accede desde la acción de competencias de cada puesto.
- El puesto queda fijado por la ruta.
- La pantalla usa encabezado, búsqueda, acción de nueva competencia y tabla.
- Solo gestiona requisitos del perfil vigente del puesto.
- No reintroduce versionado, publicación ni borradores.

## Opciones del empleado
El menú contextual del listado de empleados ofrece:
1. Contrato.
2. Deducciones.
3. Bonificaciones.
4. PDI.
5. Competencias.
6. Certificaciones.

Cada acceso lleva el identificador del empleado en la URL. Las pantallas deben mantener ese contexto, consultar solo los registros de esa persona y mostrar su identidad. Los formularios de alta no deben permitir cambiar a otro empleado cuando se entra desde este menú.

## Responsabilidades
- Contratos: listado filtrado por empleado y alta con empleado preseleccionado.
- Deducciones y bonificaciones: listado correspondiente, sin abrir automáticamente el formulario de alta.
- PDI: planes del empleado, acciones y formularios con empleado fijado.
- Competencias: niveles demostrados, evidencias, historial y análisis manual de brecha.
- Certificaciones: registros del empleado y formulario con empleado fijado.

## Datos y permisos
Se reutilizan modelos y endpoints existentes. PDI y certificaciones respetan sus permisos específicos; competencias respeta el permiso de competencias. No se crean tablas ni migraciones.
