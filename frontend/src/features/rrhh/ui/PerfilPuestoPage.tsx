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
      <CompetenciasGestionPanel apiClient={apiClient} puestoInicial={puestoId} soloPerfiles />
    </div>
  );
}
