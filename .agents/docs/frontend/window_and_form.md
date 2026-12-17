# Estándar de ventanas y formularios del ERP

## Propósito
Definir cómo debe construir el agente las pantallas de gestión y sus formularios.
La referencia visual y funcional es **Clientes**, no una plantilla para copiar literalmente.

## Referencia de implementación
- Página: `frontend/src/features/terceros/ui/ClientesPage.tsx`.
- Listado: `frontend/src/features/terceros/ui/components/list/ClientesList.tsx`.
- Lógica: `frontend/src/features/terceros/ui/hooks/useClientesLogic.ts`.
- Modal: `frontend/src/features/terceros/ui/components/modals/ClienteFormModal.tsx`.
- Formulario: `frontend/src/features/terceros/ui/components/form/ClienteForm.tsx`.

## 1. Estructura de una ventana de gestión
Toda pantalla de listado debe mantener este orden, salvo que el proceso funcional justifique otro:
1. **Cabecera:** icono representativo, título claro y contador/contexto cuando aporte valor.
2. **Acción principal:** botón «Nuevo [registro]», visible y ubicado en la cabecera.
3. **Búsqueda:** campo visible, con placeholder que indique qué datos permite localizar y botón para limpiar.
4. **Filtros:** botón independiente; abrir un panel/modal cuando existan varios filtros o estos ocupen espacio. Mostrar si hay filtros activos y permitir limpiarlos.
5. **Contenido:** tabla en escritorio/tablet y tarjetas legibles en móvil. No forzar una tabla ancha en teléfonos.
6. **Estados:** carga, error recuperable, resultado vacío, búsqueda sin coincidencias y carga adicional, según corresponda.

## 1.1 Distribución obligatoria de cabeceras y controles
En todas las pantallas de listado y gestión (incluido RRHH):
- La cabecera presenta **título y descripción alineados a la izquierda**.
- La acción principal de alta se ubica en esa cabecera, alineada a la derecha. Su texto visible es exclusivamente **«Nuevo»**; no añadir el nombre del registro.
- Debajo de la cabecera se presenta una fila independiente de controles: **buscador a la izquierda** y **filtros a la derecha**. Si no existen filtros, el buscador conserva la alineación izquierda.
- La fila de controles no debe mezclar el botón principal «Nuevo» con el buscador ni con los filtros.
- En móvil permitir que los elementos se adapten o envuelvan sin cambiar su orden ni perder alineación lógica.
- En pestañas o subprocesos, «Nuevo» crea el elemento principal de la vista activa. Las acciones secundarias conservan su verbo y contexto (ej.: «Asignar instructor», «Agregar actividad», «Registrar asistencia»).

## 2. Comportamiento del listado
- Mostrar solo columnas útiles para identificar y gestionar el registro; evitar saturación.
- Mantener acciones por fila claras: abrir/ver detalle, editar, eliminar y opciones relacionadas.
- Las acciones relacionadas deben conservar el identificador y contexto del registro al navegar.
- Las acciones destructivas requieren confirmación explícita; explicar qué se eliminará.
- Tras crear, editar o eliminar: actualizar/invalidad la consulta y mostrar confirmación o error.
- Para grandes volúmenes, usar paginación o scroll infinito; no cargar todo sin justificación.
- Búsqueda y filtros deben afectar la consulta real, no solo ocultar filas ya cargadas.
- Evitar que el estado de una pantalla (filtros, registro seleccionado o modal) se filtre a otra ruta.
- En móvil, conservar las acciones importantes sin esconderlas en interacciones difíciles.

## 3. Arquitectura recomendada
Separar responsabilidades, siguiendo el patrón de Clientes:
- **Page:** conecta los componentes, controla apertura/cierre y coordina operaciones.
- **List:** renderiza cabecera, búsqueda, filtros, tabla/tarjetas, estados y acciones.
- **Hook/lógica:** administra estado, consultas, mutaciones, paginación y handlers.
- **FormModal:** define título, subtítulo, tamaño, pie y botones del formulario.
- **Form:** contiene campos, secciones, reglas de validación y construcción del payload.
- **Componentes auxiliares:** reutilizables para subformularios o relaciones 1:N cuando proceda.

No concentrar consultas, reglas de negocio y toda la interfaz en un único componente. Reutilizar componentes compartidos del ERP antes de crear otros.

