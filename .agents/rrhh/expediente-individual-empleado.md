# Expediente individual del empleado

## Acceso

El menú de opciones de cada empleado abre seis pantallas independientes, todas con `empleado_id` en el contexto de navegación:

- Contrato: historial contractual del empleado seleccionado.
- Deducciones: movimientos del empleado en la pestaña correspondiente.
- Bonificaciones: movimientos del empleado en la pestaña correspondiente.
- PDI: planes y acciones de desarrollo del empleado.
- Competencias: niveles demostrados, evidencias, historial y análisis manual de brecha.
- Certificaciones: certificaciones registradas para el empleado.

## Reglas

- Las pantallas no deben permitir cambiar accidentalmente a otro empleado cuando se abren desde su menú contextual.
- Crear registros desde el expediente debe conservar el empleado seleccionado.
- El filtro por empleado no debe abrir automáticamente formularios de alta.
- Se reutilizan las rutas, servicios y endpoints existentes; no se duplican registros ni modelos.
- Competencias del empleado son distintas de las competencias requeridas por el puesto.

## Competencias del puesto

La pantalla accesible desde Puestos presenta las competencias requeridas en formato de listado: encabezado, búsqueda, acción de nueva competencia y tabla. Solo administra el perfil actual del puesto; no presenta versionado ni mezcla valoraciones individuales.