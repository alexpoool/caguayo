import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Award, BookOpen, Plus, ShieldCheck } from 'lucide-react';
import toast from 'react-hot-toast';
import { apiClient } from '@/shared/infrastructure/http/api';
import { useAuth } from '@/shared/ui/auth/AuthContext';

type Acreditacion = {
  id: number; nombre: string; institucion?: string | null; numero?: string | null;
  fecha_emision: string; fecha_vencimiento?: string | null; origen: string;
  estado_validacion: string; archivo_referencia?: string | null; observaciones?: string | null; curso_id?: number | null;
};
type AcreditacionFila = { acreditacion: Acreditacion; tipo_nombre: string };
type TipoAcreditacion = { id: number; codigo: string; nombre: string };
type Competencia = { id: number; codigo: string; nombre: string; activo: boolean };
type Escala = { id: number; nombre: string; tipo: string };
type Nivel = { id: number; escala_id: number; etiqueta: string; codigo: string; orden: number };
type HistorialCompetencia = { id: number; competencia_empleado_id: number; nivel_anterior_id?: number | null; nivel_nuevo_id?: number | null; estado_anterior?: string | null; estado_nuevo: string; fuente: string; fecha_cambio: string; observaciones?: string | null };
type CompetenciaEmpleado = {
  id: number; competencia_id: number; escala_id: number; nivel_id?: number | null;
  estado_valoracion: string; fecha_valoracion?: string | null; fuente: string;
};

