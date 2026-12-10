import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { BookOpen, Plus, Search, Save } from 'lucide-react';
import toast from 'react-hot-toast';
import { CompetenciasGestionPanel } from './CompetenciasGestionPanel';

type Competencia = { id: number; codigo: string; nombre: string; descripcion?: string | null; tipo: string; familia?: string | null; activo: boolean };
type Escala = { id: number; nombre: string; tipo: string; descripcion?: string | null };
type Nivel = { id: number; escala_id: number; codigo: string; etiqueta: string; valor?: number | null; orden: number };

type Api = { get<T>(path: string, params?: Record<string, unknown>): Promise<T>; post<T = unknown>(path: string, body?: unknown): Promise<T>; put<T = unknown>(path: string, body: unknown): Promise<T>; delete<T = unknown>(path: string): Promise<T> };

export function CompetenciasPage({ apiClient }: { apiClient: Api }) {
  const qc = useQueryClient();
  const [buscar, setBuscar] = useState('');
  const [tipo, setTipo] = useState('TODAS');
  const [form, setForm] = useState({ codigo: '', nombre: '', descripcion: '', tipo: 'TECNICA', familia: '' });
  const [escala, setEscala] = useState({ nombre: '', tipo: 'NUMERICA' });
  const [nivel, setNivel] = useState({ codigo: '', etiqueta: '', valor: '', orden: '1' });
  const [escalaActiva, setEscalaActiva] = useState<number | ''>('');
  const competencias = useQuery({
    queryKey: ['rrhh', 'competencias', buscar, tipo],
    queryFn: () => apiClient.get<Competencia[]>('/rrhh/competencias/catalogo', { buscar: buscar || undefined, tipo: tipo === 'TODAS' ? undefined : tipo }),
  });
  const escalas = useQuery({ queryKey: ['rrhh', 'competencias', 'escalas'], queryFn: () => apiClient.get<Escala[]>('/rrhh/competencias/escalas') });
  const niveles = useQuery({
    queryKey: ['rrhh', 'competencias', 'niveles', escalaActiva],
    queryFn: () => apiClient.get<Nivel[]>(`/rrhh/competencias/escalas/${escalaActiva}/niveles`),
    enabled: escalaActiva !== '',
  });
  const guardar = useMutation({
    mutationFn: () => apiClient.post<Competencia>('/rrhh/competencias/catalogo', form),
    onSuccess: () => { toast.success('Competencia creada'); setForm({ codigo: '', nombre: '', descripcion: '', tipo: 'TECNICA', familia: '' }); qc.invalidateQueries({ queryKey: ['rrhh', 'competencias'] }); },
    onError: (e: Error) => toast.error(e.message),
  });
  const crearEscala = useMutation({
    mutationFn: () => apiClient.post<Escala>('/rrhh/competencias/escalas', escala),
    onSuccess: () => { toast.success('Escala creada'); setEscala({ nombre: '', tipo: 'NUMERICA' }); qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'escalas'] }); },
    onError: (e: Error) => toast.error(e.message),
  });
  const crearNivel = useMutation({
    mutationFn: () => apiClient.post<Nivel>(`/rrhh/competencias/escalas/${escalaActiva}/niveles`, { ...nivel, valor: nivel.valor === '' ? null : Number(nivel.valor), orden: Number(nivel.orden) }),
    onSuccess: () => { toast.success('Nivel agregado'); setNivel({ codigo: '', etiqueta: '', valor: '', orden: '1' }); qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'niveles', escalaActiva] }); },
    onError: (e: Error) => toast.error(e.message),
  });
  return <div className="space-y-6 p-4 md:p-6">
    <header className="flex items-center gap-3">
      <div className="rounded-xl bg-brand-50 p-3 text-brand-700"><BookOpen className="h-6 w-6" /></div>
      <div><h1 className="text-xl font-bold text-gray-900">Gestión de competencias</h1><p className="text-sm text-gray-500">Catálogo, escalas y niveles de dominio.</p></div>
    </header>
    <CompetenciasGestionPanel apiClient={apiClient} />
    <section className="grid gap-4 xl:grid-cols-[minmax(0,1.4fr)_minmax(18rem,1fr)]">
      <div className="rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
        <h2 className="mb-4 font-semibold text-gray-900">Nueva competencia</h2>
        <form className="grid gap-3 sm:grid-cols-2" onSubmit={e => { e.preventDefault(); guardar.mutate(); }}>
          <label className="text-sm">Código<input required maxLength={30} value={form.codigo} onChange={e => setForm({ ...form, codigo: e.target.value })} className="mt-1 w-full rounded-lg border p-2" /></label>
          <label className="text-sm">Nombre<input required value={form.nombre} onChange={e => setForm({ ...form, nombre: e.target.value })} className="mt-1 w-full rounded-lg border p-2" /></label>
          <label className="text-sm">Tipo<select value={form.tipo} onChange={e => setForm({ ...form, tipo: e.target.value })} className="mt-1 w-full rounded-lg border p-2"><option value="TECNICA">Técnica</option><option value="CONDUCTUAL">Conductual</option></select></label>
          <label className="text-sm">Familia<input value={form.familia} onChange={e => setForm({ ...form, familia: e.target.value })} className="mt-1 w-full rounded-lg border p-2" /></label>
          <label className="text-sm sm:col-span-2">Descripción<textarea rows={2} value={form.descripcion} onChange={e => setForm({ ...form, descripcion: e.target.value })} className="mt-1 w-full rounded-lg border p-2" /></label>
          <button disabled={guardar.isPending} className="inline-flex items-center justify-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"><Plus className="h-4 w-4" />Guardar competencia</button>
        </form>
      </div>
      <div className="rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
        <h2 className="mb-4 font-semibold text-gray-900">Nueva escala</h2>
        <form className="space-y-3" onSubmit={e => { e.preventDefault(); crearEscala.mutate(); }}>
          <label className="block text-sm">Nombre<input required value={escala.nombre} onChange={e => setEscala({ ...escala, nombre: e.target.value })} className="mt-1 w-full rounded-lg border p-2" /></label>
          <label className="block text-sm">Tipo<select value={escala.tipo} onChange={e => setEscala({ ...escala, tipo: e.target.value })} className="mt-1 w-full rounded-lg border p-2"><option value="NUMERICA">Numérica</option><option value="CUALITATIVA">Cualitativa</option><option value="BINARIA">Binaria</option></select></label>
          <button disabled={crearEscala.isPending} className="inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-sm font-semibold"><Save className="h-4 w-4" />Crear escala</button>
        </form>
      </div>
    </section>
    <section className="rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3"><h2 className="font-semibold text-gray-900">Competencias registradas</h2><div className="flex gap-2"><div className="relative"><Search className="absolute left-2.5 top-2.5 h-4 w-4 text-gray-400" /><input placeholder="Buscar..." value={buscar} onChange={e => setBuscar(e.target.value)} className="rounded-lg border py-2 pl-8 pr-3 text-sm" /></div><select value={tipo} onChange={e => setTipo(e.target.value)} className="rounded-lg border px-2 text-sm"><option value="TODAS">Todas</option><option value="TECNICA">Técnicas</option><option value="CONDUCTUAL">Conductuales</option></select></div></div>
      {competencias.isLoading ? <p className="py-8 text-center text-sm text-gray-500">Cargando competencias…</p> : competencias.isError ? <p className="text-sm text-red-600">No se pudieron cargar las competencias.</p> : <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b text-xs uppercase text-gray-500"><th className="p-3">Código</th><th className="p-3">Competencia</th><th className="p-3">Tipo</th><th className="p-3">Familia</th><th className="p-3">Estado</th></tr></thead><tbody>{(competencias.data || []).map(c => <tr key={c.id} className="border-b last:border-0"><td className="p-3 font-mono">{c.codigo}</td><td className="p-3 font-medium">{c.nombre}<div className="text-xs text-gray-500">{c.descripcion}</div></td><td className="p-3">{c.tipo === 'TECNICA' ? 'Técnica' : 'Conductual'}</td><td className="p-3">{c.familia || '—'}</td><td className="p-3">{c.activo ? 'Activa' : 'Inactiva'}</td></tr>)}</tbody></table></div>}
    </section>
    <section className="rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
      <h2 className="mb-3 font-semibold text-gray-900">Niveles de dominio</h2>
      <div className="grid gap-3 md:grid-cols-[1fr_1fr_1fr_1fr_auto]">
        <select value={escalaActiva} onChange={e => setEscalaActiva(e.target.value ? Number(e.target.value) : '')} className="rounded-lg border p-2 text-sm"><option value="">Seleccionar escala</option>{(escalas.data || []).map(s => <option key={s.id} value={s.id}>{s.nombre}</option>)}</select>
        <input placeholder="Código" value={nivel.codigo} onChange={e => setNivel({ ...nivel, codigo: e.target.value })} className="rounded-lg border p-2 text-sm" />
        <input placeholder="Etiqueta" value={nivel.etiqueta} onChange={e => setNivel({ ...nivel, etiqueta: e.target.value })} className="rounded-lg border p-2 text-sm" />
        <input type="number" step="0.01" placeholder="Valor opcional" value={nivel.valor} onChange={e => setNivel({ ...nivel, valor: e.target.value })} className="rounded-lg border p-2 text-sm" />
        <button disabled={!escalaActiva || !nivel.codigo || !nivel.etiqueta || crearNivel.isPending} onClick={() => crearNivel.mutate()} className="rounded-lg bg-brand-600 px-3 py-2 text-sm font-semibold text-white disabled:opacity-40">Añadir nivel</button>
      </div>
      {escalaActiva !== '' && <div className="mt-3 flex flex-wrap gap-2">{(niveles.data || []).map(n => <span key={n.id} className="rounded-full bg-gray-100 px-3 py-1 text-xs text-gray-700">{n.codigo} · {n.etiqueta}{n.valor != null ? ` (${n.valor})` : ''}</span>)}</div>}
    </section>
  </div>;
}
