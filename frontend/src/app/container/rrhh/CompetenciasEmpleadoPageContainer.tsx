import { apiClient } from '@/shared/infrastructure/http/api';
import { CompetenciasEmpleadoPage } from '../../../features/rrhh/ui/CompetenciasEmpleadoPage';

export function CompetenciasEmpleadoPageContainer() {
  return <CompetenciasEmpleadoPage apiClient={apiClient} />;
}
