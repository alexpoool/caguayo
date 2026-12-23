# Backend Caguayo

## 1. Propósito

Este documento describe la arquitectura, responsabilidades, tecnologías y convenciones generales del backend del ERP Caguayo. Es la referencia técnica de alto nivel; la documentación funcional detallada de cada área debe residir en [modulos/](modulos/).

La implementación vigente es la fuente de verdad. Si este documento y el código difieren, inspeccionar el código y actualizar la documentación.

## 2. Stack tecnológico

Stack identificado en la configuración del proyecto:

- Python 3.13 o superior.
- uv para dependencias y ejecución.
- FastAPI y Uvicorn para la API HTTP.
- SQLModel y SQLAlchemy 2.x con operaciones asíncronas.
- PostgreSQL y asyncpg; aiosqlite en pruebas.
- Alembic para migraciones.
- Pydantic y pydantic-settings para esquemas y configuración.
- pytest, pytest-asyncio y httpx para pruebas.
- Ruff para calidad estática.

Consultar `pyproject.toml`, `uv.lock` y la configuración real antes de introducir o documentar dependencias nuevas.

## 3. Organización del código

La organización principal existente se encuentra bajo `src/`:

| Área | Responsabilidad |
|---|---|
| `agent/` | Integraciones y capacidades relacionadas con agentes. |
| `core/` | Configuración y elementos transversales. |
| `database/` | Conexiones, selección de base y sesiones. |
| `domain/` | Conceptos y reglas de dominio presentes en el proyecto. |
| `dto/` | Esquemas de entrada y salida. |
| `messaging/` | Integraciones de mensajería. |
| `middleware/` | Procesamiento transversal de solicitudes. |
| `models/` | Modelos SQLModel/SQLAlchemy. |
| `repository/` | Consultas y acceso a persistencia. |
| `routes/` | Routers y endpoints FastAPI. |
| `services/` | Orquestación y lógica de aplicación. |
| `utils/` | Utilidades compartidas. |

Además, `alembic/versions/` contiene las revisiones de base de datos y `tests/` las pruebas. Esta tabla es orientativa: seguir la convención real del módulo antes de crear o mover archivos.

## 4. Arquitectura y flujo de una solicitud

El backend utiliza responsabilidades diferenciadas, aunque los módulos históricos no necesariamente siguen una Clean Architecture estricta.

Como orientación, una solicitud HTTP pasa por las dependencias y middleware aplicables, llega a un router, delega la operación en servicios y utiliza repositorios/modelos para acceder a la base de datos. Los DTOs definen y validan los contratos de entrada y salida.

- **Routes:** transporte HTTP, dependencias y códigos de respuesta.
- **Services:** coordinación de casos de uso y reglas de aplicación.
- **Repository:** acceso y consultas de persistencia según el patrón del módulo.
- **Models:** representación persistente y relaciones.
- **DTOs:** validación y serialización de contratos.
- **Domain:** reglas e invariantes que puedan mantenerse independientes de infraestructura.

No introducir capas vacías ni refactorizar módulos completos solo para ajustarlos a un patrón teórico.

## 5. Persistencia y multibase

El sistema trabaja con PostgreSQL y dispone de selección de base de datos por solicitud. La implementación utiliza SQLAlchemy asíncrono, `AsyncSession`, `ContextVar` y caché de engines por base de datos.

Toda modificación debe preservar el aislamiento entre solicitudes, el ciclo de vida de sesiones y la distinción entre la base de autenticación y la base de trabajo. No compartir sesiones entre tareas concurrentes ni mantener sesiones globales.

Los cambios de esquema deben incluir migraciones Alembic. Antes de crear o combinar revisiones, inspeccionar el grafo completo: el repositorio ha manejado múltiples heads y revisiones merge.

## 6. API, seguridad y errores

Los endpoints deben respetar los contratos reales, validar entradas y aplicar autenticación/autorización en backend. Ocultar una acción en el frontend no sustituye el control de permisos en la API.

Las respuestas no deben exponer SQL, stack traces, secretos ni información personal innecesaria. Los importes y cálculos financieros deben utilizar tipos decimales adecuados; las reglas contables o de negocio no deben inferirse sin evidencia en la implementación o requisitos confirmados.

Los detalles de rutas, permisos, DTOs, estados y errores propios de cada módulo se documentan en su documento funcional.

## 7. Pruebas y calidad

Las pruebas se mantienen en `tests/` y siguen los fixtures y convenciones existentes. Cubrir reglas de negocio, permisos, estados, errores, límites y regresiones relevantes.

Comandos habituales desde `backend/`:

```bash
uv run pytest
uv run ruff check .
uv run alembic current
uv run alembic heads
uv run alembic history
uv run python -m scripts.init_catalogs <db_name>
uv run python -m scripts.init_office <db_name>
```

Ejecutar únicamente las verificaciones pertinentes al cambio y reportar con precisión cuáles se ejecutaron. No afirmar que una prueba pasó si no se ejecutó.

## 8. Documentación

- Este archivo (`doc/Backend.md`) describe la arquitectura y convenciones generales.
- [README.md](README.md) es el índice de la documentación backend.
- [modulos/](modulos/) contiene documentos funcionales y técnicos específicos.
- La documentación de base de datos, API transversal y arquitectura puede ampliarse en carpetas especializadas cuando exista contenido útil.

Cuando un cambio afecte reglas, endpoints, DTOs, permisos, estados, relaciones, migraciones o comportamiento observable, actualizar la documentación específica en el mismo PR. Si cambia la arquitectura general o una convención transversal, actualizar también este documento.

## 9. Pull Requests

Todo cambio se trabaja en una rama y se propone mediante PR hacia `dev`. No trabajar directamente sobre `dev` ni `master`; esta última se reserva para promociones estables desde `dev`.

Los agentes no aprueban ni fusionan sus propios PR. La aprobación e integración final corresponden a la persona autorizada. Consultar las instrucciones generales y `.agents/workflows/pull-request.md`.
