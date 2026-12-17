import { useEffect, useState } from 'react';
import { CreateButton, Modal, PageHeader } from '@/shared/ui/components';
import { BookOpen } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';

type Competencia = { id: number; nombre: string; codigo: string };
type Escala = { id: number; nombre: string };
type Nivel = { id: number; etiqueta: string; codigo: string; escala_id: number };
type Perfil = { id: number; puesto_id: number; observaciones?: string | null };
type Empleado = { id: number; nombre: string; apellido: string; codigo_empleado?: string | null; puesto_id?: number | null };
type Puesto = { id_puesto: number; nombre: string; departamento_nombre?: string | null };
type Brecha = { competencia_id: number; competencia: string; codigo: string; nivel_requerido_id: number; nivel_requerido: string; nivel_actual_id: number | null; nivel_actual: string | null; estado_valoracion: string; comparabilidad: string; tipo_brecha: string; brecha_niveles: number | null; brecha_numerica: number | null; obligatoria: boolean; criticidad: string; cursos_recomendados: Array<{ id: number; codigo: string; nombre: string }> };
type Evidencia = { id: number; tipo: string; nombre_archivo?: string | null; referencia_documento?: string | null; descripcion?: string | null; fecha_emision?: string | null; fecha_vencimiento?: string | null; validada: boolean };
type Valoracion = { id: number; competencia_id: number; escala_id: number; nivel_id: number | null; estado_valoracion: string; fecha_valoracion?: string | null; fuente?: string | null; observaciones?: string | null };
type ActividadPdiDraft = { descripcion: string; fecha_objetivo: string };

const input = 'w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm';
const button = 'rounded-lg bg-brand-600 px-3 py-2 text-sm font-semibold text-white disabled:opacity-40';

type Api = { get<T>(path: string, params?: Record<string, unknown>): Promise<T>; post<T = unknown>(path: string, body?: unknown): Promise<T>; put<T = unknown>(path: string, body: unknown): Promise<T>; delete<T = unknown>(path: string): Promise<T> };

