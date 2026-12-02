import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import type { AgentApi, AgentJob } from '../domain/agent';
import { AgentApiError } from '../infrastructure/agent-api';
import { AgentPanel } from './AgentPanel';

const completed: AgentJob = {
  id: 'job-1', question: '¿Cuántos clientes hay?', state: 'completed',
  created_at: '2026-12-01T10:00:00Z', finished_at: '2026-12-01T10:00:05Z',
  error_code: null, restricted: false,
  result: {
    status: 'answered', reason: null, answer: 'Hay 3 clientes activos.',
    citations: [{ label: 'E1', evidence: { reference: 'aggregate:test', tool: 'contar_clientes', facts: { cantidad: 3 } } }],
    partial_evidence: false, metrics: { total_ms: 5000 },
  },
};

function fakeApi(jobs: AgentJob[] = []): AgentApi {
  return {
    status: vi.fn().mockResolvedValue({ enabled: true }),
    conversations: vi.fn().mockResolvedValue([{ id: 'conv-1', title: 'Consultas' }]),
    create: vi.fn().mockResolvedValue({ id: 'conv-2', title: 'Nueva' }),
    history: vi.fn().mockResolvedValue(jobs),
    enqueue: vi.fn().mockResolvedValue({ id: 'job-new', state: 'pending' }),
  };
}

describe('AgentPanel', () => {
  it('identifica explícitamente el modo demostración', async () => {
    render(<AgentPanel api={fakeApi()} demo onClose={vi.fn()} onAccessLost={vi.fn()} />);
    expect(screen.getByText(/Modo demostración · Datos ficticios/)).toBeInTheDocument();
    await screen.findByText('Consultas');
  });
  it('muestra respuesta y referencias de evidencia', async () => {
    render(<AgentPanel api={fakeApi([completed])} onClose={vi.fn()} onAccessLost={vi.fn()} />);
    expect(await screen.findByText('Hay 3 clientes activos.')).toBeInTheDocument();
    expect(screen.getByText('Fuentes de la respuesta')).toBeInTheDocument();
    expect(screen.getByText('aggregate:test')).toBeInTheDocument();
  });
  it('no presenta resultados restringidos aunque el objeto los contenga', async () => {
    render(<AgentPanel api={fakeApi([{ ...completed, restricted: true }])} onClose={vi.fn()} onAccessLost={vi.fn()} />);
    expect(await screen.findByText('Respuesta no disponible por cambios de autorización.')).toBeInTheDocument();
    expect(screen.queryByText('Hay 3 clientes activos.')).not.toBeInTheDocument();
  });
  it('envía pregunta con identificador idempotente', async () => {
    const api = fakeApi();
    render(<AgentPanel api={api} onClose={vi.fn()} onAccessLost={vi.fn()} />);
    const input = screen.getByLabelText('Pregunta empresarial');
    await waitFor(() => expect(input).toBeEnabled());
    fireEvent.change(input, { target: { value: 'Busca clientes' } });
    fireEvent.click(screen.getByRole('button', { name: 'Enviar' }));
    await waitFor(() => expect(api.enqueue).toHaveBeenCalledWith('conv-1', expect.any(String), 'Busca clientes', expect.any(AbortSignal)));
  });
  it('impide otro envío mientras hay un trabajo activo', async () => {
    render(<AgentPanel api={fakeApi([{ ...completed, state: 'running', result: null }])} onClose={vi.fn()} onAccessLost={vi.fn()} />);
    expect(await screen.findByText('Consultando fuentes autorizadas…')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Enviar' })).toBeDisabled();
  });
  it('notifica pérdida de autorización', async () => {
    const api = fakeApi();
    vi.mocked(api.history).mockRejectedValue(new AgentApiError(403));
    const denied = vi.fn();
    render(<AgentPanel api={api} onClose={vi.fn()} onAccessLost={denied} />);
    await waitFor(() => expect(denied).toHaveBeenCalled());
  });
  it('permite ampliar, reducir y cerrar', async () => {
    const close = vi.fn();
    render(<AgentPanel api={fakeApi()} onClose={close} onAccessLost={vi.fn()} />);
    fireEvent.click(screen.getByRole('button', { name: 'Ampliar panel' }));
    expect(screen.getByRole('button', { name: 'Reducir panel' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Cerrar asistente' }));
    expect(close).toHaveBeenCalled();
  });
});
