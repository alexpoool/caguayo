import { PageHeader, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { BookOpen, Plus, Search, Layers, MoreHorizontal } from 'lucide-react';
import toast from 'react-hot-toast';
import { Modal } from '@/shared/ui/components';
import { CompetenciasGestionPanel } from './CompetenciasGestionPanel';

type Competencia = { id: number; codigo: string; nombre: string; descripcion?: string | null; tipo: string; familia?: string | null; activo: boolean };
type Escala = { id: number; nombre: string; tipo: string; descripcion?: string | null };
type Nivel = { id: number; escala_id: number; codigo: string; etiqueta: string; valor?: number | null; orden: number };
type Api = { get<T>(path: string, params?: Record<string, unknown>): Promise<T>; post<T = unknown>(path: string, body?: unknown): Promise<T>; put<T = unknown>(path: string, body: unknown): Promise<T>; delete<T = unknown>(path: string): Promise<T> };

const input = 'w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm';

export function CompetenciasPage({ apiClient }: { apiClient: Api }) {
  const qc = useQueryClient();
  const [buscar, setBuscar] = useState('');
  const [tipo, setTipo] = useState('TODAS');
  const [formOpen, setFormOpen] = useState(false);
  const [escalaFormOpen, setEscalaFormOpen] = useState(false);
  const [nivelesOpen, setNivelesOpen] = useState(false);
  const [escalaActiva, setEscalaActiva] = useState<Escala | null>(null);
  const [form, setForm] = useState({ codigo: '', nombre: '', descripcion: '', tipo: 'TECNICA', familia: '' });
  const [escala, setEscala] = useState({ nombre: '', tipo: 'NUMERICA', descripcion: '' });
  const [nivel, setNivel] = useState({ codigo: '', etiqueta: '', valor: '', orden: '1' });

  const competencias = useQuery({
    queryKey: ['rrhh', 'competencias', buscar, tipo],
    queryFn: () => apiClient.get<Competencia[]>('/rrhh/competencias/catalogo', { buscar: buscar || undefined, tipo: tipo === 'TODAS' ? undefined : tipo }),
  });
  const escalas = useQuery({ queryKey: ['rrhh', 'competencias', 'escalas'], queryFn: () => apiClient.get<Escala[]>('/rrhh/competencias/escalas') });
  const niveles = useQuery({
    queryKey: ['rrhh', 'competencias', 'niveles', escalaActiva?.id],
    queryFn: () => apiClient.get<Nivel[]>(`/rrhh/competencias/escalas/${escalaActiva?.id}/niveles`),
    enabled: escalaActiva !== null && nivelesOpen,
  });

  const guardar = useMutation({
    mutationFn: () => apiClient.post<Competencia>('/rrhh/competencias/catalogo', form),
    onSuccess: () => { toast.success('Competencia creada'); setForm({ codigo: '', nombre: '', descripcion: '', tipo: 'TECNICA', familia: '' }); setFormOpen(false); qc.invalidateQueries({ queryKey: ['rrhh', 'competencias'] }); },
    onError: (e: Error) => toast.error(e.message),
  });
  const crearEscala = useMutation({
    mutationFn: () => apiClient.post<Escala>('/rrhh/competencias/escalas', escala),
    onSuccess: () => { toast.success('Escala creada'); setEscala({ nombre: '', tipo: 'NUMERICA', descripcion: '' }); setEscalaFormOpen(false); qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'escalas'] }); },
    onError: (e: Error) => toast.error(e.message),
  });
  const crearNivel = useMutation({
    mutationFn: () => apiClient.post<Nivel>(`/rrhh/competencias/escalas/${escalaActiva?.id}/niveles`, { ...nivel, valor: nivel.valor === '' ? null : Number(nivel.valor), orden: Number(nivel.orden) }),
    onSuccess: () => { toast.success('Nivel agregado'); setNivel({ codigo: '', etiqueta: '', valor: '', orden: '1' }); qc.invalidateQueries({ queryKey: ['rrhh', 'competencias', 'niveles', escalaActiva?.id] }); },
    onError: (e: Error) => toast.error(e.message),
  });

  return <div className="space-y-6 p-4 md:p-6">
    <PageHeader
      title={<span className="inline-flex items-center gap-2"><BookOpen className="h-5 w-5 text-brand-600" />Competencias</span>}
      subtitle="Administra el catálogo de competencias y sus escalas de dominio."
    />

    <section className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative min-w-[12rem] max-w-md flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
          <input aria-label="Buscar competencias" placeholder="Buscar por código o nombre..." value={buscar} onChange={e => setBuscar(e.target.value)} className={input + ' pl-9'} />
        </div>
        <select aria-label="Filtrar por tipo" value={tipo} onChange={e => setTipo(e.target.value)} className="rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm">
          <option value="TODAS">Todas</option><option value="TECNICA">Técnicas</option><option value="CONDUCTUAL">Conductuales</option>
        </select>
        <button type="button" onClick={() => setFormOpen(true)} className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white"><Plus className="h-4 w-4" />Nuevo</button>
      </div>
      <div className="overflow-x-auto rounded-xl border border-gray-200 bg-white shadow-sm">
        <table className="w-full text-left text-sm">
          <thead className="bg-gray-50 text-xs uppercase text-gray-500"><tr><th className="p-3">Código</th><th className="p-3">Competencia</th><th className="p-3">Tipo</th><th className="p-3">Familia</th><th className="p-3">Estado</th></tr></thead>
          <tbody className="divide-y divide-gray-100">
            {competencias.isLoading && <tr><td colSpan={5} className="p-8 text-center text-gray-500">Cargando competencias…</td></tr>}
            {competencias.isError && <tr><td colSpan={5} className="p-8 text-center text-red-600">No se pudieron cargar las competencias.</td></tr>}
            {(competencias.data || []).map(c => <tr key={c.id} className="hover:bg-gray-50"><td className="p-3 font-mono">{c.codigo}</td><td className="p-3 font-medium">{c.nombre}<p className="text-xs font-normal text-gray-500">{c.descripcion || '—'}</p></td><td className="p-3">{c.tipo === 'TECNICA' ? 'Técnica' : 'Conductual'}</td><td className="p-3">{c.familia || '—'}</td><td className="p-3">{c.activo ? 'Activa' : 'Inactiva'}</td></tr>)}
            {!competencias.isLoading && !competencias.isError && !(competencias.data || []).length && <tr><td colSpan={5} className="p-8 text-center text-gray-500">No hay competencias que coincidan con la búsqueda.</td></tr>}
          </tbody>
        </table>
      </div>
    </section>

    <section className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="text-base font-semibold text-gray-900">Escalas de dominio</h2><p className="text-sm text-gray-500">Los niveles se administran desde las opciones de cada escala.</p></div><button type="button" onClick={() => setEscalaFormOpen(true)} className="inline-flex items-center gap-2 rounded-lg border border-gray-300 bg-white px-4 py-2 text-sm font-semibold text-gray-700"><Plus className="h-4 w-4" />Nueva escala</button></div>
      <div className="overflow-x-auto rounded-xl border border-gray-200 bg-white shadow-sm">
        <table className="w-full text-left text-sm"><thead className="bg-gray-50 text-xs uppercase text-gray-500"><tr><th className="p-3">Escala</th><th className="p-3">Tipo</th><th className="p-3">Descripción</th><th className="p-3 text-right">Opciones</th></tr></thead>
          <tbody className="divide-y divide-gray-100">{(escalas.data || []).map(s => <tr key={s.id}><td className="p-3 font-medium">{s.nombre}</td><td className="p-3">{s.tipo}</td><td className="p-3">{s.descripcion || '—'}</td><td className="p-3 text-right"><button type="button" className="inline-flex items-center gap-2 rounded-md px-3 py-1.5 text-sm font-medium text-brand-700 hover:bg-brand-50" onClick={() => { setEscalaActiva(s); setNivelesOpen(true); }}><MoreHorizontal className="h-4 w-4" />Gestionar niveles</button></td></tr>)}
          {!escalas.isLoading && !(escalas.data || []).length && <tr><td colSpan={4} className="p-6 text-center text-gray-500">No hay escalas registradas.</td></tr>}</tbody>
        </table>
      </div>
    </section>

    <CompetenciasGestionPanel apiClient={apiClient} />

    <Modal isOpen={formOpen} onClose={() => { if (!guardar.isPending) setFormOpen(false); }} className="!max-w-2xl">
      <form className="max-h-[min(75vh,48rem)] space-y-5 overflow-y-auto p-6" onSubmit={e => { e.preventDefault(); if (guardar.isPending || !form.codigo.trim() || !form.nombre.trim()) return; guardar.mutate(); }}>
        <header><h2 className="text-lg font-bold text-gray-900">Nueva competencia</h2><p className="text-sm text-gray-500">Define su identificación y clasificación.</p></header>
        <section className="space-y-3"><h3 className="border-b pb-2 text-sm font-semibold text-gray-800">Identificación</h3>
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="block text-sm">Código<input required maxLength={30} value={form.codigo} onChange={e => setForm({ ...form, codigo: e.target.value })} className={input} /></label>
          <label className="block text-sm">Nombre<input required value={form.nombre} onChange={e => setForm({ ...form, nombre: e.target.value })} className={input} /></label>
          <label className="block text-sm">Tipo<select value={form.tipo} onChange={e => setForm({ ...form, tipo: e.target.value })} className={input}><option value="TECNICA">Técnica</option><option value="CONDUCTUAL">Conductual</option></select></label>
          <label className="block text-sm">Familia<input value={form.familia} onChange={e => setForm({ ...form, familia: e.target.value })} className={input} /></label>
          <label className="block text-sm sm:col-span-2">Descripción<textarea rows={3} value={form.descripcion} onChange={e => setForm({ ...form, descripcion: e.target.value })} className={input} /></label>
        </div></section>
        <footer className="flex justify-end gap-2 border-t pt-4"><button type="button" onClick={() => setFormOpen(false)} disabled={guardar.isPending} className="rounded-lg border px-4 py-2 text-sm">Cancelar</button><button disabled={guardar.isPending || !form.codigo.trim() || !form.nombre.trim()} className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">{guardar.isPending ? 'Guardando…' : 'Guardar competencia'}</button></footer>
      </form>
    </Modal>

    <Modal isOpen={escalaFormOpen} onClose={() => { if (!crearEscala.isPending) setEscalaFormOpen(false); }} className="!max-w-xl">
      <form className="max-h-[min(75vh,48rem)] space-y-4 overflow-y-auto p-6" onSubmit={e => { e.preventDefault(); if (crearEscala.isPending || !escala.nombre.trim()) return; crearEscala.mutate(); }}>
        <header><h2 className="text-lg font-bold text-gray-900">Nueva escala</h2><p className="text-sm text-gray-500">Configura el tipo de escala que utilizarán las competencias.</p></header>
        <section className="space-y-3"><h3 className="border-b pb-2 text-sm font-semibold text-gray-800">Datos de la escala</h3>
        <label className="block text-sm">Nombre<input required value={escala.nombre} onChange={e => setEscala({ ...escala, nombre: e.target.value })} className={input} /></label>
        <label className="block text-sm">Tipo<select value={escala.tipo} onChange={e => setEscala({ ...escala, tipo: e.target.value })} className={input}><option value="NUMERICA">Numérica</option><option value="CUALITATIVA">Cualitativa</option><option value="BINARIA">Binaria</option></select></label>
        <label className="block text-sm">Descripción<textarea rows={2} value={escala.descripcion} onChange={e => setEscala({ ...escala, descripcion: e.target.value })} className={input} /></label>
        </section><footer className="flex justify-end gap-2 border-t pt-4"><button type="button" onClick={() => setEscalaFormOpen(false)} disabled={crearEscala.isPending} className="rounded-lg border px-4 py-2 text-sm">Cancelar</button><button disabled={crearEscala.isPending || !escala.nombre.trim()} className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">{crearEscala.isPending ? 'Guardando…' : 'Guardar escala'}</button></footer>
      </form>
    </Modal>

    <Modal isOpen={nivelesOpen} onClose={() => { if (!crearNivel.isPending) setNivelesOpen(false); }} className="!max-w-2xl">
      <div className="space-y-4 p-6">
        <div className="flex items-center gap-3"><Layers className="h-5 w-5 text-brand-700" /><div><h2 className="text-lg font-bold text-gray-900">Niveles de {escalaActiva?.nombre || 'la escala'}</h2><p className="text-sm text-gray-500">Administra los niveles asociados a esta escala.</p></div></div>
        <form className="grid gap-2 rounded-lg border border-gray-100 p-4 sm:grid-cols-4" onSubmit={e => { e.preventDefault(); if (crearNivel.isPending || !nivel.codigo.trim() || !nivel.etiqueta.trim()) return; crearNivel.mutate(); }}>
          <input required aria-label="Código" placeholder="Código" value={nivel.codigo} onChange={e => setNivel({ ...nivel, codigo: e.target.value })} className={input} />
          <input required aria-label="Etiqueta" placeholder="Etiqueta" value={nivel.etiqueta} onChange={e => setNivel({ ...nivel, etiqueta: e.target.value })} className={input} />
          <input aria-label="Valor" type="number" step="0.01" placeholder="Valor" value={nivel.valor} onChange={e => setNivel({ ...nivel, valor: e.target.value })} className={input} />
          <button disabled={!escalaActiva || crearNivel.isPending} className="rounded-lg bg-brand-600 px-3 py-2 text-sm font-semibold text-white">Añadir nivel</button>
        </form>
        <div className="overflow-x-auto rounded-lg border"><table className="w-full text-left text-sm"><thead className="bg-gray-50 text-xs text-gray-500"><tr><th className="p-3">Código</th><th className="p-3">Nivel</th><th className="p-3">Valor</th><th className="p-3">Orden</th></tr></thead><tbody className="divide-y">{(niveles.data || []).map(n => <tr key={n.id}><td className="p-3">{n.codigo}</td><td className="p-3">{n.etiqueta}</td><td className="p-3">{n.valor ?? '—'}</td><td className="p-3">{n.orden}</td></tr>)}{!niveles.isLoading && !(niveles.data || []).length && <tr><td colSpan={4} className="p-5 text-center text-gray-500">No hay niveles definidos.</td></tr>}</tbody></table></div>
      </div>
    </Modal>
  </div>;
}
