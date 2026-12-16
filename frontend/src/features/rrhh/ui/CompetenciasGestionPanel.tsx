import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';

type Competencia = { id: number; nombre: string; codigo: string };
type Escala = { id: number; nombre: string };
type Nivel = { id: number; etiqueta: string; codigo: string; escala_id: number };
type Perfil = { id: number; puesto_id: number; numero_version: number; estado: string; fecha_inicio: string };
type Empleado = { id: number; nombre: string; apellido: string; codigo_empleado?: string | null; puesto_id?: number | null };
type Puesto = { id_puesto: number; nombre: string; departamento_nombre?: string | null };
type Brecha = { competencia_id: number; competencia: string; codigo: string; nivel_requerido_id: number; nivel_requerido: string; nivel_actual_id: number | null; nivel_actual: string | null; estado_valoracion: string; comparabilidad: string; tipo_brecha: string; brecha_niveles: number | null; brecha_numerica: number | null; obligatoria: boolean; criticidad: string; cursos_recomendados: Array<{ id: number; codigo: string; nombre: string }> };
type Evidencia = { id: number; tipo: string; nombre_archivo?: string | null; referencia_documento?: string | null; descripcion?: string | null; fecha_emision?: string | null; fecha_vencimiento?: string | null; validada: boolean };
type Valoracion = { id: number; competencia_id: number; escala_id: number; nivel_id: number | null; estado_valoracion: string; fecha_valoracion?: string | null; fuente?: string | null; observaciones?: string | null };

const input = 'w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm';
const button = 'rounded-lg bg-brand-600 px-3 py-2 text-sm font-semibold text-white disabled:opacity-40';

type Api = { get<T>(path: string, params?: Record<string, unknown>): Promise<T>; post<T = unknown>(path: string, body?: unknown): Promise<T>; put<T = unknown>(path: string, body: unknown): Promise<T>; delete<T = unknown>(path: string): Promise<T> };

