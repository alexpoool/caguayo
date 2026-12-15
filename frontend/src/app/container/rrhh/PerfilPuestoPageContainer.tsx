import { useParams } from 'react-router-dom';
import { apiClient } from '@/shared/infrastructure/http/api';
import { PerfilPuestoPage } from '@/features/rrhh/ui/PerfilPuestoPage';

export function PerfilPuestoPageContainer() {
  const { puestoId = '' } = useParams<{ puestoId: string }>();
  const id = Number(puestoId);
  if (!Number.isInteger(id) || id <= 0) return <p className="p-6 text-sm text-red-600">Puesto no válido.</p>;
  return <PerfilPuestoPage apiClient={apiClient} puestoId={id} />;
}
