import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const mocks = vi.hoisted(() => ({ post: vi.fn(), get: vi.fn(), permisos: new Set<string>() }));
vi.mock('@/shared/infrastructure/http/api', () => ({ apiClient: { post: mocks.post, get: mocks.get } }));
vi.mock('@/shared/ui/auth', () => ({ useAuth: () => ({ hasFuncionalidad: (p: string) => mocks.permisos.has(p) }) }));
import { MovimientosClienteAcciones } from './MovimientosClienteAcciones';

function montar() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}><MovimientosClienteAcciones
    clienteId={12} documentos={[{ id_factura_servicio: 33, codigo_factura: 'FS-33' }]}
    pagos={[{ id_pago: 8, referencia: 'P-8' }]}
    monedas={[{ id_moneda: 1, denominacion: 'CUP' }]}
    movimientos={[{ id_movimiento: 4, estado: 'PENDIENTE' }, { id_movimiento: 5, estado: 'CONFIRMADO' }]}
  /></QueryClientProvider>);
}
describe('MovimientosClienteAcciones', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.permisos.clear();
    mocks.post.mockResolvedValue({});
    mocks.get.mockResolvedValue([]);
    vi.spyOn(crypto, 'getRandomValues').mockImplementation((array) => { if (array) new Uint8Array(array.buffer, array.byteOffset, array.byteLength).fill(1); return array; });
  });
  it('no ofrece acciones sin permisos', () => {
    montar();
    expect(screen.queryByRole('button', { name: 'Registrar movimiento' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Confirmar' })).not.toBeInTheDocument();
  });
  it('registra una entrada pendiente con documento, moneda y clave', async () => {
    mocks.permisos.add('clientes.movimientos.crear');
    montar();
    fireEvent.click(screen.getByRole('button', { name: 'Registrar movimiento' }));
    fireEvent.change(screen.getByLabelText('Moneda'), { target: { value: '1' } });
    fireEvent.change(screen.getByLabelText('Factura de servicio'), { target: { value: '33' } });
    fireEvent.change(screen.getByLabelText('Importe'), { target: { value: '10.00' } });
    fireEvent.change(screen.getByLabelText('Concepto'), { target: { value: 'Cobro' } });
    fireEvent.change(screen.getByLabelText('Justificante'), { target: { value: 'DOC-1' } });
    fireEvent.click(screen.getByRole('button', { name: 'Guardar pendiente' }));
    await waitFor(() => expect(mocks.post).toHaveBeenCalledWith('/pagos/movimientos-cliente', expect.objectContaining({
      id_cliente: 12, id_moneda: 1, tipo: 'ENTRADA', id_factura_servicio: 33, monto: '10.00', clave_idempotencia: '01010101010101010101010101010101',
    })));
  });
  it('confirma pendientes y exige motivo para anular confirmados', async () => {
    mocks.permisos.add('clientes.movimientos.confirmar');
    mocks.permisos.add('clientes.movimientos.anular');
    montar();
    fireEvent.click(screen.getByRole('button', { name: 'Confirmar' }));
    fireEvent.click(screen.getByRole('button', { name: 'Aceptar' }));
    await waitFor(() => expect(mocks.post).toHaveBeenCalledWith('/pagos/movimientos-cliente/4/confirmar', {}));
    await screen.findByRole('status');
    fireEvent.click(screen.getByRole('button', { name: 'Anular' }));
    fireEvent.change(screen.getByLabelText('Motivo obligatorio'), { target: { value: 'Corrección' } });
    fireEvent.click(screen.getByRole('button', { name: 'Aceptar' }));
    await waitFor(() => expect(mocks.post).toHaveBeenCalledWith('/pagos/movimientos-cliente/5/anular', { motivo: 'Corrección' }));
  });
  it('rechaza con motivo y consulta el historial', async () => {
    mocks.permisos.add('clientes.movimientos.rechazar');
    mocks.permisos.add('clientes.movimientos.ver');
    montar();
    fireEvent.click(screen.getByRole('button', { name: 'Rechazar' }));
    fireEvent.change(screen.getByLabelText('Motivo obligatorio'), { target: { value: 'Duplicado' } });
    fireEvent.click(screen.getByRole('button', { name: 'Aceptar' }));
    await waitFor(() => expect(mocks.post).toHaveBeenCalledWith('/pagos/movimientos-cliente/4/rechazar', { motivo: 'Duplicado' }));
    await screen.findByRole('status');
    fireEvent.click(screen.getByRole('button', { name: 'Historial #4' }));
    await waitFor(() => expect(mocks.get).toHaveBeenCalledWith('/pagos/movimientos-cliente/4/historial'));
  });
});
