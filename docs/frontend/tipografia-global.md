# Tipografía global del frontend

## Decisión
La interfaz de Caguayo utiliza Inter como familia tipográfica principal, con pesos 400, 500, 600 y 700.

## Aplicación
- La fuente se carga desde Google Fonts en `frontend/index.html`.
- La familia y las variables tipográficas globales se declaran en `frontend/src/index.css`.
- Tailwind usa Inter como familia `sans` predeterminada en `frontend/tailwind.config.js`.
- Los controles de formulario heredan la familia global.
- Los bloques de código mantienen una familia monoespaciada.
- Los documentos imprimibles/generados que declaran su propia tipografía conservan su diseño documental.

## Alcance
Este cambio modifica la familia tipográfica, no la escala de tamaños, colores, espaciados ni estructura de los componentes. Las variables de tamaño y peso quedan centralizadas para futuras iteraciones.

## Consideraciones
La fuente requiere conexión para descargarse desde Google Fonts. Si se necesita funcionamiento completamente desconectado, debe incorporarse Inter como recurso local en una iteración posterior.
