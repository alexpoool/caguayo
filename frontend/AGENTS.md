# AGENT.md — Guía del frontend de Caguayo

Guía de contexto y reglas para agentes de IA y personas que trabajen en el frontend del ERP Caguayo. Complementa las instrucciones generales de `/AGENTS.md`.

## 1. Contexto y stack real

El frontend de Caguayo es una SPA construida con:

- **React 18** y **TypeScript**.
- **Vite 7** como herramienta de desarrollo y build.
- **React Router 6** para navegación.
- **Tailwind CSS 3** para estilos.
- **TanStack Query 5** para estado remoto y caché de datos.
- **Vitest** y **Testing Library** para pruebas unitarias y de componentes.
- **Playwright** para pruebas end-to-end.
- **ESLint** y TypeScript para calidad estática.

No asumir Next.js, App Router, React 19, Server Components, Server Actions ni Jest: no forman parte del stack declarado actualmente en `frontend/package.json`. No introducirlos ni migrar la aplicación a ellos como parte de una tarea ordinaria.

Consulta siempre `frontend/package.json`, `tsconfig.json`, `vite.config.*` y la configuración real antes de proponer herramientas o comandos. No supongas que una librería está instalada.

## 2. Organización del código

Caguayo organiza el frontend por funcionalidades y módulos. Antes de crear carpetas o mover archivos, inspecciona la estructura existente y sigue las convenciones del módulo que estás modificando.

Como orientación, mantener responsabilidades diferenciadas:

- **Rutas y navegación:** configuración de React Router y composición de páginas.
- **Features/módulos:** pantallas, componentes, hooks, tipos y servicios propios de cada funcionalidad.
- **Servicios/API:** comunicación HTTP con el backend y normalización de respuestas.
- **Componentes compartidos:** elementos visuales realmente reutilizables.
- **Utilidades/configuración:** funciones puras y configuración transversal.

Una feature puede agrupar sus páginas, componentes, hooks, tipos y servicios cuando eso coincida con la organización existente. No impongas una estructura nueva ni hagas refactors masivos solo para ajustarte a un árbol de ejemplo.

Si el módulo ya separa responsabilidades en capas, conserva esa separación:

- **Presentación/UI:** páginas, componentes y composición visual.
- **Aplicación:** coordinación de acciones y flujos de interfaz cuando aporte claridad.
- **Dominio frontend:** tipos, constantes y funciones puras necesarias para presentación.
- **Infraestructura:** clientes HTTP, servicios, adaptadores y acceso a datos.

Esta separación es una guía de responsabilidades, no una obligación de crear carpetas vacías o casos de uso ceremoniales.

## 3. Reglas de arquitectura y dependencias

- Los componentes visuales no deben contener consultas HTTP dispersas ni duplicar lógica de acceso a datos.
- Centraliza las llamadas al backend en los servicios/API del módulo, reutilizando el cliente HTTP y los mecanismos de autenticación existentes.
- Usa TanStack Query para gestionar datos remotos, caché, estados de carga, errores, invalidación y actualización después de mutaciones, siguiendo los patrones del proyecto.
- No mantengas una segunda caché manual de los mismos datos sin una razón documentada.
- Los hooks específicos de una feature deben permanecer cerca de esa feature; los hooks compartidos deben ser realmente genéricos.
- Los componentes compartidos no deben depender de detalles internos de una feature concreta.
- Evita dependencias circulares y accesos profundos a la implementación interna de otros módulos. Reutiliza sus APIs públicas o servicios compartidos.
- Mantén las dependencias en una sola dirección: presentación consume hooks/servicios; servicios consumen el cliente API y tipos; las utilidades puras no dependen de React ni del navegador.
- No importes componentes, páginas o módulos desde la configuración de rutas para crear dependencias inversas.
- No dupliques reglas de negocio del backend en el frontend. La validación visual mejora la experiencia, pero el backend sigue siendo la autoridad.

## 4. Dominio y TypeScript

