import { lazy, Suspense } from 'react';
import { useSearchParams } from 'react-router-dom';
import { PagosProyectoPage } from '../../../features/proyectos/ui/PagosProyectoPage';

const PagosFacturaServicioLegacy = lazy(() =>
  import('./PagosFacturaServicioLegacyContainer').then((module) => ({
    default: module.PagosFacturaServicioLegacyContainer,
  })),
);

export function PagosFacturaServicioPageContainer() {
  const [searchParams] = useSearchParams();
  if (searchParams.has('factura')) {
    return (
      <Suspense fallback={<div className="p-6 text-sm text-gray-500">Cargando pagos de factura…</div>}>
        <PagosFacturaServicioLegacy />
      </Suspense>
    );
  }
  return <PagosProyectoPage />;
}
