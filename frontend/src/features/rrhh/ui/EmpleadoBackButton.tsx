import { useLocation, useNavigate } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { Button } from '@/shared/ui/components';

type EstadoNavegacionEmpleado = {
  rrhhEmpleadoReturnTo?: unknown;
};

/** Regresa al listado que abrió la opción, o al listado de empleados si se abrió directamente. */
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
    <Button
      type="button"
      size="sm"
      variant="outline"
      className="gap-2"
      onClick={() => navigate(destino, { replace: true })}
    >
      <ArrowLeft className="h-4 w-4" />
      Atrás
    </Button>
  );
}
