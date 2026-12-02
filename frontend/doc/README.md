# Documentación del frontend

La documentación del frontend se mantiene como espejo de las funcionalidades, pantallas, rutas y flujos reales. La arquitectura general está descrita en [Frontend.md](Frontend.md); este README funciona como índice para localizar la información.

## Documentos principales

- [Frontend.md](Frontend.md): stack, arquitectura de interfaz, organización, navegación, estado remoto, integración con backend, pruebas y convenciones.
- [modulos/](modulos/): documentación funcional de módulos, pantallas y recorridos de usuario.
- [Asistente empresarial](modulos/agente/README.md): interfaz y demostración visual de desarrollo.
- [arquitectura/](arquitectura/): documentación transversal de navegación, estado remoto y decisiones de arquitectura.
- [componentes-compartidos/](componentes-compartidos/): documentación de componentes realmente reutilizados.

## Organización por módulo

Crear documentos solo para funcionalidades existentes y cuando aporten información útil. Como guía:

```
modulos/
└── <modulo>/
    ├── README.md
    ├── pantallas-y-rutas.md
    ├── flujos-de-usuario.md
    └── integracion-api.md
```

No copiar la estructura completa de `src/`, crear documentos vacíos ni duplicar la especificación backend.

## Qué documentar

Por cada módulo o pantalla relevante:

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

## Regla de documentación espejo

1. Revisar primero [Frontend.md](Frontend.md) y los documentos existentes del módulo.
2. Identificar la feature y sus páginas, componentes, hooks y servicios en `src/`.
3. Actualizar el documento funcional cuando cambie una ruta, pantalla, formulario, selector, tabla, modal, permiso, flujo, contrato API o comportamiento visible.
4. Si cambia la integración con backend, describir el consumo frontend y enlazar la documentación backend; no duplicar toda su especificación.
5. Actualizar este índice cuando se añada o renombre documentación.
6. Actualizar [Frontend.md](Frontend.md) cuando cambie una convención transversal, el stack o la arquitectura general.
7. Usar capturas solo cuando expliquen una interacción difícil de describir y puedan mantenerse actualizadas.
8. Si una conducta depende de una regla no confirmada o de una función parcial, señalarlo expresamente.
9. Si el cambio es interno y no afecta el comportamiento ni la comprensión de la funcionalidad, no crear documentación artificial; indicar en el PR que se revisó y no aplicaba.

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
