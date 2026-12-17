import { describe, expect, it } from 'vitest';
import {
  cargarAdministracion,
  cargarAdministracionHome,
  cargarCompra,
  cargarDashboard,
  cargarDj08,
  cargarInventario,
  cargarProyectosEtapas,
  cargarProyectosHome,
  cargarProyectosListado,
  cargarProyectosServicios,
  cargarReportes,
  cargarRrhhCatalogos,
  cargarRrhhCompetencias,
  cargarRrhhDepartamentos,
  cargarRrhhPuestos,
  cargarRrhhPerfilPuesto,
  cargarRrhhEvaluacionDetalle,
  cargarRrhhEvaluaciones,
  cargarRrhhHome,
  cargarRrhhNomina,
  cargarRrhhNominaDetalle,
  cargarRrhhPagoResultadoNuevo,
  cargarRrhhPagosResultado,
  cargarRuta,
  cargarTerceros,
  cargarVentaHome,
  cargarVentas,
  RUTAS_PRECARGA_INICIAL,
} from './cargadores';

describe('cargarRuta', () => {
  it('resuelve la ruta exacta de cada módulo', () => {
    expect(cargarRuta('/dashboard')).toBe(cargarDashboard);
    expect(cargarRuta('/movimientos')).toBe(cargarInventario);
    expect(cargarRuta('/productos')).toBe(cargarInventario);
    expect(cargarRuta('/clientes')).toBe(cargarTerceros);
    expect(cargarRuta('/compra')).toBe(cargarCompra);
    expect(cargarRuta('/ventas/facturas')).toBe(cargarVentas);
    expect(cargarRuta('/reportes')).toBe(cargarReportes);
    expect(cargarRuta('/dj08')).toBe(cargarDj08);
  });

  it('carga el chunk correcto en las rutas de proveedores de Terceros', () => {
    expect(cargarRuta('/terceros/proveedores')).toBe(cargarTerceros);
    expect(cargarRuta('/terceros/cuentas')).toBe(cargarTerceros);
    expect(cargarRuta('/terceros/convenios')).toBe(cargarCompra);
    expect(cargarRuta('/terceros/liquidaciones')).toBe(cargarCompra);
    expect(cargarRuta('/terceros/anexos')).toBe(cargarCompra);
  });

  it('carga solo la página de proyectos pedida', () => {
    expect(cargarRuta('/proyectos/etapas')).toBe(cargarProyectosEtapas);
    expect(cargarRuta('/proyectos/servicios')).toBe(cargarProyectosServicios);
    expect(cargarRuta('/proyectos/desconocida')).toBe(cargarProyectosListado);
  });

  it('resuelve departamentos, puestos y perfil por puesto en RRHH', () => {
    expect(cargarRuta('/rrhh/departamentos')).toBe(cargarRrhhDepartamentos);
    expect(cargarRuta('/rrhh/puestos')).toBe(cargarRrhhPuestos);
    expect(cargarRuta('/rrhh/puestos?departamento_id=7')).toBe(cargarRrhhPuestos);
    expect(cargarRuta('/rrhh/puestos/15/competencias')).toBe(cargarRrhhPerfilPuesto);
  });

  it('distingue rutas de RRHH con identificadores', () => {
    expect(cargarRuta('/rrhh/nomina')).toBe(cargarRrhhNomina);
    expect(cargarRuta('/rrhh/nomina/12')).toBe(cargarRrhhNominaDetalle);
    expect(cargarRuta('/rrhh/evaluaciones')).toBe(cargarRrhhEvaluaciones);
    expect(cargarRuta('/rrhh/evaluaciones/9')).toBe(
      cargarRrhhEvaluacionDetalle,
    );
    expect(cargarRuta('/rrhh/pagos-resultado')).toBe(cargarRrhhPagosResultado);
    expect(cargarRuta('/rrhh/pagos-resultado/nuevo')).toBe(
      cargarRrhhPagoResultadoNuevo,
    );
  });

  it('prefiere el prefijo más específico', () => {
    // Los reportes alojados en otros módulos cargan el chunk de reportes.
    expect(cargarRuta('/inventario/existencias')).toBe(cargarReportes);
    expect(cargarRuta('/compra/resumen-liquidaciones')).toBe(cargarReportes);
    expect(cargarRuta('/proyectos/registro-proyectos')).toBe(cargarReportes);
    expect(cargarRuta('/terceros/registro-clientes')).toBe(cargarReportes);
    // Las rutas antiguas de Compra redirigen a Terceros y no precargan su chunk.
    expect(cargarRuta('/compra/clientes')).toBe(cargarCompra);
    expect(cargarRuta('/compra/proveedores')).toBe(cargarCompra);
    expect(cargarRuta('/compra/cuentas')).toBe(cargarCompra);
    // El catálogo maestro de competencias usa su pantalla independiente.
    expect(cargarRuta('/configuracion/rrhh/competencias')).toBe(
      cargarRrhhCompetencias,
    );
    // Los demás catálogos de RRHH se sirven desde Administración.
    expect(cargarRuta('/configuracion/rrhh/departamentos')).toBe(
      cargarRrhhCatalogos,
    );
    expect(cargarRuta('/configuracion/usuarios')).toBe(cargarAdministracion);
  });

  it('resuelve las homes de módulo y las rutas con anidamiento', () => {
    expect(cargarRuta('/venta')).toBe(cargarVentaHome);
    expect(cargarRuta('/proyecto')).toBe(cargarProyectosHome);
    expect(cargarRuta('/administracion')).toBe(cargarAdministracionHome);
    expect(cargarRuta('/rrhh')).toBe(cargarRrhhHome);
    expect(cargarRuta('/clientes/42')).toBe(cargarTerceros);
  });

  it('ignora query string y hash', () => {
    expect(cargarRuta('/ventas/facturas?pagina=2')).toBe(cargarVentas);
    expect(cargarRuta('/proyectos/etapas#tarea-3')).toBe(
      cargarProyectosEtapas,
    );
  });

  it('devuelve null para rutas sin módulo asociado', () => {
    expect(cargarRuta('/')).toBeNull();
    expect(cargarRuta('/perfil')).toBeNull();
    expect(cargarRuta('/login')).toBeNull();
    expect(cargarRuta('/desconocida')).toBeNull();
  });

  it('no confunde prefijos parciales', () => {
    // `/clientesalgo` no es una subruta de `/clientes`.
    expect(cargarRuta('/clientesalgo')).toBeNull();
    expect(cargarRuta('/productosx')).toBeNull();
  });

  it('solo precarga rutas que tienen cargador', () => {
    for (const ruta of RUTAS_PRECARGA_INICIAL) {
      expect(cargarRuta(ruta)).not.toBeNull();
    }
  });
});
