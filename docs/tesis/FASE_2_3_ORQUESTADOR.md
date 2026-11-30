# Fase 2.3 — Orquestador conversacional básico

## Alcance y flujo

AgentRequest (identidad interna, no DTO de API) → AgentContextSource →
verificación de snapshot y presupuesto → LLMProvider → AgentResult.
El contrato de fuente exige autorización antes de leer contenido; aún no
existe implementación PostgreSQL de esa fuente. No conectar directamente
peticiones HTTP ni eventos Kafka a AgentRequest. La identidad debe resolverse
en backend y revalidarse en el worker futuro.

- Único participante humano, canal person_to_agent, conversación no archivada.
- Comprobar tenant, UUID de conversación y mensaje, remitente y pertenencia.
- Historial anterior a la solicitud, ordenado por la fuente. Sin metadatos
  arbitrarios ni mensajes de sistema procedentes del usuario.
- Hasta 8 mensajes históricos por defecto, configurable entre 0 y 20.
- Presupuesto por caracteres (8000 por defecto), contando el prompt del
  sistema y la pregunta; no equivale a presupuesto de tokens. Reservar
  tokens de salida y verificar el tokenizer antes de usar datos reales.
- Se toma un sufijo reciente sin cortar mensajes; se descarta una respuesta
  inicial huérfana. Si la pregunta no cabe, se rechaza sin inferencia.
- Un slot por instancia, timeout total de 130 s por defecto incluyendo espera,
  contexto e inferencia. Compartir una instancia por proceso.
- No se reintenta, no se hace fallback a mock, se propaga cancelación.
- Respuesta no fundamentada (grounded=false), sin herramientas ni citas.
  Las instrucciones del sistema no garantizan ausencia de alucinaciones:
  no debe presentarse como resultado verificado del ERP.

## Decisión de transporte

Kafka sigue siendo opcional. En la etapa de ejecución persistente habrá
una cola PostgreSQL por defecto y un adaptador Kafka opcional, ambos con
la misma identidad de solicitud, control de idempotencia y persistencia.
El orquestador actual no consume eventos, no crea mensajes, no implementa
deduplicación ni acceso a datos reales. La concurrencia entre procesos y el
control de admisión pertenecen al worker.

## Verificación pendiente

Desde backend:

    uv run pytest --noconftest tests/test_agent_llm.py tests/test_benchmark_llm.py tests/test_agent_orchestrator.py -q --tb=short

Las nuevas pruebas usan datos ficticios y proveedores simulados. No se
necesitan PostgreSQL, Kafka ni llama.cpp. No se han ejecutado en el
entorno objetivo. Mantener pendientes las mediciones reales de Fase 2.2.

## Siguiente paso

Implementar fuente de contexto con ACL de sesión y herramientas de solo
lectura en un catálogo explícito; preservar el aislamiento y las referencias
verificadas. El registro persistente de ejecución y la entrega por mensajería
se incorporarán antes de habilitar el agente en la interfaz.
