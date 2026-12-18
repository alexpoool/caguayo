import { lazy, Suspense } from 'react';
import { useSearchParams } from 'react-router-dom';
import { PagosProyectoPage } from '../../../features/proyectos/ui/PagosProyectoPage';
import { HistorialPagosProyectoPage } from '../../../features/proyectos/ui/HistorialPagosProyectoPage';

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
  const [searchParams] = useSearchParams();
  if (searchParams.get('vista') === 'historial-pagos') {
    return <HistorialPagosProyectoPage />;
  }
  if (searchParams.get('vista') === 'pagos') {
    return <PagosProyectoPage />;
  }

  return (
    <Suspense fallback={<div className="p-6 text-sm text-gray-500">Cargando proyectos…</div>}>
      <ProyectosListado />
    </Suspense>
  );
}