export function CompetenciasGestionPanel({ apiClient, puestoInicial, soloPerfiles = false, soloEmpleados = false, empleadoInicial }: { apiClient: Api; puestoInicial?: number; soloPerfiles?: boolean; soloEmpleados?: boolean; empleadoInicial?: number }) {
  const qc = useQueryClient();
  const [puestoId, setPuestoId] = useState(puestoInicial ? String(puestoInicial) : '');
  const [empleadoId, setEmpleadoId] = useState(empleadoInicial ? String(empleadoInicial) : '');
  const [buscarRequisito, setBuscarRequisito] = useState('');
  const [buscarValoracion, setBuscarValoracion] = useState('');
  const [pdiOpen, setPdiOpen] = useState(false);
  const [pdiObjetivo, setPdiObjetivo] = useState('Cerrar las brechas de competencias del puesto actual.');
  const [pdiFechaInicio, setPdiFechaInicio] = useState(new Date().toISOString().slice(0, 10));
  const [pdiFechaFin, setPdiFechaFin] = useState('');
  const [pdiSeleccionadas, setPdiSeleccionadas] = useState<number[]>([]);
  const [pdiActividades, setPdiActividades] = useState<Record<number, ActividadPdiDraft[]>>({});
  const [perfilId, setPerfilId] = useState<number | null>(null);
  const [escalaId, setEscalaId] = useState('');
  const [requisito, setRequisito] = useState({ competencia_id: '', nivel_requerido_id: '', peso: '100', criticidad: 'MEDIA', obligatoria: true });
  const [valoracionId, setValoracionId] = useState<number | null>(null);
  const [valoracionOriginal, setValoracionOriginal] = useState<string | null>(null);
  const [requisitoOriginal, setRequisitoOriginal] = useState<string | null>(null);
  const [evidenciaOriginal, setEvidenciaOriginal] = useState<string | null>(null);
  const [requisitoOpen, setRequisitoOpen] = useState(false);
  const [valoracionOpen, setValoracionOpen] = useState(false);
  const [evidenciasOpen, setEvidenciasOpen] = useState(false);
  const [evidencia, setEvidencia] = useState({ tipo: 'DOCUMENTO', nombre_archivo: '', referencia_documento: '', descripcion: '', fecha_emision: '', fecha_vencimiento: '' });
  const [valoracion, setValoracion] = useState({ nivel_id: '', estado_valoracion: 'NO_EVALUADO', fuente: 'MANUAL', fecha_valoracion: new Date().toISOString().slice(0, 10), observaciones: '' });
  useEffect(() => { if (puestoInicial) { setPuestoId(String(puestoInicial)); setPerfilId(null); } }, [puestoInicial]);
  useEffect(() => { if (empleadoInicial) { setEmpleadoId(String(empleadoInicial)); setValoracionId(null); } }, [empleadoInicial]);

  const puestos = useQuery({ queryKey: ['rrhh', 'competencias', 'puestos'], queryFn: () => apiClient.get<Puesto[]>('/rrhh/puestos', { limit: 500, activo: true }) });
  const empleados = useQuery({ queryKey: ['rrhh', 'competencias', 'empleados'], queryFn: () => apiClient.get<Empleado[]>('/rrhh/empleados', { limit: 1000, activo: true }) });
  const empleadoSeleccionado = (empleados.data || []).find(e => e.id === Number(empleadoId));
  const puestoSeleccionado = (puestos.data || []).find(p => p.id_puesto === Number(puestoId));
  useEffect(() => {
    if (soloEmpleados && empleadoSeleccionado?.puesto_id) setPuestoId(String(empleadoSeleccionado.puesto_id));
  }, [soloEmpleados, empleadoSeleccionado?.puesto_id]);
  const competencias = useQuery({ queryKey: ['rrhh', 'competencias', 'activas'], queryFn: () => apiClient.get<Competencia[]>('/rrhh/competencias/catalogo') });
  const escalas = useQuery({ queryKey: ['rrhh', 'competencias', 'escalas'], queryFn: () => apiClient.get<Escala[]>('/rrhh/competencias/escalas') });
  const niveles = useQuery({ queryKey: ['rrhh', 'competencias', 'niveles', escalaId], queryFn: () => apiClient.get<Nivel[]>(`/rrhh/competencias/escalas/${escalaId}/niveles`), enabled: !!escalaId });
  const perfiles = useQuery({ queryKey: ['rrhh', 'competencias', 'perfiles', puestoId], queryFn: () => apiClient.get<Perfil[]>('/rrhh/competencias/perfiles', { puesto_id: Number(puestoId) }), enabled: !!puestoId });
  useEffect(() => { const actual = perfiles.data?.[0]; if (actual) setPerfilId(actual.id); else setPerfilId(null); }, [perfiles.data]);
  const detalle = useQuery({ queryKey: ['rrhh', 'competencias', 'perfil', perfilId], queryFn: () => apiClient.get<{ perfil: Perfil; requisitos: Array<{ id: number; competencia_id: number; escala_id: number; nivel_requerido_id: number; obligatoria: boolean; peso?: number; criticidad: string }> }>(`/rrhh/competencias/perfiles/${perfilId}`), enabled: perfilId !== null });
  const valoraciones = useQuery({ queryKey: ['rrhh', 'competencias', 'empleado', empleadoId], queryFn: () => apiClient.get<Valoracion[]>(`/rrhh/competencias/empleados/${empleadoId}`), enabled: !!empleadoId });
  const evidencias = useQuery({ queryKey: ['rrhh', 'competencias', 'evidencias', valoracionId], queryFn: () => apiClient.get<Evidencia[]>(`/rrhh/competencias/valoraciones/${valoracionId}/evidencias`), enabled: valoracionId !== null });
  const brecha = useQuery({ queryKey: ['rrhh', 'competencias', 'brecha', empleadoId], queryFn: () => apiClient.get<{ perfil: { id: number; puesto_id: number } | null; resumen: { total: number; cubiertas: number; brechas: number; sin_valoracion: number; no_comparables: number; porcentaje_cobertura: number }; brechas: Brecha[] }>(`/rrhh/competencias/empleados/${empleadoId}/brecha`), enabled: false });
  useEffect(() => {
    const elegibles = new Set((brecha.data?.brechas || [])
      .filter(item => ['BRECHA', 'SIN_VALORACION'].includes(item.tipo_brecha))
      .map(item => item.competencia_id));
    setPdiSeleccionadas(actual => actual.filter(id => elegibles.has(id)));
  }, [brecha.data]);

  const historial = useQuery({ queryKey: ['rrhh', 'competencias', 'historial', empleadoId], queryFn: () => apiClient.get<Array<{ id: number; estado_anterior?: string; estado_nuevo: string; fuente: string; fecha_cambio: string; observaciones?: string }>>(`/rrhh/competencias/empleados/${empleadoId}/historial`), enabled: !!empleadoId });
  const nivelesPerfil = useQuery({
    queryKey: ['rrhh', 'competencias', 'niveles-perfil', detalle.data?.requisitos.map(r => r.escala_id).join(',')],
    queryFn: async () => {
      const ids = [...new Set((detalle.data?.requisitos || []).map(r => r.escala_id))];
      const listas = await Promise.all(ids.map(id => apiClient.get<Nivel[]>(`/rrhh/competencias/escalas/${id}/niveles`)));
      return listas.flat();
    },
    enabled: !!detalle.data,
  });
  const nivelesEmpleado = useQuery({
    queryKey: ['rrhh', 'competencias', 'niveles-empleado', valoraciones.data?.map(v => v.escala_id).join(',')],
    queryFn: async () => {
      const ids = [...new Set((valoraciones.data || []).map(v => v.escala_id))];
      const listas = await Promise.all(ids.map(id => apiClient.get<Nivel[]>(`/rrhh/competencias/escalas/${id}/niveles`)));
      return listas.flat();
    },
    enabled: !!valoraciones.data?.length,
  });
  const requisitosFiltrados = (detalle.data?.requisitos || []).filter(r => {
    const competencia = competencias.data?.find(c => c.id === r.competencia_id);
    const termino = buscarRequisito.trim().toLowerCase();
    return !termino || `${competencia?.codigo || ''} ${competencia?.nombre || ''}`.toLowerCase().includes(termino);
  });
  const competenciasAsignadas = new Set((detalle.data?.requisitos || []).map(r => r.competencia_id));
  const competenciasDisponibles = (competencias.data || []).filter(c => !competenciasAsignadas.has(c.id));
  const valoracionesFiltradas = (valoraciones.data || []).filter(v =>
    (competencias.data?.find(c => c.id === v.competencia_id)?.nombre || '').toLowerCase().includes(buscarValoracion.trim().toLowerCase()),
  );
  const filasCompetencias = (detalle.data?.requisitos || []).map(r => ({
    requisito: r,
    valoracion: (valoraciones.data || []).find(v => v.competencia_id === r.competencia_id),
    competencia: competencias.data?.find(c => c.id === r.competencia_id),
    nivelRequerido: nivelesPerfil.data?.find(n => n.id === r.nivel_requerido_id)?.etiqueta || '—',
  })).filter(row => (row.competencia?.nombre || '').toLowerCase().includes(buscarValoracion.trim().toLowerCase()));
  const competenciasSinPerfil = (valoraciones.data || [])
    .filter(v => !(detalle.data?.requisitos || []).some(r => r.competencia_id === v.competencia_id))
    .map(v => ({ requisito: null, valoracion: v, competencia: competencias.data?.find(c => c.id === v.competencia_id), nivelRequerido: '—' }))
    .filter(row => (row.competencia?.nombre || '').toLowerCase().includes(buscarValoracion.trim().toLowerCase()));
  const filasVisibles = [...filasCompetencias, ...competenciasSinPerfil];
  const totalRequeridas = detalle.data?.requisitos.length || 0;
  const totalValoradas = (detalle.data?.requisitos || []).filter(r => {
    const v = (valoraciones.data || []).find(item => item.competencia_id === r.competencia_id);
    return v?.estado_valoracion === 'VIGENTE' && v.nivel_id !== null;
  }).length;
  const totalPendientes = Math.max(totalRequeridas - totalValoradas, 0);
  const abrirValoracion = (v: Valoracion) => {
    setValoracionId(v.id);
    const inicial = {
      nivel_id: v.nivel_id ? String(v.nivel_id) : '',
      estado_valoracion: v.estado_valoracion,
      fuente: v.fuente || 'MANUAL',
      fecha_valoracion: v.fecha_valoracion || '',
      observaciones: v.observaciones || '',
    };
    setValoracion(inicial);
    setValoracionOriginal(JSON.stringify(inicial));
    setEscalaId(String(v.escala_id));
    setValoracionOpen(true);
  };

  const crearPerfil = useMutation({
    mutationFn: () => apiClient.post<Perfil>('/rrhh/competencias/perfiles', { puesto_id: Number(puestoId) }),
    onSuccess: p => { setPerfilId(p.id); qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'perfiles'] }); toast.success('Perfil del puesto disponible'); },
    onError: (e: Error) => toast.error(e.message),
  });
  const agregar = useMutation({
    mutationFn: () => {
      const peso = Number(requisito.peso);
      if (!perfilId || !requisito.competencia_id || !escalaId || !requisito.nivel_requerido_id) throw new Error('Completa competencia, escala y nivel requerido.');
      if (!Number.isFinite(peso) || peso < 0 || peso > 100) throw new Error('El peso debe estar entre 0 y 100.');
      return apiClient.post('/rrhh/competencias/perfiles/' + perfilId + '/requisitos', { ...requisito, competencia_id: Number(requisito.competencia_id), escala_id: Number(escalaId), nivel_requerido_id: Number(requisito.nivel_requerido_id), peso });
    },
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'perfil', perfilId] }); toast.success('Competencia agregada al perfil'); setRequisitoOriginal(null); setRequisitoOpen(false); },
    onError: (e: Error) => toast.error(e.message),
  });
  const quitar = useMutation({
    mutationFn: (id: number) => apiClient.delete('/rrhh/competencias/perfiles/' + perfilId + '/requisitos/' + id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'perfil', perfilId] }); toast.success('Requisito eliminado'); },
    onError: (e: Error) => toast.error(e.message),
  });
  const crearEvidencia = useMutation({
    mutationFn: () => {
      if (!valoracionId || !evidencia.tipo.trim()) throw new Error('Indica el tipo de evidencia.');
      if (evidencia.fecha_emision && evidencia.fecha_vencimiento && evidencia.fecha_vencimiento < evidencia.fecha_emision) throw new Error('La fecha de vencimiento no puede ser anterior a la emisión.');
      return apiClient.post<Evidencia>(`/rrhh/competencias/valoraciones/${valoracionId}/evidencias`, { ...evidencia, tipo: evidencia.tipo.trim(), fecha_emision: evidencia.fecha_emision || null, fecha_vencimiento: evidencia.fecha_vencimiento || null });
    },
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'evidencias', valoracionId] }); const limpia = { tipo: 'DOCUMENTO', nombre_archivo: '', referencia_documento: '', descripcion: '', fecha_emision: '', fecha_vencimiento: '' }; setEvidencia(limpia); setEvidenciaOriginal(JSON.stringify(limpia)); toast.success('Evidencia registrada'); },
    onError: (e: Error) => toast.error(e.message),
  });
  const validarEvidencia = useMutation({
    mutationFn: (id: number) => apiClient.post(`/rrhh/competencias/evidencias/${id}/validar`, {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'evidencias', valoracionId] }),
    onError: (e: Error) => toast.error(e.message),
  });
  const eliminarEvidencia = useMutation({
    mutationFn: (id: number) => apiClient.delete(`/rrhh/competencias/evidencias/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'evidencias', valoracionId] }),
    onError: (e: Error) => toast.error(e.message),
  });
  const generarPdi = useMutation({
    mutationFn: () => {
      const competenciasPdi = pdiSeleccionadas.map(competencia_id => ({
        competencia_id,
        actividades: (pdiActividades[competencia_id] || []).map(item => ({
          descripcion: item.descripcion.trim(), fecha_objetivo: item.fecha_objetivo || null,
        })),
      }));
      if (!pdiObjetivo.trim()) throw new Error('Define el objetivo general del PDI.');
      if (!pdiFechaInicio || (pdiFechaFin && pdiFechaFin < pdiFechaInicio)) throw new Error('Revisa las fechas del PDI.');
      if (!competenciasPdi.length || competenciasPdi.some(item => !item.actividades.length || item.actividades.some(a => a.descripcion.length < 5))) throw new Error('Cada competencia necesita al menos una actividad de cinco caracteres.');
      return apiClient.post<{ plan: { id: number }; acciones_creadas: number }>(
        `/rrhh/competencias/empleados/${empleadoId}/pdi/generar-desde-brechas`,
        { objetivo_general: pdiObjetivo.trim(), fecha_inicio: pdiFechaInicio, fecha_fin: pdiFechaFin || null, competencias: competenciasPdi },
      );
    },
    onSuccess: result => {
      toast.success(`PDI borrador creado con ${result.acciones_creadas} actividades`);
      setPdiOpen(false); setPdiSeleccionadas([]); setPdiActividades({});
      qc.invalidateQueries({ queryKey: ['rrhh', 'capacitacion', 'pdi', empleadoId] });
      qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'brecha', empleadoId] });
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const actualizar = useMutation({
    mutationFn: () => {
      if (!valoracionId) throw new Error('No se encontró la valoración que se desea actualizar.');
      if (valoracion.estado_valoracion === 'VIGENTE' && !valoracion.nivel_id) throw new Error('Selecciona el nivel demostrado para una valoración vigente.');
      if (!valoracion.fecha_valoracion) throw new Error('Indica la fecha de valoración.');
      if (!valoracion.fuente.trim()) throw new Error('Indica la fuente de la valoración.');
      return apiClient.put('/rrhh/competencias/valoraciones/' + valoracionId, { nivel_id: valoracion.nivel_id ? Number(valoracion.nivel_id) : null, estado_valoracion: valoracion.estado_valoracion, fecha_valoracion: valoracion.fecha_valoracion, fuente: valoracion.fuente.trim(), observaciones: valoracion.observaciones.trim() || null });
    },
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'empleado', empleadoId] }); qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'historial', empleadoId] }); toast.success('Valoración actualizada y guardada en el historial'); setValoracionId(null); setValoracionOriginal(null); setValoracionOpen(false); },
    onError: (e: Error) => toast.error(e.message),
  });

  const abrirRequisito = () => {
    const inicial = { competencia_id: '', nivel_requerido_id: '', peso: '100', criticidad: 'MEDIA', obligatoria: true };
    setRequisito(inicial);
    setRequisitoOriginal(JSON.stringify(inicial));
    setEscalaId('');
    setRequisitoOpen(true);
  };
  const handleNuevoRequisito = async () => {
    if (!puestoId || crearPerfil.isPending || agregar.isPending) return;
    if (!perfilId) {
      try { await crearPerfil.mutateAsync(); } catch { return; }
    }
    abrirRequisito();
  };
  const cerrarRequisito = () => {
    if (agregar.isPending) return;
    if (requisitoOriginal && JSON.stringify(requisito) !== requisitoOriginal && !window.confirm('Hay datos sin guardar. ¿Deseas descartarlos?')) return;
    setRequisitoOpen(false);
    setRequisitoOriginal(null);
  };
  const abrirEvidencias = (v: Valoracion) => {
    const inicial = { tipo: 'DOCUMENTO', nombre_archivo: '', referencia_documento: '', descripcion: '', fecha_emision: '', fecha_vencimiento: '' };
    setValoracionId(v.id);
    setEvidencia(inicial);
    setEvidenciaOriginal(JSON.stringify(inicial));
    setEvidenciasOpen(true);
  };
  const cerrarEvidencias = () => {
    if (crearEvidencia.isPending) return;
    if (evidenciaOriginal && JSON.stringify(evidencia) !== evidenciaOriginal && !window.confirm('Hay datos de evidencia sin guardar. ¿Deseas descartarlos?')) return;
    setEvidenciasOpen(false);
    setEvidenciaOriginal(null);
  };

  const cerrarValoracion = () => {
    if (actualizar.isPending) return;
    if (valoracionOriginal && JSON.stringify(valoracion) !== valoracionOriginal && !window.confirm('Hay cambios sin guardar. ¿Deseas descartarlos?')) return;
    setValoracionOpen(false);
    setValoracionOriginal(null);
  };

  return <section className="space-y-5">
    {soloPerfiles && <PageHeader title={<span className="inline-flex items-center gap-2"><BookOpen className="h-5 w-5 text-brand-600" />Competencias del puesto</span>} subtitle={`Competencias y niveles requeridos para ${puestoSeleccionado?.nombre || 'este puesto'}.`} actions={<CreateButton label="Nuevo" onClick={handleNuevoRequisito} size="sm" disabled={!puestoId || perfiles.isLoading || crearPerfil.isPending || agregar.isPending || (!!perfilId && detalle.isLoading)} />} />}
    {(empleados.isError || competencias.isError || escalas.isError || puestos.isError) && <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700"><span>No se pudieron cargar algunos catálogos necesarios para gestionar las competencias.</span><button type="button" className="rounded-md border border-red-300 px-3 py-1.5 font-medium" onClick={() => { void empleados.refetch(); void competencias.refetch(); void escalas.refetch(); void puestos.refetch(); }}>Reintentar carga</button></div>}

    {soloEmpleados && <div className="space-y-5">
      <section className="rounded-xl border border-gray-200 bg-white p-4 md:p-5">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0">
            <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">Ficha del empleado</p>
            <h2 className="mt-1 text-xl font-semibold text-gray-900">{empleadoSeleccionado ? `${empleadoSeleccionado.nombre} ${empleadoSeleccionado.apellido}` : 'Competencias del empleado'}</h2>
            <p className="mt-1 text-sm text-gray-500">{empleadoSeleccionado?.codigo_empleado ? `Código: ${empleadoSeleccionado.codigo_empleado} · ` : ''}{(puestos.data || []).find(p => p.id_puesto === empleadoSeleccionado?.puesto_id)?.nombre || 'Puesto no especificado'}{(puestos.data || []).find(p => p.id_puesto === empleadoSeleccionado?.puesto_id)?.departamento_nombre ? ` · ${(puestos.data || []).find(p => p.id_puesto === empleadoSeleccionado?.puesto_id)?.departamento_nombre}` : ''}</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <span className="rounded-lg bg-gray-50 px-3 py-2 text-xs text-gray-600">Perfil del puesto</span>
            <span className="rounded-lg bg-gray-50 px-3 py-2 text-xs text-gray-600">{detalle.data?.requisitos.length || 0} competencias asignadas</span>
          </div>
        </div>
        <div className="mt-5 grid grid-cols-2 gap-3 border-t border-gray-100 pt-4 sm:grid-cols-3">
          <div><p className="text-xs text-gray-500">Requeridas</p><p className="mt-1 text-2xl font-semibold tabular-nums text-gray-900">{totalRequeridas}</p></div>
          <div><p className="text-xs text-gray-500">Con nivel vigente</p><p className="mt-1 text-2xl font-semibold tabular-nums text-gray-900">{totalValoradas}</p></div>
          <div className="col-span-2 sm:col-span-1"><p className="text-xs text-gray-500">Pendientes de valoración</p><p className="mt-1 text-2xl font-semibold tabular-nums text-gray-900">{totalPendientes}</p></div>
        </div>
      </section>

      <section className="overflow-hidden rounded-xl border border-gray-200 bg-white">
        <div className="flex flex-col gap-3 border-b border-gray-100 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div><h3 className="font-semibold text-gray-900">Competencias del puesto y del empleado</h3><p className="mt-1 text-xs text-gray-500">Compara el nivel requerido con el nivel demostrado. La brecha se analiza por separado y solo cuando lo solicites.</p></div>
          <div className="relative w-full sm:max-w-xs">
            <input aria-label="Buscar competencias del empleado" className={input} value={buscarValoracion} onChange={e => setBuscarValoracion(e.target.value)} placeholder="Buscar competencia…" />
            {buscarValoracion && <button type="button" aria-label="Limpiar búsqueda" className="absolute right-2 top-1/2 -translate-y-1/2 rounded px-2 py-1 text-xs text-gray-500 hover:bg-gray-100" onClick={() => setBuscarValoracion('')}>Limpiar</button>}
          </div>
        </div>

        {!empleadoId && <div className="p-8 text-center text-sm text-gray-500">No se encontró el empleado asociado a esta página.</div>}
        {empleadoId && puestos.isLoading && <div className="p-6 text-sm text-gray-500">Cargando información del puesto…</div>}
        {empleadoId && !puestos.isLoading && !empleadoSeleccionado?.puesto_id && <div className="p-6 text-sm text-gray-500">Este empleado no tiene un puesto asignado. No hay un perfil de competencias que comparar.</div>}
        {detalle.isLoading && <div className="p-6 text-sm text-gray-500">Cargando competencias requeridas…</div>}
        {detalle.isLoading && perfilId && <p className="border-t pt-4 text-sm text-gray-500">Cargando competencias requeridas…</p>}
        {detalle.isError && <div role="alert" className="flex items-center justify-between gap-3 p-4 text-sm text-red-700">No se pudo cargar el perfil de competencias del puesto.<button type="button" className="font-semibold underline" onClick={() => void detalle.refetch()}>Reintentar</button></div>}
        {valoraciones.isError && <div role="alert" className="flex items-center justify-between gap-3 border-t p-4 text-sm text-red-700">No se pudieron cargar las valoraciones.<button type="button" className="font-semibold underline" onClick={() => void valoraciones.refetch()}>Reintentar</button></div>}
        {valoraciones.isLoading && <div className="p-6 text-sm text-gray-500">Cargando niveles demostrados…</div>}

        {!detalle.isLoading && !detalle.isError && !valoraciones.isLoading && !valoraciones.isError && empleadoSeleccionado?.puesto_id && <div>
          <div className="hidden overflow-x-auto md:block">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50 text-xs font-semibold uppercase tracking-wide text-gray-500"><tr><th className="px-4 py-3">Competencia</th><th className="px-4 py-3">Nivel requerido</th><th className="px-4 py-3">Nivel demostrado</th><th className="px-4 py-3">Estado</th><th className="px-4 py-3 text-right">Acciones</th></tr></thead>
              <tbody className="divide-y divide-gray-100">
                {filasVisibles.map(row => {
                  const v = row.valoracion;
                  const nivel = nivelesEmpleado.data?.find(n => n.id === v?.nivel_id)?.etiqueta || '—';
                  const vigente = v?.estado_valoracion === 'VIGENTE' && !!v.nivel_id;
                  return <tr key={row.requisito?.id || v?.id} className="hover:bg-gray-50/70">
                    <td className="px-4 py-3"><p className="font-medium text-gray-900">{row.competencia?.nombre || `Competencia #${v?.competencia_id}`}</p><p className="mt-0.5 text-xs text-gray-400">{row.competencia?.codigo || ''}</p></td>
                    <td className="px-4 py-3 text-gray-600">{row.nivelRequerido}</td>
                    <td className="px-4 py-3 font-medium text-gray-900">{nivel}</td>
                    <td className="px-4 py-3"><span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${vigente ? 'bg-green-50 text-green-700' : 'bg-amber-50 text-amber-700'}`}>{vigente ? 'Vigente' : v?.estado_valoracion?.replaceAll('_', ' ') || 'Sin valoración'}</span></td>
                    <td className="px-4 py-3"><div className="flex justify-end gap-3 whitespace-nowrap">{v && <><button type="button" className="font-medium text-brand-700 hover:underline" onClick={() => abrirValoracion(v)}>Editar nivel</button><button type="button" className="font-medium text-gray-600 hover:underline" onClick={() => abrirEvidencias(v)}>Evidencias</button></>}</div></td>
                  </tr>;
                })}
                {!filasVisibles.length && <tr><td colSpan={5} className="px-4 py-12 text-center"><p className="font-medium text-gray-700">{buscarValoracion ? 'No hay coincidencias' : 'No hay competencias para mostrar'}</p><p className="mt-1 text-xs text-gray-500">{buscarValoracion ? 'Prueba con otro término de búsqueda.' : 'Verifica que el puesto tenga un perfil de competencias asignado.'}</p></td></tr>}
              </tbody>
            </table>
          </div>
          <div className="space-y-3 p-3 md:hidden">
            {filasVisibles.map(row => {
              const v = row.valoracion;
              const nivel = nivelesEmpleado.data?.find(n => n.id === v?.nivel_id)?.etiqueta || '—';
              const vigente = v?.estado_valoracion === 'VIGENTE' && !!v.nivel_id;
              return <article key={row.requisito?.id || v?.id} className="rounded-lg border border-gray-200 p-3">
                <div className="flex items-start justify-between gap-3"><div><h4 className="font-semibold text-gray-900">{row.competencia?.nombre || `Competencia #${v?.competencia_id}`}</h4><p className="mt-1 text-xs text-gray-500">{row.competencia?.codigo || ''}</p></div><span className={`shrink-0 rounded-full px-2 py-1 text-xs font-medium ${vigente ? 'bg-green-50 text-green-700' : 'bg-amber-50 text-amber-700'}`}>{vigente ? 'Vigente' : v?.estado_valoracion?.replaceAll('_', ' ') || 'Sin valorar'}</span></div>
                <dl className="mt-3 grid grid-cols-2 gap-3 border-t border-gray-100 pt-3 text-sm"><div><dt className="text-xs text-gray-500">Requerido</dt><dd className="mt-1 font-medium text-gray-800">{row.nivelRequerido}</dd></div><div><dt className="text-xs text-gray-500">Demostrado</dt><dd className="mt-1 font-medium text-gray-800">{nivel}</dd></div></dl>
                {v && <div className="mt-3 flex gap-4 border-t border-gray-100 pt-3"><button type="button" className="text-sm font-medium text-brand-700" onClick={() => abrirValoracion(v)}>Editar nivel</button><button type="button" className="text-sm font-medium text-gray-600" onClick={() => abrirEvidencias(v)}>Evidencias</button></div>}
              </article>;
            })}
            {!filasVisibles.length && <div className="rounded-lg border border-dashed p-6 text-center text-sm text-gray-500">{buscarValoracion ? 'No hay coincidencias para la búsqueda.' : 'No hay competencias asignadas al puesto.'}</div>}
          </div>
        </div>}
      </section>

      <section className="overflow-hidden rounded-xl border border-gray-200 bg-white">
        <div className="flex flex-col gap-3 border-b border-gray-100 p-4 md:flex-row md:items-center md:justify-between md:p-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">Evaluación y desarrollo</p>
            <h3 className="mt-1 text-lg font-semibold text-gray-900">Desarrollo de competencias</h3>
            <p className="mt-1 max-w-2xl text-sm text-gray-500">Compara el nivel demostrado con el requerido por el puesto. El análisis se ejecuta únicamente cuando lo solicitas y no modifica las valoraciones.</p>
          </div>
          <button type="button" className={button} disabled={!empleadoId || brecha.isFetching} onClick={() => brecha.refetch()}>{brecha.isFetching ? 'Analizando…' : brecha.data ? 'Actualizar análisis' : 'Analizar brechas'}</button>
        </div>
        {brecha.isError && <div role="alert" className="m-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">No se pudo realizar el análisis. <button type="button" className="font-semibold underline" onClick={() => void brecha.refetch()}>Reintentar</button></div>}
        {!brecha.data && !brecha.isError && <div className="p-6 text-center">
          <p className="font-medium text-gray-800">Todavía no se ha realizado el análisis</p>
          <p className="mt-1 text-sm text-gray-500">Ejecuta el análisis para identificar competencias cubiertas, brechas y competencias pendientes de valoración.</p>
        </div>}
        {brecha.data?.resumen && <div className="grid grid-cols-2 gap-3 border-b border-gray-100 p-4 sm:grid-cols-4 md:px-5">
          {[[ 'Competencias', brecha.data.resumen.total ],[ 'Cubiertas', brecha.data.resumen.cubiertas ],[ 'Con brecha', brecha.data.resumen.brechas ],[ 'Sin valoración', brecha.data.resumen.sin_valoracion ]].map(([label,value]) => <div key={String(label)}><p className="text-xs text-gray-500">{label}</p><p className="mt-1 text-2xl font-semibold tabular-nums text-gray-900">{value}</p></div>)}
        </div>}
        {brecha.data?.brechas && <div className="p-4 md:p-5">
          <div className="mb-3 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div><h4 className="font-semibold text-gray-900">Resultado del análisis</h4><p className="text-xs text-gray-500">Selecciona las competencias que deseas trabajar y define sus actividades antes de crear el PDI.</p></div>
            <button type="button" className={button} disabled={!pdiSeleccionadas.length || generarPdi.isPending} onClick={() => {
              const elegidas = (brecha.data?.brechas || []).filter(b => pdiSeleccionadas.includes(b.competencia_id));
              setPdiActividades(actual => {
                const next = { ...actual };
                elegidas.forEach(b => { if (!next[b.competencia_id]?.length) next[b.competencia_id] = [{ descripcion: `Desarrollar ${b.competencia}: alcanzar el nivel ${b.nivel_requerido}.`, fecha_objetivo: '' }]; });
                return next;
              });
              setPdiOpen(true);
            }}>Definir PDI ({pdiSeleccionadas.length})</button>
          </div>
          {!(brecha.data.brechas || []).some(b => ['BRECHA', 'SIN_VALORACION'].includes(b.tipo_brecha)) && <p className="mb-3 rounded-lg bg-gray-50 p-3 text-sm text-gray-600">No hay brechas ni competencias pendientes de valoración para generar un PDI.</p>}
          <div className="overflow-x-auto rounded-lg border border-gray-200">
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead className="bg-gray-50 text-xs text-gray-500"><tr><th className="px-3 py-3">Incluir</th><th className="px-3 py-3">Competencia</th><th className="px-3 py-3">Nivel demostrado</th><th className="px-3 py-3">Nivel requerido</th><th className="px-3 py-3">Resultado</th></tr></thead>
              <tbody className="divide-y divide-gray-100">{brecha.data.brechas.map(b => {
                const elegible = ['BRECHA', 'SIN_VALORACION'].includes(b.tipo_brecha);
                const checked = pdiSeleccionadas.includes(b.competencia_id);
                return <tr key={b.competencia_id} className={checked ? 'bg-brand-50/40' : ''}>
                  <td className="px-3 py-3">{elegible ? <input type="checkbox" aria-label={`Incluir ${b.competencia} en el PDI`} checked={checked} onChange={e => setPdiSeleccionadas(actual => e.target.checked ? [...actual, b.competencia_id] : actual.filter(id => id !== b.competencia_id))} /> : <span className="text-xs text-gray-300">—</span>}</td>
                  <td className="px-3 py-3"><p className="font-medium text-gray-900">{b.competencia}</p><p className="text-xs text-gray-400">{b.codigo}</p></td>
                  <td className="px-3 py-3 text-gray-600">{b.nivel_actual || 'Sin valorar'}</td>
                  <td className="px-3 py-3 text-gray-600">{b.nivel_requerido}</td>
                  <td className="px-3 py-3"><span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${b.tipo_brecha === 'CUBIERTA' ? 'bg-green-50 text-green-700' : b.tipo_brecha === 'BRECHA' ? 'bg-amber-50 text-amber-700' : 'bg-gray-100 text-gray-700'}`}>{b.tipo_brecha === 'CUBIERTA' ? 'Cubierta' : b.tipo_brecha === 'BRECHA' ? `Déficit ${Math.abs(b.brecha_niveles || 0)} nivel(es)` : b.tipo_brecha === 'SIN_VALORACION' ? 'Sin valoración' : 'No comparable'}</span></td>
                </tr>;
              })}
              {!brecha.data.brechas.length && <tr><td colSpan={5} className="p-6 text-center text-sm text-gray-500">El análisis no devolvió competencias.</td></tr>}</tbody>
            </table>
          </div>
        </div>}
      </section>

      <Modal isOpen={pdiOpen} onClose={() => { if (!generarPdi.isPending) setPdiOpen(false); }} className="!max-w-3xl">
        <form className="space-y-5 p-5 md:p-6" onSubmit={e => { e.preventDefault(); generarPdi.mutate(); }}>
          <header><p className="text-xs font-semibold uppercase tracking-wide text-brand-700">Plan de desarrollo individual</p><h3 className="mt-1 text-lg font-semibold text-gray-900">Preparar PDI</h3><p className="mt-1 text-sm text-gray-500">Define el propósito y las actividades. El plan se guardará como borrador.</p></header>
          <section className="grid gap-3 sm:grid-cols-2">
            <label className="space-y-1 text-sm font-medium sm:col-span-2">Objetivo general <span className="text-red-600">*</span><textarea required minLength={5} maxLength={2000} rows={3} className={input} value={pdiObjetivo} onChange={e => setPdiObjetivo(e.target.value)} /></label>
            <label className="space-y-1 text-sm font-medium">Fecha de inicio <span className="text-red-600">*</span><input required type="date" className={input} value={pdiFechaInicio} onChange={e => setPdiFechaInicio(e.target.value)} /></label>
            <label className="space-y-1 text-sm font-medium">Fecha de fin<input type="date" min={pdiFechaInicio} className={input} value={pdiFechaFin} onChange={e => setPdiFechaFin(e.target.value)} /></label>
          </section>
          <section className="space-y-4 border-t border-gray-100 pt-4">
            <div><h4 className="font-semibold text-gray-900">Competencias y actividades</h4><p className="text-xs text-gray-500">Cada actividad queda vinculada a su competencia.</p></div>
            {(brecha.data?.brechas || []).filter(b => pdiSeleccionadas.includes(b.competencia_id)).map(b => <article key={b.competencia_id} className="space-y-3 rounded-lg border border-gray-200 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2"><div><h5 className="text-sm font-semibold text-gray-900">{b.competencia}</h5><p className="text-xs text-gray-500">Actual: {b.nivel_actual || 'Sin valorar'} · Requerido: {b.nivel_requerido}</p></div><button type="button" className="text-xs font-semibold text-red-600" onClick={() => setPdiSeleccionadas(ids => ids.filter(id => id !== b.competencia_id))}>Quitar</button></div>
              {(pdiActividades[b.competencia_id] || []).map((actividad, index) => <div key={index} className="grid gap-2 rounded-md bg-gray-50 p-3 sm:grid-cols-[1fr_180px_auto]">
                <label className="space-y-1 text-xs font-medium">Actividad {index + 1}<textarea required minLength={5} maxLength={300} rows={2} className={input} value={actividad.descripcion} onChange={e => setPdiActividades(state => ({ ...state, [b.competencia_id]: (state[b.competencia_id] || []).map((item, i) => i === index ? { ...item, descripcion: e.target.value } : item) }))} /></label>
                <label className="space-y-1 text-xs font-medium">Fecha objetivo<input type="date" min={pdiFechaInicio} max={pdiFechaFin || undefined} className={input} value={actividad.fecha_objetivo} onChange={e => setPdiActividades(state => ({ ...state, [b.competencia_id]: (state[b.competencia_id] || []).map((item, i) => i === index ? { ...item, fecha_objetivo: e.target.value } : item) }))} /></label>
                <button type="button" className="self-end rounded-lg border border-gray-300 px-2 py-2 text-xs text-gray-600 disabled:opacity-40" disabled={(pdiActividades[b.competencia_id] || []).length === 1} onClick={() => setPdiActividades(state => ({ ...state, [b.competencia_id]: (state[b.competencia_id] || []).filter((_, i) => i !== index) }))}>Eliminar</button>
              </div>)}
              <button type="button" className="text-sm font-semibold text-brand-700" onClick={() => setPdiActividades(state => ({ ...state, [b.competencia_id]: [...(state[b.competencia_id] || []), { descripcion: '', fecha_objetivo: '' }] }))}>+ Añadir actividad</button>
            </article>)}
            {!pdiSeleccionadas.length && <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">Selecciona al menos una competencia para continuar.</p>}
          </section>
          <footer className="flex flex-wrap justify-end gap-2 border-t border-gray-100 pt-4">
            <button type="button" className="rounded-lg border border-gray-300 px-3 py-2 text-sm" disabled={generarPdi.isPending} onClick={() => setPdiOpen(false)}>Cancelar</button>
            <button type="submit" className={button} disabled={generarPdi.isPending || !pdiSeleccionadas.length || !pdiObjetivo.trim()}>{generarPdi.isPending ? 'Creando borrador…' : 'Crear PDI borrador'}</button>
          </footer>
        </form>
      </Modal>
      <section className="rounded-xl border border-gray-200 bg-white p-4 md:p-5">
        <h3 className="font-semibold text-gray-900">Historial de valoraciones</h3>
        <p className="mt-1 text-xs text-gray-500">Registro cronológico de los cambios realizados en las competencias.</p>
        {historial.isError && <p role="alert" className="mt-3 text-sm text-red-700">No se pudo cargar el historial. <button type="button" className="font-semibold underline" onClick={() => void historial.refetch()}>Reintentar</button></p>}
        {historial.isLoading ? <p className="mt-3 text-sm text-gray-500">Cargando historial…</p> : (historial.data || []).length ? <ol className="mt-4 divide-y divide-gray-100">{(historial.data || []).map(h => <li key={h.id} className="py-3"><div className="flex flex-wrap items-center justify-between gap-2"><p className="text-sm font-medium text-gray-800">{h.estado_anterior || 'Nueva valoración'} → {h.estado_nuevo}</p><time className="text-xs text-gray-500">{new Date(h.fecha_cambio).toLocaleString()}</time></div><p className="mt-1 text-xs text-gray-500">Fuente: {h.fuente}{h.observaciones ? ` · ${h.observaciones}` : ''}</p></li>)}</ol> : <p className="mt-3 text-sm text-gray-500">Todavía no hay movimientos en el historial.</p>}
      </section>
    </div>}

    {!soloEmpleados && <div className={soloPerfiles ? 'space-y-4' : 'grid gap-5 xl:grid-cols-2'}>
      <div className="space-y-4 rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
        <div><h2 className="font-semibold text-gray-900">Perfil del puesto</h2><p className="text-xs text-gray-500">Competencias y niveles requeridos para este puesto.</p></div>
        {soloPerfiles ? <p className="text-sm text-gray-600">Puesto seleccionado: <strong>{puestoSeleccionado?.nombre || `#${puestoInicial}`}</strong>{puestoSeleccionado?.departamento_nombre ? ` · ${puestoSeleccionado.departamento_nombre}` : ''}</p> : <label className="block text-sm">Puesto<select className={input} value={puestoId} onChange={e => { setPuestoId(e.target.value); setPerfilId(null); }}><option value="">Seleccionar puesto</option>{(puestos.data || []).map(p => <option key={p.id_puesto} value={p.id_puesto}>{p.nombre}{p.departamento_nombre ? ` · ${p.departamento_nombre}` : ''}</option>)}</select></label>}
        {soloPerfiles && perfiles.isLoading && <p className="border-t pt-4 text-sm text-gray-500">Cargando perfil del puesto…</p>}
        {soloPerfiles && perfiles.isError && <div role="alert" className="border-t pt-4 text-sm text-red-700">No se pudo cargar el perfil. <button type="button" className="font-semibold underline" onClick={() => void perfiles.refetch()}>Reintentar</button></div>}
        {soloPerfiles && !perfiles.isLoading && !perfiles.isError && !perfilId && <div className="rounded-lg border border-dashed p-6 text-center"><p className="font-medium text-gray-800">El puesto todavía no tiene un perfil de competencias.</p><p className="mt-1 text-sm text-gray-500">Pulsa «Nuevo» para crear el perfil y agregar su primera competencia.</p></div>}
        {detalle.isError && <div role="alert" className="border-t pt-4 text-sm text-red-700">No se pudo cargar el detalle del perfil. <button type="button" className="font-semibold underline" onClick={() => void detalle.refetch()}>Reintentar</button></div>}
        {nivelesPerfil.isError && <div role="alert" className="border-t pt-4 text-sm text-red-700">No se pudieron cargar los niveles requeridos. <button type="button" className="font-semibold underline" onClick={() => void nivelesPerfil.refetch()}>Reintentar</button></div>}
        {!perfilId && !soloPerfiles && <div className="flex justify-end"><button type="button" className={button} disabled={!puestoId || crearPerfil.isPending} onClick={() => crearPerfil.mutate()}>{crearPerfil.isPending ? 'Creando…' : 'Crear perfil'}</button></div>}
        {detalle.data && <div className="space-y-3 border-t pt-3">
          <div className="flex flex-wrap items-center justify-between gap-2"><div><h3 className="font-medium">Competencias requeridas</h3><p className="text-xs text-gray-500">Los cambios se aplican al perfil actual del puesto.</p></div>{!soloPerfiles && <CreateButton label="Nuevo" onClick={abrirRequisito} size="sm" />}</div>
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center"><div className="w-full sm:max-w-md"><input aria-label="Buscar competencias requeridas" className={input} value={buscarRequisito} onChange={e => setBuscarRequisito(e.target.value)} placeholder="Buscar competencia..." /></div></div>
          <div className="overflow-x-auto rounded-lg border"><table className="w-full text-left text-xs"><thead className="bg-gray-50 text-gray-500"><tr><th className="p-3">Competencia</th><th className="p-3">Nivel requerido</th><th className="p-3">Peso</th><th className="p-3">Criticidad</th><th className="p-3 text-right">Opciones</th></tr></thead><tbody className="divide-y">{requisitosFiltrados.map(r => <tr key={r.id}><td className="p-3">{competencias.data?.find(c => c.id === r.competencia_id)?.nombre || `Competencia #${r.competencia_id}`}</td><td className="p-3">{nivelesPerfil.data?.find(n => n.id === r.nivel_requerido_id)?.etiqueta || `Nivel #${r.nivel_requerido_id}`}</td><td className="p-3">{r.peso ?? '—'}</td><td className="p-3">{r.criticidad}</td><td className="p-3 text-right"><button type="button" className="text-red-600 hover:underline" disabled={quitar.isPending} onClick={() => { if (window.confirm('¿Quitar esta competencia del perfil? Los empleados conservarán su historial.')) quitar.mutate(r.id); }}>Quitar</button></td></tr>)}{!requisitosFiltrados.length && <tr><td colSpan={5} className="p-5 text-center text-gray-500">{buscarRequisito ? 'No hay competencias que coincidan con la búsqueda.' : 'El perfil todavía no tiene competencias requeridas.'}</td></tr>}</tbody></table></div>
        </div>}
      </div>

      {!soloPerfiles && <div className="space-y-4 rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
        <div><h2 className="font-semibold text-gray-900">Competencias del empleado</h2><p className="text-xs text-gray-500">Consulta niveles demostrados, evidencia y brechas del puesto.</p></div>
        {soloEmpleados ? <p className="text-sm text-gray-600">Empleado: <strong>{(empleados.data || []).find(e => e.id === Number(empleadoId)) ? `${(empleados.data || []).find(e => e.id === Number(empleadoId))?.codigo_empleado ? `${(empleados.data || []).find(e => e.id === Number(empleadoId))?.codigo_empleado} · ` : ''}${(empleados.data || []).find(e => e.id === Number(empleadoId))?.nombre} ${(empleados.data || []).find(e => e.id === Number(empleadoId))?.apellido}` : `#${empleadoId}`}</strong></p> : <label className="block text-sm">Empleado<select className={input} value={empleadoId} onChange={e => { setEmpleadoId(e.target.value); setValoracionId(null); }}><option value="">Seleccionar empleado</option>{(empleados.data || []).map(e => <option key={e.id} value={e.id}>{e.codigo_empleado ? `${e.codigo_empleado} · ` : ''}{e.nombre} {e.apellido}</option>)}</select></label>}
        <div className="flex gap-2"><input aria-label="Buscar competencias del empleado" className={input} value={buscarValoracion} onChange={e => setBuscarValoracion(e.target.value)} placeholder="Buscar competencia..." /><button type="button" className="shrink-0 rounded-lg border px-3 text-sm text-gray-600 disabled:opacity-40" disabled={!buscarValoracion} onClick={() => setBuscarValoracion('')}>Limpiar</button></div>
        {valoraciones.isError && <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">No se pudieron cargar las competencias del empleado. <button type="button" className="font-semibold underline" onClick={() => void valoraciones.refetch()}>Reintentar</button></div>}
        {valoraciones.isLoading && <p className="text-sm text-gray-500">Cargando competencias del empleado…</p>}
        <div className="hidden overflow-x-auto rounded-lg border md:block"><table className="w-full text-left text-xs"><thead className="bg-gray-50 text-gray-500"><tr><th className="p-3">Competencia</th><th className="p-3">Estado</th><th className="p-3">Nivel</th><th className="p-3">Fecha</th><th className="p-3 text-right">Opciones</th></tr></thead><tbody className="divide-y">{valoracionesFiltradas.map(v => <tr key={v.id}><td className="p-3 font-medium">{competencias.data?.find(c => c.id === v.competencia_id)?.nombre || `#${v.competencia_id}`}</td><td className="p-3">{v.estado_valoracion}</td><td className="p-3">{nivelesEmpleado.data?.find(n => n.id === v.nivel_id)?.etiqueta || (v.nivel_id ? `Nivel #${v.nivel_id}` : '—')}</td><td className="p-3">{v.fecha_valoracion || '—'}</td><td className="p-3 text-right"><div className="inline-flex gap-3"><button type="button" className="text-brand-700 hover:underline" onClick={() => abrirValoracion(v)}>Editar</button><button type="button" className="text-brand-700 hover:underline" onClick={() => abrirEvidencias(v)}>Evidencias</button></div></td></tr>)}{!valoracionesFiltradas.length && <tr><td colSpan={5} className="p-5 text-center text-gray-500">{empleadoId ? 'No hay competencias valoradas.' : 'Selecciona un empleado para consultar sus competencias.'}</td></tr>}</tbody></table></div>
        <div className="space-y-2 md:hidden">
          {valoracionesFiltradas.map(v => <article key={v.id} className="rounded-lg border border-gray-200 bg-white p-3">
            <div className="font-semibold text-gray-900">{competencias.data?.find(item => item.id === v.competencia_id)?.nombre || `Competencia #${v.competencia_id}`}</div>
            <dl className="mt-2 grid grid-cols-2 gap-2 text-xs"><div><dt className="text-gray-500">Estado</dt><dd className="font-medium">{v.estado_valoracion}</dd></div><div><dt className="text-gray-500">Nivel</dt><dd className="font-medium">{nivelesEmpleado.data?.find(n => n.id === v.nivel_id)?.etiqueta || '—'}</dd></div><div><dt className="text-gray-500">Fecha</dt><dd>{v.fecha_valoracion || '—'}</dd></div></dl>
            <div className="mt-3 flex gap-3 border-t pt-2"><button type="button" className="text-sm font-medium text-brand-700" onClick={() => abrirValoracion(v)}>Editar valoración</button><button type="button" className="text-sm font-medium text-brand-700" onClick={() => abrirEvidencias(v)}>Evidencias</button></div>
          </article>)}
          {!valoracionesFiltradas.length && <p className="rounded-lg border p-4 text-center text-sm text-gray-500">{empleadoId ? 'No hay competencias valoradas.' : 'Selecciona un empleado para consultar sus competencias.'}</p>}
        </div>
        <div className="space-y-3 border-t pt-3">
          <div className="flex flex-wrap items-center justify-between gap-2"><div><h3 className="text-sm font-semibold">Análisis de brecha</h3><p className="text-xs text-gray-500">El análisis se ejecuta únicamente cuando el usuario lo solicita.</p></div><button className={button} disabled={!empleadoId || brecha.isFetching} onClick={() => brecha.refetch()}>{brecha.isFetching ? 'Analizando…' : 'Analizar brecha'}</button></div>
          {brecha.data?.perfil && <div className="flex flex-wrap items-center justify-between gap-2"><p className="text-xs text-gray-500">Perfil actual del puesto</p><button className={button} disabled={generarPdi.isPending || !(brecha.data.brechas || []).some(b => ['BRECHA', 'SIN_VALORACION'].includes(b.tipo_brecha))} onClick={() => generarPdi.mutate()}>{generarPdi.isPending ? 'Generando…' : 'Crear PDI desde brechas'}</button></div>}
          {brecha.isError && <p role="alert" className="rounded-lg bg-red-50 p-3 text-xs text-red-700">No se pudo realizar el análisis. <button type="button" className="font-semibold underline" onClick={() => void brecha.refetch()}>Reintentar</button></p>}
          {brecha.data?.resumen && <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">{[['Requisitos',brecha.data.resumen.total],['Cubiertas',brecha.data.resumen.cubiertas],['Brechas',brecha.data.resumen.brechas],['Sin evaluar',brecha.data.resumen.sin_valoracion],['Cobertura',`${Number(brecha.data.resumen.porcentaje_cobertura).toFixed(1)}%`]].map(([label,value]) => <div key={String(label)} className="rounded-lg bg-gray-50 p-2"><p className="text-xs text-gray-500">{label}</p><strong>{value}</strong></div>)}</div>}
          <div className="overflow-x-auto rounded-lg border"><table className="w-full text-left text-xs"><thead className="bg-gray-50 text-gray-500"><tr><th className="p-3">Competencia</th><th className="p-3">Actual</th><th className="p-3">Requerido</th><th className="p-3">Resultado</th></tr></thead><tbody className="divide-y">{(brecha.data?.brechas || []).map(b => <tr key={b.competencia_id}><td className="p-3">{b.competencia}</td><td className="p-3">{b.nivel_actual || '—'}</td><td className="p-3">{b.nivel_requerido}</td><td className="p-3">{b.tipo_brecha === 'CUBIERTA' ? 'Cubierta' : b.tipo_brecha === 'BRECHA' ? `Déficit ${Math.abs(b.brecha_niveles || 0)} nivel(es)` : b.tipo_brecha === 'SIN_VALORACION' ? 'Sin valoración' : 'No comparable'}</td></tr>)}</tbody></table></div>
          <div className="border-t pt-3"><h3 className="mb-2 text-sm font-semibold">Historial</h3>{historial.isError && <p role="alert" className="text-xs text-red-700">No se pudo cargar el historial. <button type="button" className="font-semibold underline" onClick={() => void historial.refetch()}>Reintentar</button></p>}{historial.isLoading ? <p className="py-2 text-xs text-gray-500">Cargando historial…</p> : (historial.data || []).map(h => <p key={h.id} className="border-b py-2 text-xs text-gray-600">{new Date(h.fecha_cambio).toLocaleString()} · {h.estado_anterior || 'Nueva'} → {h.estado_nuevo} · {h.fuente}</p>)}</div>
        </div>
      </div>}
    </div>}

    <Modal isOpen={requisitoOpen} onClose={cerrarRequisito} className="!max-w-xl">
      <form className="space-y-5 p-6" onSubmit={e => { e.preventDefault(); agregar.mutate(); }}>
        <header>
          <h3 className="text-lg font-semibold">Añadir competencia requerida</h3>
          <p className="text-sm text-gray-500">Define la competencia y el nivel que exige el puesto.</p>
        </header>
        <section className="space-y-3">
          <h4 className="text-sm font-semibold text-gray-800">Requisito del puesto</h4>
          <label className="block space-y-1 text-sm font-medium">Competencia <span className="text-red-600">*</span>
            <select required className={input} value={requisito.competencia_id} onChange={e => { setRequisito({ ...requisito, competencia_id: e.target.value, nivel_requerido_id: '' }); setEscalaId(''); }}>
              <option value="">{competenciasDisponibles.length ? "Seleccionar competencia" : "No hay competencias disponibles"}</option>{competenciasDisponibles.map(c => <option key={c.id} value={c.id}>{c.codigo} · {c.nombre}</option>)}
            </select>
          </label>
          <label className="block space-y-1 text-sm font-medium">Escala <span className="text-red-600">*</span>
            <select required className={input} value={escalaId} onChange={e => { setEscalaId(e.target.value); setRequisito({ ...requisito, nivel_requerido_id: '' }); }}>
              <option value="">Seleccionar escala</option>{(escalas.data || []).map(s => <option key={s.id} value={s.id}>{s.nombre}</option>)}
            </select>
          </label>
          <label className="block space-y-1 text-sm font-medium">Nivel requerido <span className="text-red-600">*</span>
            <select required className={input} value={requisito.nivel_requerido_id} onChange={e => setRequisito({ ...requisito, nivel_requerido_id: e.target.value })}>
              <option value="">Seleccionar nivel</option>{(niveles.data || []).map(n => <option key={n.id} value={n.id}>{n.codigo} · {n.etiqueta}</option>)}
            </select>
          </label>
          <label className="block space-y-1 text-sm font-medium">Peso (%)
            <input required className={input} type="number" min="0" max="100" step="0.01" value={requisito.peso} onChange={e => setRequisito({ ...requisito, peso: e.target.value })} />
          </label>
        </section>
        <footer className="flex justify-end gap-2 border-t pt-4">
          <button type="button" className="rounded-lg border px-3 py-2 text-sm" disabled={agregar.isPending} onClick={cerrarRequisito}>Cancelar</button>
          <button type="submit" className={button} disabled={!competenciasDisponibles.length || !requisito.competencia_id || !escalaId || !requisito.nivel_requerido_id || agregar.isPending}>{agregar.isPending ? 'Guardando…' : 'Guardar requisito'}</button>
        </footer>
      </form>
    </Modal>

    <Modal isOpen={valoracionOpen} onClose={cerrarValoracion} className="!max-w-xl">
      <form className="space-y-5 p-6" onSubmit={e => { e.preventDefault(); actualizar.mutate(); }}>
        <header>
          <h3 className="text-lg font-semibold">{valoracionId ? 'Editar valoración' : 'Registrar valoración'}</h3>
          <p className="text-sm text-gray-500">Registra el nivel demostrado y el origen de la valoración.</p>
        </header>
        <section className="space-y-3">
          <h4 className="text-sm font-semibold text-gray-800">Resultado de la evaluación</h4>
          <label className="block space-y-1 text-sm font-medium">Estado
            <select required className={input} value={valoracion.estado_valoracion} onChange={e => setValoracion({ ...valoracion, estado_valoracion: e.target.value, nivel_id: e.target.value === 'VIGENTE' ? valoracion.nivel_id : '' })}>
              <option value="VIGENTE">Vigente</option><option value="NO_EVALUADO">No evaluado</option><option value="SIN_EVIDENCIA">Sin evidencia</option><option value="PENDIENTE_VALIDACION">Pendiente de validación</option>
            </select>
          </label>
          {valoracion.estado_valoracion === 'VIGENTE' && <label className="block space-y-1 text-sm font-medium">Nivel demostrado <span className="text-red-600">*</span>
            <select required className={input} value={valoracion.nivel_id} onChange={e => setValoracion({ ...valoracion, nivel_id: e.target.value })}>
              <option value="">Seleccionar nivel</option>{(niveles.data || []).map(n => <option key={n.id} value={n.id}>{n.codigo} · {n.etiqueta}</option>)}
            </select>
          </label>}
        </section>
        <section className="space-y-3 border-t pt-4">
          <h4 className="text-sm font-semibold text-gray-800">Datos de respaldo</h4>
          <label className="block space-y-1 text-sm font-medium">Fuente <span className="text-red-600">*</span>
            <input required className={input} value={valoracion.fuente} onChange={e => setValoracion({ ...valoracion, fuente: e.target.value })} />
          </label>
          <label className="block space-y-1 text-sm font-medium">Fecha de valoración <span className="text-red-600">*</span>
            <input required className={input} type="date" value={valoracion.fecha_valoracion} onChange={e => setValoracion({ ...valoracion, fecha_valoracion: e.target.value })} />
          </label>
          <label className="block space-y-1 text-sm font-medium">Observaciones
            <textarea className={input} rows={3} value={valoracion.observaciones} onChange={e => setValoracion({ ...valoracion, observaciones: e.target.value })} />
          </label>
        </section>
        <footer className="flex justify-end gap-2 border-t pt-4">
          <button type="button" className="rounded-lg border px-3 py-2 text-sm" disabled={actualizar.isPending} onClick={cerrarValoracion}>Cancelar</button>
          <button type="submit" className={button} disabled={actualizar.isPending || (valoracion.estado_valoracion === 'VIGENTE' && !valoracion.nivel_id)}>{actualizar.isPending ? 'Guardando…' : 'Guardar valoración'}</button>
        </footer>
      </form>
    </Modal>

    <Modal isOpen={evidenciasOpen} onClose={cerrarEvidencias} className="!max-w-2xl">
      <div className="space-y-5 p-6">
        <header><h3 className="text-lg font-semibold">Evidencias de la valoración</h3><p className="text-sm text-gray-500">Adjunta referencias que respalden el nivel demostrado.</p></header>
        <form className="grid gap-3 sm:grid-cols-2" onSubmit={e => { e.preventDefault(); crearEvidencia.mutate(); }}>
          <section className="space-y-3 sm:col-span-2">
            <h4 className="text-sm font-semibold text-gray-800">Identificación de la evidencia</h4>
            <label className="block space-y-1 text-sm font-medium">Tipo de evidencia <span className="text-red-600">*</span>
              <input required className={input} value={evidencia.tipo} onChange={e => setEvidencia({ ...evidencia, tipo: e.target.value })} />
            </label>
            <label className="block space-y-1 text-sm font-medium">Nombre del documento
              <input className={input} value={evidencia.nombre_archivo} onChange={e => setEvidencia({ ...evidencia, nombre_archivo: e.target.value })} />
            </label>
            <label className="block space-y-1 text-sm font-medium">Referencia documental
              <input className={input} value={evidencia.referencia_documento} onChange={e => setEvidencia({ ...evidencia, referencia_documento: e.target.value })} />
            </label>
          </section>
          <section className="space-y-3 sm:col-span-2">
            <h4 className="text-sm font-semibold text-gray-800">Vigencia y detalles</h4>
            <label className="block space-y-1 text-sm font-medium">Fecha de emisión
              <input className={input} type="date" value={evidencia.fecha_emision} onChange={e => setEvidencia({ ...evidencia, fecha_emision: e.target.value })} />
            </label>
            <label className="block space-y-1 text-sm font-medium">Fecha de vencimiento
              <input className={input} type="date" min={evidencia.fecha_emision || undefined} value={evidencia.fecha_vencimiento} onChange={e => setEvidencia({ ...evidencia, fecha_vencimiento: e.target.value })} />
            </label>
            <label className="block space-y-1 text-sm font-medium">Descripción
              <textarea className={input} rows={3} value={evidencia.descripcion} onChange={e => setEvidencia({ ...evidencia, descripcion: e.target.value })} />
            </label>
          </section>
          <div className="sm:col-span-2 flex justify-end border-t pt-3">
            <button type="submit" className={button} disabled={crearEvidencia.isPending}>{crearEvidencia.isPending ? 'Registrando…' : 'Registrar evidencia'}</button>
          </div>
        </form>
        {evidencias.isError && <div role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">No se pudieron cargar las evidencias. <button type="button" className="font-semibold underline" onClick={() => void evidencias.refetch()}>Reintentar</button></div>}
        <div className="overflow-x-auto rounded-lg border">
          <table className="w-full text-left text-xs">
            <thead className="bg-gray-50 text-gray-500"><tr><th className="p-3">Evidencia</th><th className="p-3">Estado</th><th className="p-3 text-right">Opciones</th></tr></thead>
            <tbody className="divide-y">
              {evidencias.isLoading ? <tr><td colSpan={3} className="p-5 text-center text-gray-500">Cargando evidencias…</td></tr> :
                (evidencias.data || []).map(ev => <tr key={ev.id}><td className="p-3">{ev.tipo} · {ev.nombre_archivo || ev.referencia_documento || ev.descripcion || 'Sin descripción'}</td><td className="p-3">{ev.validada ? 'Validada' : 'Pendiente'}</td><td className="p-3 text-right"><span className="inline-flex gap-2">{!ev.validada && <button type="button" className="text-brand-700" disabled={validarEvidencia.isPending} onClick={() => validarEvidencia.mutate(ev.id)}>Validar</button>}<button type="button" className="text-red-600" disabled={eliminarEvidencia.isPending} onClick={() => eliminarEvidencia.mutate(ev.id)}>Eliminar</button></span></td></tr>)}
              {!evidencias.isLoading && !(evidencias.data || []).length && <tr><td colSpan={3} className="p-5 text-center text-gray-500">No hay evidencias registradas.</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
    </Modal>
  </section>;
}
