import { Link, useSearchParams } from 'react-router-dom';
import { ProyectosPage } from '../../../features/proyectos/ui/ProyectosPage';
import { PagosProyectoPage } from '../../../features/proyectos/ui/PagosProyectoPage';
import { casosUsoProyectos } from './casos-uso';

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
      <ProyectosPage casosUso={casosUsoProyectos} />
    </div>
  );
}
