import { useEffect, useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import {
  ArrowLeft, CheckCircle2, Loader2, MoreVertical, Pencil,
  RefreshCw, Search, Trash2, Users, Wallet,
} from 'lucide-react';
import type { CasosUsoNominaVacaciones } from '../domain/nomina-vacaciones';
import type {
  RrhhNominaVacacionesCandidato,
  RrhhNominaVacacionesCreate,
  RrhhNominaVacacionesDetalle,
  RrhhNominaVacacionesListado,
} from '@/types/rrhh';
import {
  PageHeader, Button, DateInput, Input, Label, Card, CardContent,
  CardHeader, Table, TableHeader, TableBody, TableRow, TableHead,
  TableCell, ConfirmModal, Modal, ModalOverlay, CreateButton,
  IconButton, MobileRecordCard, FilterButton, FilterModal,
} from '@/shared/ui/components';
import { getCachedNumberFormat } from '@/utils/formato';

const money = (v: number | string | null | undefined) =>
  v === null || v === undefined || v === ''
    ? '—'
    : getCachedNumberFormat('es-CU', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(Number(v));
const number = (v: number | string | null | undefined) =>
  v === null || v === undefined || v === ''
    ? '—'
    : getCachedNumberFormat('es-CU', { maximumFractionDigits: 4 }).format(Number(v));
const dateLabel = (v: string | null | undefined) => {
  if (!v) return '—';
  const [year, month, day] = v.split('-');
  return year && month && day ? `${day}/${month}/${year}` : v;
};
const estadoSolicitudLabel = (estado: string) => {
  const labels: Record<string, string> = {
    disponible: 'Disponible',
    asignada: 'En pre-nómina',
    reservada: 'Reservada hasta el fin de las vacaciones',
    consumida: 'Consumida',
    liberada: 'Liberada',
  };
  return labels[estado] ?? estado;
};
const STATUS: Record<string, { label: string; className: string }> = {
  pre_nomina: { label: 'Pre-nómina', className: 'bg-amber-100 text-amber-700' },
  nomina: { label: 'Confirmada', className: 'bg-green-100 text-green-700' },
  anulada: { label: 'Anulada', className: 'bg-gray-100 text-gray-600' },
};
const EMPTY_CANDIDATES: RrhhNominaVacacionesCandidato[] = [];
const EMPTY_EMPLOYEES: RrhhNominaVacacionesDetalle['empleados'] = [];
type FilaNominaVacaciones = RrhhNominaVacacionesCandidato | RrhhNominaVacacionesDetalle['empleados'][number];
const FORM_EMPTY = {
  descripcion: '',
  fecha: new Date().toISOString().slice(0, 10),
  moneda_id: '' as number | '',
  metodo_pago_id: '' as number | '',
  tasa: '1',
  porcentaje_impuesto: '5',
};

export function NominaVacacionesPage({ casosUso }: { casosUso: CasosUsoNominaVacaciones }) {
  const { id } = useParams<{ id?: string }>();
  return id ? <DetalleVacaciones id={Number(id)} casosUso={casosUso} /> : <ListadoVacaciones casosUso={casosUso} />;
}

function ListadoVacaciones({ casosUso }: { casosUso: CasosUsoNominaVacaciones }) {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [modalNuevo, setModalNuevo] = useState(false);
  const [buscar, setBuscar] = useState('');
  const [estado, setEstado] = useState('');
  const [filtrosAbiertos, setFiltrosAbiertos] = useState(false);
  const [estadoBorrador, setEstadoBorrador] = useState('');
  const [aEliminar, setAEliminar] = useState<RrhhNominaVacacionesListado | null>(null);
  const nominas = useQuery({
    queryKey: ['rrhh', 'nomina-vacaciones', 'listado', buscar, estado],
    queryFn: () => casosUso.listarNominasVacaciones({ buscar: buscar.trim() || undefined, estado: estado || undefined }),
  });
  const eliminar = useMutation({
    mutationFn: (nominaId: number) => casosUso.eliminarNominaVacaciones(nominaId),
    onSuccess: (res) => {
      toast.success(res.accion === 'anulada' ? 'Nómina anulada; los saldos fueron liberados' : 'Pre-nómina eliminada');
      queryClient.invalidateQueries({ queryKey: ['rrhh', 'nomina-vacaciones'] });
      setAEliminar(null);
    },
    onError: (e) => toast.error(e instanceof Error ? e.message : 'No se pudo eliminar la nómina'),
  });
  const filas = nominas.data ?? [];
  const hayFiltros = buscar.trim() !== '' || estado !== '';
  return <div className="space-y-4">
    <PageHeader
      title={<span className="inline-flex items-center gap-2"><Wallet className="h-5 w-5 text-brand-600" />Nómina de vacaciones</span>}
      subtitle="Liquidación de días y salario acumulados por empleado"
      actions={<CreateButton label="Nuevo" onClick={() => setModalNuevo(true)} />}
    />
    <Card>
      <CardHeader className="pb-3">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative min-w-0 flex-1 sm:min-w-[240px]">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
            <Input placeholder="Buscar por descripción..." value={buscar} onChange={e => setBuscar(e.target.value)} className="pl-9" />
          </div>
          <FilterButton onClick={() => { setEstadoBorrador(estado); setFiltrosAbiertos(true); }} active={estado !== ''} />
          <Button variant="outline" size="sm" onClick={() => nominas.refetch()} disabled={nominas.isFetching} title="Actualizar">
            <RefreshCw className={`h-4 w-4 ${nominas.isFetching ? 'animate-spin' : ''}`} />
          </Button>
          <FilterModal isOpen={filtrosAbiertos} onClose={() => setFiltrosAbiertos(false)}
            onApply={() => { setEstado(estadoBorrador); setFiltrosAbiertos(false); }}
            onClear={() => setEstadoBorrador('')} title="Filtros de nómina de vacaciones">
            <div className="space-y-1">
              <Label htmlFor="nomina-vac-estado">Estado</Label>
              <select id="nomina-vac-estado" value={estadoBorrador} onChange={e => setEstadoBorrador(e.target.value)}
                className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm">
                <option value="">Todos los estados</option>
                <option value="pre_nomina">Pre-nómina</option>
                <option value="nomina">Confirmada</option>
                <option value="anulada">Anulada</option>
              </select>
            </div>
          </FilterModal>
        </div>
      </CardHeader>
      <CardContent>
        {nominas.isLoading ? <LoadingRows /> : nominas.isError ? (
          <ErrorState message={nominas.error instanceof Error ? nominas.error.message : 'No se pudieron cargar las nóminas'} onRetry={() => nominas.refetch()} />
        ) : filas.length === 0 ? (
          <EmptyState message={hayFiltros ? 'No hay nóminas que coincidan con los filtros.' : 'Todavía no hay nóminas de vacaciones.'} onCreate={!hayFiltros ? () => setModalNuevo(true) : undefined} />
        ) : <>
          <div className="space-y-3 md:hidden">
            {filas.map(f => <MobileRecordCard key={f.id} title={f.descripcion}
              subtitle={`${f.cantidad_empleados} empleado${f.cantidad_empleados === 1 ? '' : 's'}`}
              icon={<Wallet className="h-4 w-4" />}
              badges={<StatusBadge estado={f.estado} />}
              fields={[
                { label: 'Fecha', value: dateLabel(f.fecha) },
                { label: 'Devengado', value: money(f.total_devengado) },
                { label: 'Neto', value: money(f.total_neto) },
                { label: 'Pagos', value: f.cantidad_pagos ? `${f.cantidad_pagos} · ${money(f.total_pagado)}` : '—' },
              ]}
              actions={<>
                <Button size="sm" variant="outline" onClick={() => navigate(`/rrhh/nomina-vacaciones/${f.id}`)}>Abrir</Button>
                <IconButton label={f.estado === 'nomina' ? 'Anular nómina' : 'Eliminar pre-nómina'} icon={<Trash2 className="h-4 w-4" />} variant="danger" onClick={() => setAEliminar(f)} />
              </>}
            />)}
          </div>
          <div className="hidden md:block">
            <Table>
              <TableHeader><TableRow>
                <TableHead>Descripción</TableHead><TableHead>Fecha</TableHead>
                <TableHead>Estado</TableHead><TableHead className="text-right">Empleados</TableHead>
                <TableHead className="text-right">Devengado</TableHead><TableHead className="text-right">Neto</TableHead>
                <TableHead className="text-right">Pagos</TableHead><TableHead className="text-right">Acciones</TableHead>
              </TableRow></TableHeader>
              <TableBody>{filas.map(f => <TableRow key={f.id}>
                <TableCell><button className="text-left font-medium text-brand-700 hover:underline" onClick={() => navigate(`/rrhh/nomina-vacaciones/${f.id}`)}>{f.descripcion}</button><div className="text-xs text-gray-500">{f.moneda_nombre ?? 'Moneda'} · tasa {number(f.tasa)}</div></TableCell>
                <TableCell className="whitespace-nowrap">{dateLabel(f.fecha)}</TableCell>
                <TableCell><StatusBadge estado={f.estado} /></TableCell>
                <TableCell className="text-right tabular-nums">{f.cantidad_empleados}</TableCell>
                <TableCell className="text-right tabular-nums">{money(f.total_devengado)}</TableCell>
                <TableCell className="text-right font-semibold tabular-nums">{money(f.total_neto)}</TableCell>
                <TableCell className="text-right tabular-nums">{f.cantidad_pagos ? `${f.cantidad_pagos} · ${money(f.total_pagado)}` : '—'}</TableCell>
                <TableCell><div className="flex justify-end gap-1">
                  <Button size="sm" variant="outline" onClick={() => navigate(`/rrhh/nomina-vacaciones/${f.id}`)}>Abrir</Button>
                  <IconButton label={f.estado === 'nomina' ? 'Anular nómina' : 'Eliminar pre-nómina'} icon={<Trash2 className="h-4 w-4" />} variant="danger" onClick={() => setAEliminar(f)} />
                </div></TableCell>
              </TableRow>)}</TableBody>
            </Table>
          </div>
        </>}
      </CardContent>
    </Card>
    <NominaVacacionesFormModal casosUso={casosUso} isOpen={modalNuevo} onClose={() => setModalNuevo(false)} />
    <ConfirmModal isOpen={!!aEliminar} title={aEliminar?.estado === 'nomina' ? 'Anular nómina de vacaciones' : 'Eliminar pre-nómina'}
      message={aEliminar?.estado === 'nomina' ? 'Se anulará la nómina y se liberarán sus saldos. No se permite anular si existen pagos registrados.' : 'Se eliminará la pre-nómina y su selección de empleados.'}
      confirmText={aEliminar?.estado === 'nomina' ? 'Anular' : 'Eliminar'} type="warning"
      onConfirm={() => { if (aEliminar) eliminar.mutate(aEliminar.id); }} onClose={() => setAEliminar(null)} />
  </div>;
}

function NominaVacacionesFormModal({ casosUso, isOpen, onClose, nomina = null }: {
  casosUso: CasosUsoNominaVacaciones; isOpen: boolean; onClose: () => void;
  nomina?: RrhhNominaVacacionesListado | null;
}) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [form, setForm] = useState(FORM_EMPTY);
  const [errores, setErrores] = useState<Record<string, string>>({});
  const monedas = useQuery({ queryKey: ['monedas'], queryFn: () => casosUso.getMonedas(0, 100), enabled: isOpen });
  const metodos = useQuery({ queryKey: ['rrhh', 'catalogos', 'tipos-pago', 'activos'], queryFn: () => casosUso.listarTiposPago({ limit: 500, activo: true }), enabled: isOpen });
  useEffect(() => {
    if (!isOpen) return;
    setForm(nomina ? {
      descripcion: nomina.descripcion, fecha: nomina.fecha, moneda_id: nomina.moneda_id,
      metodo_pago_id: nomina.metodo_pago_id ?? '', tasa: String(nomina.tasa),
      porcentaje_impuesto: String(nomina.porcentaje_impuesto),
    } : { ...FORM_EMPTY });
    setErrores({});
  }, [isOpen, nomina]);
  useEffect(() => {
    if (!form.moneda_id && monedas.data?.length) setForm(prev => ({ ...prev, moneda_id: prev.moneda_id || monedas.data![0].id_moneda }));
  }, [monedas.data, form.moneda_id]);
  const esEdicion = nomina !== null;
  const mutation = useMutation({
    mutationFn: (payload: RrhhNominaVacacionesCreate) => nomina
      ? casosUso.actualizarNominaVacaciones(nomina.id, payload)
      : casosUso.crearNominaVacaciones(payload),
    onSuccess: (data: RrhhNominaVacacionesDetalle) => {
      toast.success(esEdicion ? 'Datos actualizados' : 'Nómina creada');
      queryClient.invalidateQueries({ queryKey: ['rrhh', 'nomina-vacaciones'] });
      onClose();
      if (!esEdicion) navigate(`/rrhh/nomina-vacaciones/${data.id}`);
    },
    onError: e => toast.error(e instanceof Error ? e.message : 'No se pudo guardar la nómina'),
  });
  const set = <K extends keyof typeof FORM_EMPTY,>(key: K, value: typeof FORM_EMPTY[K]) => setForm(prev => ({ ...prev, [key]: value }));
  const validar = () => {
    const next: Record<string, string> = {};
    if (!form.descripcion.trim()) next.descripcion = 'La descripción es obligatoria';
    if (!form.fecha) next.fecha = 'Indica la fecha';
    if (form.moneda_id === '') next.moneda_id = 'Elige una moneda';
    if (!form.tasa.trim() || !Number.isFinite(Number(form.tasa)) || Number(form.tasa) < 0) next.tasa = 'Indica una tasa válida';
    if (!form.porcentaje_impuesto.trim() || !Number.isFinite(Number(form.porcentaje_impuesto)) || Number(form.porcentaje_impuesto) < 0 || Number(form.porcentaje_impuesto) > 100) next.porcentaje_impuesto = 'Debe estar entre 0 y 100';
    setErrores(next);
    return Object.keys(next).length === 0;
  };
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (mutation.isPending || !validar()) return;
    mutation.mutate({
      descripcion: form.descripcion.trim(), fecha: form.fecha,
      moneda_id: Number(form.moneda_id), metodo_pago_id: form.metodo_pago_id === '' ? null : Number(form.metodo_pago_id),
      tasa: Number(form.tasa), porcentaje_impuesto: Number(form.porcentaje_impuesto),
    });
  };
  const close = () => { if (!mutation.isPending) onClose(); };
  return <Modal isOpen={isOpen} onClose={close} className="!max-w-2xl overflow-hidden !rounded-none [&>button.absolute]:hidden">
    <div className="sticky top-0 z-10 flex items-center gap-3 border-b bg-gradient-to-r from-brand-50 to-brand-100 px-6 py-4 pr-12">
      <div className="rounded-lg bg-gradient-to-br from-brand-500 to-brand-600 p-2"><Wallet className="h-5 w-5 text-white" /></div>
      <div className="min-w-0"><h2 className="truncate text-lg font-bold text-gray-900">{esEdicion ? 'Editar datos de la nómina' : 'Nueva nómina de vacaciones'}</h2><p className="text-xs text-gray-500">{esEdicion ? 'Solo se puede editar mientras esté en pre-nómina.' : 'Después podrás seleccionar empleados y definir los días a consumir.'}</p></div>
    </div>
    <form onSubmit={submit} className="max-h-[min(75vh,48rem)] space-y-6 overflow-y-auto px-6 py-5">
      <section className="space-y-4">
        <SectionTitle title="Identificación" subtitle="Descripción y fecha de la liquidación." />
        <div className="space-y-2"><Label htmlFor="vac-descripcion">Descripción *</Label><Input id="vac-descripcion" value={form.descripcion} onChange={e => set('descripcion', e.target.value)} placeholder="Ej. Nómina de vacaciones diciembre 2026" error={errores.descripcion} /></div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-2"><Label htmlFor="vac-fecha">Fecha *</Label><DateInput id="vac-fecha" value={form.fecha} onChange={v => set('fecha', v)} />{errores.fecha && <p className="text-xs text-red-500">{errores.fecha}</p>}</div>
          <div className="space-y-2"><Label htmlFor="vac-moneda">Moneda *</Label><select id="vac-moneda" value={form.moneda_id} onChange={e => set('moneda_id', e.target.value === '' ? '' : Number(e.target.value))} className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"><option value="">Elegir moneda...</option>{(monedas.data ?? []).map(m => <option key={m.id_moneda} value={m.id_moneda}>{m.nombre} ({m.simbolo})</option>)}</select>{errores.moneda_id && <p className="text-xs text-red-500">{errores.moneda_id}</p>}</div>
        </div>
      </section>
      <section className="space-y-4">
        <SectionTitle title="Configuración del pago" subtitle="Método predeterminado para los pagos individuales." />
        <div className="space-y-2"><Label htmlFor="vac-metodo">Método de pago (opcional)</Label><select id="vac-metodo" value={form.metodo_pago_id} onChange={e => set('metodo_pago_id', e.target.value === '' ? '' : Number(e.target.value))} className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"><option value="">Sin método por defecto</option>{(metodos.data ?? []).map(m => <option key={m.id_tipo_pago} value={m.id_tipo_pago}>{m.nombre}</option>)}</select><p className="text-xs text-gray-400">Se propondrá al registrar los pagos; cada empleado podrá cambiarlo.</p></div>
      </section>
      <section className="space-y-4">
        <SectionTitle title="Cálculo de nómina" subtitle="Parámetros aplicados al cálculo de los importes." />
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-2"><Label htmlFor="vac-tasa">Tasa *</Label><Input id="vac-tasa" type="number" min="0" step="0.0001" value={form.tasa} onChange={e => set('tasa', e.target.value)} error={errores.tasa} /></div>
          <div className="space-y-2"><Label htmlFor="vac-impuesto">Porcentaje de impuesto *</Label><Input id="vac-impuesto" type="number" min="0" max="100" step="0.01" value={form.porcentaje_impuesto} onChange={e => set('porcentaje_impuesto', e.target.value)} error={errores.porcentaje_impuesto} /><p className="text-xs text-gray-400">Se aplica según la regla de cálculo de la nómina de vacaciones.</p></div>
        </div>
      </section>
      <div className="sticky bottom-0 -mx-6 flex justify-end gap-2 border-t bg-white px-6 pb-5 pt-4">
        <Button type="button" variant="outline" onClick={close} disabled={mutation.isPending}>Cancelar</Button>
        <Button type="submit" disabled={mutation.isPending}>{mutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wallet className="h-4 w-4" />}{esEdicion ? 'Guardar cambios' : 'Crear nómina'}</Button>
      </div>
    </form>
  </Modal>;
}

