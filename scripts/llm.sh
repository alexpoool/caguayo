#!/usr/bin/env bash
# Ejecuta un GGUF local, en primer plano. No descarga, no instala, no mata procesos.
set -euo pipefail
if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  printf '%s\n' 'Uso: scripts/llm.sh /ruta/modelo.gguf' 'LLAMA_SERVER_BIN=/ruta/llama-server (opcional)' 'LLM_THREADS=2 LLM_CONTEXT_SIZE=2048 (opcional)' 'Servidor: 127.0.0.1:8080, alias local-model, CPU, un slot.'
  exit 0
fi
if [[ $# != 1 || ! -f "$1" || ! -r "$1" || "$1" != *.gguf ]]; then
  echo 'Indica un archivo GGUF local legible.' >&2
  exit 2
fi
model="$(realpath -- "$1")"
if [[ "$(head -c 4 -- "$model")" != GGUF ]]; then
  echo 'El archivo no tiene cabecera GGUF.' >&2
  exit 2
fi
bin="${LLAMA_SERVER_BIN:-llama-server}"
command -v "$bin" >/dev/null || { echo 'No se encontró llama-server; configura LLAMA_SERVER_BIN con la ruta al ejecutable.' >&2; exit 1; }
threads="${LLM_THREADS:-2}"
context="${LLM_CONTEXT_SIZE:-2048}"
[[ "$threads" =~ ^[1-4]$ ]] || { echo 'LLM_THREADS: 1 a 4.' >&2; exit 2; }
[[ "$context" == 1024 || "$context" == 2048 || "$context" == 4096 ]] || { echo 'LLM_CONTEXT_SIZE: 1024, 2048 o 4096.' >&2; exit 2; }
# No heredar configuraciones de descarga, red, GPU o caché del servidor.
while IFS= read -r key; do
  if [[ "$key" == LLAMA_ARG_* ]]; then unset "$key"; fi
done < <(compgen -e)
printf 'llama.cpp local | PID %s | CPU=%s | contexto=%s | http://127.0.0.1:8080\n' "$$" "$threads" "$context"
echo 'Ctrl+C detiene únicamente este servidor. Use solo datos ficticios durante la validación.'
exec "$bin" --model "$model" --alias local-model --host 127.0.0.1 --port 8080 \
  --threads "$threads" --threads-batch "$threads" --ctx-size "$context" \
  --parallel 1 --n-gpu-layers 0 --batch-size 128 --ubatch-size 128 \
  --cache-ram 0 --no-context-shift
