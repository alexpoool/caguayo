import { describe, expect, it } from 'vitest';
import { FUNCIONALIDADES_POR_MODULO, moduloDeRuta, obtenerRuta, puedeAccederRuta } from './rutas';

describe('ubicación del catálogo maestro de competencias', () => {
  it('lo ubica en Administración y exige el permiso centralizado de catálogos RRHH', () => {
    expect(moduloDeRuta('/configuracion/rrhh/competencias')).toBe('administracion');
    expect(obtenerRuta('/configuracion/rrhh/competencias')?.funcionalidades).toEqual(['rrhh_catalogos']);
    expect(puedeAccederRuta('/configuracion/rrhh/competencias', (f) => f === 'rrhh_catalogos')).toBe(true);
    expect(puedeAccederRuta('/configuracion/rrhh/competencias', (f) => f === 'rrhh_competencias')).toBe(false);
  });

  it('mantiene la ruta antigua como alias protegido por el permiso de catálogos', () => {
    expect(moduloDeRuta('/rrhh/competencias')).toBe('administracion');
    expect(puedeAccederRuta('/rrhh/competencias', (f) => f === 'rrhh_catalogos')).toBe(true);
  });

  it('no concede acceso al módulo RRHH únicamente por administrar el catálogo', () => {
    expect(FUNCIONALIDADES_POR_MODULO.rrhh).not.toContain('rrhh_competencias');
  });
});
