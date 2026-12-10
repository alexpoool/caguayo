import { describe, expect, it } from 'vitest';
import { FUNCIONALIDADES_POR_MODULO } from './rutas';

describe('catálogo de funcionalidades por módulo', () => {
  it('mantiene clientes y proveedores exclusivamente en Terceros', () => {
    expect(FUNCIONALIDADES_POR_MODULO.terceros).toContain('clientes');
    expect(FUNCIONALIDADES_POR_MODULO.terceros).toContain('proveedores');
    expect(FUNCIONALIDADES_POR_MODULO.venta).not.toContain('clientes');
    expect(FUNCIONALIDADES_POR_MODULO.compra).not.toContain('proveedores');
    expect(FUNCIONALIDADES_POR_MODULO.venta).not.toContain('reporte_clientes');
    expect(FUNCIONALIDADES_POR_MODULO.compra).not.toContain('reporte_proveedores');
  });
});
