import { API_BASE_URL } from '@/config/api';
import { authHelpers } from '@/shared/infrastructure/http/api';
import type { AgentApi } from '../domain/agent';

export class AgentApiError extends Error {
  constructor(readonly status: number) {
    super('No se pudo completar la solicitud del asistente.');
  }
}

// Capturar el token de esta sesión; no cambiar de identidad entre solicitudes.
// No registrar respuestas ni errores del asistente en consola.
export function createAgentApi(token: string): AgentApi {
  async function request<T>(path: string, signal: AbortSignal, body?: object): Promise<T> {
    if (signal.aborted || authHelpers.getToken() !== token) throw new AgentApiError(401);
    const res = await fetch(API_BASE_URL + '/agente' + path, {
      method: body === undefined ? 'GET' : 'POST',
      headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
      cache: 'no-store',
    });
    if (signal.aborted || authHelpers.getToken() !== token) throw new AgentApiError(401);
    if (!res.ok) throw new AgentApiError(res.status);
    const data = await res.json() as T;
    if (signal.aborted || authHelpers.getToken() !== token) throw new AgentApiError(401);
    return data;
  }

  return {
    status: signal => request('/estado', signal),
    conversations: signal => request('/conversaciones', signal),
    create: (title, signal) => request('/conversaciones', signal, { title }),
    history: (id, signal) => request('/conversaciones/' + encodeURIComponent(id) + '/consultas', signal),
    enqueue: (id, jobId, question, signal) => request(
      '/conversaciones/' + encodeURIComponent(id) + '/consultas', signal, { id: jobId, question },
    ),
  };
}

export function accessLost(error: unknown): boolean {
  return error instanceof AgentApiError && [401, 403, 404].includes(error.status);
}
