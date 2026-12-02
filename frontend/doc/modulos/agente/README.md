# Asistente empresarial

El icono global abre un panel lateral de 420/720 px para conversaciones
privadas, preguntas independientes y fuentes de respuestas históricas.
El modo real requiere sesión, permiso agente y GET /api/v1/agente/estado
positivo. No usa WebSocket ni streaming; consulta el historial cada 3 s
mientras está abierto. El backend determina la autorización.

## Vista de desarrollo

Ejecutar desde frontend: `env VITE_AGENT_DEMO=true pnpm dev`.
Iniciar sesión en el ERP habitual. El icono utiliza únicamente el adaptador
de memoria con ejemplos ficticios y una abstención simulada. No se necesita
Qwen, permiso agente ni base experimental. No introducir datos reales.
No guarda conversaciones al salir de sesión y no funciona en producción.
La autenticación normal del ERP no cambia. Reiniciar sin la variable para
volver al modo real.

## Código y pruebas

- `src/features/agent/ui/AgentLauncher.tsx` y `AgentPanel.tsx`.
- `src/features/agent/infrastructure/agent-demo-api.ts`: simulación aislada.
- `AgentPanel.test.tsx` y `agent-demo-api.test.ts`: comportamiento visual y adaptador.
- [Diseño técnico de la interfaz](../../../../docs/tesis/FASE_2_7_INTERFAZ.md).
