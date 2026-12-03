# Fase 2.2 — Inferencia local reproducible (CPU)

## Alcance

Preparación de la validación real de LLMProvider sobre llama.cpp. Sin Kafka,
PostgreSQL, herramientas ERP, datos de usuarios ni cambios de mensajería.
No se incluyen pesos ni binarios en Git. Las cifras de rendimiento quedan
pendientes de medición sobre el hardware objetivo (i3-1005G1, 8 GB, sin GPU).

## 1. Modelo candidato

Qwen/Qwen2.5-1.5B-Instruct-GGUF, archivo
qwen2.5-1.5b-instruct-q4_k_m.gguf (aprox. 1.12 GB en disco, Apache-2.0).
Es un punto de partida, no un modelo ya evaluado. Descargar exclusivamente
el archivo indicado desde https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/main
y conservar fuera del repositorio, por ejemplo en ~/models/.
Registrar SHA256, revisión de origen y versión de llama.cpp.

## 2. Compilar llama.cpp (si no está instalado)

Fuentes: https://github.com/ggml-org/llama.cpp
Documentación: https://github.com/ggml-org/llama.cpp/tree/master/tools/server

En Debian, instalar git, cmake y build-essential si faltan. En un directorio
externo al ERP, clonar llama.cpp y seleccionar una revisión estable explícita.
Usar esa misma revisión para los ensayos comparables. Compilar con:

    cmake -S . -B build -DGGML_NATIVE=ON -DGGML_CUDA=OFF -DGGML_VULKAN=OFF
    cmake --build build --target llama-server -j 2
    ./build/bin/llama-server --version

El lanzador requiere una versión que soporte --cache-ram y --no-context-shift.
Comprobar --help; no eliminar controles de memoria para hacer funcionar una
versión antigua. Se usa un único slot, contexto 2048, batch 128, 2 hilos,
CPU y caché RAM adicional desactivada. No se instala nada automáticamente.

## 3. Arranque y prueba

Desde la raíz de Caguayo, con el servidor anterior detenido si existe:

    env LLAMA_SERVER_BIN="$HOME/llama.cpp/build/bin/llama-server" \
        ./scripts/llm.sh "$HOME/models/qwen2.5-1.5b-instruct-q4_k_m.gguf"

Anotar PID mostrado y verificar desde otra terminal:

    curl -f http://127.0.0.1:8080/health
    curl -f http://127.0.0.1:8080/v1/models

No arrancar otros modelos a la vez. El servidor debe responder con el alias
local-model. Usar solo prompts sintéticos; los logs del servidor pueden
contener contenido según la versión. Ctrl+C lo detiene.

## 4. Benchmark

Desde backend con el entorno instalado:

    uv run pytest --noconftest tests/test_agent_llm.py tests/test_benchmark_llm.py -q

    env LLM_PROVIDER=llama.cpp LLM_BASE_URL=http://127.0.0.1:8080/v1 LLM_MODEL=local-model \
        uv run python -m scripts.benchmark_llm \
        --model-file "$HOME/models/qwen2.5-1.5b-instruct-q4_k_m.gguf" \
        --server-pid PID_REAL --server-version VERSION_REAL --profile isolated

Sustituir PID_REAL y VERSION_REAL por los valores observados. No se carga
el archivo en Python; se calcula su SHA256. La correspondencia del PID,
binario y archivo es declarada por el operador. El perfil isolated significa
que el ERP y Kafka están detenidos, no que el script lo compruebe.

Repetir con --profile erp una vez que el ERP esté activo; Kafka solo si forma
parte del escenario y anotar qué servicios estaban activos. No modificar
bases existentes. Para comparar modelos, mantener la suite y parámetros;
--threads y --context-size registran la configuración declarada, no la cambian.
Temperatura 0, salida 64 tokens por defecto y solicitudes secuenciales.
Un warmup excluido de agregados, seis solicitudes medidas por defecto.
En caso de fallo se detiene el ensayo y se registra el resultado parcial.

## 5. Evidencia y límites

Informe JSON privado en .dev/llm/ (ignorado por Git), con hash del GGUF,
versión declarada, parámetros, resultados por caso y métricas agregadas.
No incluye prompts ni respuestas. Latencia total HTTP y tokens de salida
por segundo extremo a extremo, no velocidad de decodificación pura.
Sin streaming no medimos TTFT. p95 por rango más cercano; seis observaciones
sirven para un diagnóstico inicial, no una estimación estadística robusta.
RSS máximo muestreado cada 250 ms (no PSS ni máximo exacto), CPU media del
proceso por solicitud (100% = un núcleo), memoria disponible mínima del sistema.
No sumar RSS de procesos compartidos como si fueran consumo físico exclusivo.
Si las métricas no pueden leerse, el informe lo indica y el ensayo falla.
La exactitud semántica no se evalúa automáticamente en esta fase.

Cierre: proveedor real responde, todos los casos medidos terminan, se conserva
el JSON de ambos perfiles y se revisa que no haya presión de memoria
inaceptable, OOM o timeouts. No hay umbral de rendimiento validado todavía.
Si 1.5B funciona, considerar 3B solo tras verificar RAM disponible.
Siguiente etapa: orquestador (2.3), con contexto autorizado y límites.
