import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { CalendarX, Check, X, Pencil, Search, Ban, Loader2 } from 'lucide-react';
import { apiClient } from '@/shared/infrastructure/http/api';
import { rrhhService } from '@/services/rrhh';
import type { RrhhAusencia, RrhhAusenciaEmpleado, RrhhAusenciaEmpleadoCreate, RrhhEmpleadoListado } from '@/types/rrhh';
import { Button, Input, Label, Modal, CreateButton, Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from '@/shared/ui/components';

type FormState = {
  id_empleado: number | null;
  id_ausencia: number | null;
  fecha_inicio: string;
  fecha_fin: string;
  porciento_a_descontar: string;
  justificacion: string;
  observaciones: string;
};
const FORM_INICIAL: FormState = {
  id_empleado: null, id_ausencia: null, fecha_inicio: '', fecha_fin: '',
  porciento_a_descontar: '', justificacion: '', observaciones: '',
};
const ESTADOS = ['pendiente', 'aprobada', 'rechazada', 'anulada'] as const;
const etiquetaEstado: Record<string, string> = {
  pendiente: 'Pendiente', aprobada: 'Aprobada', rechazada: 'Rechazada', anulada: 'Anulada',
};
const colorEstado: Record<string, string> = {
  pendiente: 'bg-amber-100 text-amber-800', aprobada: 'bg-green-100 text-green-800',
  rechazada: 'bg-red-100 text-red-800', anulada: 'bg-gray-100 text-gray-600',
};

export function AusenciasPage() {
  const queryClient = useQueryClient();
  const [buscar, setBuscar] = useState('');
  const [estado, setEstado] = useState('todos');
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<RrhhAusenciaEmpleado | null>(null);
  const [form, setForm] = useState<FormState>(FORM_INICIAL);

  const ausenciasQuery = useQuery({
    queryKey: ['rrhh', 'ausencias', buscar, estado],
    queryFn: () => apiClient.get<RrhhAusenciaEmpleado[]>('/rrhh/ausencias', {
      limit: 500, buscar: buscar || undefined, estado: estado === 'todos' ? undefined : estado,
    }),
  });
  const empleadosQuery = useQuery({
    queryKey: ['rrhh', 'ausencias', 'empleados'],
    queryFn: () => rrhhService.listarEmpleados({ limit: 500, activo: true }),
  });
  const motivosQuery = useQuery({
    queryKey: ['rrhh', 'catalogos', 'ausencias', 'activos'],
    queryFn: () => apiClient.get<RrhhAusencia[]>('/rrhh/catalogos/ausencias', { limit: 500, activo: true }),
  });

  const invalidar = () => queryClient.invalidateQueries({ queryKey: ['rrhh', 'ausencias'] });
  const guardar = useMutation({
    mutationFn: async () => {
      const payload: RrhhAusenciaEmpleadoCreate = {
        id_empleado: form.id_empleado!, id_ausencia: form.id_ausencia!,
        fecha_inicio: form.fecha_inicio, fecha_fin: form.fecha_fin,
        ...(form.porciento_a_descontar.trim() ? { porciento_a_descontar: Number(form.porciento_a_descontar) } : {}),
        justificacion: form.justificacion || null, observaciones: form.observaciones || null,
      };
      return editing
        ? apiClient.put<RrhhAusenciaEmpleado>(`/rrhh/ausencias/${editing.id}`, {
            id_ausencia: payload.id_ausencia, fecha_inicio: payload.fecha_inicio,
            fecha_fin: payload.fecha_fin,
            ...(payload.porciento_a_descontar !== undefined ? { porciento_a_descontar: payload.porciento_a_descontar } : {}),
            justificacion: payload.justificacion, observaciones: payload.observaciones,
          })
        : apiClient.post<RrhhAusenciaEmpleado>('/rrhh/ausencias', payload);
    },
    onSuccess: () => { toast.success(editing ? 'Ausencia actualizada' : 'Ausencia registrada'); setModalOpen(false); invalidar(); },
    onError: (error: unknown) => toast.error(error instanceof Error ? error.message : 'No se pudo guardar la ausencia'),
  });
  const accion = useMutation({
    mutationFn: ({ id, accion }: { id: number; accion: 'aprobar' | 'rechazar' | 'anular' }) =>
      apiClient.post<RrhhAusenciaEmpleado>(`/rrhh/ausencias/${id}/${accion}`, {}),
    onSuccess: () => { toast.success('Estado de la ausencia actualizado'); invalidar(); },
    onError: (error: unknown) => toast.error(error instanceof Error ? error.message : 'No se pudo actualizar el estado'),
  });

  const empleados = empleadosQuery.data || [];
  const motivos = motivosQuery.data || [];
  const rows = ausenciasQuery.data || [];
  const empleadoOptions = useMemo(() => empleados.map((e: RrhhEmpleadoListado) => ({
    id: e.id, nombre: `${e.nombre} ${e.apellido}${e.codigo_empleado ? ` · ${e.codigo_empleado}` : ''}`,
  })), [empleados]);

  const abrirNuevo = () => { setEditing(null); setForm(FORM_INICIAL); setModalOpen(true); };
  const abrirEdicion = (item: RrhhAusenciaEmpleado) => {
    setEditing(item);
    setForm({
      id_empleado: item.id_empleado, id_ausencia: item.id_ausencia,
      fecha_inicio: item.fecha_inicio, fecha_fin: item.fecha_fin,
      porciento_a_descontar: String(item.porciento_a_descontar),
      justificacion: item.justificacion || '', observaciones: item.observaciones || '',
    });
    setModalOpen(true);
  };
  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.id_empleado || !form.id_ausencia || !form.fecha_inicio || !form.fecha_fin) {
      toast.error('Completa empleado, motivo y período'); return;
    }
    if (form.fecha_fin < form.fecha_inicio) { toast.error('La fecha final no puede ser anterior a la inicial'); return; }
    if (form.porciento_a_descontar.trim() && (Number(form.porciento_a_descontar) < 0 || Number(form.porciento_a_descontar) > 100)) {
      toast.error('El descuento debe estar entre 0 y 100 %'); return;
    }
    guardar.mutate();
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <div className="rounded-lg bg-brand-50 p-2 text-brand-700"><CalendarX className="h-5 w-5" /></div>
          <div><h1 className="text-xl font-semibold text-gray-900">Ausencias</h1><p className="text-sm text-gray-500">Registro, seguimiento y aprobación de ausencias de empleados.</p></div>
        </div>
        <CreateButton label="Nuevo" onClick={abrirNuevo} size="sm" />
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="relative min-w-[220px] flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
          <Input value={buscar} onChange={(e) => setBuscar(e.target.value)} placeholder="Buscar empleado o código..." className="pl-9" />
        </div>
        <select value={estado} onChange={(e) => setEstado(e.target.value)} className="h-10 rounded-md border border-gray-300 bg-white px-3 text-sm">
          <option value="todos">Todos los estados</option>
          {ESTADOS.map((e) => <option key={e} value={e}>{etiquetaEstado[e]}</option>)}
        </select>
      </div>

      <div className="overflow-hidden rounded-lg border border-gray-200 bg-white">
        {ausenciasQuery.isLoading ? <div className="space-y-3 p-6"><div className="h-8 animate-pulse rounded bg-gray-100"/><div className="h-8 animate-pulse rounded bg-gray-100"/></div>
        : ausenciasQuery.isError ? <div className="p-8 text-center text-sm text-red-600">No se pudieron cargar las ausencias. <button className="underline" onClick={() => ausenciasQuery.refetch()}>Reintentar</button></div>
        : rows.length === 0 ? <div className="p-10 text-center text-sm text-gray-500">{buscar || estado !== 'todos' ? 'No hay ausencias que coincidan con los filtros.' : 'Todavía no hay ausencias registradas.'}</div>
        : <>
          <div className="hidden overflow-x-auto md:block">
            <Table><TableHeader><TableRow>
              <TableHead>Empleado</TableHead><TableHead>Motivo</TableHead><TableHead>Período</TableHead><TableHead className="text-center">Descuento</TableHead><TableHead>Estado</TableHead><TableHead className="text-right">Acciones</TableHead>
            </TableRow></TableHeader><TableBody>
              {rows.map((item) => <TableRow key={item.id}>
                <TableCell><div className="font-medium">{item.empleado_nombre}</div><div className="text-xs text-gray-500">{item.departamento_nombre || 'Sin departamento'}</div></TableCell>
                <TableCell><div>{item.ausencia_nombre}</div><div className="text-xs text-gray-500">{item.tipo_ausencia_nombre}</div></TableCell>
                <TableCell className="whitespace-nowrap">{item.fecha_inicio} – {item.fecha_fin}</TableCell>
                <TableCell className="text-center">{Number(item.porciento_a_descontar).toLocaleString('es-ES')}%</TableCell>
                <TableCell><span className={`rounded-full px-2 py-1 text-xs font-medium ${colorEstado[item.estado]}`}>{etiquetaEstado[item.estado]}</span></TableCell>
                <TableCell><div className="flex justify-end gap-1">
                  {item.estado === 'pendiente' && <>
                    <button title="Editar" onClick={() => abrirEdicion(item)} className="rounded p-2 text-brand-700 hover:bg-brand-50"><Pencil className="h-4 w-4"/></button>
                    <button title="Aprobar" onClick={() => accion.mutate({id:item.id,accion:'aprobar'})} className="rounded p-2 text-green-700 hover:bg-green-50"><Check className="h-4 w-4"/></button>
                    <button title="Rechazar" onClick={() => accion.mutate({id:item.id,accion:'rechazar'})} className="rounded p-2 text-red-700 hover:bg-red-50"><X className="h-4 w-4"/></button>
                  </>}
                  {item.estado === 'aprobada' && <button title="Anular" onClick={() => accion.mutate({id:item.id,accion:'anular'})} className="rounded p-2 text-gray-600 hover:bg-gray-100"><Ban className="h-4 w-4"/></button>}
                </div></TableCell>
              </TableRow>)}
            </TableBody></Table>
          </div>
          <div className="space-y-3 p-3 md:hidden">
            {rows.map((item) => <article key={item.id} className="rounded-lg border border-gray-200 p-3">
              <div className="flex items-start justify-between gap-2"><div className="font-medium">{item.empleado_nombre}</div><span className={`rounded-full px-2 py-1 text-xs ${colorEstado[item.estado]}`}>{etiquetaEstado[item.estado]}</span></div>
              <p className="mt-1 text-sm">{item.ausencia_nombre} · {Number(item.porciento_a_descontar)}%</p>
              <p className="text-xs text-gray-500">{item.fecha_inicio} – {item.fecha_fin}</p>
              {item.estado === 'pendiente' && <div className="mt-3 flex gap-2">
                <Button size="sm" variant="outline" onClick={() => abrirEdicion(item)}>Editar</Button>
                <Button size="sm" onClick={() => accion.mutate({id:item.id,accion:'aprobar'})}>Aprobar</Button>
                <Button size="sm" variant="outline" onClick={() => accion.mutate({id:item.id,accion:'rechazar'})}>Rechazar</Button>
              </div>}
            </article>)}
          </div>
        </>}
      </div>

      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)} className="!max-w-2xl">
        <div className="border-b px-6 py-4"><h2 className="text-lg font-semibold">{editing ? 'Editar ausencia' : 'Nueva ausencia'}</h2><p className="text-sm text-gray-500">El descuento se propone desde el catálogo y puede ajustarse para este registro.</p></div>
        <form onSubmit={enviar} className="space-y-4 p-6">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1 sm:col-span-2"><Label htmlFor="ausencia-empleado">Empleado *</Label><select id="ausencia-empleado" required value={form.id_empleado ?? ''} onChange={(e) => setForm({...form,id_empleado:e.target.value ? Number(e.target.value):null})} disabled={Boolean(editing)} className="h-10 w-full rounded-md border border-gray-300 bg-white px-3 text-sm"><option value="">Seleccionar empleado</option>{empleadoOptions.map((e) => <option key={e.id} value={e.id}>{e.nombre}</option>)}</select></div>
            <div className="space-y-1 sm:col-span-2"><Label htmlFor="ausencia-motivo">Motivo *</Label><select id="ausencia-motivo" required value={form.id_ausencia ?? ''} onChange={(e) => {const id=e.target.value ? Number(e.target.value):null; const motivo=motivos.find((m) => m.id===id); setForm({...form,id_ausencia:id,porciento_a_descontar:motivo ? String(motivo.porciento_a_descontar_default):''});}} className="h-10 w-full rounded-md border border-gray-300 bg-white px-3 text-sm"><option value="">Seleccionar motivo</option>{motivos.map((m) => <option key={m.id} value={m.id}>{m.nombre} · {m.tipo_ausencia_nombre}</option>)}</select></div>
            <div className="space-y-1"><Label htmlFor="ausencia-inicio">Fecha inicio *</Label><Input id="ausencia-inicio" type="date" required value={form.fecha_inicio} onChange={(e) => setForm({...form,fecha_inicio:e.target.value})}/></div>
            <div className="space-y-1"><Label htmlFor="ausencia-fin">Fecha fin *</Label><Input id="ausencia-fin" type="date" required value={form.fecha_fin} onChange={(e) => setForm({...form,fecha_fin:e.target.value})}/></div>
            <div className="space-y-1"><Label htmlFor="ausencia-descuento">Descuento aplicado (%)</Label><Input id="ausencia-descuento" type="number" min="0" max="100" step="0.01" value={form.porciento_a_descontar} onChange={(e) => setForm({...form,porciento_a_descontar:e.target.value})}/></div>
            <div className="space-y-1 sm:col-span-2"><Label htmlFor="ausencia-justificacion">Justificación</Label><textarea id="ausencia-justificacion" rows={2} value={form.justificacion} onChange={(e) => setForm({...form,justificacion:e.target.value})} className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"/></div>
            <div className="space-y-1 sm:col-span-2"><Label htmlFor="ausencia-observaciones">Observaciones</Label><textarea id="ausencia-observaciones" rows={2} value={form.observaciones} onChange={(e) => setForm({...form,observaciones:e.target.value})} className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"/></div>
          </div>
          {motivosQuery.isError && <p className="text-sm text-red-600">No se pudieron cargar los motivos de ausencia.</p>}
          {empleadosQuery.isError && <p className="text-sm text-red-600">No se pudieron cargar los empleados.</p>}
          <div className="flex justify-end gap-2 border-t pt-4"><Button type="button" variant="outline" onClick={() => setModalOpen(false)}>Cancelar</Button><Button type="submit" disabled={guardar.isPending || empleadosQuery.isLoading || motivosQuery.isLoading}>{guardar.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin"/>}{editing ? 'Guardar' : 'Crear'}</Button></div>
        </form>
      </Modal>
    </div>
  );
}
