import { BookOpen } from 'lucide-react';
import { PageHeader } from '@/shared/ui/components';
import { CompetenciasGestionPanel } from './CompetenciasGestionPanel';

type Api = {
  get<T>(path: string, params?: Record<string, unknown>): Promise<T>;
  post<T = unknown>(path: string, body?: unknown): Promise<T>;
  put<T = unknown>(path: string, body: unknown): Promise<T>;
  delete<T = unknown>(path: string): Promise<T>;
};

export function PerfilPuestoPage({ apiClient, puestoId }: { apiClient: Api; puestoId: number }) {
  return (
    <div className="space-y-4 p-4 md:p-6">
      <PageHeader
        title={<span className="inline-flex items-center gap-2"><BookOpen className="h-5 w-5 text-brand-600" />Competencias del puesto</span>}
        subtitle="Competencias y niveles requeridos para el puesto."
      />
      <CompetenciasGestionPanel apiClient={apiClient} puestoInicial={puestoId} soloPerfiles />
    </div>
  );
}
