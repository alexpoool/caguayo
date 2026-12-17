import { BookOpen } from 'lucide-react';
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
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="rounded-xl bg-brand-50 p-3 text-brand-700"><BookOpen className="h-6 w-6" /></div>
        <div>
          <h1 className="text-xl font-bold text-gray-900">Competencias del puesto</h1>
          <p className="text-sm text-gray-500">Competencias y niveles requeridos para el puesto.</p>
        </div>
      </header>
      <CompetenciasGestionPanel apiClient={apiClient} puestoInicial={puestoId} soloPerfiles />
    </div>
  );
}
