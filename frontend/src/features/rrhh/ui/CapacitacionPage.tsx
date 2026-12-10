import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { BookOpen, CalendarDays, GraduationCap, Plus } from 'lucide-react';
import toast from 'react-hot-toast';
import { apiClient } from '@/shared/infrastructure/http/api';

type Curso = { id: number; codigo: string; nombre: string; modalidad: string; duracion_horas: string; activo: boolean };
type Convocatoria = { id: number; codigo: string; nombre: string; estado: string; fecha_inicio: string; fecha_fin: string; cupo?: number | null };
type Tab = 'cursos' | 'convocatorias';

const input = 'w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900';
const button = 'inline-flex items-center justify-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50';

export function CapacitacionPage() {
  const qc = useQueryClient();
  const [tab, setTab] = useState<Tab>('cursos');
  const [curso, setCurso] = useState({ codigo: '', nombre: '', descripcion: '', objetivos: '', modalidad: 'PRESENCIAL', duracion_horas: '1', requisitos: '' });
  const [conv, setConv] = useState({ codigo: '', curso_id: '', nombre: '', modalidad: 'PRESENCIAL', fecha_inicio: '', fecha_fin: '', cupo: '', lugar: '' });
  const cursos = useQuery({ queryKey: ['rrhh', 'capacitacion', 'cursos'], queryFn: () => apiClient.get<Curso[]>('/rrhh/capacitacion/cursos') });
  const convocatorias = useQuery({ queryKey: ['rrhh', 'capacitacion', 'convocatorias'], queryFn: () => apiClient.get<Convocatoria[]>('/rrhh/capacitacion/convocatorias') });
  const crearCurso = useMutation({
    mutationFn: () => apiClient.post('/rrhh/capacitacion/cursos', { ...curso, duracion_horas: Number(curso.duracion_horas) }),
    onSuccess: () => { toast.success('Curso creado'); setCurso({ codigo: '', nombre: '', descripcion: '', objetivos: '', modalidad: 'PRESENCIAL', duracion_horas: '1', requisitos: '' }); qc.invalidateQueries({ queryKey: ['rrhh', 'capacitacion'] }); },
    onError: (e: Error) => toast.error(e.message),
  });
  const crearConvocatoria = useMutation({
    mutationFn: () => apiClient.post('/rrhh/capacitacion/convocatorias', { ...conv, curso_id: Number(conv.curso_id), cupo: conv.cupo ? Number(conv.cupo) : null, lugar: conv.lugar || null }),
    onSuccess: () => { toast.success('Convocatoria creada'); setConv({ codigo: '', curso_id: '', nombre: '', modalidad: 'PRESENCIAL', fecha_inicio: '', fecha_fin: '', cupo: '', lugar: '' }); qc.invalidateQueries({ queryKey: ['rrhh', 'capacitacion', 'convocatorias'] }); },
    onError: (e: Error) => toast.error(e.message),
  });
  return <div className="space-y-6 p-4 md:p-6">
    <header className="flex items-center gap-3">
      <div className="rounded-xl bg-brand-50 p-3 text-brand-700"><GraduationCap className="h-6 w-6" /></div>
      <div><h1 className="text-xl font-bold text-gray-900">Gestión de capacitación</h1><p className="text-sm text-gray-500">Cursos, convocatorias y desarrollo de competencias.</p></div>
    </header>
    <nav className="flex flex-wrap gap-2 border-b pb-3">
      <button onClick={() => setTab('cursos')} className={tab === 'cursos' ? button : 'rounded-lg border px-4 py-2 text-sm'}><BookOpen className="inline h-4 w-4" /> Cursos</button>
      <button onClick={() => setTab('convocatorias')} className={tab === 'convocatorias' ? button : 'rounded-lg border px-4 py-2 text-sm'}><CalendarDays className="inline h-4 w-4" /> Convocatorias</button>
    </nav>
    {tab === 'cursos' ? <section className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(18rem,1fr)]">
      <div className="rounded-xl border bg-white p-4 shadow-sm">
        <h2 className="mb-4 font-semibold">Nuevo curso</h2>
        <form className="grid gap-3 sm:grid-cols-2" onSubmit={e => { e.preventDefault(); crearCurso.mutate(); }}>
          <label className="text-sm">Código<input required className={input} value={curso.codigo} onChange={e => setCurso({ ...curso, codigo: e.target.value })} /></label>
          <label className="text-sm">Nombre<input required className={input} value={curso.nombre} onChange={e => setCurso({ ...curso, nombre: e.target.value })} /></label>
          <label className="text-sm">Modalidad<select className={input} value={curso.modalidad} onChange={e => setCurso({ ...curso, modalidad: e.target.value })}><option>PRESENCIAL</option><option>DISTANCIA</option><option>MIXTA</option></select></label>
          <label className="text-sm">Duración (horas)<input required min="0.01" step="0.01" type="number" className={input} value={curso.duracion_horas} onChange={e => setCurso({ ...curso, duracion_horas: e.target.value })} /></label>
          <label className="text-sm sm:col-span-2">Descripción<textarea className={input} rows={2} value={curso.descripcion} onChange={e => setCurso({ ...curso, descripcion: e.target.value })} /></label>
          <label className="text-sm sm:col-span-2">Objetivos<textarea className={input} rows={2} value={curso.objetivos} onChange={e => setCurso({ ...curso, objetivos: e.target.value })} /></label>
          <button className={button} disabled={crearCurso.isPending}><Plus className="h-4 w-4" /> Crear curso</button>
        </form>
      </div>
      <div className="rounded-xl border bg-white p-4 shadow-sm">
        <h2 className="mb-3 font-semibold">Catálogo de cursos</h2>
        <div className="space-y-2">{(cursos.data || []).map(c => <article key={c.id} className="rounded-lg border p-3"><div className="font-medium">{c.nombre}</div><div className="text-xs text-gray-500">{c.codigo} · {c.modalidad} · {c.duracion_horas} h</div></article>)}
          {!cursos.data?.length && <p className="text-sm text-gray-500">No hay cursos registrados.</p>}</div>
      </div>
    </section> : <section className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(18rem,1fr)]">
      <div className="rounded-xl border bg-white p-4 shadow-sm">
        <h2 className="mb-4 font-semibold">Nueva convocatoria</h2>
        <form className="grid gap-3 sm:grid-cols-2" onSubmit={e => { e.preventDefault(); crearConvocatoria.mutate(); }}>
          <label className="text-sm">Curso<select required className={input} value={conv.curso_id} onChange={e => setConv({ ...conv, curso_id: e.target.value })}><option value="">Seleccionar curso</option>{(cursos.data || []).map(c => <option key={c.id} value={c.id}>{c.codigo} · {c.nombre}</option>)}</select></label>
          <label className="text-sm">Código<input required className={input} value={conv.codigo} onChange={e => setConv({ ...conv, codigo: e.target.value })} /></label>
          <label className="text-sm sm:col-span-2">Nombre<input required className={input} value={conv.nombre} onChange={e => setConv({ ...conv, nombre: e.target.value })} /></label>
          <label className="text-sm">Inicio<input required type="date" className={input} value={conv.fecha_inicio} onChange={e => setConv({ ...conv, fecha_inicio: e.target.value })} /></label>
          <label className="text-sm">Fin<input required type="date" className={input} value={conv.fecha_fin} onChange={e => setConv({ ...conv, fecha_fin: e.target.value })} /></label>
          <label className="text-sm">Cupo<input type="number" min="1" className={input} value={conv.cupo} onChange={e => setConv({ ...conv, cupo: e.target.value })} /></label>
          <label className="text-sm">Modalidad<select className={input} value={conv.modalidad} onChange={e => setConv({ ...conv, modalidad: e.target.value })}><option>PRESENCIAL</option><option>DISTANCIA</option><option>MIXTA</option></select></label>
          <label className="text-sm sm:col-span-2">Lugar<input className={input} value={conv.lugar} onChange={e => setConv({ ...conv, lugar: e.target.value })} /></label>
          <button className={button} disabled={crearConvocatoria.isPending || !cursos.data?.length}><Plus className="h-4 w-4" /> Crear convocatoria</button>
        </form>
      </div>
      <div className="rounded-xl border bg-white p-4 shadow-sm">
        <h2 className="mb-3 font-semibold">Convocatorias</h2>
        <div className="space-y-2">{(convocatorias.data || []).map(c => <article key={c.id} className="rounded-lg border p-3"><div className="font-medium">{c.nombre}</div><div className="text-xs text-gray-500">{c.codigo} · {c.fecha_inicio} — {c.fecha_fin}</div><span className="mt-2 inline-block rounded bg-gray-100 px-2 py-1 text-xs">{c.estado}</span></article>)}
          {!convocatorias.data?.length && <p className="text-sm text-gray-500">No hay convocatorias.</p>}</div>
      </div>
    </section>}
  </div>;
}
