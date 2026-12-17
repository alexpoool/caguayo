# Pruebas: patrón de pantallas RRHH

## Competencias
- Abrir Competencias y verificar encabezado, búsqueda, filtro, tabla y modal Nuevo.
- Crear competencia y confirmar que aparece en la tabla sin recargar la página.
- Crear una escala; desde sus opciones abrir niveles, agregar uno y comprobar que queda listado.
- Abrir el perfil de un puesto, seleccionar una versión, agregar un requisito desde modal y publicar solo si está en borrador.
- Abrir una valoración de empleado, editarla en modal y comprobar que el historial se actualiza.
- Abrir evidencias desde opciones de la valoración; registrar, validar y eliminar según permisos.

## Capacitación
- Cursos: crear/editar desde modal; abrir competencias objetivo desde opciones y asociar una.
- Convocatorias: crear y buscar; abrir Instructores y Participantes desde opciones.
- Instructores: buscar, crear desde modal y desactivar.
- Participantes: buscar, inscribir desde modal, aprobar/rechazar y registrar asistencia/resultado desde sus acciones.
- PDI: filtrar por empleado, buscar, abrir acciones desde opciones y cambiar estado.
- Certificaciones: filtrar por empleado, buscar y validar desde opciones.

## Relaciones organizativas
- Departamentos: la columna Puestos muestra solo el conteo; la navegación a puestos está en Opciones.
- Puestos: gestionar competencias está en Opciones, no en una columna de relación.

## Regresión
- Confirmar estados vacíos y mensajes de carga/error.
- Confirmar que los endpoints y payloads existentes siguen siendo los mismos.
- Ejecutar lint, typecheck, build y pruebas frontend/backend aplicables.
