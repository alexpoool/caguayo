# Validación — competencias por puesto

1. Verificar que cada puesto tenga como máximo un perfil y que desaparezcan las rutas/acciones de versionado y publicación.
2. Verificar creación y edición directa de requisitos.
3. Verificar sincronización de empleados con contrato vigente al agregar o retirar requisitos.
4. Verificar que las competencias comunes conservan nivel, las nuevas quedan sin evaluar y las retiradas quedan inactivas sin borrar historial/evidencias.
5. Verificar reactivación de competencias reintroducidas y cambio de escala con trazabilidad.
6. Verificar sincronización manual de empleados preexistentes y cambio de puesto.
7. Verificar que la brecha solo se solicita al pulsar **Analizar brecha**.
8. Verificar que acreditar un curso no modifica `rrhh_competencias_empleado`.
9. Verificar que cada PDI guarda el snapshot del perfil y que no cambia al editar el perfil del puesto.
10. Ejecutar migración, pruebas de rutas, typecheck, lint, build frontend y suite backend RRHH.

## Pantalla Competencias del puesto
- [ ] Abrir desde un puesto con perfil y comprobar que se muestran todos los requisitos.
- [ ] Abrir desde un puesto sin perfil: «Nuevo» crea el perfil y abre el formulario de la primera competencia.
- [ ] Confirmar cabecera: título/descripción izquierda, «Nuevo» derecha; buscador debajo y a la izquierda.
- [ ] Verificar que el selector excluye competencias ya asignadas.
- [ ] Cambiar competencia después de seleccionar escala/nivel y verificar que se limpian ambos campos dependientes.
- [ ] Intentar duplicar por API y comprobar HTTP 409, sin alterar empleados.
- [ ] Intentar asignar una competencia inactiva y comprobar HTTP 409.
- [ ] Quitar un requisito: requiere confirmación y conserva historial de empleados.
- [ ] Diferenciar perfil vacío de búsqueda sin coincidencias y de errores de carga.
- [ ] El catálogo maestro se abre desde Administración → RRHH → Competencias con permiso `rrhh_catalogos`.
- [ ] La ruta antigua `/rrhh/competencias` redirige al catálogo de Administración.
- [ ] La página del catálogo solo administra competencias y escalas; no muestra el panel operativo de competencias del puesto/empleado.
