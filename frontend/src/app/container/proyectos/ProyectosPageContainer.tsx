import { lazy, Suspense } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { PagosProyectoPage } from '../../../features/proyectos/ui/PagosProyectoPage';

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
  if (searchParams.get('vista') === 'pagos') {
    return <PagosProyectoPage />;
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Link
          to="/proyectos/proyectos?vista=pagos"
          className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-brand-700"
        >
          Pagos de proyectos
        </Link>
      </div>
      <Suspense fallback={<div className="p-6 text-sm text-gray-500">Cargando proyectos…</div>}>
        <ProyectosListado />
      </Suspense>
    </div>
  );
}
