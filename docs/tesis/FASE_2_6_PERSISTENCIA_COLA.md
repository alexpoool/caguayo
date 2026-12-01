# Fase 2.6 — Persistencia y ejecución experimental

Conversaciones privadas y trabajos PostgreSQL independientes de mensajería.
API con permiso agente, flag AGENT_ENABLED (false por defecto) y tenant
experimental explícito de patrón agent_tesis_<32 hex>_a, únicamente localhost.
No usar bases reales. El worker se inicia manualmente; no es un proceso
automático del backend.

Cada consulta tiene UUID idempotente, dueño por conversación, fecha,
referencia a sesión existente (sin duplicar JWT), grupo inicial, estado
pending/running/completed/failed, tiempos, resultado JSON y código de error.
Reclamo atómico con SKIP LOCKED y advisory xact lock; máximo un running
por base experimental, 20 trabajos activos y uno por usuario. No se
mantiene transacción durante inferencia. Lease de 10 minutos y vencimiento
de espera 15 minutos: marcar failed, sin reintentar automáticamente.
El claim UUID evita que un worker tardío sobrescriba otro estado.
El worker vuelve a comprobar JWT, sesión, grupo y permisos; el adaptador
real revalida antes de consultar; antes de guardar y mostrar se comprueba
autorización. Para documentos se valida el grupo y el contenido de todos
los fragmentos entregados al modelo. Los resultados históricos son snapshots,
no información actual. No se incorporan al prompt automáticamente. No
se ofrecen garantías de reglas por fila de instalaciones reales.

API:
- GET /api/v1/agente/estado
- GET/POST /api/v1/agente/conversaciones
- GET/POST /api/v1/agente/conversaciones/{id}/consultas

POST consulta: {"id":"UUID generado por cliente","question":"pregunta"}.
Respuesta 202 con ID/estado. Historial de hasta 50 consultas y 50 conversaciones.
No streaming, cola distribuida, edición, borrado ni paginación profunda.
No autenticación alternativa, ni credenciales en los argumentos del LLM.
El esquema está en agent_schema.py, no se aplica automáticamente. Se
proporcionará un bootstrap aislado y validación de integración antes de
habilitar el panel; no ejecutar DDL en una base de negocio.
