import { describe, expect, it, vi } from 'vitest';
import { createAgentDemoApi } from './agent-demo-api';

describe('createAgentDemoApi', () => {
  const signal = () => new AbortController().signal;
  it('contiene un ejemplo ficticio con fuente y no hace peticiones HTTP', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch');
    try {
      const api = createAgentDemoApi();
      const [conversation] = await api.conversations(signal());
      const [job] = await api.history(conversation.id, signal());
      expect(job.result?.answer).toContain('ficticio');
      expect(job.result?.citations[0].evidence.reference).toContain('demo:');
      expect(fetchSpy).not.toHaveBeenCalled();
    } finally { fetchSpy.mockRestore(); }
  });
  it('simula cola, ejecución y abstención sin inferencia', async () => {
    let time = 10000;
    const api = createAgentDemoApi(() => time);
    const conv = await api.create('Prueba', signal());
    expect(await api.enqueue(conv.id, 'j1', 'Pregunta', signal())).toEqual({ id: 'j1', state: 'pending' });
    expect((await api.history(conv.id, signal()))[0].state).toBe('pending');
    time += 3000;
    expect((await api.history(conv.id, signal()))[0].state).toBe('running');
    time += 3000;
    const [job] = await api.history(conv.id, signal());
    expect(job.state).toBe('completed');
    expect(job.result?.status).toBe('abstained');
    expect(job.result?.citations).toEqual([]);
  });
  it('aísla instancias y no duplica un UUID reenviado', async () => {
    const a = createAgentDemoApi();
    const b = createAgentDemoApi();
    const conv = await a.create('Temporal', signal());
    await a.enqueue(conv.id, 'j1', 'Pregunta', signal());
    await a.enqueue(conv.id, 'j1', 'Pregunta', signal());
    expect(await a.history(conv.id, signal())).toHaveLength(1);
    expect(await b.conversations(signal())).toHaveLength(1);
    await expect(b.history(conv.id, signal())).rejects.toMatchObject({ status: 404 });
  });
  it('rechaza solicitudes canceladas', async () => {
    const controller = new AbortController();
    controller.abort();
    await expect(createAgentDemoApi().status(controller.signal)).rejects.toMatchObject({ name: 'AbortError' });
  });
});
