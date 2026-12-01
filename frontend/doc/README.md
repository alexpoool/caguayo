# Documentación del frontend

Esta carpeta contiene la documentación funcional y técnica del frontend de Caguayo. Debe mantenerse como **documentación espejo** de las funcionalidades, pantallas, rutas y flujos reales de la aplicación.

## Organización

La documentación se organiza por módulos y flujos de usuario. La estructura propuesta es orientativa: crear únicamente documentos útiles y correspondientes a funcionalidades existentes.

```
doc/
├── README.md
├── arquitectura/
│   ├── estructura-frontend.md
│   ├── navegacion-y-rutas.md
│   └── estado-remoto-y-cache.md
├── componentes-compartidos/
│   └── README.md
└── modulos/
    └── <modulo>/
        ├── README.md
        ├── pantallas-y-rutas.md
        ├── flujos-de-usuario.md
        └── integracion-api.md
```

No copiar la estructura completa de `src/` ni crear documentos vacíos. La correspondencia debe ser funcional y fácil de navegar.

## Qué debe documentarse

Por cada módulo/pantalla relevante:

- Propósito y alcance funcional.
- Rutas y navegación para acceder.
- Pantallas, componentes y hooks principales.
- Flujos de usuario y pasos de interacción.
- Formularios, filtros, tablas, modales y acciones relevantes.
- Servicios y endpoints backend consumidos, con parámetros y contratos importantes.
- Permisos, roles y condiciones de visibilidad.
- Estados de carga, error, vacío, éxito y restricciones.
- Comportamiento de paginación, búsqueda y caché cuando sea relevante.
- Pruebas asociadas y referencias relativas a archivos fuente.

## Regla de espejo

1. Identificar la feature y sus páginas/componentes/servicios en `src/`.
2. Localizar el documento funcional correspondiente en `doc/modulos/`.
3. Si cambia una ruta, pantalla, formulario, selector, tabla, modal, permiso, flujo, contrato API o comportamiento visible, actualizar la documentación en el mismo PR.
4. Si cambia la integración con backend, describir el consumo frontend y enlazar la documentación backend; no duplicar toda su especificación.
5. Actualizar este índice al añadir o renombrar documentos.
6. Usar capturas solo cuando expliquen una interacción difícil de describir y puedan mantenerse actualizadas.
7. Si una conducta depende de una regla no confirmada o de una función parcial, señalarlo expresamente.
8. Si el cambio es interno y no afecta el comportamiento ni la comprensión de la funcionalidad, no crear documentación artificial; indicar en el PR que se revisó y no aplicaba.

## Plantilla mínima de un módulo

```markdown
# <Nombre del módulo>

## Propósito
## Rutas y navegación
## Pantallas y componentes
## Flujos de usuario
## Formularios, filtros y acciones
## Integración con API
## Permisos y estados
## Pruebas
## Referencias al código
## Historial de cambios relevantes
```

## Calidad documental

- Escribir en español y usar los nombres de la interfaz.
- Usar datos ficticios en ejemplos; no incluir credenciales ni datos personales.
- Mantener coherencia con React Router, servicios y contratos existentes.
- No describir como disponible una acción que esté oculta, incompleta o no conectada.
- Evitar duplicar documentación del backend.
- Mantener enlaces relativos válidos.
- Ante una discrepancia, verificar el comportamiento real del frontend y la API antes de corregir el texto.

## Pull Requests

Todo PR que modifique comportamiento visible, navegación, contratos consumidos o flujos relevantes debe revisar esta documentación. La descripción del PR indicará qué documentos se actualizaron o por qué no fue necesario.