El dominio frontend debe ser mínimo y orientado a necesidades de presentación. No reproduzcas entidades, políticas o procesos del backend si no son necesarios para representar o editar datos.

- Mantén TypeScript estricto y define tipos explícitos para datos de API, props, formularios y estados.
- Evita `any`; si resulta inevitable, limita su alcance y explica el motivo.
- Distingue tipos de transporte/API de los modelos de vista cuando sus formas o responsabilidades sean diferentes.
- Valida y normaliza datos externos en los límites de la aplicación cuando corresponda.
- Coloca funciones puras de formato, presentación y transformación en módulos independientes para poder probarlas.
- No uses `Date.now()`, `Math.random()` ni efectos secundarios dentro de helpers que deban ser deterministas; inyecta esos valores cuando sean necesarios para pruebas.
- No añadas Zod u otra librería de validación sin comprobar primero las dependencias y patrones existentes.

## 5. Comunicación con el backend y datos

- Respeta los contratos reales de la API: rutas, parámetros, nombres de campos, tipos, paginación y códigos de respuesta.
- Revisa el servicio y los consumidores existentes antes de modificar un endpoint.
- No construyas URLs ni consultas duplicando lógica que ya exista en el cliente API.
- Maneja explícitamente carga, error, ausencia de resultados y éxito.
- En listados grandes, usa paginación y filtros del servidor; no descargues miles de registros para resolver un selector.
- Conserva los límites de paginación y parámetros por defecto acordados con el backend.
- Define invalidaciones de caché precisas después de crear, editar o eliminar registros.
- Evita mostrar datos obsoletos como si fueran confirmados después de una mutación fallida.
- No registres tokens, contraseñas, datos personales ni respuestas sensibles en consola.

## 6. UI, formularios y accesibilidad

- Reutiliza los componentes, patrones, paleta y estilos de Caguayo. Consulta pantallas equivalentes antes de crear una nueva interacción.
- Mantén consistencia visual entre módulos: tablas, filtros, modales, menús de opciones, botones, formularios y notificaciones.
- Prioriza interfaces responsive para escritorio y tabletas, sin romper la experiencia en pantallas pequeñas.
- Los modales deben gestionar correctamente foco, cierre, scroll y contenido largo.
- Los formularios deben mostrar errores comprensibles, conservar los datos cuando sea apropiado y evitar envíos duplicados.
- Respeta permisos y estados de usuario en la interfaz, pero recuerda que la autorización real siempre debe comprobarse en backend.
- Usa etiquetas accesibles, navegación por teclado, foco visible y nombres comprensibles para controles con iconos.
- No introduzcas cambios globales de diseño para solucionar un problema localizado.
- No añadas gráficos, columnas, filtros o acciones que no estén justificados por los requisitos funcionales.

## 7. Pruebas y comandos

Usa los scripts existentes de `frontend/package.json`. Los comandos habituales son:

```bash
pnpm typecheck
pnpm lint
pnpm test
pnpm e2e
pnpm build
pnpm check:arch
```

El comando integral disponible es:

```bash
pnpm check
```

- Añade pruebas para lógica pura, servicios, hooks y componentes según el alcance del cambio.
- Usa Vitest y Testing Library para pruebas unitarias y de componentes; Playwright para flujos end-to-end.
- Cubre estados de carga, error, vacío, permisos, validaciones y casos límite relevantes.
- No sustituyas pruebas por comprobaciones manuales cuando exista una prueba automatizable razonable.
- Ejecuta las verificaciones pertinentes y comunica exactamente cuáles se ejecutaron y sus resultados.
- Si el entorno impide ejecutar una prueba, indícalo; nunca afirmes que pasó sin haberla ejecutado.

## 8. Rendimiento y mantenibilidad

- Evita renders, peticiones y cálculos redundantes; mide antes de introducir memoización compleja.
- Usa paginación, filtros y consultas acotadas para catálogos y tablas grandes.
- Reutiliza TanStack Query y su invalidación en lugar de crear mecanismos paralelos de caché.
- Evita cargar módulos o dependencias pesadas cuando no sean necesarias para la pantalla.
- Mantén componentes enfocados y divide aquellos que acumulen responsabilidades difíciles de probar.
- No hagas refactors ajenos al objetivo del PR.

