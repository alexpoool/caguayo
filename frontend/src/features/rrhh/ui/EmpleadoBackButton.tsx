import { useLocation, useNavigate } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';

type EstadoNavegacionEmpleado = {
  rrhhEmpleadoReturnTo?: unknown;
};

/** Botón compacto para regresar al contexto del expediente del empleado. */
export function EmpleadoBackButton() {
  const location = useLocation();
  const navigate = useNavigate();
  const state = location.state as EstadoNavegacionEmpleado | null;
  const candidato = state?.rrhhEmpleadoReturnTo;
  const destino =
    typeof candidato === 'string' &&
    (candidato === '/rrhh/empleados' ||
      candidato.startsWith('/rrhh/empleados?') ||
      candidato.startsWith('/rrhh/empleados/'))
      ? candidato
      : '/rrhh/empleados';

  return (
    <button
      type="button"
      title="Volver a empleados"
      aria-label="Volver a empleados"
      onClick={() => navigate(destino, { replace: true })}
      className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-gray-300 bg-white text-gray-600 transition-colors hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500"
    >
      <ArrowLeft className="h-4 w-4" aria-hidden="true" />
    </button>
  );
}