export function CompetenciasGestionPanel({ apiClient, puestoInicial, soloPerfiles = false }: { apiClient: Api; puestoInicial?: number; soloPerfiles?: boolean }) {
  const qc = useQueryClient();
  const [puestoId, setPuestoId] = useState(puestoInicial ? String(puestoInicial) : '');
  const [empleadoId, setEmpleadoId] = useState('');
  const [perfilId, setPerfilId] = useState<number | null>(null);
  const [escalaId, setEscalaId] = useState('');
  const [requisito, setRequisito] = useState({ competencia_id: '', nivel_requerido_id: '', peso: '100', criticidad: 'MEDIA', obligatoria: true });
  const [valoracionId, setValoracionId] = useState<number | null>(null);
  const [evidencia, setEvidencia] = useState({ tipo: 'DOCUMENTO', nombre_archivo: '', referencia_documento: '', descripcion: '', fecha_emision: '', fecha_vencimiento: '' });
  const [valoracion, setValoracion] = useState({ nivel_id: '', estado_valoracion: 'NO_EVALUADO', fuente: 'MANUAL', fecha_valoracion: new Date().toISOString().slice(0, 10), observaciones: '' });

  const puestos = useQuery({ queryKey: ['rrhh', 'competencias', 'puestos'], queryFn: () => apiClient.get<Puesto[]>('/rrhh/puestos', { limit: 500, activo: true }) });
  const empleados = useQuery({ queryKey: ['rrhh', 'competencias', 'empleados'], queryFn: () => apiClient.get<Empleado[]>('/rrhh/empleados', { limit: 1000, activo: true }) });
  const competencias = useQuery({ queryKey: ['rrhh', 'competencias', 'activas'], queryFn: () => apiClient.get<Competencia[]>('/rrhh/competencias/catalogo') });
  const escalas = useQuery({ queryKey: ['rrhh', 'competencias', 'escalas'], queryFn: () => apiClient.get<Escala[]>('/rrhh/competencias/escalas') });
  const niveles = useQuery({ queryKey: ['rrhh', 'competencias', 'niveles', escalaId], queryFn: () => apiClient.get<Nivel[]>(`/rrhh/competencias/escalas/${escalaId}/niveles`), enabled: !!escalaId });
  const perfiles = useQuery({ queryKey: ['rrhh', 'competencias', 'perfiles', puestoId], queryFn: () => apiClient.get<Perfil[]>('/rrhh/competencias/perfiles', { puesto_id: Number(puestoId) }), enabled: !!puestoId });
  const detalle = useQuery({ queryKey: ['rrhh', 'competencias', 'perfil', perfilId], queryFn: () => apiClient.get<{ perfil: Perfil; requisitos: Array<{ id: number; competencia_id: number; escala_id: number; nivel_requerido_id: number; obligatoria: boolean; peso?: number; criticidad: string }> }>(`/rrhh/competencias/perfiles/${perfilId}`), enabled: perfilId !== null });
  const valoraciones = useQuery({ queryKey: ['rrhh', 'competencias', 'empleado', empleadoId], queryFn: () => apiClient.get<Valoracion[]>(`/rrhh/competencias/empleados/${empleadoId}`), enabled: !!empleadoId });
  const evidencias = useQuery({ queryKey: ['rrhh', 'competencias', 'evidencias', valoracionId], queryFn: () => apiClient.get<Evidencia[]>(`/rrhh/competencias/valoraciones/${valoracionId}/evidencias`), enabled: valoracionId !== null });
  const brecha = useQuery({ queryKey: ['rrhh', 'competencias', 'brecha', empleadoId], queryFn: () => apiClient.get<{ perfil: { numero_version: number; fecha_inicio: string } | null; resumen: { total: number; cubiertas: number; brechas: number; sin_valoracion: number; no_comparables: number; porcentaje_cobertura: number }; brechas: Brecha[] }>(`/rrhh/competencias/empleados/${empleadoId}/brecha`), enabled: false });
  const historial = useQuery({ queryKey: ['rrhh', 'competencias', 'historial', empleadoId], queryFn: () => apiClient.get<Array<{ id: number; estado_anterior?: string; estado_nuevo: string; fuente: string; fecha_cambio: string; observaciones?: string }>>(`/rrhh/competencias/empleados/${empleadoId}/historial`), enabled: !!empleadoId });

  const crearPerfil = useMutation({
    mutationFn: () => apiClient.post<Perfil>('/rrhh/competencias/perfiles', { puesto_id: Number(puestoId), fecha_inicio: new Date().toISOString().slice(0, 10) }),
    onSuccess: p => { setPerfilId(p.id); qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'perfiles'] }); toast.success('Borrador de perfil creado'); },
    onError: (e: Error) => toast.error(e.message),
  });
  const agregar = useMutation({
    mutationFn: () => apiClient.post('/rrhh/competencias/perfiles/' + perfilId + '/requisitos', { ...requisito, competencia_id: Number(requisito.competencia_id), escala_id: Number(escalaId), nivel_requerido_id: Number(requisito.nivel_requerido_id), peso: Number(requisito.peso) }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'perfil', perfilId] }); toast.success('Competencia agregada al perfil'); },
    onError: (e: Error) => toast.error(e.message),
  });
  const publicar = useMutation({
    mutationFn: () => apiClient.post('/rrhh/competencias/perfiles/' + perfilId + '/publicar', {}),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'perfil', perfilId] }); qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'perfiles'] }); toast.success('Perfil publicado'); },
    onError: (e: Error) => toast.error(e.message),
  });
  const quitar = useMutation({
    mutationFn: (id: number) => apiClient.delete('/rrhh/competencias/perfiles/' + perfilId + '/requisitos/' + id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'perfil', perfilId] }); toast.success('Requisito eliminado'); },
    onError: (e: Error) => toast.error(e.message),
  });
  const crearEvidencia = useMutation({
    mutationFn: () => apiClient.post<Evidencia>(`/rrhh/competencias/valoraciones/${valoracionId}/evidencias`, { ...evidencia, fecha_emision: evidencia.fecha_emision || null, fecha_vencimiento: evidencia.fecha_vencimiento || null }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'evidencias', valoracionId] }); setEvidencia({ tipo: 'DOCUMENTO', nombre_archivo: '', referencia_documento: '', descripcion: '', fecha_emision: '', fecha_vencimiento: '' }); toast.success('Evidencia registrada'); },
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
    mutationFn: () => apiClient.post<{ plan: { id: number }; acciones_creadas: number }>(
      `/rrhh/competencias/empleados/${empleadoId}/pdi/generar-desde-brechas`, {},
    ),
    onSuccess: result => {
      toast.success(`PDI borrador creado con ${result.acciones_creadas} acciones`);
      qc.invalidateQueries({ queryKey: ['rrhh', 'capacitacion', 'pdi', empleadoId] });
      qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'brecha', empleadoId] });
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const actualizar = useMutation({
    mutationFn: () => apiClient.put('/rrhh/competencias/valoraciones/' + valoracionId, { nivel_id: valoracion.nivel_id ? Number(valoracion.nivel_id) : null, estado_valoracion: valoracion.estado_valoracion, fecha_valoracion: valoracion.fecha_valoracion || null, fuente: valoracion.fuente, observaciones: valoracion.observaciones || null }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'empleado', empleadoId] }); qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'historial', empleadoId] }); toast.success('Valoración actualizada y guardada en el historial'); setValoracionId(null); },
    onError: (e: Error) => toast.error(e.message),
  });

  return <section className="grid gap-5 xl:grid-cols-2">
    <div className="space-y-4 rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
      <div><h2 className="font-semibold text-gray-900">Perfiles por puesto</h2><p className="text-xs text-gray-500">Crea versiones, define requisitos y publica perfiles.</p></div>
      {soloPerfiles ? <p className="text-sm text-gray-600">Puesto seleccionado: <strong>{(puestos.data || []).find(p => p.id_puesto === puestoInicial)?.nombre || `#${puestoInicial}`}</strong></p> : <label className="block text-sm">Puesto<select className={input} value={puestoId} onChange={e => { setPuestoId(e.target.value); setPerfilId(null); }}><option value="">Seleccionar puesto</option>{(puestos.data || []).map(p => <option key={p.id_puesto} value={p.id_puesto}>{p.nombre}{p.departamento_nombre ? ` · ${p.departamento_nombre}` : ""}</option>)}</select></label>}
      <button className={button} disabled={!puestoId || crearPerfil.isPending} onClick={() => crearPerfil.mutate()}>Crear nueva versión</button>
      <div className="space-y-2">{(perfiles.data || []).map(p => <button key={p.id} onClick={() => setPerfilId(p.id)} className={`w-full rounded-lg border p-3 text-left text-sm ${perfilId === p.id ? 'border-brand-500 bg-brand-50' : 'border-gray-200'}`}>Versión {p.numero_version} · {p.estado} · {p.fecha_inicio}</button>)}</div>
      {detalle.data && <div className="space-y-3 border-t pt-3">
        <div className="flex items-center justify-between"><h3 className="font-medium">Versión {detalle.data.perfil.numero_version}</h3><span className="text-xs text-gray-500">{detalle.data.perfil.estado}</span></div>
        <div className="grid gap-2 sm:grid-cols-2">
          <select className={input} value={requisito.competencia_id} onChange={e => setRequisito({ ...requisito, competencia_id: e.target.value })}><option value="">Competencia</option>{(competencias.data || []).map(c => <option key={c.id} value={c.id}>{c.codigo} · {c.nombre}</option>)}</select>
          <select className={input} value={escalaId} onChange={e => setEscalaId(e.target.value)}><option value="">Escala</option>{(escalas.data || []).map(s => <option key={s.id} value={s.id}>{s.nombre}</option>)}</select>
          <select className={input} value={requisito.nivel_requerido_id} onChange={e => setRequisito({ ...requisito, nivel_requerido_id: e.target.value })}><option value="">Nivel requerido</option>{(niveles.data || []).map(n => <option key={n.id} value={n.id}>{n.codigo} · {n.etiqueta}</option>)}</select>
          <input className={input} type="number" min="0" max="100" step="0.01" placeholder="Peso %" value={requisito.peso} onChange={e => setRequisito({ ...requisito, peso: e.target.value })} />
        </div>
        {detalle.data.perfil.estado === 'BORRADOR' && <button className={button} disabled={!requisito.competencia_id || !escalaId || !requisito.nivel_requerido_id || agregar.isPending} onClick={() => agregar.mutate()}>Añadir requisito</button>}
        <ul className="divide-y">{detalle.data.requisitos.map(r => <li key={r.id} className="flex items-center justify-between gap-2 py-2 text-sm"><span>{competencias.data?.find(c => c.id === r.competencia_id)?.nombre || `Competencia #${r.competencia_id}`} · nivel #{r.nivel_requerido_id}</span>{detalle.data?.perfil.estado === 'BORRADOR' && <button className="text-red-600" onClick={() => quitar.mutate(r.id)}>Quitar</button>}</li>)}</ul>
        {detalle.data.perfil.estado === 'BORRADOR' && <button className={button} disabled={!detalle.data.requisitos.length || publicar.isPending} onClick={() => publicar.mutate()}>Publicar versión</button>}
      </div>}
    </div>
    {!soloPerfiles && <div className="space-y-4 rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
      <div><h2 className="font-semibold text-gray-900">Valoraciones del empleado</h2><p className="text-xs text-gray-500">Las modificaciones conservan estado anterior y nuevo en el historial.</p></div>
      <label className="block text-sm">Empleado<select className={input} value={empleadoId} onChange={e => { setEmpleadoId(e.target.value); setValoracionId(null); }}><option value="">Seleccionar empleado</option>{(empleados.data || []).map(e => <option key={e.id} value={e.id}>{e.codigo_empleado ? `${e.codigo_empleado} · ` : ""}{e.nombre} {e.apellido}</option>)}</select></label>
      <div className="space-y-2">{(valoraciones.data || []).map(v => <button key={v.id} onClick={() => { setValoracionId(v.id); setValoracion({ nivel_id: v.nivel_id ? String(v.nivel_id) : '', estado_valoracion: v.estado_valoracion, fuente: v.fuente || 'MANUAL', fecha_valoracion: v.fecha_valoracion || '', observaciones: v.observaciones || '' }); setEscalaId(String(v.escala_id)); }} className={`w-full rounded-lg border p-3 text-left text-sm ${valoracionId === v.id ? 'border-brand-500 bg-brand-50' : 'border-gray-200'}`}>Competencia #{v.competencia_id} · {v.estado_valoracion} · nivel {v.nivel_id ?? '—'}</button>)}</div>
      {valoracionId !== null && <div className="space-y-2 border-t pt-3">
        <select className={input} value={valoracion.estado_valoracion} onChange={e => setValoracion({ ...valoracion, estado_valoracion: e.target.value, nivel_id: e.target.value === 'VIGENTE' ? valoracion.nivel_id : '' })}><option value="VIGENTE">Vigente</option><option value="NO_EVALUADO">No evaluado</option><option value="SIN_EVIDENCIA">Sin evidencia</option><option value="PENDIENTE_VALIDACION">Pendiente de validación</option></select>
        {valoracion.estado_valoracion === 'VIGENTE' && <select className={input} value={valoracion.nivel_id} onChange={e => setValoracion({ ...valoracion, nivel_id: e.target.value })}><option value="">Seleccionar nivel</option>{(niveles.data || []).map(n => <option key={n.id} value={n.id}>{n.codigo} · {n.etiqueta}</option>)}</select>}
        <input className={input} value={valoracion.fuente} onChange={e => setValoracion({ ...valoracion, fuente: e.target.value })} placeholder="Fuente" />
        <input className={input} type="date" value={valoracion.fecha_valoracion} onChange={e => setValoracion({ ...valoracion, fecha_valoracion: e.target.value })} />
        <textarea className={input} rows={2} value={valoracion.observaciones} onChange={e => setValoracion({ ...valoracion, observaciones: e.target.value })} placeholder="Observaciones" />
        <button className={button} disabled={actualizar.isPending || (valoracion.estado_valoracion === 'VIGENTE' && !valoracion.nivel_id)} onClick={() => actualizar.mutate()}>Guardar valoración</button>
      </div>}
        <div className="space-y-3 border-t pt-3">
          <h3 className="text-sm font-semibold">Evidencias documentales (metadatos)</h3>
          <div className="grid gap-2 sm:grid-cols-2">
            <input className={input} placeholder="Tipo de evidencia" value={evidencia.tipo} onChange={e => setEvidencia({ ...evidencia, tipo: e.target.value })} />
            <input className={input} placeholder="Nombre del documento" value={evidencia.nombre_archivo} onChange={e => setEvidencia({ ...evidencia, nombre_archivo: e.target.value })} />
            <input className={input} placeholder="Referencia documental" value={evidencia.referencia_documento} onChange={e => setEvidencia({ ...evidencia, referencia_documento: e.target.value })} />
            <input className={input} type="date" aria-label="Fecha de emisión" value={evidencia.fecha_emision} onChange={e => setEvidencia({ ...evidencia, fecha_emision: e.target.value })} />
            <input className={input} type="date" aria-label="Fecha de vencimiento" value={evidencia.fecha_vencimiento} onChange={e => setEvidencia({ ...evidencia, fecha_vencimiento: e.target.value })} />
          </div>
          <textarea className={input} rows={2} placeholder="Descripción de la evidencia" value={evidencia.descripcion} onChange={e => setEvidencia({ ...evidencia, descripcion: e.target.value })} />
          <button className={button} disabled={!evidencia.tipo.trim() || crearEvidencia.isPending} onClick={() => crearEvidencia.mutate()}>Registrar evidencia</button>
          <ul className="divide-y">{(evidencias.data || []).map(ev => <li key={ev.id} className="flex flex-wrap items-center justify-between gap-2 py-2 text-xs"><span>{ev.tipo} · {ev.nombre_archivo || ev.referencia_documento || ev.descripcion || 'Sin descripción'} · {ev.validada ? 'Validada' : 'Pendiente'}</span><span className="flex gap-2">{!ev.validada && <button className="text-brand-700" onClick={() => validarEvidencia.mutate(ev.id)}>Validar</button>}<button className="text-red-600" onClick={() => eliminarEvidencia.mutate(ev.id)}>Eliminar</button></span></li>)}</ul>
        </div>
      <div className="space-y-3 border-t pt-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div><h3 className="text-sm font-semibold">Análisis de brecha</h3>
            <button className={button} disabled={!empleadoId || brecha.isFetching} onClick={() => brecha.refetch()}>{brecha.isFetching ? 'Analizando…' : 'Analizar brecha'}</button>
            {brecha.data?.perfil && <p className="text-xs text-gray-500">Versión {brecha.data.perfil.numero_version} · desde {brecha.data.perfil.fecha_inicio}</p>}
          </div>
          {brecha.data?.perfil && <button className={button} disabled={generarPdi.isPending || !(brecha.data.brechas || []).some(b => ['BRECHA', 'SIN_VALORACION'].includes(b.tipo_brecha))} onClick={() => generarPdi.mutate()}>
            {generarPdi.isPending ? 'Generando…' : 'Crear PDI desde brechas'}
          </button>}
        </div>
        {brecha.data?.resumen && <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
          <div className="rounded-lg bg-gray-50 p-2"><p className="text-xs text-gray-500">Requisitos</p><strong>{brecha.data.resumen.total}</strong></div>
          <div className="rounded-lg bg-gray-50 p-2"><p className="text-xs text-gray-500">Cubiertas</p><strong>{brecha.data.resumen.cubiertas}</strong></div>
          <div className="rounded-lg bg-gray-50 p-2"><p className="text-xs text-gray-500">Brechas</p><strong>{brecha.data.resumen.brechas}</strong></div>
          <div className="rounded-lg bg-gray-50 p-2"><p className="text-xs text-gray-500">Sin evaluar</p><strong>{brecha.data.resumen.sin_valoracion}</strong></div>
          <div className="rounded-lg bg-gray-50 p-2"><p className="text-xs text-gray-500">Cobertura</p><strong>{Number(brecha.data.resumen.porcentaje_cobertura).toFixed(1)}%</strong></div>
        </div>}
        {!brecha.data?.perfil && <p className="text-xs text-gray-500">El empleado no tiene un perfil vigente asociado a su puesto.</p>}
        <ul className="divide-y">{(brecha.data?.brechas || []).map(b => <li key={b.competencia_id} className="space-y-1 py-2 text-xs">
          <div className="flex flex-wrap justify-between gap-2"><span className="font-medium">{b.competencia} · {b.criticidad}{b.obligatoria ? ' · Obligatoria' : ''}</span>
            <span>{b.tipo_brecha === 'CUBIERTA' ? 'Nivel cubierto' : b.tipo_brecha === 'BRECHA' ? `Déficit: ${Math.abs(b.brecha_niveles || 0)} nivel(es)` : b.tipo_brecha === 'SIN_VALORACION' ? 'Sin valoración' : 'Escala no comparable'}</span>
          </div>
          <p className="text-gray-500">Actual: {b.nivel_actual || '—'} · Requerido: {b.nivel_requerido}</p>
          {b.cursos_recomendados.length > 0 && <p className="text-gray-500">Cursos relacionados: {b.cursos_recomendados.map(x => x.nombre).join(', ')}</p>}
        </li>)}</ul>
      </div>
      <div className="border-t pt-3"><h3 className="mb-2 text-sm font-semibold">Historial</h3>{(historial.data || []).slice(0, 8).map(h => <p key={h.id} className="border-b py-2 text-xs text-gray-600">{new Date(h.fecha_cambio).toLocaleString()} · {h.estado_anterior || 'Nueva'} → {h.estado_nuevo} · {h.fuente}</p>)}</div>
    </div>}
  </section>;
}
