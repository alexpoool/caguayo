# Documentación del backend

Esta carpeta contiene la documentación funcional y técnica del backend de Caguayo. Debe mantenerse como **documentación espejo** de los módulos y contratos reales: cuando el código cambia de forma observable, su documentación relacionada se revisa en el mismo PR.

## Organización

Mantener una estructura por módulo/feature, no una copia literal de cada archivo Python:

```
doc/
├── README.md
├── arquitectura/
│   ├── vision-general.md
│   ├── multibase-y-sesiones.md
│   └── seguridad-y-permisos.md
├── base-datos/
│   ├── modelo-de-datos.md
│   └── migraciones.md
├── api/
│   └── convenciones-api.md
└── modulos/
    └── <modulo>/
        ├── README.md
        ├── reglas-de-negocio.md
        ├── api.md
        └── persistencia.md
```

Crear solo documentos que tengan contenido real. No generar archivos vacíos ni documentar módulos que no existan.

## Qué debe documentarse

Para cada módulo que lo necesite:

- Propósito, alcance y conceptos principales.
- Flujos y reglas de negocio confirmadas.
- Endpoints: método, ruta, autenticación/permisos, parámetros, filtros, paginación, códigos HTTP y esquemas de respuesta.
- Servicios/repositorios implicados y responsabilidades.
- Tablas, relaciones, restricciones e índices relevantes.
- Estados y transiciones permitidas.
- Errores funcionales conocidos y comportamiento esperado.
- Pruebas relevantes y escenarios límite.
- Referencias relativas a archivos de implementación y a otros documentos.

## Regla de espejo

1. Identificar el módulo afectado en `src/routes/`, `src/services/`, `src/repository/`, `src/models/` y `src/dto/`.
2. Localizar el documento correspondiente en `doc/modulos/`.
3. Actualizarlo cuando cambie un endpoint, contrato, regla, permiso, estado, relación, migración o comportamiento.
4. Actualizar este índice si se crea un módulo/documento nuevo.
5. Enlazar código y documentos mediante rutas relativas; evitar copiar bloques extensos de implementación.
6. Si el comportamiento no está confirmado, marcarlo como **Pendiente de definición**.
7. Si un cambio no afecta comportamiento ni comprensión técnica, no añadir documentación artificial; dejar constancia en el PR si se revisó y no aplicaba.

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
- Evitar contradicciones entre documentos; actualizar enlaces y referencias.
- No tratar esta documentación como fuente superior al código: ante discrepancias, verificar la implementación y corregir el documento.

## Pull Requests

Todo PR que cambie comportamiento, contratos o estructura relevante del backend debe revisar esta documentación. La descripción del PR indicará qué documentos se actualizaron o por qué no fue necesario.
