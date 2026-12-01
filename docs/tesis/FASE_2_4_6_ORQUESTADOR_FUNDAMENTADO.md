# Fase 2.4.6 — Orquestador fundamentado

Primer flujo integrado de la configuración experimental con fuentes. Es
independiente de mensajería humana, Kafka, WebSocket y persistencia. El
orquestador conversacional anterior conserva su comportamiento; no se
modifican sus contratos ni se introduce acceso a datos en él.

GroundedOrchestrator comparte el proveedor y un semáforo por instancia.
Cada run recibe una pregunta, fecha de referencia confiable y una fuente
autorizada creada por el servidor para esa solicitud. No compartir fuentes
con tokens entre usuarios. Todavía no se registra endpoint ni worker.

## Flujo

1. Selector de un paso: catálogo filtrado, JSON y argumentos estrictos.
2. ToolCatalog.invoke: autorización nuevamente y recuperación determinista.
3. Si no hay evidencia, abstención sin segunda inferencia. Un conteo cero
   válido sí es evidencia.
4. Contexto con registros completos y etiquetas E1...E10; preservar filtros,
   cifras, moneda y condición de lista parcial. Si un registro no cabe,
   detener inclusión; si ninguno cabe, abstención.
5. Segunda inferencia: JSON con answer y citations o abstención explícita.
   Rechazar truncamiento, JSON inválido, citas vacías, duplicadas o ajenas.
6. Revalidar permiso después de la inferencia y antes de devolver respuesta.
   Si se revoca, descartar texto y evidencia. La comprobación no es una
   garantía de atomicidad frente a revocación posterior o reglas por fila.
7. Resolver las etiquetas a referencias reales desde el backend.
   Las citas comprueban pertenencia a la evidencia recuperada, NO respaldo
   semántico de cada afirmación. La evaluación deberá comprobar ese respaldo.

## Límites y métricas

Una herramienta por consulta; máximo dos inferencias, sin reintentos.
Temperatura 0; selección 192 tokens, generación 256 por defecto.
Presupuesto de caracteres 4500 por inferencia; no equivale a tokens.
Timeout total 260 s por defecto incluyendo cola; una solicitud a la vez
por instancia, no entre procesos. Cancelación se propaga.
Medir tiempo total, cola, selección, recuperación, generación y revalidación
de permisos; tokens reportados por cada inferencia y número de evidencias
recuperadas/incluidas. Las etapas no ejecutadas quedan nulas; no inventar
tokens cuando el proveedor no los informa. Una selección inválida no conserva
uso de tokens porque el selector actual devuelve una excepción.
Errores de infraestructura y timeout siguen siendo excepciones distintas
de abstención; el futuro ejecutor experimental debe medirlos también.
La memoria se medirá externamente mediante el benchmark, no en este resultado.

No persistir preguntas, respuestas, evidencia ni tokens de autenticación
en logs. Las referencias agregadas requieren conservar un snapshot para
reproducir resultados; aquí se devuelve el objeto citado en memoria.
No hay todavía comprobación de IDs inventados semánticamente, selección
multiherramienta, RAG documental o historial. No habilitar producción hasta
validar aislamiento real, reglas de acceso por dependencia y modelo local.

## Validación

Desde backend:

    uv run --no-sync pytest --noconftest tests/test_agent_*.py tests/test_benchmark_llm.py -q --tb=short

Pruebas del flujo con fuentes sintéticas: resultado positivo, cero real,
permisos revocados, ausencia de evidencia, citas inválidas, límites de
contexto, errores, timeout y cancelación. Pendiente ejecución en laptop
y validación de PostgreSQL y GGUF reales.
