import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { HistorialVersionesFacturaServicio } from './HistorialVersionesFacturaServicio';
import type { CasosUsoProyectos } from '../application/casos-uso';

describe('HistorialVersionesFacturaServicio', () => {
  it('muestra versiones y permite comparar dos snapshots', async () => {
    const versionesFacturaServicio = vi.fn().mockResolvedValue([
      {
        id_factura_version: 11,
        numero_version: 1,
        snapshot: { cabecera: { importe: '100.00' } },
        tipo_evento: 'CREACION_PREFACTURA',
        creado_en: '2026-12-24T10:00:00Z',
        motivo: 'Creación inicial',
      },
      {
        id_factura_version: 12,
        numero_version: 2,
        snapshot: { cabecera: { importe: '120.00' } },
        tipo_evento: 'MODIFICACION_PREFACTURA',
        creado_en: '2026-12-24T11:00:00Z',
        motivo: 'Ajuste autorizado',
      },
    ]);
    const compararVersionesFacturaServicio = vi.fn().mockResolvedValue({
      desde: 1,
      hasta: 2,
      diferencias: {
        importe: { anterior: '100.00', nuevo: '120.00' },
      },
    });
    const casosUso = {
      versionesFacturaServicio,
      compararVersionesFacturaServicio,
    } as unknown as CasosUsoProyectos;

    render(
      <HistorialVersionesFacturaServicio facturaId={45} casosUso={casosUso} />,
    );

    expect(await screen.findByText('CREACION_PREFACTURA')).toBeTruthy();
    expect(screen.getByText('MODIFICACION_PREFACTURA')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Comparar' }));

    await waitFor(() => {
      expect(compararVersionesFacturaServicio).toHaveBeenCalledWith(45, 1, 2);
    });
    expect(await screen.findByText(/Diferencias entre versión 1 y 2/)).toBeTruthy();
    expect(screen.getByText('100.00')).toBeTruthy();
    expect(screen.getByText('120.00')).toBeTruthy();
  });
});
