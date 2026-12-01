# Fase 2.4.5 — Selección de herramientas por modelo local

## Alcance

Planificador de un único paso, independiente de persistencia, transporte
y function calling nativo. Funciona sobre LLMProvider.generate.
No ejecuta herramientas, no genera una respuesta empresarial final, no activa
rutas públicas ni almacena conversaciones.

## Flujo

1. Recibir pregunta y fecha de referencia confiable del backend.
2. Obtener catálogo filtrado por permisos vigentes. Si está vacío, abstenerse
   sin llamar al modelo.
3. Construir prompt compacto con nombres y firmas autorizadas; pregunta
   como contenido de usuario, separada del mensaje de sistema.
4. Pedir un objeto JSON con una llamada o abstención:
   {"action":"call","tool":"contar_clientes","arguments":{"estado":"ACTIVO"}}
   {"action":"abstain","reason":"missing_arguments"}
   {"action":"abstain","reason":"no_tool"}
5. Rechazar contenido truncado, JSON inválido, claves duplicadas, constantes
   no JSON, propiedades adicionales, herramientas no anunciadas y argumentos
   que no cumplen el esquema Pydantic canónico. No reparar ni ejecutar texto.
6. Devolver decisión tipada y métricas de inferencia, sin guardar texto bruto.
   El futuro ejecutor llamará a ToolCatalog.invoke, que revalida permisos.
   Una selección válida nunca equivale a autorización.

## Límites iniciales

- Pregunta: 1200 caracteres. Prompt total: 4500 caracteres (configurable).
- Generación: temperatura 0, 192 tokens de salida (32–256 configurable).
- Una llamada por selección, sin reintentos ni fallback automático.
- Salida JSON: máximo 2048 caracteres.
- El límite de caracteres no garantiza que quepa en 2048 tokens reales;
  verificar con tokenizer y uso reportado por llama.cpp.
- Un paso; no resuelve automáticamente nombre → ID → contrato ni convierte
  códigos de moneda a IDs. Abstenerse si faltan argumentos o herramientas.
- No se proporciona historial, resultados empresariales ni credenciales.
  El modelo puede elegir una herramienta incorrecta o inventar un ID
  formalmente válido: validar el esquema no comprueba fidelidad semántica.
  Medir con preguntas anotadas antes de habilitar el uso real.
- Una salida inválida es SelectionOutputError, distinta de abstención válida
  y de error de disponibilidad del modelo.

## Validación

Desde backend:

    uv run --no-sync pytest --noconftest tests/test_agent_*.py tests/test_benchmark_llm.py -q --tb=short

Pruebas simuladas: las 11 herramientas, JSON estricto, abstención, permisos,
presupuesto, truncamiento, errores del proveedor y ausencia de ejecución.
Pendiente regresión local y evaluación de selección con el modelo GGUF real.

## Siguiente fase

Integrar selección y ejecución autorizada con el orquestador; acotar evidencia,
registrar métricas por etapa, resolver errores sin inventar resultados y
preparar generación con citas. Mantener mensajería humana independiente.
