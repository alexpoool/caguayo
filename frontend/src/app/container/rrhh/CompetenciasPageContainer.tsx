import { apiClient } from '@/shared/infrastructure/http/api';
import { CompetenciasPage } from '@/features/rrhh/ui/CompetenciasPage';

export function CompetenciasPageContainer() {
  return <CompetenciasPage apiClient={apiClient} />;
}
