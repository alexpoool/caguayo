import { describe, expect, it } from 'vitest';
import { FUNCIONALIDADES_POR_MODULO } from './rutas';

describe('catálogo de funcionalidades por módulo', () => {
  it('mantiene departamentos y puestos dentro del módulo RRHH', () => {
    expect(FUNCIONALIDADES_POR_MODULO.rrhh).toContain('rrhh_departamentos');
    expect(FUNCIONALIDADES_POR_MODULO.rrhh).toContain('rrhh_puestos');
    expect(FUNCIONALIDADES_POR_MODULO.administracion).not.toContain('rrhh_departamentos');
    expect(FUNCIONALIDADES_POR_MODULO.administracion).not.toContain('rrhh_puestos');
  });

  it('mantiene clientes y proveedores exclusivamente en Terceros', () => {
    expect(FUNCIONALIDADES_POR_MODULO.terceros).toContain('clientes');
    expect(FUNCIONALIDADES_POR_MODULO.terceros).toContain('proveedores');
    expect(FUNCIONALIDADES_POR_MODULO.venta).not.toContain('clientes');
    expect(FUNCIONALIDADES_POR_MODULO.compra).not.toContain('proveedores');
    expect(FUNCIONALIDADES_POR_MODULO.venta).not.toContain('reporte_clientes');
    expect(FUNCIONALIDADES_POR_MODULO.compra).not.toContain('reporte_proveedores');
  });
});
