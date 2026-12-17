import { useParams } from 'react-router-dom';
import { BadgeCheck } from 'lucide-react';
import { apiClient } from '@/shared/infrastructure/http/api';
import { CompetenciasGestionPanel } from './CompetenciasGestionPanel';

export function CompetenciasEmpleadoPage() {
  const { empleadoId = '' } = useParams<{ empleadoId: string }>();
  const id = Number(empleadoId);

  if (!Number.isInteger(id) || id <= 0) {
    return <p className="p-6 text-sm text-red-600">Empleado no válido.</p>;
  }

  return (
    <div className="space-y-4 p-4 md:p-6">
      <header className="flex items-center gap-3">
        <div className="rounded-xl bg-brand-50 p-3 text-brand-700">
          <BadgeCheck className="h-6 w-6" />
        </div>
        <div>
          <h1 className="text-xl font-bold text-gray-900">Competencias del empleado</h1>
          <p className="text-sm text-gray-500">
            Niveles demostrados, evidencias, historial y análisis de brechas.
          </p>
        </div>
      </header>
      <CompetenciasGestionPanel
        apiClient={apiClient}
        empleadoInicial={id}
        soloEmpleados
      />
    </div>
  );
}
