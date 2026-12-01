# Instrucciones del backend

- Respeta la arquitectura y los patrones existentes de FastAPI, SQLModel/SQLAlchemy asíncrono y PostgreSQL.
- Reutiliza servicios, repositorios, esquemas y dependencias existentes antes de crear otros.
- Mantén consistencia entre modelos, esquemas Pydantic, endpoints, servicios y migraciones.
- Usa operaciones asíncronas correctamente; evita bloquear el event loop.
- Aplica autorización en cada endpoint protegido y no confíes en identificadores enviados por el cliente.
- Evita N+1 y cargas masivas; usa paginación y consultas selectivas según el caso de uso.
- Si introduces caché, define claves, expiración, invalidación y comportamiento ante fallos.
- Añade pruebas para reglas de negocio, permisos, errores y límites de paginación.
- No cambies contratos API sin revisar sus consumidores frontend y mobile.
