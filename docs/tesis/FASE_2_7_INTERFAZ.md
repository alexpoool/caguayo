# Fase 2.7 — Interfaz global experimental

Icono flotante de asistente en el layout autenticado, independiente de
mensajería humana. Solo aparece con permiso agente y respuesta positiva
del endpoint /agente/estado. El panel tiene dos anchos (420/720 px),
adaptados a pantalla estrecha, historial privado, creación y selección
de conversación, envío con UUID idempotente, estados, errores y citas
desplegables. No muestra HTML del modelo ni usa localStorage para datos
del asistente. El token existente se captura por sesión; las solicitudes
comprueban su vigencia local y se abortan al desmontar. El panel vuelve
a consultar permisos/estado cada 15 s y el historial cada 3 s mientras
está abierto. No se garantiza revocación instantánea en el navegador.
No hay streaming, edición o borrado de conversaciones, ni memoria semántica:
cada pregunta se procesa por separado. No se muestra la evidencia interna
no citada. Las respuestas son snapshots históricos.

## Validación

Desde frontend:
    pnpm typecheck
    pnpm exec vitest run src/features/agent/ui/AgentPanel.test.tsx
    pnpm build

Desde backend:
    uv run --no-sync pytest --noconftest tests/test_agent_*.py tests/test_benchmark_llm.py -q --tb=short

Pendientes: preparar bootstrap de tenant sintético con autenticación completa,
instalar esquema experimental, conceder permiso agente a usuarios de prueba,
arrancar worker y validar extremo a extremo con modelo real. No habilitar
AGENT_ENABLED sobre bases de negocio. Sin nuevas dependencias ni cambios
a mensajería humana.
