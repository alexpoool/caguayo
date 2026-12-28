# Documentación del backend

La documentación del backend se mantiene como espejo de la implementación real. La arquitectura general está descrita en [Backend.md](Backend.md); este README funciona como índice para localizar la información.

## Documentos principales

- [Backend.md](Backend.md): stack, arquitectura, responsabilidades, persistencia multibase, API, seguridad, pruebas y convenciones generales.
- [Inventario unificado](modulos/inventario-stock.md): motor transaccional, partición por origen/dependencia, confirmación y reversión de movimientos, y pendientes de migración.
- [modulos/](modulos/): documentación funcional y técnica de cada módulo del ERP.
- [arquitectura/](arquitectura/): documentación transversal de arquitectura cuando exista contenido que no corresponda al documento general.
- [base-datos/](base-datos/): modelo de datos, relaciones y migraciones cuando requieran documentación detallada.
- [api/](api/): convenciones y contratos transversales de la API.

## Organización por módulo

Crear documentos solo para módulos existentes y con contenido confirmado. Como guía, cada módulo puede organizarse así:

```
modulos/
└── <modulo>/
    ├── README.md
    ├── reglas-de-negocio.md
    ├── api.md
    └── persistencia.md
```

No generar archivos vacíos ni copiar la estructura de cada archivo Python. La documentación debe explicar el comportamiento y enlazar a la implementación.

## Qué documentar

Según corresponda al módulo:

- Propósito, alcance y conceptos principales.
- Flujos y reglas de negocio confirmadas.
- Endpoints: método, ruta, autenticación/permisos, parámetros, filtros, paginación, códigos HTTP y esquemas de respuesta.
- Servicios y repositorios implicados.
- Tablas, relaciones, restricciones e índices relevantes.
- Estados y transiciones permitidas.
- Errores funcionales conocidos y comportamiento esperado.
- Pruebas relevantes y escenarios límite.
- Referencias relativas a archivos de implementación y otros documentos.

## Regla de documentación espejo

1. Revisar primero [Backend.md](Backend.md) y los documentos existentes del módulo.
2. Identificar la implementación en `src/routes/`, `src/services/`, `src/repository/`, `src/models/` y `src/dto/`.
3. Actualizar el documento existente cuando cambie un endpoint, contrato, regla, permiso, estado, relación, migración o comportamiento.
4. Actualizar este índice cuando se cree o renombre documentación.
5. Actualizar [Backend.md](Backend.md) cuando cambie la arquitectura general, una convención transversal o el stack.
6. Enlazar código y documentos mediante rutas relativas; evitar copiar bloques extensos de implementación.
7. Si el comportamiento no está confirmado, marcarlo como **Pendiente de definición**.
8. Si un cambio no afecta comportamiento ni comprensión técnica, no añadir documentación artificial; explicar en el PR por qué no aplica.

## Plantilla mínima de un módulo

```markdown
# <Nombre del módulo>

## Propósito y alcance
## Reglas de negocio
## Flujos principales
## API y permisos
## Persistencia
## Estados y errores
## Pruebas
## Referencias al código
## Historial de cambios relevantes
```

## Calidad documental

- Escribir en español, con términos consistentes con la interfaz y el dominio.
- Usar ejemplos ficticios, nunca credenciales o datos personales reales.
- Mantener los ejemplos sincronizados con DTOs y rutas actuales.
- No describir como existente una funcionalidad futura.
- Evitar contradicciones entre documentos y mantener enlaces válidos.
- La implementación y los esquemas vigentes son la fuente de verdad.

## Pull Requests

Todo PR que cambie comportamiento, contratos o estructura relevante del backend debe revisar esta documentación. La descripción del PR indicará qué documentos se actualizaron o por qué no fue necesario.
