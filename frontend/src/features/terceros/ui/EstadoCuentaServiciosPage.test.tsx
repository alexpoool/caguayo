import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

const api = vi.hoisted(() => ({
  getCliente: vi.fn(),
  getMonedas: vi.fn(),
  consultar: vi.fn(),
}));

vi.mock('@/shared/ui/auth', () => ({ useAuth: () => ({ hasFuncionalidad: () => false }) }));

vi.mock('@/services/api', () => ({
  clientesService: { getCliente: api.getCliente },
  monedaService: { getMonedas: api.getMonedas },
  estadoCuentaServiciosService: { consultar: api.consultar },
}));

import { EstadoCuentaServiciosPage } from './EstadoCuentaServiciosPage';

const respuesta = {
  cliente: { id_cliente: 12, nombre: 'Cliente de prueba', nit: '123' },
  filtros: {},
  resumen_por_moneda: [{
    id_moneda: 1, moneda: 'CUP', simbolo_moneda: '$',
    total_facturado: '150.00', total_rectificado: '0.00', total_pagado: '50.00',
    saldo_pendiente: '100.00', saldo_vencido: '100.00',
    antiguedad: { TRAMO_1: '0.00', TRAMO_2: '100.00', TRAMO_3: '0.00', MAS_3: '0.00' },
  }],
  documentos: [{
    id_factura_servicio: 33, codigo_factura: 'FS-0033',
    tipo_documento: 'FACTURA', estado_documental: 'EMITIDA',
    fecha_emision: '2026-10-01', fecha_vencimiento: '2026-11-24',
    importe_original: '150.00', importe_vigente: '150.00',
    pagado: '50.00', saldo_pendiente: '100.00',
    estado_financiero: 'PARCIAL', situacion_vencimiento: 'VENCIDA',
    dias_vencida: 31, tramo_antiguedad: 'TRAMO_2', simbolo_moneda: '$',
  }],
  pagos: [{ id_pago: 8, fecha: '2026-10-05', referencia: 'REF-8', estado: 'APLICADO', monto: '50.00', id_moneda: 1 }],
  movimientos: [{
    id_movimiento: 4, fecha_efectiva: '2026-10-06', tipo: 'ENTRADA',
    concepto: 'Ajuste justificado', monto: '10.00', id_moneda: 1,
    estado: 'PENDIENTE', justificante: 'DOC-4', origen: 'Cliente', destino: 'Cuenta', dias_pendiente: 35, id_usuario_creador: 7,
  }],
  nota: 'Los movimientos pendientes no reducen el saldo.',
};

function renderPage() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={['/clientes/12/estado-cuenta-servicios']}>
        <Routes>
          <Route path="/clientes/:id/estado-cuenta-servicios" element={<EstadoCuentaServiciosPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('EstadoCuentaServiciosPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    api.getCliente.mockResolvedValue(respuesta.cliente);
    api.getMonedas.mockResolvedValue([{ id_moneda: 1, denominacion: 'CUP' }]);
    api.consultar.mockResolvedValue(respuesta);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('presenta resumen, vencimientos, pagos y movimientos', async () => {
    renderPage();

    expect(await screen.findByText('Cliente de prueba · NIT: 123')).toBeInTheDocument();
    expect(screen.getByText('FS-0033')).toBeInTheDocument();
    expect(screen.getByText('31 días')).toBeInTheDocument();
    expect(screen.getByText((_, element) => element?.tagName === 'SUMMARY' && element.textContent?.includes('REF-8') === true)).toBeInTheDocument();
    expect(screen.getByText('Ajuste justificado')).toBeInTheDocument();
    expect(screen.getByText('Pendiente desde hace 35 días')).toBeInTheDocument();
    expect(screen.getByText('Usuario creador')).toBeInTheDocument();
    expect(screen.getByText('Los movimientos pendientes no reducen el saldo.')).toBeInTheDocument();
    expect(screen.getByRole('alert')).toHaveTextContent('El cliente tiene saldos vencidos.');
  });

  it('envía filtros de fechas, moneda, situación y antigüedad al servicio', async () => {
    renderPage();
    await screen.findByText('FS-0033');

    fireEvent.change(screen.getByLabelText('Desde'), { target: { value: '2026-10-01' } });
    fireEvent.change(screen.getByLabelText('Hasta'), { target: { value: '2026-12-31' } });
    fireEvent.change(screen.getByLabelText('Moneda'), { target: { value: '1' } });
    fireEvent.change(screen.getByLabelText('Situación financiera'), { target: { value: 'PARCIAL' } });
    fireEvent.change(screen.getByLabelText('Antigüedad'), { target: { value: 'TRAMO_2' } });
    fireEvent.change(screen.getByLabelText('Tipo de movimiento'), { target: { value: 'SALIDA' } });

    await waitFor(() => {
      expect(api.consultar).toHaveBeenLastCalledWith(12, expect.objectContaining({
        fecha_desde: '2026-10-01',
        fecha_hasta: '2026-12-31',
        id_moneda: 1,
        situacion: 'PARCIAL',
        tramo_antiguedad: 'TRAMO_2',
        tipo_movimiento: 'SALIDA',
      }));
    });
  });

  it('impide consultar cuando los límites configurados no son crecientes', async () => {
    renderPage();
    await screen.findByText('FS-0033');
    const llamadasAntes = api.consultar.mock.calls.length;

    fireEvent.change(screen.getByLabelText('Segundo límite'), { target: { value: '20' } });
    expect(screen.getByRole('alert')).toHaveTextContent('Los límites deben ser positivos y crecientes.');

    await new Promise(resolve => setTimeout(resolve, 30));
    expect(api.consultar).toHaveBeenCalledTimes(llamadasAntes);
  });

  it('exporta el estado consultado a un archivo CSV', async () => {
    const createObjectURL = vi.fn<(obj: Blob) => string>(() => 'blob:estado-cuenta');
    Object.defineProperty(URL, 'createObjectURL', { configurable: true, value: createObjectURL });
    const descargas: string[] = [];
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
      descargas.push(this.download);
    });

    renderPage();
    await screen.findByText('FS-0033');
    fireEvent.click(screen.getByRole('button', { name: /Exportar CSV/i }));

    expect(createObjectURL).toHaveBeenCalledTimes(1);
    expect(createObjectURL.mock.calls[0][0]).toBeInstanceOf(Blob);
    expect(click).toHaveBeenCalledTimes(1);
    expect(descargas).toEqual(['estado-cuenta-servicios-cliente-12.csv']);
  });

  it('invoca la impresión del navegador para generar PDF', async () => {
    const imprimir = vi.spyOn(window, 'print').mockImplementation(() => {});
    renderPage();
    await screen.findByText('FS-0033');
    fireEvent.click(screen.getByRole('button', { name: /Imprimir \/ PDF/i }));
    expect(imprimir).toHaveBeenCalledTimes(1);
  });
});