## 9. Reglas de Git y Pull Request

- Los cambios de frontend deben realizarse en ramas de trabajo y proponerse mediante PR hacia `dev`.
- Mantén la rama actualizada con `dev` antes de integrar; vuelve a ejecutar las validaciones después de resolver conflictos o actualizarla.
- Revisa el diff para evitar archivos generados, cambios accidentales, secretos o modificaciones fuera del alcance.
- El PR debe explicar el problema, la solución, los módulos afectados, las pruebas ejecutadas y los riesgos conocidos.
- No integres directamente en `master`; esa rama se reserva para promociones estables desde `dev`.

## 10. Checklist antes de cerrar un cambio

- [ ] Se respetan los patrones y la estructura existente del módulo.
- [ ] Se mantienen los contratos reales con el backend.
- [ ] No se duplican reglas de negocio ni mecanismos de caché.
- [ ] Se contemplan carga, error, vacío y permisos.
- [ ] La interfaz es responsive y accesible.
- [ ] Se añadieron o actualizaron pruebas pertinentes.
- [ ] Se ejecutaron y reportaron las validaciones aplicables.
- [ ] El diff contiene únicamente cambios relacionados con la tarea.

## 11. Documentación espejo (`frontend/doc/`)

- `frontend/doc/Frontend.md` es el documento principal de arquitectura, stack, navegación, estado remoto y convenciones generales del frontend. Debe actualizarse cuando cambie alguno de esos aspectos.
- `frontend/doc/README.md` es el índice de la documentación frontend.
- La documentación funcional detallada de pantallas y recorridos se organiza en `frontend/doc/modulos/` y carpetas temáticas cuando corresponda.

La documentación del frontend debe mantenerse en `frontend/doc/` y reflejar los módulos, pantallas y flujos reales de la aplicación.

- Antes de crear o modificar documentación, revisar `frontend/doc/` y actualizar el documento existente adecuado; evitar duplicados.
- Organizarla por módulo/feature y mantener una correspondencia comprensible con las áreas reales de `src/`. No imponer una estructura nueva ni documentar módulos inexistentes.
- Documentar por módulo: objetivo, rutas/pantallas, componentes principales, hooks y servicios, llamadas API y contratos consumidos, permisos visibles, estados de carga/error/vacío, interacciones importantes y pruebas relacionadas.
- Documentar flujos de usuario relevantes con pasos claros. Incluir capturas solo cuando aporten valor y puedan mantenerse actualizadas.
- Si cambia una ruta, pantalla, formulario, selector, tabla, modal, permiso, flujo, contrato API o comportamiento visible, actualizar la documentación correspondiente en el mismo PR.
- No duplicar la documentación del backend: describir cómo consume el frontend el contrato y enlazar a la documentación backend cuando proceda.
- No documentar como garantía una conducta que solo esté implementada parcialmente o dependa de una regla no confirmada.
- Usar enlaces relativos, nombres claros y ejemplos sin datos personales ni credenciales reales.
- No copiar componentes o código completo en la documentación; enlazar a sus archivos y explicar responsabilidades y uso.
- El índice de `frontend/doc/README.md` debe permitir localizar la documentación por módulo, pantalla y flujo.

**Regla de cierre:** ante cualquier cambio observable en la interfaz o en la interacción con la API, el agente debe revisar y actualizar `frontend/doc/` antes de cerrar el PR, o justificar por qué no aplica.


## Estándar obligatorio de ventanas y formularios
Antes de crear o modificar páginas, listados, modales o formularios, consulta `../.agents/docs/frontend/window_and_form.md`. Es un requisito de trabajo, no una referencia opcional. Aplica su estructura, comportamiento y checklist, adaptándolos al dominio y a los componentes reales existentes. No copies reglas o campos exclusivos de Clientes.
