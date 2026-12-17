import { useParams } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { BadgeCheck, RefreshCw } from 'lucide-react';
import { Button, PageHeader } from '@/shared/ui/components';
import { CompetenciasGestionPanel } from './CompetenciasGestionPanel';
import { EmpleadoBackButton } from './EmpleadoBackButton';

type Api = {
  get<T>(path: string, params?: Record<string, unknown>): Promise<T>;
  post<T = unknown>(path: string, body?: unknown): Promise<T>;
  put<T = unknown>(path: string, body: unknown): Promise<T>;
  delete<T = unknown>(path: string): Promise<T>;
};

type ResultadoSincronizacion = {
  asignadas: number;
  nuevas: number;
  conservadas: number;
  desactivadas: number;
  perfil_id: number | null;
};

export function CompetenciasEmpleadoPage({ apiClient }: { apiClient: Api }) {
  const { empleadoId = '' } = useParams<{ empleadoId: string }>();
  const queryClient = useQueryClient();
  const id = Number(empleadoId);

  const sincronizar = useMutation({
    mutationFn: () =>
      apiClient.post<ResultadoSincronizacion>(
        `/rrhh/competencias/empleados/${id}/sincronizar-puesto`,
        {},
      ),
    onSuccess: (resultado) => {
      void queryClient.invalidateQueries({ queryKey: ['rrhh', 'competencias'] });
      const resumen = [
        `${resultado.nuevas} nuevas`,
        `${resultado.conservadas} conservadas`,
        `${resultado.desactivadas} desactivadas`,
      ].join(', ');
      toast.success(`Competencias sincronizadas: ${resumen}.`);
    },
    onError: (error: Error) => {
      toast.error(error.message || 'No se pudieron sincronizar las competencias.');
    },
  });

  if (!Number.isInteger(id) || id <= 0) {
    return <p className="p-6 text-sm text-red-600">Empleado no válido.</p>;
  }

  return (
    <div className="space-y-4 p-4 md:p-6">
      <PageHeader
        title={<span className="inline-flex items-center gap-2"><BadgeCheck className="h-5 w-5 text-brand-600" />Competencias del empleado</span>}
        subtitle="Niveles demostrados, evidencias, historial y análisis de brechas."
        actions={
          <div className="flex flex-wrap items-center gap-2">
          <EmpleadoBackButton />
          <Button
            type="button"
            variant="outline"
            disabled={sincronizar.isPending}
            onClick={() => sincronizar.mutate()}
            className="gap-2"
          >
            <RefreshCw className={`h-4 w-4 ${sincronizar.isPending ? 'animate-spin' : ''}`} />
            {sincronizar.isPending ? 'Sincronizando…' : 'Sincronizar competencias'}
          </Button>
          </div>
        }
      />
      <CompetenciasGestionPanel
        apiClient={apiClient}
        empleadoInicial={id}
        soloEmpleados
      />
    </div>
  );
}
