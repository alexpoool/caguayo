import { useParams } from 'react-router-dom';
import { PageHeader } from '@/shared/ui/components';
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
      <PageHeader
        title={<span className="inline-flex items-center gap-2"><BadgeCheck className="h-5 w-5 text-brand-600" />Competencias del empleado</span>}
        subtitle="Niveles demostrados, evidencias, historial y análisis de brechas."
      />
      <CompetenciasGestionPanel
        apiClient={apiClient}
        empleadoInicial={id}
        soloEmpleados
      />
    </div>
  );
}
