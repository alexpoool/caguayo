import { useState } from 'react';
import { useLocation, useSearchParams } from 'react-router-dom';
import { EmpleadoBackButton } from './EmpleadoBackButton';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import type { CasosUsoRrhh } from '../application/casos-uso';
import type { RrhhContrato } from '../domain/rrhh';
import { EmpleadoContratoFormModal } from './EmpleadoContratoFormModal';
import { PageHeader, Button, Card, CardContent, CardHeader } from '@/shared/ui/components';

export function ContratosPage({ casosUso }: { casosUso: CasosUsoRrhh }) {
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const empleadoFiltro = Number(searchParams.get('empleado_id')) || null;
  const [open, setOpen] = useState(false);
  const [buscar, setBuscar] = useState('');
  const [editing, setEditing] = useState<RrhhContrato | null>(null);
  const qc = useQueryClient();
  const { data: contratos = [], isLoading } = useQuery({
    queryKey: ['rrhh', 'contratos', 'empleado', empleadoFiltro],
    queryFn: () => casosUso.listarContratos({ limit: 500, empleado_id: empleadoFiltro ?? undefined }),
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
  const contratosFiltrados = contratos.filter(c => [c.empleado_nombre, c.empleado_codigo, c.puesto_nombre, c.tipo_contrato_nombre].some(v => (v || '').toLowerCase().includes(buscar.trim().toLowerCase())));
  const empleadoActual = empleados.find(e => e.id === empleadoFiltro);
  const save = useMutation({
    mutationFn: async (data: { empleado: import('../domain/rrhh').RrhhEmpleadoCreate | null; empleadoId: number | null; contrato: import('../domain/rrhh').RrhhContratoCreate }) => {
      if (editing) return casosUso.actualizarContrato(editing.id_contrato, data.contrato);
      if (data.empleadoId) return casosUso.crearContrato(data.empleadoId, data.contrato);
      if (data.empleado) return casosUso.crearEmpleadoConContrato({ empleado: data.empleado, contrato: data.contrato });
      throw new Error('Selecciona un empleado o completa los datos personales');
    },
    onSuccess: () => {
      toast.success('Contrato guardado correctamente');
      setOpen(false);
      setEditing(null);
      qc.invalidateQueries({ queryKey: ['rrhh', 'contratos'] });
      qc.invalidateQueries({ queryKey: ['rrhh', 'empleados'] });
    },
    onError: (e: unknown) => toast.error(e instanceof Error ? e.message : 'No se pudo guardar'),
  });
  return <div className="space-y-4">
    <PageHeader
      title="Contratos laborales"
      subtitle={<span>Historial, vigencias y renovaciones por empleado.{empleadoFiltro ? <span className="ml-2 font-medium text-brand-700">Empleado: {empleadoActual ? `${empleadoActual.apellido}, ${empleadoActual.nombre}` : `#${empleadoFiltro}`}</span> : null}</span>}
      actions={<div className="flex items-center gap-2">{empleadoFiltro && <EmpleadoBackButton />}<Button onClick={() => { setEditing(null); setOpen(true); }}>Nuevo contrato</Button></div>}
    />
    <div className="relative max-w-md"><input aria-label="Buscar contratos" className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm" placeholder="Buscar contrato o empleado..." value={buscar} onChange={e => setBuscar(e.target.value)} /></div>
    <Card><CardHeader><h2 className="font-semibold">Historial de contratos</h2></CardHeader>
      <CardContent><div className="overflow-x-auto">
        <table className="w-full text-sm"><thead><tr className="border-b text-left">
          <th className="p-2">Empleado</th><th className="p-2">Puesto</th><th className="p-2">Departamento</th><th className="p-2">Tipo</th><th className="p-2">Inicio</th>
          <th className="p-2">Fin</th><th className="p-2">Salario</th><th className="p-2">Estado</th><th className="p-2">Acciones</th>
        </tr></thead><tbody>
          {isLoading ? <tr><td className="p-4" colSpan={9}>Cargando contratos…</td></tr> :
            contratosFiltrados.map(c => <tr key={c.id_contrato} className="border-b">
              <td className="p-2"><strong>{c.empleado_nombre}</strong><div className="text-xs text-gray-500">{c.empleado_codigo}</div></td>
              <td className="p-2">{c.puesto_nombre ?? c.puesto_descripcion ?? '—'}</td><td className="p-2">{c.departamento_nombre ?? '—'}</td><td className="p-2">{c.tipo_contrato_nombre ?? '—'}</td><td className="p-2">{c.fecha_inicio}</td>
              <td className="p-2">{c.fecha_fin ?? 'Vigente'}</td>
              <td className="p-2">{c.salario == null ? '—' : Number(c.salario).toFixed(2)}</td>
              <td className="p-2 capitalize">{c.estado}</td><td className="p-2"><Button size="sm" variant="outline" onClick={() => { setEditing(c); setOpen(true); }}>Editar</Button></td>
            </tr>)}
          {!isLoading && contratosFiltrados.length === 0 && <tr><td colSpan={9} className="p-6 text-center text-gray-500">No hay contratos registrados.</td></tr>}
        </tbody></table>
      </div></CardContent>
    </Card>
    <EmpleadoContratoFormModal key={editing?.id_contrato ?? (open ? 'new' : 'closed')} open={open} onClose={() => { setOpen(false); setEditing(null); }}
      saving={save.isPending} empleados={empleados} departamentos={departamentos}
      puestos={puestos} tiposContrato={tiposContrato} titulo={editing ? 'Editar contrato' : 'Nuevo contrato o renovación'} initial={editing ?? undefined} empleadoInicialId={empleadoFiltro ?? undefined}
      onSubmit={data => save.mutate(data)} />
  </div>;
}
