# Frontend Caguayo

## 1. Propósito

Este documento describe la arquitectura, responsabilidades, tecnologías y convenciones generales del frontend del ERP Caguayo. Es la referencia técnica de alto nivel; la documentación funcional de pantallas, recorridos y módulos debe mantenerse en [modulos/](modulos/).

La implementación vigente es la fuente de verdad. Si este documento y el código difieren, inspeccionar el comportamiento real y corregir la documentación.

## 2. Stack tecnológico

Stack identificado en la configuración del proyecto:

- React 18.
- TypeScript 5.
- Vite 7.
- React Router 6 para navegación.
- Tailwind CSS 3 para estilos.
- TanStack Query 5 para estado remoto y caché.
- Vitest y Testing Library para pruebas unitarias y de componentes.
- Playwright para pruebas end-to-end.
- ESLint y TypeScript para calidad estática.

Verificar `package.json` y los archivos de configuración antes de introducir o documentar dependencias nuevas. No asumir Next.js, React 19, Jest ni tecnologías que no estén instaladas.

## 3. Organización del código

El frontend se organiza por funcionalidades y módulos. La estructura concreta debe verificarse en `src/` antes de crear carpetas o mover archivos.

Responsabilidades habituales:

- **Rutas y navegación:** configuración de React Router y composición de páginas.
- **Módulos/features:** pantallas, componentes, hooks, tipos y servicios propios de cada funcionalidad.
- **Servicios/API:** comunicación HTTP con el backend y normalización de respuestas.
- **Componentes compartidos:** elementos visuales reutilizables entre módulos.
- **Utilidades/configuración:** funciones transversales y configuración de la aplicación.

No imponer un árbol de carpetas nuevo ni realizar refactorizaciones masivas para ajustarse a un ejemplo. Mantener las convenciones ya utilizadas por cada módulo.

## 4. Arquitectura de interfaz y datos

La interfaz presenta información y coordina interacciones; las reglas de negocio y la autorización definitiva corresponden al backend.

- Los componentes visuales deben evitar llamadas HTTP dispersas.
- Centralizar la comunicación con la API en los servicios y el cliente HTTP existentes.
- Usar TanStack Query para consultas, caché, estados de carga/error, invalidaciones y mutaciones, siguiendo los patrones del proyecto.
- Evitar mantener una segunda caché manual de los mismos datos sin una razón documentada.
- Mantener los hooks cerca de la feature que los utiliza, salvo que sean realmente compartidos.
- Evitar dependencias circulares y acoplamientos entre detalles internos de módulos.
- Mantener tipos explícitos para contratos API, props, formularios y estados; evitar `any` sin justificación.

## 5. Navegación, permisos y experiencia de usuario

React Router gestiona la navegación. Las rutas, guards y condiciones de visibilidad deben seguir la implementación actual y respetar los permisos recibidos o definidos por la aplicación.

La interfaz debe mantener consistencia en tablas, filtros, formularios, menús, modales y notificaciones. Los modales deben gestionar foco, cierre, scroll y contenido extenso. Las pantallas deben conservar un comportamiento responsive y accesible.

La visibilidad de botones o páginas no es un control de seguridad: las operaciones protegidas deben validarse también en backend.

## 6. Integración con backend

Respetar los contratos reales de la API: rutas, parámetros, nombres de campos, tipos, paginación y códigos de respuesta.

- Revisar servicios y consumidores existentes antes de cambiar una integración.
- Manejar estados de carga, error, vacío y éxito.
- Para listados grandes, priorizar paginación y filtros del servidor.
- Definir invalidaciones precisas después de crear, editar o eliminar.
- No presentar datos obsoletos como confirmados después de una mutación fallida.
- No registrar tokens, contraseñas ni datos personales en consola.

La documentación de cada módulo debe describir cómo consume los contratos backend y enlazar a la documentación backend cuando corresponda, evitando duplicar su especificación.

## 7. Pruebas y calidad

Comandos habituales desde `frontend/`:

```bash
pnpm typecheck
pnpm lint
pnpm test
pnpm e2e
pnpm build
pnpm check:arch
pnpm check
```

Usar Vitest y Testing Library para pruebas unitarias y de componentes; Playwright para flujos end-to-end. Añadir pruebas para estados de carga, error, vacío, permisos, validaciones y casos límite pertinentes.

Ejecutar las verificaciones adecuadas al alcance del cambio y reportar resultados reales. No afirmar que una prueba pasó si no se ejecutó.

## 8. Documentación

- Este archivo (`doc/Frontend.md`) describe la arquitectura y convenciones generales.
- [README.md](README.md) es el índice de la documentación frontend.
- [modulos/](modulos/) contiene la documentación funcional de pantallas, rutas, componentes y flujos.
- La documentación transversal de navegación, estado remoto y componentes compartidos puede ampliarse cuando exista contenido útil.

Si cambia una ruta, pantalla, formulario, selector, tabla, modal, permiso, flujo, contrato consumido o comportamiento visible, actualizar la documentación específica en el mismo PR. Si cambia una convención transversal o la arquitectura general, actualizar también este documento.

## 9. Pull Requests

Todo cambio se trabaja en una rama y se propone mediante PR hacia `dev`. No trabajar directamente sobre `dev` ni `master`; esta última se reserva para promociones estables desde `dev`.

Los agentes no aprueban ni fusionan sus propios PR. La aprobación e integración final corresponden a la persona autorizada. Consultar las instrucciones generales y `.agents/workflows/pull-request.md`.
