import { lazy, Suspense } from 'react';
import { useSearchParams } from 'react-router-dom';
import { PagosProyectoPage } from '../../../features/proyectos/ui/PagosProyectoPage';
import { PagoDetallePage } from '../../../features/pagos/ui/PagoDetallePage';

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
  if (searchParams.get('vista') === 'pago' && Number(searchParams.get('id')) > 0) {
    return <PagoDetallePage idPago={Number(searchParams.get('id'))} onBack={() => setSearchParams({ vista: 'pagos' })} />;
  }
  if (['pagos', 'historial-pagos'].includes(searchParams.get('vista') || '')) {
    return <PagosProyectoPage />;
  }

  return (
    <Suspense fallback={<div className="p-6 text-sm text-gray-500">Cargando proyectos…</div>}>
      <ProyectosListado />
    </Suspense>
  );
}
