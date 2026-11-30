# Validación de mensajería antes de Fase 2

Rama: tesis/mensajeria. No aplicar sobre datos reales sin respaldo y revisión.
Las revisiones homónimas de Alembic en solji y esta rama tienen esquemas
incompatibles; comprobar tablas y tipos antes de integrar. No modificar
migraciones ya aplicadas ni usar downgrade base.

## Entorno aislado
Python 3.13, PostgreSQL de pruebas, Node/pnpm y Podman o Docker Compose.
Crear una base desechable y configurar DATABASE_URL, AUTH_DATABASE y SECRET_KEY
de prueba. El conftest general contiene limpieza SQL de RRHH: **nunca ejecutar
pytest contra producción**. Usar una copia sin datos reales.
Desde backend, instalar dependencias: uv sync --extra messaging --group dev.
Comprobar alembic heads y alembic upgrade head con la BD desechable. Una BD
vacía usa create_all + stamp en env.py; probar también una BD previa compatible
para ejercer la nueva migración incremental. Verificar tipos UUID y JSONB.

```bash
cd backend
uv run pytest tests/test_mensajeria_service.py tests/test_messaging_contracts.py tests/test_websocket_manager.py tests/test_mensajeria_ws.py tests/test_mensajeria_outbox.py -q
cd ../frontend
pnpm install --frozen-lockfile
pnpm exec vitest run src/features/mensajeria
pnpm build
```

## Broker real y worker
Desde raíz: podman compose -f deploy/compose.kafka.tesis.yml up -d
(o docker compose). El broker está ligado a localhost, KRaft de un nodo,
sin alta disponibilidad; no usar PLAINTEXT fuera de un entorno confiable.
Configurar KAFKA_ENABLED=true, KAFKA_BOOTSTRAP_SERVERS=localhost:9092 y
KAFKA_MESSAGE_TOPIC=caguayo.messages en backend. Ejecutar en otro terminal:
```bash
cd backend
uv run --extra messaging python -m src.messaging.outbox_worker --tenant NOMBRE_BD_DE_PRUEBA
```
Un proceso por tenant provisionado. No se inicia automáticamente en la API.
Con Kafka desactivado, los eventos siguen acumulándose; no se descartan.
Crear conversación y enviar mensajes. Detener broker sin borrar volumen,
enviar de nuevo, verificar publicado_en NULL, reiniciar broker y verificar
publicado_en no NULL. Consultar topic y cotejar event_id. Una caída entre
ACK Kafka y commit SQL puede repetir el mismo event_id: entrega al menos una
vez, no exactamente una vez. El consumidor de Fase 2 deberá deduplicar.
La estrategia FIFO puede bloquear un tenant si un evento falla permanentemente.
Establecer política de retención del outbox antes de uso productivo.

## Aceptación de WebSocket/ACK
- Dos usuarios autorizados, dos pestañas y conversación abierta.
- Envío REST y socket, recuperación tras desconexión (últimos 200 mensajes).
- Ocultar pestaña receptora: entrega sí, lectura no; al volver al foco, lectura.
- Repetir ACK y simular confirmaciones concurrentes: mismas fechas, un evento por transición.
- Emisor y usuario ajeno rechazados; UUID idéntico en dos tenants no cruza salas.
- JWT en primer frame, no en URL en cliente nuevo; vencimiento cierra socket.
- Compatibilidad query JWT temporal: revisar proxy/access logs y retirar cuando migren clientes.
- Lectura significa conversación activa y pestaña visible, no seguimiento ocular.
- Una sola instancia/worker de API para difusión en memoria.

## Criterio de salida
Registrar versiones, resultados y tiempos de todas las pruebas. Validar
PostgreSQL real y broker real, revisar conflictos con solji y comprobar
migraciones de cada tenant antes del PR. No afirmar que se pasó la validación
hasta ejecutar estos pasos. Fase 2 (LLM, herramientas, consumidor agente)
no implementada aquí.
