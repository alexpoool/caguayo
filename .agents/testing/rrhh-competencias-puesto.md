# Pruebas — competencias por puesto

- [ ] Un puesto admite un solo perfil y la API no ofrece creación de versiones ni publicación.
- [ ] Crear el perfil de un puesto y agregar requisitos.
- [ ] Editar requisitos sincroniza empleados con contrato vigente en ese puesto.
- [ ] Cambiar el puesto mediante un nuevo contrato sincroniza el conjunto activo.
- [ ] Competencia común entre perfiles: conserva nivel y valoración.
- [ ] Competencia nueva: aparece `NO_EVALUADO`, sin nivel demostrado.
- [ ] Competencia retirada: queda inactiva, conserva historial y evidencias.
- [ ] Competencia reintroducida: se reactiva sin duplicar la valoración.
- [ ] Cambiar escala: invalida el nivel incompatible y registra historial.
- [ ] Sin perfil para el puesto: las competencias previas quedan inactivas.
- [ ] El análisis de brecha solo se ejecuta al pulsar Analizar brecha.
- [ ] La acreditación de un curso no cambia el nivel demostrado.
- [ ] PDI nuevo guarda el snapshot del perfil y sus requisitos.
- [ ] Cambiar el perfil después de crear el PDI no modifica su snapshot.
- [ ] Ejecutar migración desde `a0903f7c546a` y verificar una sola cabeza Alembic.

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