## 4. Estándar de formularios
- Título contextual: «Nuevo [registro]» o «Editar [registro]»; subtítulo breve que indique qué completar.
- Agrupar campos por secciones con títulos descriptivos; ordenar de lo general a lo específico.
- Usar etiquetas visibles, nombres comprensibles, placeholders solo como ayuda y unidades cuando sean necesarias.
- Marcar obligatoriedad y validar en el cliente; el backend sigue siendo la autoridad final.
- Mostrar errores junto al campo y mensajes generales cuando la operación falle.
- Usar controles adecuados al dato: fecha, número, moneda, catálogo, texto largo, etc.
- Cargar catálogos desde las fuentes existentes; mostrar carga/error y no inventar opciones.
- Los campos dependientes deben actualizarse correctamente (ej.: provincia → municipios) y limpiar selecciones incompatibles.
- En edición, precargar los datos reales; no reemplazar valores existentes por defaults.
- No enviar campos no modificados como nulos ni sobrescribir relaciones por omisión.
- Normalizar tipos y valores del payload según los contratos existentes.
- Deshabilitar guardar mientras haya envío; mostrar indicador y evitar doble envío.
- Botones al pie: **Cancelar** y **Crear/Guardar/Actualizar**. Cancelar no guarda cambios.
- Si hay cambios sin guardar, aplicar la protección de salida/cierre que corresponda al patrón del ERP.

## 5. Formularios con subregistros y relaciones
- Para relaciones 1:N editables dentro del formulario, presentar una sección propia con listado, estado vacío y acciones agregar/editar/eliminar.
- Editar un subregistro en un modal o panel secundario; validar antes de incorporarlo al formulario principal.
- Mantener cambios en borrador hasta guardar el registro principal, salvo que el proceso requiera persistencia independiente.
- Distinguir claramente datos del registro principal y datos de sus subregistros.
- No copiar la complejidad de Clientes (tipos de persona, cuentas bancarias y formularios específicos) si el dominio no la necesita.

## 6. Modal y navegación
- Usar los componentes compartidos `FormModal`, `Modal`, `Button`, `Input`, `Select`, `CreateButton`, tablas y tarjetas del proyecto.
- Elegir tamaño según la complejidad; formularios extensos deben poder desplazarse sin perder el pie de acciones.
- Mantener consistencia entre creación y edición; cambiar título, datos iniciales y texto del botón.
- Si el formulario también se usa como página, permitir modo integrado sin duplicar su lógica.
- Al navegar desde una fila, pasar filtros/contexto mediante parámetros de ruta o query y validarlos.

## 7. Accesibilidad y consistencia visual
- Controles con etiquetas, foco visible, estados disabled/loading y nombres accesibles.
- No depender solo del color para comunicar estado.
- Respetar tipografía, espaciado, colores, radios y componentes compartidos del sistema.
- Mantener jerarquía visual, alineación y densidad similares a Clientes.
- Diseño responsive: probar teléfono, tablet y escritorio.

## 8. Lo que NO debe hacer el agente
- No crear una interfaz distinta por cada módulo sin una razón funcional.
- No copiar campos, filtros, columnas ni reglas de Clientes a otros dominios.
- No inventar endpoints, catálogos, permisos, estados ni reglas de negocio.
- No duplicar componentes existentes ni introducir estilos aislados innecesarios.
- No dejar botones sin acción, formularios sin validación o estados vacíos sin explicación.

## 9. Lista de aceptación
- [ ] Título y descripción están a la izquierda; «Nuevo» está a la derecha y su texto es exactamente ese.
- [ ] En una fila inferior, el buscador está a la izquierda y los filtros a la derecha.
- [ ] Búsqueda y filtros funcionan y pueden limpiarse.
- [ ] Tabla y tarjetas móviles muestran la misma información esencial.
- [ ] Carga, error y vacío están resueltos.
- [ ] Crear, editar y eliminar actualizan los datos y notifican el resultado.
- [ ] El formulario precarga edición, valida y construye el payload correcto.
- [ ] Guardar evita envíos duplicados; cancelar no persiste.
- [ ] Relaciones/subformularios mantienen su contexto y validación.
- [ ] No se introdujeron reglas propias de Clientes en otro módulo.
- [ ] Se verificaron permisos, responsive, typecheck, lint y pruebas aplicables.

## Regla final
Antes de implementar una pantalla nueva, revisar Clientes y los componentes compartidos.
Reutilizar el patrón; adaptar únicamente los campos, acciones y reglas confirmadas del dominio.