export function EmpleadoExpedientePanel({ empleadoId }: { empleadoId: number }) {
  const qc = useQueryClient();
  const { hasFuncionalidad } = useAuth();
  const puedeGestionarAcreditaciones = hasFuncionalidad('rrhh_acreditaciones');
  const puedeGestionarCompetencias = hasFuncionalidad('rrhh_competencias');
  const [tab, setTab] = useState<'acreditaciones' | 'competencias'>('acreditaciones');
  const [formOpen, setFormOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [valoracionOpen, setValoracionOpen] = useState(false);
  const [valoracion, setValoracion] = useState({ competencia_id: '', escala_id: '', nivel_id: '', fecha_valoracion: new Date().toISOString().slice(0, 10), observaciones: '' });
  const [form, setForm] = useState({
    tipo_id: '', nombre: '', institucion: '', numero: '',
    fecha_emision: new Date().toISOString().slice(0, 10),
    fecha_vencimiento: '', origen: 'EXTERNA', archivo_referencia: '', observaciones: '', curso_id: '',
  });
  const acreditaciones = useQuery({
    queryKey: ['rrhh', 'expediente', empleadoId, 'acreditaciones'],
    queryFn: () => apiClient.get<AcreditacionFila[]>(`/rrhh/acreditaciones/empleados/${empleadoId}`),
  });
  const cursos = useQuery({
    queryKey: ['rrhh', 'cursos', 'expediente-acreditaciones'],
    queryFn: () => apiClient.get<{ id: number; codigo: string; nombre: string }[]>('/rrhh/capacitacion/cursos', { activo: true }),
    enabled: hasFuncionalidad('rrhh_cursos'),
  });
  const tipos = useQuery({
    queryKey: ['rrhh', 'acreditaciones', 'tipos'],
    queryFn: () => apiClient.get<TipoAcreditacion[]>('/rrhh/acreditaciones/tipos'),
  });
  const competencias = useQuery({
    queryKey: ['rrhh', 'expediente', empleadoId, 'competencias'],
    queryFn: () => apiClient.get<CompetenciaEmpleado[]>(`/rrhh/competencias/empleados/${empleadoId}`),
    enabled: tab === 'competencias',
  });
  const historialCompetencias = useQuery({
    queryKey: ['rrhh', 'expediente', empleadoId, 'historial-competencias'],
    queryFn: () => apiClient.get<HistorialCompetencia[]>(`/rrhh/competencias/empleados/${empleadoId}/historial`),
    enabled: tab === 'competencias',
  });
  const catalogoCompetencias = useQuery({
    queryKey: ['rrhh', 'competencias', 'catalogo', 'expediente'],
    queryFn: () => apiClient.get<Competencia[]>('/rrhh/competencias/catalogo', { activo: true }),
    enabled: tab === 'competencias',
  });
  const escalas = useQuery({
    queryKey: ['rrhh', 'competencias', 'escalas', 'expediente'],
    queryFn: () => apiClient.get<Escala[]>('/rrhh/competencias/escalas'),
    enabled: tab === 'competencias',
  });
  const niveles = useQuery({
    queryKey: ['rrhh', 'competencias', 'niveles', valoracion.escala_id],
    queryFn: () => apiClient.get<Nivel[]>(`/rrhh/competencias/escalas/${valoracion.escala_id}/niveles`),
    enabled: tab === 'competencias' && Boolean(valoracion.escala_id),
  });
  const crear = useMutation({
    mutationFn: () => editingId
      ? apiClient.put<Acreditacion>(`/rrhh/acreditaciones/${editingId}`, {
          ...form, tipo_id: Number(form.tipo_id), curso_id: form.curso_id ? Number(form.curso_id) : null, fecha_vencimiento: form.fecha_vencimiento || null,
          institucion: form.institucion || null, numero: form.numero || null,
          archivo_referencia: form.archivo_referencia || null, observaciones: form.observaciones || null,
        })
      : apiClient.post<Acreditacion>(`/rrhh/acreditaciones/empleados/${empleadoId}`, {
      ...form, tipo_id: Number(form.tipo_id), curso_id: form.curso_id ? Number(form.curso_id) : null,
      fecha_vencimiento: form.fecha_vencimiento || null,
      institucion: form.institucion || null, numero: form.numero || null,
      archivo_referencia: form.archivo_referencia || null,
      observaciones: form.observaciones || null,
    }),
    onSuccess: () => {
      toast.success(editingId ? 'Acreditación actualizada' : 'Acreditación registrada');
      setFormOpen(false);
      setEditingId(null);
      setForm({ tipo_id: '', nombre: '', institucion: '', numero: '',
        fecha_emision: new Date().toISOString().slice(0, 10),
        fecha_vencimiento: '', origen: 'EXTERNA', archivo_referencia: '', observaciones: '', curso_id: '' });
      qc.invalidateQueries({ queryKey: ['rrhh', 'expediente', empleadoId, 'acreditaciones'] });
    },
    onError: (error: Error) => toast.error(error.message || 'No se pudo registrar la acreditación'),
  });
  const registrarCompetencia = useMutation({
    mutationFn: () => {
      const existente = (competencias.data ?? []).find((item) => item.competencia_id === Number(valoracion.competencia_id));
      const payload = {
        competencia_id: Number(valoracion.competencia_id), escala_id: Number(valoracion.escala_id),
        nivel_id: Number(valoracion.nivel_id), estado_valoracion: 'VIGENTE',
        fecha_valoracion: valoracion.fecha_valoracion, fuente: 'MANUAL',
        observaciones: valoracion.observaciones || null,
      };
      return existente
        ? apiClient.put(`/rrhh/competencias/valoraciones/${existente.id}`, {
            nivel_id: payload.nivel_id, estado_valoracion: payload.estado_valoracion,
            fecha_valoracion: payload.fecha_valoracion, fuente: payload.fuente,
            observaciones: payload.observaciones,
          })
        : apiClient.post(`/rrhh/competencias/empleados/${empleadoId}`, payload);
    },
    onSuccess: () => {
      toast.success('Competencia registrada');
      setValoracionOpen(false);
      setValoracion({ competencia_id: '', escala_id: '', nivel_id: '', fecha_valoracion: new Date().toISOString().slice(0, 10), observaciones: '' });
      qc.invalidateQueries({ queryKey: ['rrhh', 'expediente', empleadoId, 'competencias'] });
      qc.invalidateQueries({ queryKey: ['rrhh', 'expediente', empleadoId, 'historial-competencias'] });
    },
    onError: (error: Error) => toast.error(error.message || 'No se pudo registrar la competencia'),
  });
  const rechazar = useMutation({
    mutationFn: (id: number) => apiClient.post(`/rrhh/acreditaciones/${id}/rechazar`, {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['rrhh', 'expediente', empleadoId, 'acreditaciones'] }),
    onError: (error: Error) => toast.error(error.message),
  });
  const validar = useMutation({
    mutationFn: (id: number) => apiClient.post(`/rrhh/acreditaciones/${id}/validar`, {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['rrhh', 'expediente', empleadoId, 'acreditaciones'] }),
    onError: (error: Error) => toast.error(error.message),
  });

  const tabs = [
    { id: 'acreditaciones' as const, label: 'Acreditaciones', icon: Award },
    { id: 'competencias' as const, label: 'Competencias', icon: BookOpen },
  ];
  return (
    <section className="border-t border-gray-200 pt-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h3 className="flex items-center gap-2 text-sm font-semibold text-gray-800">
          <ShieldCheck className="h-4 w-4 text-brand-600" /> Expediente profesional
        </h3>
        <div className="flex rounded-lg border border-gray-200 p-1">
          {tabs.map(({ id, label, icon: Icon }) => (
            <button key={id} type="button" onClick={() => setTab(id)}
              className={`flex items-center gap-2 rounded-md px-3 py-1.5 text-xs font-medium ${tab === id ? 'bg-brand-600 text-white' : 'text-gray-600 hover:bg-gray-100'}`}>
              <Icon className="h-3.5 w-3.5" />{label}
            </button>
          ))}
        </div>
      </div>

      {tab === 'acreditaciones' && (
        <div className="space-y-3">
          {puedeGestionarAcreditaciones && <div className="flex justify-end">
            <button type="button" onClick={() => { setEditingId(null); setForm({ tipo_id: '', nombre: '', institucion: '', numero: '', fecha_emision: new Date().toISOString().slice(0, 10), fecha_vencimiento: '', origen: 'EXTERNA', archivo_referencia: '', observaciones: '', curso_id: '' }); setFormOpen((v) => !v); }}
              className="inline-flex items-center gap-2 rounded-md bg-brand-600 px-3 py-2 text-xs font-medium text-white hover:bg-brand-700">
              <Plus className="h-4 w-4" /> Nueva acreditación
            </button>
          </div>}
          {formOpen && puedeGestionarAcreditaciones && (
            <form onSubmit={(e) => { e.preventDefault(); crear.mutate(); }}
              className="grid grid-cols-1 gap-3 rounded-lg border border-gray-200 bg-gray-50 p-4 sm:grid-cols-2">
              <label className="space-y-1 text-xs text-gray-600">Tipo
                <select required value={form.tipo_id} onChange={(e) => setForm({ ...form, tipo_id: e.target.value })}
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm">
                  <option value="">Seleccionar tipo</option>
                  {(tipos.data ?? []).map((t) => <option key={t.id} value={t.id}>{t.nombre}</option>)}
                </select>
              </label>
              <label className="space-y-1 text-xs text-gray-600">Nombre de la acreditación
                <input required minLength={2} value={form.nombre} onChange={(e) => setForm({ ...form, nombre: e.target.value })}
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm" />
              </label>
              <label className="space-y-1 text-xs text-gray-600">Institución emisora
                <input value={form.institucion} onChange={(e) => setForm({ ...form, institucion: e.target.value })}
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm" />
              </label>
              <label className="space-y-1 text-xs text-gray-600">Número o código
                <input value={form.numero} onChange={(e) => setForm({ ...form, numero: e.target.value })}
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm" />
              </label>
              <label className="space-y-1 text-xs text-gray-600">Fecha de emisión
                <input required type="date" value={form.fecha_emision} onChange={(e) => setForm({ ...form, fecha_emision: e.target.value })}
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm" />
              </label>
              <label className="space-y-1 text-xs text-gray-600">Fecha de vencimiento
                <input type="date" min={form.fecha_emision} value={form.fecha_vencimiento} onChange={(e) => setForm({ ...form, fecha_vencimiento: e.target.value })}
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm" />
              </label>
              <label className="space-y-1 text-xs text-gray-600">Origen
                <select value={form.origen} onChange={(e) => setForm({ ...form, origen: e.target.value })}
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm">
                  <option value="EXTERNA">Externa</option><option value="INTERNA">Interna</option>
                </select>
              </label>
              <label className="space-y-1 text-xs text-gray-600">Curso asociado (opcional)
                <select value={form.curso_id} onChange={(e) => setForm({ ...form, curso_id: e.target.value })}
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm">
                  <option value="">Sin curso asociado</option>
                  {(cursos.data ?? []).map((curso) => <option key={curso.id} value={curso.id}>{curso.codigo} — {curso.nombre}</option>)}
                </select>
              </label>
              <label className="space-y-1 text-xs text-gray-600">Referencia del documento
                <input value={form.archivo_referencia} onChange={(e) => setForm({ ...form, archivo_referencia: e.target.value })}
                  placeholder="Ruta o identificador documental"
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm" />
              </label>
              <label className="space-y-1 text-xs text-gray-600 sm:col-span-2">Observaciones
                <textarea value={form.observaciones} onChange={(e) => setForm({ ...form, observaciones: e.target.value })}
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm" rows={2} />
              </label>
              <div className="flex justify-end gap-2 sm:col-span-2">
                <button type="button" onClick={() => { setFormOpen(false); setEditingId(null); }} className="rounded-md border px-3 py-2 text-xs">Cancelar</button>
                <button disabled={crear.isPending || !form.tipo_id} className="rounded-md bg-brand-600 px-3 py-2 text-xs font-medium text-white disabled:opacity-50">
                  {crear.isPending ? 'Guardando…' : editingId ? 'Guardar cambios' : 'Guardar acreditación'}
                </button>
              </div>
            </form>
          )}
          {acreditaciones.isLoading ? <p className="text-sm text-gray-500">Cargando acreditaciones…</p> :
            acreditaciones.isError ? <p className="text-sm text-red-600">No se pudieron cargar las acreditaciones.</p> :
            (acreditaciones.data ?? []).length === 0 ? <p className="rounded-lg bg-gray-50 p-4 text-sm text-gray-500">Este empleado todavía no tiene acreditaciones registradas.</p> :
            <div className="overflow-x-auto rounded-lg border border-gray-200">
              <table className="w-full text-left text-xs">
                <thead className="bg-gray-50 text-gray-500"><tr><th className="p-3">Acreditación</th><th className="p-3">Emisor</th><th className="p-3">Emisión</th><th className="p-3">Estado</th><th className="p-3">Acción</th></tr></thead>
                <tbody>{(acreditaciones.data ?? []).map((fila) => {
                  const a = fila.acreditacion;
                  return <tr key={a.id} className="border-t border-gray-100">
                    <td className="p-3"><div className="font-medium text-gray-800">{a.nombre}</div><div className="text-gray-400">{fila.tipo_nombre}</div></td>
                    <td className="p-3">{a.institucion || '—'}</td><td className="p-3">{a.fecha_emision}</td>
                    <td className="p-3"><span className="rounded-full bg-gray-100 px-2 py-1">{a.estado_validacion}</span></td>
                    <td className="p-3">
                      <div className="flex flex-wrap gap-2">
                        {puedeGestionarAcreditaciones && <button type="button" onClick={() => {
                          setEditingId(a.id); setFormOpen(true);
                          setForm({ tipo_id: String((tipos.data ?? []).find((t) => t.nombre === fila.tipo_nombre)?.id ?? ''),
                            nombre: a.nombre, institucion: a.institucion ?? '', numero: a.numero ?? '',
                            fecha_emision: a.fecha_emision, fecha_vencimiento: a.fecha_vencimiento ?? '',
                            origen: a.origen, archivo_referencia: a.archivo_referencia ?? '', observaciones: a.observaciones ?? '', curso_id: a.curso_id ? String(a.curso_id) : '' });
                        }} className="text-brand-700 hover:underline">Editar</button>}
                        {puedeGestionarAcreditaciones && a.estado_validacion === 'PENDIENTE' && <>
                          <button type="button" disabled={validar.isPending} onClick={() => validar.mutate(a.id)} className="text-emerald-700 hover:underline">Validar</button>
                          <button type="button" disabled={rechazar.isPending} onClick={() => rechazar.mutate(a.id)} className="text-red-700 hover:underline">Rechazar</button>
                        </>}
                      </div>
                    </td>
                  </tr>;
                })}</tbody>
              </table>
            </div>}
        </div>
      )}

      {tab === 'competencias' && (
        <div className="space-y-3">
          {puedeGestionarCompetencias && <div className="flex justify-end">
            <button type="button" onClick={() => setValoracionOpen((v) => !v)}
              className="inline-flex items-center gap-2 rounded-md bg-brand-600 px-3 py-2 text-xs font-medium text-white hover:bg-brand-700">
              <Plus className="h-4 w-4" /> Registrar competencia demostrada
            </button>
          </div>}
          {valoracionOpen && puedeGestionarCompetencias && (
            <form onSubmit={(e) => { e.preventDefault(); registrarCompetencia.mutate(); }}
              className="grid grid-cols-1 gap-3 rounded-lg border border-gray-200 bg-gray-50 p-4 sm:grid-cols-2">
              <label className="space-y-1 text-xs text-gray-600">Competencia
                <select required value={valoracion.competencia_id} onChange={(e) => {
                  const existente = (competencias.data ?? []).find((item) => item.competencia_id === Number(e.target.value));
                  setValoracion({ ...valoracion, competencia_id: e.target.value,
                    escala_id: existente ? String(existente.escala_id) : '',
                    nivel_id: existente?.nivel_id ? String(existente.nivel_id) : '' });
                }}
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm">
                  <option value="">Seleccionar competencia</option>
                  {(catalogoCompetencias.data ?? []).map((x) => <option key={x.id} value={x.id}>{x.codigo} — {x.nombre}</option>)}
                </select>
              </label>
              <label className="space-y-1 text-xs text-gray-600">Escala
                <select required value={valoracion.escala_id} onChange={(e) => setValoracion({ ...valoracion, escala_id: e.target.value, nivel_id: '' })}
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm">
                  <option value="">Seleccionar escala</option>
                  {(escalas.data ?? []).map((x) => <option key={x.id} value={x.id}>{x.nombre}</option>)}
                </select>
              </label>
              <label className="space-y-1 text-xs text-gray-600">Nivel demostrado
                <select required value={valoracion.nivel_id} onChange={(e) => setValoracion({ ...valoracion, nivel_id: e.target.value })}
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm">
                  <option value="">Seleccionar nivel</option>
                  {(niveles.data ?? []).map((x) => <option key={x.id} value={x.id}>{x.codigo} — {x.etiqueta}</option>)}
                </select>
              </label>
              <label className="space-y-1 text-xs text-gray-600">Fecha de evaluación
                <input required type="date" value={valoracion.fecha_valoracion} onChange={(e) => setValoracion({ ...valoracion, fecha_valoracion: e.target.value })}
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm" />
              </label>
              <label className="space-y-1 text-xs text-gray-600 sm:col-span-2">Evidencia / observaciones
                <textarea rows={2} value={valoracion.observaciones} onChange={(e) => setValoracion({ ...valoracion, observaciones: e.target.value })}
                  className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm" />
              </label>
              <div className="flex justify-end gap-2 sm:col-span-2">
                <button type="button" onClick={() => setValoracionOpen(false)} className="rounded-md border px-3 py-2 text-xs">Cancelar</button>
                <button disabled={registrarCompetencia.isPending || !valoracion.competencia_id || !valoracion.escala_id || !valoracion.nivel_id}
                  className="rounded-md bg-brand-600 px-3 py-2 text-xs font-medium text-white disabled:opacity-50">
                  {registrarCompetencia.isPending ? 'Guardando…' : 'Guardar valoración'}
                </button>
              </div>
            </form>
          )}
          {competencias.isLoading ? <p className="text-sm text-gray-500">Cargando competencias…</p> :
            competencias.isError ? <p className="text-sm text-red-600">No se pudieron cargar las competencias.</p> :
            (competencias.data ?? []).length === 0 ? <p className="rounded-lg bg-gray-50 p-4 text-sm text-gray-500">No hay competencias demostradas registradas para este empleado.</p> :
            <div className="overflow-x-auto rounded-lg border border-gray-200">
              <table className="w-full text-left text-xs">
                <thead className="bg-gray-50 text-gray-500"><tr><th className="p-3">Competencia</th><th className="p-3">Escala</th><th className="p-3">Nivel</th><th className="p-3">Estado</th><th className="p-3">Fecha</th></tr></thead>
                <tbody>{(competencias.data ?? []).map((c) => <tr key={c.id} className="border-t border-gray-100">
                  <td className="p-3 font-medium text-gray-800">{catalogoCompetencias.data?.find((x) => x.id === c.competencia_id)?.nombre ?? `#${c.competencia_id}`}</td><td className="p-3">{escalas.data?.find((x) => x.id === c.escala_id)?.nombre ?? `#${c.escala_id}`}</td><td className="p-3">{niveles.data?.find((x) => x.id === c.nivel_id)?.etiqueta ?? (c.nivel_id ? `#${c.nivel_id}` : '—')}</td><td className="p-3">{c.estado_valoracion}</td><td className="p-3">{c.fecha_valoracion || '—'}</td>
                </tr>)}</tbody>
              </table>
            </div>}
          <div className="border-t border-gray-200 pt-3">
            <h4 className="mb-2 text-xs font-semibold text-gray-700">Historial de evaluaciones</h4>
            {historialCompetencias.isLoading ? <p className="text-xs text-gray-500">Cargando historial…</p> :
              (historialCompetencias.data ?? []).length === 0 ? <p className="text-xs text-gray-500">Sin cambios históricos registrados.</p> :
              <div className="space-y-2">
                {(historialCompetencias.data ?? []).slice(0, 10).map((h) => (
                  <div key={h.id} className="flex flex-wrap justify-between gap-2 rounded-md bg-gray-50 px-3 py-2 text-xs">
                    <span className="text-gray-700">{h.estado_anterior ?? 'Inicial'} → <strong>{h.estado_nuevo}</strong> · {h.fuente}</span>
                    <span className="text-gray-500">{new Date(h.fecha_cambio).toLocaleDateString('es-CU')}</span>
                  </div>
                ))}
              </div>}
          </div>
          <p className="text-xs text-gray-500">Las competencias y sus evaluaciones históricas se administran en el módulo Competencias. Esta vista reúne el estado del empleado en su expediente.</p>
        </div>
      )}
    </section>
  );
}
