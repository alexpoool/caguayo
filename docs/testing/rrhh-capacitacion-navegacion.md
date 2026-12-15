# Pruebas — Navegación y formularios de Capacitación

## Manual
1. Verificar que Cursos, Convocatorias y Certificaciones abren páginas independientes.
2. Comprobar que cada página presenta un solo encabezado principal con icono, título y subtítulo.
3. Confirmar que Instructores y Participantes no aparecen en el sidebar.
4. Abrir Nuevo curso y Editar curso; ambos deben abrir el mismo modal y guardar correctamente.
5. Asociar una competencia objetivo desde su modal.
6. Abrir Nueva convocatoria y verificar que Autosuperación continúa disponible.
7. Abrir Opciones de una convocatoria y entrar en Instructores y Participantes; ambas rutas deben conservar el ID.
8. En Instructores, comprobar que Nuevo instructor, Asignar instructor y Cambiar estado abren modales.
9. En Participantes, comprobar que Inscribir participante, Registrar asistencia y Evaluar participante abren modales; el listado permanece visible fuera de ellos.
10. En Certificaciones, comprobar que Nueva certificación abre modal y que el listado permanece visible al cerrar el modal.
11. En Planes de desarrollo, comprobar que Nuevo PDI y Nueva acción abren modales.
12. Verificar que los modales se cierran manualmente y después de guardar correctamente; ante error permanecen abiertos.
13. Confirmar que búsquedas, aprobaciones, validaciones y listados siguen funcionando.

## Regresión
- Reutilizar endpoints y modelos existentes, sin migraciones.
- No introducir sesiones.
- Mantener permisos RRHH y parámetros de convocatoria.
- Verificar typecheck, lint, pruebas E2E y build de frontend.
