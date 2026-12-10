import { apiClient } from '@/shared/infrastructure/http/api';
import { CapacitacionPage } from '@/features/rrhh/ui/CapacitacionPage';

export function CapacitacionPageContainer() {
  return <CapacitacionPage apiClient={apiClient} />;
}
