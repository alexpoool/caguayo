# Pruebas — Navegación y formularios de Capacitación

## Manual
1. Verificar que Cursos, Convocatorias y Certificaciones abren páginas independientes.
2. Comprobar que cada página presenta un solo encabezado principal con icono, título y subtítulo; no debe repetirse debajo otro título/subtítulo de la misma página.
3. Confirmar que Instructores y Participantes no aparecen en el sidebar.
4. Abrir Nuevo curso y Editar curso; ambos deben abrir el modal de Nómina, permitir guardar y cerrarse tras el éxito.
5. Abrir Nueva convocatoria; debe abrir modal y conservar Autosuperación como modalidad disponible.
6. Abrir Opciones de una convocatoria y entrar en Instructores y Participantes; ambas rutas deben conservar el ID.
7. En Instructores, comprobar que Nuevo instructor, Asignar instructor y Cambiar estado abren modales.
8. En Participantes, comprobar que Inscribir participante, Registrar asistencia y Evaluar participante abren modales; el listado de participantes permanece visible fuera de los modales.
9. En Certificaciones, comprobar que Nueva certificación abre modal y que el listado permanece visible al cerrar el modal.
10. En Planes de desarrollo, comprobar que Nuevo PDI y Nueva acción abren modales.
11. Verificar que los modales se cierran manualmente y después de guardar correctamente; ante error permanecen abiertos.
12. Confirmar que búsquedas, listados, acciones de aprobación y validación continúan funcionando.

## Regresión
- Reutilizar endpoints y modelos existentes, sin migraciones.
- No introducir sesiones.
- Mantener permisos RRHH y parámetros de convocatoria.
- Verificar typecheck, lint, pruebas E2E y build de frontend.
