import { lazy, Suspense } from 'react';
import { useSearchParams } from 'react-router-dom';
import { PagosProyectoPage } from '../../../features/proyectos/ui/PagosProyectoPage';
import { PagoDetallePage } from '../../../features/pagos/ui/PagoDetallePage';
import { DevolucionPagoPage } from '../../../features/pagos/ui/DevolucionPagoPage';

const ProyectosListado = lazy(async () => {
  const [page, casos] = await Promise.all([
    import('../../../features/proyectos/ui/ProyectosPage'),
    import('./casos-uso'),
  ]);
  const ProyectosPage = page.ProyectosPage;
  return {
    default: () => <ProyectosPage casosUso={casos.casosUsoProyectos} />,
  };
});

export function ProyectosPageContainer() {
  const [searchParams, setSearchParams] = useSearchParams();
  const vista = searchParams.get('vista');
  const idPago = Number(searchParams.get('id'));
  const volverPagos = () => setSearchParams({ vista: 'pagos' });

  if (vista === 'devolucion' && idPago > 0) {
    return <DevolucionPagoPage idPago={idPago} onBack={volverPagos} />;
  }
  if (vista === 'pago' && idPago > 0) {
    return <PagoDetallePage idPago={idPago} onBack={volverPagos} />;
  }
  if (['pagos', 'historial-pagos'].includes(vista || '')) {
    return <PagosProyectoPage />;
  }

  return (
    <Suspense fallback={<div className="p-6 text-sm text-gray-500">Cargando proyectos…</div>}>
      <ProyectosListado />
    </Suspense>
  );
}