function DetalleVacaciones({ id, casosUso }: { id: number; casosUso: CasosUsoNominaVacaciones }) {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [seleccion, setSeleccion] = useState<Set<number>>(new Set());
  const [seleccionInicializada, setSeleccionInicializada] = useState(false);
  const [editar, setEditar] = useState<RrhhNominaVacacionesCandidato | null>(null);
  const [editarCabecera, setEditarCabecera] = useState(false);
  const [confirmar, setConfirmar] = useState(false);
  const [pagos, setPagos] = useState<Record<number, { fecha: string; monto: string; metodo: string; referencia: string }>>({});
  const detalle = useQuery({ queryKey: ['rrhh', 'nomina-vacaciones', id], queryFn: () => casosUso.obtenerNominaVacaciones(id) });
  const candidatos = useQuery({ queryKey: ['rrhh', 'nomina-vacaciones', id, 'candidatos'], queryFn: () => casosUso.candidatosNominaVacaciones(id), enabled: detalle.data?.estado === 'pre_nomina' });
  const tiposPago = useQuery({ queryKey: ['rrhh', 'tipos-pago'], queryFn: () => casosUso.listarTiposPago({ limit: 500, activo: true }) });
  const editable = detalle.data?.estado === 'pre_nomina';
  useEffect(() => {
    if (candidatos.data && !seleccionInicializada) {
      setSeleccion(new Set(candidatos.data.filter(x => x.seleccionado).map(x => x.empleado_id)));
      setSeleccionInicializada(true);
    }
  }, [candidatos.data, seleccionInicializada]);
  useEffect(() => {
    if (!detalle.data?.empleados) return;
    setPagos(Object.fromEntries(detalle.data.empleados.map(e => [e.empleado_id, {
      fecha: e.fecha_pago ?? '', monto: e.monto == null ? '' : String(e.monto),
      metodo: e.metodo_id == null ? '' : String(e.metodo_id), referencia: e.referencia ?? '',
    }])));
  }, [detalle.data?.empleados]);
  const refrescar = async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ['rrhh', 'nomina-vacaciones', id] }),
      queryClient.invalidateQueries({ queryKey: ['rrhh', 'nomina-vacaciones', id, 'candidatos'] }),
      queryClient.invalidateQueries({ queryKey: ['rrhh', 'nomina-vacaciones'] }),
    ]);
  };
  const guardar = useMutation({
    mutationFn: () => casosUso.guardarEmpleadosNominaVacaciones(id, [...seleccion].sort((a, b) => a - b)),
    onSuccess: async () => { await refrescar(); toast.success('Selección guardada'); },
    onError: e => toast.error(e instanceof Error ? e.message : 'No se pudo guardar la selección'),
  });
  const confirmarMutation = useMutation({
    mutationFn: async () => {
      await casosUso.guardarEmpleadosNominaVacaciones(id, [...seleccion].sort((a, b) => a - b));
      return casosUso.confirmarNominaVacaciones(id);
    },
    onSuccess: async () => { await refrescar(); setConfirmar(false); toast.success('Nómina de vacaciones confirmada'); },
    onError: e => toast.error(e instanceof Error ? e.message : 'No se pudo confirmar la nómina'),
  });
  const conceptos = useMutation({
    mutationFn: (v: { empleadoId: number; dias: number; bon: number; ded: number; condiciones_extra: { condicion_extra_id: number; cantidad_horas: number }[] }) =>
      casosUso.actualizarConceptosNominaVacaciones(id, v.empleadoId, { dias_consumidos: v.dias, bonificaciones: v.bon, deducciones: v.ded, condiciones_extra: v.condiciones_extra }),
    onSuccess: async () => { await refrescar(); setEditar(null); toast.success('Conceptos actualizados'); },
    onError: e => toast.error(e instanceof Error ? e.message : 'No se pudieron actualizar los conceptos'),
  });
  const guardarPagos = useMutation({
    mutationFn: () => casosUso.guardarPagosNominaVacaciones(id, (detalle.data?.empleados ?? []).map(e => ({
      empleado_id: e.empleado_id, fecha_pago: pagos[e.empleado_id]?.fecha || null,
      monto: pagos[e.empleado_id]?.monto ? Number(pagos[e.empleado_id].monto) : null,
      metodo_id: pagos[e.empleado_id]?.metodo ? Number(pagos[e.empleado_id].metodo) : null,
      referencia: pagos[e.empleado_id]?.referencia || null,
    }))),
    onSuccess: async () => { await refrescar(); toast.success('Pagos actualizados'); },
    onError: e => toast.error(e instanceof Error ? e.message : 'No se pudieron guardar los pagos'),
  });
  const candidatosData = candidatos.data ?? EMPTY_CANDIDATES;
  const empleadosData = detalle.data?.empleados ?? EMPTY_EMPLOYEES;
  const filas = editable ? candidatosData : empleadosData;
  const filasSeleccionadas = useMemo(() => editable ? filas.filter(f => seleccion.has(f.empleado_id)) : filas, [editable, filas, seleccion]);
  const totales = useMemo(() => filasSeleccionadas.reduce((a, f) => ({
    dev: a.dev + Number(f.devengado), imp: a.imp + Number(f.impuesto),
    ded: a.ded + Number(f.deducciones), net: a.net + Number(f.neto_a_cobrar),
  }), { dev: 0, imp: 0, ded: 0, net: 0 }), [filasSeleccionadas]);
  const grupos = useMemo(() => {
    const map = new Map<string, { nombre: string; filas: FilaNominaVacaciones[] }>();
    for (const f of filas) {
      const key = f.departamento_id == null ? 'sin-departamento' : String(f.departamento_id);
      const current = map.get(key) ?? { nombre: f.departamento_nombre || 'Sin departamento', filas: [] };
      current.filas.push(f);
      map.set(key, current);
    }
    return [...map.entries()].map(([clave, value]) => ({ clave, ...value })).sort((a, b) => a.nombre.localeCompare(b.nombre, 'es'));
  }, [filas]);
  if (detalle.isLoading) return <div className="space-y-3"><div className="h-8 w-64 animate-pulse rounded bg-gray-100" /><div className="h-72 animate-pulse rounded-xl bg-gray-100" /></div>;
  if (detalle.isError || !detalle.data) return <ErrorState message={detalle.error instanceof Error ? detalle.error.message : 'No se pudo cargar la nómina'} onRetry={() => detalle.refetch()} />;
  const data = detalle.data;
  const alternar = (empleadoId: number) => setSeleccion(prev => { const next = new Set(prev); if (next.has(empleadoId)) next.delete(empleadoId); else next.add(empleadoId); return next; });
  const marcarGrupo = (ids: number[], marcar: boolean) => setSeleccion(prev => { const next = new Set(prev); ids.forEach(idEmpleado => marcar ? next.add(idEmpleado) : next.delete(idEmpleado)); return next; });
  return <div className="space-y-4">
    <PageHeader
      back={<Button variant="ghost" size="sm" onClick={() => navigate('/rrhh/nomina-vacaciones')} className="gap-2"><ArrowLeft className="h-4 w-4" />Volver a nóminas</Button>}
      title={<span className="inline-flex flex-wrap items-center gap-2"><Wallet className="h-5 w-5 text-brand-600" />{data.descripcion}<StatusBadge estado={data.estado} /></span>}
      subtitle={<span className="flex flex-wrap items-center gap-x-2 gap-y-1"><span>{dateLabel(data.fecha)}</span><span className="text-gray-300">·</span><span>{data.moneda_nombre ?? 'Moneda'}{data.moneda_simbolo ? ` (${data.moneda_simbolo})` : ''}</span><span className="text-gray-300">·</span><span>Tasa {number(data.tasa)}</span><span className="text-gray-300">·</span><span>Impuesto {number(data.porcentaje_impuesto)}%</span>{data.metodo_pago_nombre && <><span className="text-gray-300">·</span><span>{data.metodo_pago_nombre}</span></>}</span>}
      actions={editable ? <>
        <Button size="sm" variant="outline" onClick={() => setEditarCabecera(true)}><Pencil className="h-4 w-4" />Editar datos</Button>
        <Button size="sm" variant="outline" onClick={() => guardar.mutate()} disabled={guardar.isPending}><RefreshCw className={`h-4 w-4 ${guardar.isPending ? 'animate-spin' : ''}`} />Guardar selección</Button>
        <Button size="sm" onClick={() => setConfirmar(true)} disabled={seleccion.size === 0 || confirmarMutation.isPending}><CheckCircle2 className="h-4 w-4" />Confirmar nómina</Button>
      </> : null}
    />
    {!editable && <div className={`flex items-center gap-2 rounded-lg border px-4 py-3 text-sm ${data.estado === 'nomina' ? 'border-brand-100 bg-brand-50 text-brand-700' : 'border-gray-200 bg-gray-50 text-gray-600'}`}>
      <CheckCircle2 className="h-4 w-4 shrink-0" />{data.estado === 'nomina' ? 'Nómina confirmada: detalle en solo lectura. Los pagos pueden registrarse abajo.' : 'Esta nómina fue anulada y sus saldos ya están disponibles nuevamente.'}
    </div>}
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
      <Summary title="Empleados" value={String(editable ? seleccion.size : data.empleados.length)} />
      <Summary title="Devengado" value={money(editable ? totales.dev : data.total_devengado)} />
      <Summary title="Impuesto" value={money(editable ? totales.imp : data.total_impuesto)} />
      <Summary title="Deducciones" value={money(editable ? totales.ded : data.total_deducciones)} />
      <Summary title="Neto a cobrar" value={money(editable ? totales.net : data.total_neto)} />
    </div>
    <Card>
      <CardHeader className="pb-2">
        <div className="flex flex-wrap items-center justify-between gap-2"><div><h2 className="text-sm font-semibold text-gray-800">{editable ? 'Empleados candidatos' : 'Detalle por empleado'}</h2><p className="text-xs text-gray-500">{editable ? 'Selecciona los empleados que recibirán esta liquidación y define sus días a consumir desde Opciones.' : 'Los días y el salario consumidos quedan bloqueados tras confirmar.'}</p></div><span className="rounded-full bg-brand-50 px-2.5 py-1 text-xs font-semibold text-brand-700">{editable ? seleccion.size : filas.length} seleccionado{(editable ? seleccion.size : filas.length) === 1 ? '' : 's'}</span></div>
      </CardHeader>
      <CardContent>
        {editable && candidatos.isLoading ? <LoadingRows /> : editable && candidatos.isError ? <ErrorState message="No se pudieron cargar los empleados candidatos" onRetry={() => candidatos.refetch()} /> : (editable ? (candidatos.data ?? []).length === 0 : filas.length === 0) ? <EmptyState message="No hay solicitudes de vacaciones aprobadas disponibles para empleados con saldo." /> : <div className="space-y-4">
          {grupos.map(grupo => {
            const ids = grupo.filas.map(f => f.empleado_id);
            const todos = ids.length > 0 && ids.every(x => seleccion.has(x));
            const algunos = ids.some(x => seleccion.has(x));
            return <section key={grupo.clave} className="rounded-lg border border-gray-200">
              <div className={`flex items-center gap-3 px-4 py-3 ${editable && todos ? 'bg-brand-50' : 'bg-gray-50'}`}>
                {editable && <input type="checkbox" aria-label={`Seleccionar departamento ${grupo.nombre}`} checked={todos} ref={el => { if (el) el.indeterminate = algunos && !todos; }} onChange={e => marcarGrupo(ids, e.target.checked)} />}
                <Users className="h-4 w-4 text-gray-400" /><span className="flex-1 font-semibold text-gray-800">{grupo.nombre}</span><span className="text-xs text-gray-500">{ids.length}</span>
              </div>
              <div className="overflow-x-auto">
                <div className="md:min-w-0">
                  <div className={`hidden gap-x-1 gap-y-3 border-b bg-white px-4 py-2 text-[11px] font-semibold uppercase tracking-wide text-gray-500 md:grid ${editable ? "md:grid-cols-[24px_minmax(140px,1fr)_76px_88px_100px_100px_76px_76px_76px_76px_88px_64px]" : "md:grid-cols-[minmax(140px,1fr)_76px_88px_100px_100px_76px_76px_76px_76px_88px]"}`}>
                    {editable && <span aria-hidden="true" />}<span>Empleado</span><span className="text-right leading-tight"><span className="block">Días</span><span className="block">acumulados</span></span><span className="text-right leading-tight"><span className="block">Días a</span><span className="block">consumir</span></span><span className="text-right">Acumulado</span><span className="text-right">A cobrar</span><span className="text-right">Bon</span><span className="text-right">P.A.T.</span><span className="text-right">Impuesto</span><span className="text-right">Deduc</span><span className="text-right">Neto</span>{editable && <span className="text-right">Opciones</span>}
                  </div>
                  {grupo.filas.map(f => <VacationEmployeeRow key={f.empleado_id} fila={f} editable={!!editable} seleccionada={seleccion.has(f.empleado_id)} onToggle={() => alternar(f.empleado_id)} onEdit={() => setEditar(f as RrhhNominaVacacionesCandidato)} />)}
                </div>
              </div>
            </section>;
          })}
          {editable && <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-brand-100 bg-brand-50/60 px-4 py-3"><span className="text-sm font-semibold text-brand-700">Totales de la selección ({seleccion.size})</span><div className="flex flex-wrap gap-x-5 gap-y-1 text-sm text-gray-700"><span>Devengado: <strong>{money(totales.dev)}</strong></span><span>Impuesto: <strong>{money(totales.imp)}</strong></span><span>Deducciones: <strong>{money(totales.ded)}</strong></span><span>Neto: <strong className="text-brand-700">{money(totales.net)}</strong></span></div></div>}
        </div>}
      </CardContent>
    </Card>
    {data.estado === 'nomina' && <PagosSection empleados={data.empleados} tiposPago={tiposPago.data ?? []} pagos={pagos} setPagos={setPagos} onSave={() => guardarPagos.mutate()} pending={guardarPagos.isPending} />}
    {editar && editable && <EditarVacaciones casosUso={casosUso} nominaId={id} fila={editar} pending={conceptos.isPending} onClose={() => setEditar(null)} onSave={v => conceptos.mutate({ empleadoId: editar.empleado_id, ...v })} />}
    {editarCabecera && <NominaVacacionesFormModal casosUso={casosUso} isOpen onClose={() => setEditarCabecera(false)} nomina={data} />}
    <ConfirmModal isOpen={confirmar} title="Confirmar nómina de vacaciones" message={`¿Confirmar «${data.descripcion}»? Se reservarán los días y salarios seleccionados y la nómina quedará en solo lectura.`} confirmText="Confirmar nómina" type="warning" onConfirm={() => confirmarMutation.mutate()} onClose={() => setConfirmar(false)} />
  </div>;
}

