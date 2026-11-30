# Fase 2.1 — Contratos y proveedor LLM

## Alcance

La inferencia se abstrae mediante el protocolo asíncrono LLMProvider. Los
contratos Pydantic son independientes de mensajería, Kafka y PostgreSQL.
El adaptador llama.cpp usa POST /v1/chat/completions con texto y sin streaming.
MockLLMProvider devuelve una respuesta determinista explícitamente simulada.
La fábrica no abre conexiones al construirse ni al importarse.

## Parámetros iniciales

- LLM_PROVIDER=llama.cpp (mock únicamente para pruebas explícitas).
- LLM_BASE_URL=http://127.0.0.1:8080/v1.
- LLM_MODEL=local-model (alias que deberá configurar el servidor real).
- LLM_TIMEOUT_SECONDS=120; conexión limitada a 5 s.
- LLM_MAX_INPUT_CHARS=8000; límite de caracteres, no de tokens.
- LLM_TEMPERATURE=0.2.
- LLM_MAX_TOKENS=256; límite contractual de hasta 2048.
- Hasta 64 mensajes y 256 KiB de respuesta HTTP descomprimida.
- Contexto de llama.cpp inicialmente 2048 tokens en fase 2.2; deberá medirse
  con el tokenizer y reservar espacio para la salida. No se garantiza que
  8000 caracteres quepan en ese contexto.

## Seguridad y comportamiento

Solo HTTP loopback, sin credenciales URL, proxies ambientales ni redirects.
No se aceptan respuestas de tool calling en esta fase. Timeout total,
cancelación propagada, errores clasificados sin cuerpos HTTP ni prompts.
No hay reintentos automáticos ni fallback silencioso al proveedor mock.
Se registran en la respuesta la latencia total y los tokens si el servidor
los devuelve. No se mide TTFT hasta incorporar streaming o métricas del servidor.
La concurrencia global, permisos ERP, contexto autorizado y control de jobs
pertenecen a las siguientes fases; este proveedor no autoriza datos.

## Validación

Desde backend, con el entorno de desarrollo instalado:

    uv run pytest --noconftest tests/test_agent_llm.py -q

34 pruebas aisladas con HTTPX MockTransport, sin servicios ni modelo.
Ejecutadas en un entorno de prueba separado (Python 3.13.5, httpx 0.28.1);
falta validar el checkout completo y el entorno local del desarrollador.
Se usa --noconftest para evitar el cleanup global de tests del ERP.

HTTPX ya estaba resuelto como dependencia dev; se promueve a dependencia
runtime y se ajustan sus metadatos del lock. El lock previo no reflejaba
el extra messaging/aiokafka, por lo que debe regenerarse con uv lock en un
entorno con acceso al índice y validar con uv lock --check antes de cerrar.

## Fuera de alcance

No se instala llama.cpp ni se descarga GGUF. No se habilita persona-agente
en el frontend, no se ejecuta inferencia desde las rutas, no hay cambios
de esquema ni datos, consumidor Kafka, herramientas, RAG ni acceso SQL.
Fase 2.2: validar inferencia real y consumo de recursos con un modelo pequeño.
