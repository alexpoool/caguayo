import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import type { CasosUsoRrhh } from '../application/casos-uso';
import { EmpleadoContratoFormModal } from './EmpleadoContratoFormModal';
import { Button, Card, CardContent, CardHeader } from '@/shared/ui/components';

export function ContratosPage({ casosUso }: { casosUso: CasosUsoRrhh }) {
  const [open, setOpen] = useState(false);
  const qc = useQueryClient();
  const { data: contratos = [], isLoading } = useQuery({
    queryKey: ['rrhh', 'contratos'],
    queryFn: () => casosUso.listarContratos({ limit: 500 }),
  });
  const { data: empleados = [] } = useQuery({
    queryKey: ['rrhh', 'empleados', 'selector-contratos'],
    queryFn: () => casosUso.listarEmpleados({ limit: 500 }),
  });
  const { data: departamentos = [] } = useQuery({
    queryKey: ['rrhh', 'departamentos', 'selector-contratos'],
    queryFn: () => casosUso.listarDepartamentos({ limit: 500, activo: true }),
  });
  const { data: puestos = [] } = useQuery({
    queryKey: ['rrhh', 'puestos', 'selector-contratos'],
    queryFn: () => casosUso.listarPuestos({ limit: 500, activo: true }),
  });
  const { data: tiposContrato = [] } = useQuery({
    queryKey: ['rrhh', 'catalogos', 'tipos-contrato', 'selector-contratos'],
    queryFn: () => casosUso.listarTiposContrato({ limit: 500, activo: true }),
  });
  const save = useMutation({
    mutationFn: async (data: { empleado: import('../domain/rrhh').RrhhEmpleadoCreate | null; empleadoId: number | null; contrato: import('../domain/rrhh').RrhhContratoCreate }) => {
      if (data.empleadoId) return casosUso.crearContrato(data.empleadoId, data.contrato);
      if (data.empleado) return casosUso.crearEmpleadoConContrato({ empleado: data.empleado, contrato: data.contrato });
      throw new Error('Selecciona un empleado o completa los datos personales');
    },
    onSuccess: () => {
      toast.success('Contrato guardado correctamente');
      setOpen(false);
      qc.invalidateQueries({ queryKey: ['rrhh', 'contratos'] });
      qc.invalidateQueries({ queryKey: ['rrhh', 'empleados'] });
    },
    onError: (e: unknown) => toast.error(e instanceof Error ? e.message : 'No se pudo guardar'),
  });
  return <div className="space-y-4">
    <header className="flex flex-wrap items-center justify-between gap-3">
      <div><h1 className="text-xl font-bold">Contratos laborales</h1>
        <p className="text-sm text-gray-500">Historial, vigencias y renovaciones por empleado.</p></div>
      <Button onClick={() => setOpen(true)}>Nuevo contrato</Button>
    </header>
    <Card><CardHeader><h2 className="font-semibold">Historial de contratos</h2></CardHeader>
      <CardContent><div className="overflow-x-auto">
        <table className="w-full text-sm"><thead><tr className="border-b text-left">
          <th className="p-2">Empleado</th><th className="p-2">Puesto</th><th className="p-2">Inicio</th>
          <th className="p-2">Fin</th><th className="p-2">Salario</th><th className="p-2">Estado</th>
        </tr></thead><tbody>
          {isLoading ? <tr><td className="p-4" colSpan={6}>Cargando contratos…</td></tr> :
            contratos.map(c => <tr key={c.id_contrato} className="border-b">
              <td className="p-2"><strong>{c.empleado_nombre}</strong><div className="text-xs text-gray-500">{c.empleado_codigo}</div></td>
              <td className="p-2">{c.puesto_nombre ?? '—'}</td><td className="p-2">{c.fecha_inicio}</td>
              <td className="p-2">{c.fecha_fin ?? 'Vigente'}</td>
              <td className="p-2">{c.salario == null ? '—' : Number(c.salario).toFixed(2)}</td>
              <td className="p-2 capitalize">{c.estado}</td>
            </tr>)}
          {!isLoading && contratos.length === 0 && <tr><td colSpan={6} className="p-6 text-center text-gray-500">No hay contratos registrados.</td></tr>}
        </tbody></table>
      </div></CardContent>
    </Card>
    <EmpleadoContratoFormModal open={open} onClose={() => setOpen(false)}
      saving={save.isPending} empleados={empleados} departamentos={departamentos}
      puestos={puestos} tiposContrato={tiposContrato} titulo="Nuevo contrato o renovación"
      onSubmit={data => save.mutate(data)} />
  </div>;
}