function VacationEmployeeRow({ fila, editable, seleccionada, onToggle, onEdit }: {
  fila: RrhhNominaVacacionesCandidato | RrhhNominaVacacionesDetalle['empleados'][number];
  editable: boolean; seleccionada: boolean; onToggle: () => void; onEdit: () => void;
}) {
  return <>
    <div className={`hidden min-w-0 items-center gap-x-1 gap-y-3 border-t px-4 py-3 text-sm md:grid ${editable ? "md:grid-cols-[24px_minmax(140px,1fr)_76px_88px_100px_100px_76px_76px_76px_76px_88px_64px]" : "md:grid-cols-[minmax(140px,1fr)_76px_88px_100px_100px_76px_76px_76px_76px_88px]"}`}>
      {editable && <div><input type="checkbox" checked={seleccionada} onChange={onToggle} aria-label={`Incluir a ${fila.empleado_nombre ?? 'empleado'}`} /></div>}
      <div className="min-w-0"><div className="truncate font-medium text-gray-900">{fila.empleado_nombre}</div><div className="truncate text-xs text-gray-500">{fila.puesto_nombre ?? fila.departamento_nombre ?? '—'}</div>{fila.solicitudes?.length ? <div className="mt-1 space-y-0.5 text-[11px] text-gray-500">{fila.solicitudes.map(s => <div key={s.solicitud_id}>Solicitud #{s.solicitud_id} · {dateLabel(s.fecha_inicio)}–{dateLabel(s.fecha_fin)} · {s.dias_laborables} jornadas</div>)}</div> : <div className="mt-1 text-[11px] text-amber-700">Sin solicitud aprobada vinculada</div>}</div>
      <span className="text-right tabular-nums">{number(fila.dias_disponibles)}</span>
      <span className="text-right tabular-nums">{number(fila.dias_consumidos)}</span>
      <span className="text-right tabular-nums">{money(fila.salario_disponible)}</span>
      <span className="text-right font-medium tabular-nums">{money(fila.salario_consumido)}</span>
      <span className="text-right tabular-nums">{money(fila.bonificaciones)}</span>
      <span className="text-right tabular-nums">{money(fila.pat)}</span>
      <span className="text-right tabular-nums">{money(fila.impuesto)}</span>
      <span className="text-right tabular-nums">{money(fila.deducciones)}</span>
      <span className="text-right font-semibold tabular-nums">{money(fila.neto_a_cobrar)}</span>
      {editable && <div className="flex justify-end"><IconButton label={seleccionada ? "Opciones del empleado" : "Incluye al empleado para habilitar opciones"} icon={<MoreVertical className="h-4 w-4" />} onClick={onEdit} disabled={!seleccionada} /></div>}
    </div>
    <div className="space-y-2 border-t p-3 md:hidden">
      <div className="flex items-start gap-2">{editable && <input type="checkbox" checked={seleccionada} onChange={onToggle} aria-label={`Incluir a ${fila.empleado_nombre ?? 'empleado'}`} className="mt-1" />}<div className="min-w-0 flex-1"><div className="font-medium">{fila.empleado_nombre}</div><div className="text-xs text-gray-500">{fila.puesto_nombre ?? fila.departamento_nombre ?? '—'}</div>{fila.solicitudes?.length ? <div className="mt-1 space-y-0.5 text-[11px] text-gray-500">{fila.solicitudes.map(s => <div key={s.solicitud_id}>Solicitud #{s.solicitud_id} · {dateLabel(s.fecha_inicio)}–{dateLabel(s.fecha_fin)} · {s.dias_laborables} jornadas</div>)}</div> : <div className="mt-1 text-[11px] text-amber-700">Sin solicitud aprobada vinculada</div>}</div>{editable && <IconButton label={seleccionada ? "Opciones del empleado" : "Incluye al empleado para habilitar opciones"} icon={<MoreVertical className="h-4 w-4" />} onClick={onEdit} disabled={!seleccionada} />}</div>
      <div className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
        <Data label="Días acumulados" value={number(fila.dias_disponibles)} />
        <Data label="Días a consumir" value={number(fila.dias_consumidos)} />
        <Data label="Salario acumulado" value={money(fila.salario_disponible)} />
        <Data label="A cobrar" value={money(fila.salario_consumido)} />
        <Data label="Bonificaciones" value={money(fila.bonificaciones)} />
        <Data label="P.A.T." value={money(fila.pat)} />
        <Data label="Impuesto" value={money(fila.impuesto)} />
        <Data label="Deduc" value={money(fila.deducciones)} />
        <Data label="Neto" value={money(fila.neto_a_cobrar)} strong />
      </div>
    </div>
  </>;
}

function EditarVacaciones({ casosUso, nominaId, fila, pending, onClose, onSave }: {
  casosUso: CasosUsoNominaVacaciones; nominaId: number; fila: RrhhNominaVacacionesCandidato; pending: boolean; onClose: () => void;
  onSave: (v: { dias: number; bon: number; ded: number; condiciones_extra: { condicion_extra_id: number; cantidad_horas: number }[] }) => void;
}) {
  const catalogo = useQuery({ queryKey: ['rrhh', 'nomina', 'condiciones-extra'], queryFn: () => casosUso.listarCondicionesExtra() });
  const aplicadas = useQuery({ queryKey: ['rrhh', 'nomina-vacaciones', nominaId, 'empleado', fila.empleado_id, 'condiciones-extra'], queryFn: () => casosUso.obtenerCondicionesExtraNominaVacaciones(nominaId, fila.empleado_id) });
  const dias = String(fila.dias_consumidos);
  const [bon, setBon] = useState(String(fila.bonificaciones));
  const [ded, setDed] = useState(String(fila.deducciones));
  const [condiciones, setCondiciones] = useState<{ condicion_extra_id: number; cantidad_horas: string }[]>([]);
  const [nueva, setNueva] = useState('');
  const [horas, setHoras] = useState('0');
  useEffect(() => { setCondiciones((aplicadas.data ?? []).map(x => ({ condicion_extra_id: x.condicion_extra_id, cantidad_horas: String(x.cantidad_horas) }))); }, [aplicadas.data]);
  const agregar = () => { const idCondicion = Number(nueva); if (!idCondicion || condiciones.some(x => x.condicion_extra_id === idCondicion)) return; setCondiciones(prev => [...prev, { condicion_extra_id: idCondicion, cantidad_horas: horas }]); setNueva(''); setHoras('0'); };
  const totalPat = condiciones.reduce((sum, x) => sum + Number(x.cantidad_horas) * Number(catalogo.data?.find(c => c.id === x.condicion_extra_id)?.tarifa_x_hora ?? 0), 0);
  const valido = [dias, bon, ded, ...condiciones.map(x => x.cantidad_horas)].every(x => x.trim() !== '' && Number.isFinite(Number(x)) && Number(x) >= 0) && Number(dias) <= Number(fila.dias_disponibles);
  return <ModalOverlay isOpen onClose={onClose} ariaLabel={`Opciones de ${fila.empleado_nombre ?? 'empleado'}`} className="items-center justify-center p-4">
    <div className="w-full max-w-xl max-h-[90dvh] space-y-4 overflow-y-auto rounded-xl bg-white p-5 shadow-xl">
      <div className="border-b pb-3"><h2 className="font-semibold text-gray-900">Opciones de {fila.empleado_nombre}</h2><p className="mt-1 text-sm text-gray-500">Los importes de la nómina se recalculan al guardar los cambios.</p></div>
      <div className="rounded-lg bg-gray-50 p-3 text-sm"><div className="flex justify-between"><span className="text-gray-500">Días acumulados</span><strong>{number(fila.dias_disponibles)}</strong></div><div className="mt-1 flex justify-between"><span className="text-gray-500">Salario acumulado</span><strong>{money(fila.salario_disponible)}</strong></div><p className="mt-2 text-xs text-gray-500">El salario a cobrar se calcula proporcionalmente a los días consumidos.</p></div>
      <div className="rounded-lg border border-brand-100 bg-brand-50/50 p-3">
        <h3 className="text-sm font-semibold text-gray-800">Solicitudes de vacaciones asociadas</h3>
        {fila.solicitudes?.length ? <ul className="mt-2 space-y-1 text-xs text-gray-600">{fila.solicitudes.map(s => <li key={s.solicitud_id}>Solicitud #{s.solicitud_id}: {dateLabel(s.fecha_inicio)} al {dateLabel(s.fecha_fin)} · {s.dias_laborables} jornadas laborables · {estadoSolicitudLabel(s.estado)}</li>)}</ul> : <p className="mt-2 text-xs text-amber-700">No hay solicitudes asociadas. Guarda la selección para vincular las solicitudes aprobadas disponibles.</p>}
        <p className="mt-2 text-xs text-gray-500">Los días no se editan manualmente: se obtienen de las solicitudes aprobadas, contando lunes a sábado y excluyendo domingos.</p>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Días a consumir"><div className="rounded-md border bg-gray-50 px-3 py-2 text-sm font-semibold tabular-nums">{number(dias)}</div></Field>
        <Field label="Salario a cobrar"><div className="rounded-md border bg-gray-50 px-3 py-2 text-sm font-semibold tabular-nums">{money(Number(fila.salario_disponible) * (Number(fila.dias_disponibles) > 0 ? Number(dias) / Number(fila.dias_disponibles) : 0))}</div></Field>
        <Field label="Bonificaciones"><Input type="number" min="0" step="0.01" value={bon} onChange={e => setBon(e.target.value)} /></Field>
        <Field label="Deducciones"><Input type="number" min="0" step="0.01" value={ded} onChange={e => setDed(e.target.value)} /></Field>
      </div>
      <p className="text-xs text-gray-500">Las bonificaciones y deducciones se precargan con los movimientos calculados para la fecha de esta nómina. Puedes ajustarlas aquí; los importes se recalculan al guardar.</p>
      <section className="space-y-3 rounded-lg border p-3">
        <div><h3 className="text-sm font-semibold">P.A.T. — condiciones extra</h3><p className="text-xs text-gray-500">Selecciona las condiciones y sus horas aplicadas.</p></div>
        <div className="grid grid-cols-[minmax(0,1fr)_90px_auto] gap-2">
          <select value={nueva} onChange={e => setNueva(e.target.value)} className="min-w-0 rounded-md border px-2 py-2 text-sm"><option value="">Seleccionar condición</option>{(catalogo.data ?? []).map(c => <option key={c.id} value={c.id}>{c.nombre} · {money(c.tarifa_x_hora)}/h</option>)}</select>
          <Input type="number" min="0" step="0.01" aria-label="Horas" value={horas} onChange={e => setHoras(e.target.value)} />
          <Button type="button" size="sm" onClick={agregar} disabled={!nueva || !Number.isFinite(Number(horas)) || Number(horas) < 0}>Añadir</Button>
        </div>
        {(aplicadas.isLoading || catalogo.isLoading) && <p className="text-xs text-gray-500">Cargando condiciones...</p>}
        {condiciones.map(c => { const item = catalogo.data?.find(x => x.id === c.condicion_extra_id); return <div key={c.condicion_extra_id} className="grid grid-cols-[minmax(0,1fr)_90px_auto] items-center gap-2 text-sm"><span className="min-w-0">{item?.nombre ?? 'Condición'} · {money(item?.tarifa_x_hora)}/h</span><Input type="number" min="0" step="0.01" aria-label="Horas aplicadas" value={c.cantidad_horas} onChange={e => setCondiciones(prev => prev.map(x => x.condicion_extra_id === c.condicion_extra_id ? { ...x, cantidad_horas: e.target.value } : x))} /><button type="button" onClick={() => setCondiciones(prev => prev.filter(x => x.condicion_extra_id !== c.condicion_extra_id))} className="text-xs font-medium text-red-600 hover:underline">Quitar</button></div>; })}
        <p className="text-right text-sm">P.A.T. calculado: <strong>{money(totalPat)}</strong></p>
      </section>
      <div className="flex justify-end gap-2 border-t pt-3"><Button variant="outline" onClick={onClose} disabled={pending}>Cancelar</Button><Button onClick={() => onSave({ dias: Number(dias), bon: Number(bon), ded: Number(ded), condiciones_extra: condiciones.map(x => ({ condicion_extra_id: x.condicion_extra_id, cantidad_horas: Number(x.cantidad_horas) })) })} disabled={pending || !valido}>{pending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}Guardar cambios</Button></div>
    </div>
  </ModalOverlay>;
}

function PagosSection({ empleados, tiposPago, pagos, setPagos, onSave, pending }: {
  empleados: RrhhNominaVacacionesDetalle['empleados']; tiposPago: { id_tipo_pago: number; nombre: string }[];
  pagos: Record<number, { fecha: string; monto: string; metodo: string; referencia: string }>;
  setPagos: React.Dispatch<React.SetStateAction<Record<number, { fecha: string; monto: string; metodo: string; referencia: string }>>>;
  onSave: () => void; pending: boolean;
}) {
  return <Card><CardHeader className="pb-2"><div className="flex flex-wrap items-center justify-between gap-2"><div><h2 className="text-sm font-semibold text-gray-800">Pagos por empleado</h2><p className="text-xs text-gray-500">Registra fecha, importe, método y referencia del pago.</p></div><Button size="sm" onClick={onSave} disabled={pending}>{pending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}Guardar pagos</Button></div></CardHeader><CardContent>
    <div className="hidden overflow-x-auto md:block"><Table><TableHeader><TableRow><TableHead>Empleado</TableHead><TableHead>Fecha de pago</TableHead><TableHead>Monto</TableHead><TableHead>Método</TableHead><TableHead>Referencia</TableHead></TableRow></TableHeader><TableBody>{empleados.map(e => { const p = pagos[e.empleado_id] ?? { fecha: '', monto: '', metodo: '', referencia: '' }; return <TableRow key={e.empleado_id}><TableCell className="font-medium">{e.empleado_nombre}</TableCell><TableCell><DateInput value={p.fecha} onChange={v => setPagos(prev => ({ ...prev, [e.empleado_id]: { ...p, fecha: v } }))} /></TableCell><TableCell><Input type="number" min="0.01" step="0.01" value={p.monto} onChange={ev => setPagos(prev => ({ ...prev, [e.empleado_id]: { ...p, monto: ev.target.value } }))} className="w-32" /></TableCell><TableCell><select value={p.metodo} onChange={ev => setPagos(prev => ({ ...prev, [e.empleado_id]: { ...p, metodo: ev.target.value } }))} className="rounded-md border border-gray-300 px-2 py-2 text-sm"><option value="">Pendiente</option>{tiposPago.map(m => <option key={m.id_tipo_pago} value={m.id_tipo_pago}>{m.nombre}</option>)}</select></TableCell><TableCell><Input value={p.referencia} onChange={ev => setPagos(prev => ({ ...prev, [e.empleado_id]: { ...p, referencia: ev.target.value } }))} className="w-36" /></TableCell></TableRow>; })}</TableBody></Table></div>
    <div className="space-y-3 md:hidden">{empleados.map(e => { const p = pagos[e.empleado_id] ?? { fecha: '', monto: '', metodo: '', referencia: '' }; return <div key={e.empleado_id} className="space-y-2 rounded-lg border p-3"><div className="font-medium">{e.empleado_nombre}</div><div className="grid grid-cols-2 gap-2"><Field label="Fecha"><DateInput value={p.fecha} onChange={v => setPagos(prev => ({ ...prev, [e.empleado_id]: { ...p, fecha: v } }))} /></Field><Field label="Monto"><Input type="number" min="0.01" step="0.01" value={p.monto} onChange={ev => setPagos(prev => ({ ...prev, [e.empleado_id]: { ...p, monto: ev.target.value } }))} /></Field><Field label="Método"><select value={p.metodo} onChange={ev => setPagos(prev => ({ ...prev, [e.empleado_id]: { ...p, metodo: ev.target.value } }))} className="w-full rounded-md border px-2 py-2 text-sm"><option value="">Pendiente</option>{tiposPago.map(m => <option key={m.id_tipo_pago} value={m.id_tipo_pago}>{m.nombre}</option>)}</select></Field><Field label="Referencia"><Input value={p.referencia} onChange={ev => setPagos(prev => ({ ...prev, [e.empleado_id]: { ...p, referencia: ev.target.value } }))} /></Field></div></div>; })}</div>
  </CardContent></Card>;
}

function StatusBadge({ estado }: { estado: string }) { const status = STATUS[estado] ?? STATUS.pre_nomina; return <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${status.className}`}>{status.label}</span>; }
function Summary({ title, value }: { title: string; value: string }) { return <Card><CardContent className="p-4"><p className="text-xs text-gray-500">{title}</p><p className="mt-1 truncate text-lg font-semibold tabular-nums text-gray-900">{value}</p></CardContent></Card>; }
function SectionTitle({ title, subtitle }: { title: string; subtitle: string }) { return <div className="border-b border-gray-100 pb-2"><h3 className="text-sm font-semibold text-gray-800">{title}</h3><p className="text-xs text-gray-500">{subtitle}</p></div>; }
function Field({ label, children }: { label: string; children: React.ReactNode }) { return <label className="block space-y-1 text-sm"><span className="font-medium text-gray-700">{label}</span>{children}</label>; }
function Data({ label, value, strong = false }: { label: string; value: string; strong?: boolean }) { return <div className="flex justify-between gap-2"><span className="text-xs text-gray-500">{label}</span><span className={`text-right tabular-nums ${strong ? 'font-semibold' : 'font-medium'}`}>{value}</span></div>; }
function LoadingRows() { return <div className="space-y-2 py-4">{Array.from({ length: 5 }, (_, i) => <div key={i} className="h-10 animate-pulse rounded-md bg-gray-100" />)}</div>; }
function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) { return <div className="flex flex-col items-center gap-2 py-10 text-center"><p className="text-sm text-gray-600">{message}</p><Button size="sm" variant="outline" onClick={onRetry}><RefreshCw className="h-4 w-4" />Reintentar</Button></div>; }
function EmptyState({ message, onCreate }: { message: string; onCreate?: () => void }) { return <div className="flex flex-col items-center gap-3 py-10 text-center"><Wallet className="h-8 w-8 text-gray-300" /><p className="text-sm text-gray-500">{message}</p>{onCreate && <Button size="sm" onClick={onCreate}>Nueva nómina</Button>}</div>; }
