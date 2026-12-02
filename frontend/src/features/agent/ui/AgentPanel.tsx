import { useEffect, useRef, useState } from 'react';
import { Bot, ChevronLeft, ChevronRight, Plus, Send, X } from 'lucide-react';
import type { AgentApi, AgentJob, Citation, Conversation } from '../domain/agent';
import { accessLost, AgentApiError } from '../infrastructure/agent-api';

const labels: Record<string, string> = {
  nombre: 'Nombre', codigo: 'Código', titulo: 'Documento', texto: 'Fragmento',
  version: 'Versión', fragmento: 'Número de fragmento', cantidad: 'Cantidad',
  monto_total: 'Monto total', stock_fisico: 'Stock físico', moneda: 'Moneda',
  fecha: 'Fecha', vigencia: 'Vigencia', estado: 'Estado',
};

function Fact({ name, value }: { name: string; value: unknown }) {
  if (name === 'sha256') return null;
  return <div className="break-words"><strong>{labels[name] ?? name}: </strong>{String(value ?? '—')}</div>;
}

function Source({ citation }: { citation: Citation }) {
  const ev = citation.evidence;
  return (
    <details className="rounded-md border border-gray-200 p-2 text-xs">
      <summary className="cursor-pointer break-words font-medium">
        {citation.label} · {typeof ev.facts.titulo === 'string' ? ev.facts.titulo : ev.table ?? ev.tool ?? 'Fuente'}
      </summary>
      <div className="mt-2 space-y-1">
        <div className="break-all text-gray-500">{ev.reference}</div>
        {ev.source_tables && <div>Tablas: {ev.source_tables.join(', ')}</div>}
        {ev.observed_at && <div>Observado: {new Date(ev.observed_at).toLocaleString('es')}</div>}
        {ev.filters && <div className="break-words">Filtros: {JSON.stringify(ev.filters)}</div>}
        {Object.entries(ev.facts).map(([name, value]) => <Fact key={name} name={name} value={value} />)}
      </div>
    </details>
  );
}

function Job({ job }: { job: AgentJob }) {
  return (
    <article className="space-y-2">
      <div className="ml-8 rounded-xl bg-brand-600 p-3 text-sm text-white whitespace-pre-wrap break-words">{job.question}</div>
      <div className="mr-4 rounded-xl border border-gray-200 bg-gray-50 p-3 text-sm text-gray-800">
        <div className="mb-2 flex items-center gap-2 font-medium"><Bot size={16} /> Asistente</div>
        {job.restricted ? <p>Respuesta no disponible por cambios de autorización.</p>
          : job.state === 'pending' ? <p role="status">En cola de procesamiento…</p>
          : job.state === 'running' ? <p role="status">Consultando fuentes autorizadas…</p>
          : job.state === 'failed' ? <p role="status">No se pudo completar la consulta. Puedes enviar una nueva.</p>
          : job.result ? <>
              {job.result.status === 'abstained' && <p className="mb-1 text-xs font-medium">Evidencia insuficiente</p>}
              <p className="whitespace-pre-wrap break-words">{job.result.answer}</p>
              {job.result.partial_evidence && <p className="mt-2 text-xs font-medium">La evidencia recuperada es parcial.</p>}
              {job.result.citations.length > 0 && <div className="mt-3 space-y-1">
                <p className="text-xs font-semibold">Fuentes de la respuesta</p>
                {job.result.citations.map(c => <Source key={c.label} citation={c} />)}
              </div>}
              <p className="mt-2 text-xs text-gray-500">Respuesta histórica · {(job.result.metrics.total_ms / 1000).toFixed(1)} s de procesamiento</p>
            </> : <p>Respuesta no disponible.</p>}
      </div>
    </article>
  );
}

export function AgentPanel({ api, onClose, onAccessLost, demo = false }: {
  api: AgentApi;
  demo?: boolean;
  onClose: () => void;
  onAccessLost: () => void;
}) {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [jobs, setJobs] = useState<AgentJob[]>([]);
  const [question, setQuestion] = useState('');
  const [title, setTitle] = useState('');
  const [creating, setCreating] = useState(false);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);
  const [wide, setWide] = useState(false);
  const mutation = useRef<AbortController | null>(null);
  const retry = useRef<{ id: string; conversation: string; question: string } | null>(null);
  const bottom = useRef<HTMLDivElement>(null);
  const closeButton = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    closeButton.current?.focus();
    return () => mutation.current?.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    api.conversations(controller.signal).then(items => {
      if (controller.signal.aborted) return;
      setConversations(items);
      setSelected(current => current && items.some(c => c.id === current) ? current : items[0]?.id ?? null);
      setLoading(false);
    }).catch(err => {
      if (controller.signal.aborted) return;
      if (accessLost(err)) onAccessLost();
      else { setError('No se pudieron cargar las conversaciones.'); setLoading(false); }
    });
    return () => controller.abort();
  }, [api, onAccessLost, revision]);

  useEffect(() => {
    if (!selected) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const items = await api.history(selected!, controller.signal);
        if (controller.signal.aborted) return;
        setJobs(items);
        setLoading(false);
      } catch (err) {
        if (controller.signal.aborted) return;
        setJobs([]); // No conservar evidencia si falla su revalidación.
        if (accessLost(err)) { onAccessLost(); return; }
        setError('No se pudo actualizar el historial.');
        setLoading(false);
      }
      if (!controller.signal.aborted) timer = setTimeout(poll, 3000);
    }
    void poll();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [api, selected, onAccessLost, revision]);

  const last = jobs[jobs.length - 1];
  useEffect(() => { bottom.current?.scrollIntoView?.({ block: 'end' }); }, [last?.id, last?.state]);

  function select(id: string) {
    setJobs([]);
    setLoading(true);
    setSelected(id);
    setQuestion('');
    setError('');
    retry.current = null;
  }

  async function create() {
    if (mutation.current || !title.trim()) return;
    const controller = new AbortController();
    mutation.current = controller;
    setBusy(true);
    setError('');
    try {
      const item = await api.create(title.trim(), controller.signal);
      if (controller.signal.aborted) return;
      setConversations(previous => [item, ...previous]);
      select(item.id);
      setCreating(false);
      setTitle('');
      setRevision(v => v + 1);
    } catch (err) {
      if (!controller.signal.aborted) {
        if (accessLost(err)) onAccessLost();
        else setError('No se pudo crear la conversación.');
      }
    } finally {
      if (mutation.current === controller) mutation.current = null;
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  const active = jobs.some(job => job.state === 'pending' || job.state === 'running');
  async function send() {
    if (mutation.current || !selected || !question.trim() || active) return;
    const text = question.trim();
    const cid = selected;
    const previous = retry.current;
    const id = previous?.conversation === cid && previous.question === text
      ? previous.id : crypto.randomUUID();
    retry.current = { id, conversation: cid, question: text };
    const controller = new AbortController();
    mutation.current = controller;
    setBusy(true);
    setError('');
    try {
      await api.enqueue(cid, id, text, controller.signal);
      if (controller.signal.aborted) return;
      setQuestion('');
      retry.current = null;
      setLoading(true);
      setRevision(v => v + 1);
    } catch (err) {
      if (!controller.signal.aborted) {
        if (accessLost(err)) onAccessLost();
        else {
          setError(err instanceof AgentApiError && err.status === 429
            ? 'Ya hay una consulta pendiente. Espera a que termine.'
            : 'No se confirmó el envío. Puedes volver a intentarlo.');
          setRevision(v => v + 1);
        }
      }
    } finally {
      if (mutation.current === controller) mutation.current = null;
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  return (
    <aside role="complementary" aria-label="Asistente empresarial"
      className="fixed inset-y-0 right-0 z-50 flex min-w-0 max-w-full flex-col border-l border-gray-200 bg-white text-gray-900 shadow-xl xl:static xl:h-screen xl:h-[100dvh] xl:shrink-0 xl:max-w-[calc(100vw_-_800px)]"
      style={{ width: wide ? 'min(720px, 100vw)' : 'min(420px, 100vw)' }}
      onKeyDown={e => { if (e.key === 'Escape') onClose(); }}>
      <header className="flex items-center gap-2 border-b border-gray-200 p-3">
        <Bot className="text-brand-600" size={22} />
        <h2 className="flex-1 text-base font-semibold">Asistente empresarial</h2>
        <button type="button" className="rounded p-2 hover:bg-gray-100" onClick={() => setWide(v => !v)}
          aria-label={wide ? 'Reducir panel' : 'Ampliar panel'}>
          {wide ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
        </button>
        <button ref={closeButton} type="button" className="rounded p-2 hover:bg-gray-100" onClick={onClose} aria-label="Cerrar asistente"><X size={20} /></button>
      </header>
      {demo
        ? <p className="border-b border-amber-200 bg-amber-50 px-3 py-2 text-xs font-medium text-amber-900">Modo demostración · Datos ficticios · Sin IA ni consultas al ERP. No introduzcas información real.</p>
        : <p className="border-b border-gray-100 px-3 py-2 text-xs text-gray-500">Prototipo local · Solo lectura de fuentes empresariales · Cada pregunta es independiente.</p>}
      <div className="flex items-center gap-2 border-b border-gray-200 p-3">
        <select aria-label="Conversación" className="min-w-0 flex-1 rounded-md border border-gray-300 p-2 text-sm"
          value={selected ?? ''} disabled={busy} onChange={e => select(e.target.value)}>
          {!selected && <option value="">Sin conversaciones</option>}
          {conversations.map(c => <option key={c.id} value={c.id}>{c.title}</option>)}
        </select>
        <button type="button" className="rounded-md border border-gray-300 p-2" disabled={busy}
          aria-label="Nueva conversación" onClick={() => setCreating(v => !v)}><Plus size={18} /></button>
      </div>
      {creating && <form className="flex gap-2 border-b border-gray-200 p-3" onSubmit={e => { e.preventDefault(); void create(); }}>
        <input aria-label="Título de conversación" value={title} maxLength={100} onChange={e => setTitle(e.target.value)}
          className="min-w-0 flex-1 rounded border border-gray-300 p-2 text-sm" placeholder="Título" disabled={busy} />
        <button className="rounded bg-brand-600 px-3 text-sm text-white disabled:opacity-50" disabled={busy || !title.trim()} type="submit">Crear</button>
      </form>}
      <div className="min-h-0 flex-1 space-y-4 overflow-y-auto p-3" aria-live="polite">
        {loading && <p className="text-sm text-gray-500" role="status">Cargando historial…</p>}
        {!loading && jobs.length === 0 && <p className="text-sm text-gray-500">{selected ? 'Escribe una pregunta para comenzar.' : 'Crea una conversación privada para comenzar.'}</p>}
        {jobs.map(job => <Job key={job.id} job={job} />)}
        <div ref={bottom} />
      </div>
      {error && <p role="alert" className="border-t border-gray-200 px-3 py-2 text-sm text-red-700">{error}</p>}
      <form className="border-t border-gray-200 p-3" onSubmit={e => { e.preventDefault(); void send(); }}>
        <label className="sr-only" htmlFor="agent-question">Pregunta empresarial</label>
        <textarea id="agent-question" className="w-full resize-y rounded-lg border border-gray-300 p-2 text-sm"
          rows={3} maxLength={1200} value={question} disabled={!selected || busy || loading || active}
          onChange={e => setQuestion(e.target.value)} placeholder="Escribe tu pregunta…" />
        <div className="mt-2 flex items-center justify-between">
          <span className="text-xs text-gray-500">{question.length}/1200</span>
          <button type="submit" disabled={!selected || busy || loading || active || !question.trim()}
            className="flex items-center gap-2 rounded-lg bg-brand-600 px-3 py-2 text-sm text-white disabled:opacity-50">
            <Send size={16} /> Enviar
          </button>
        </div>
      </form>
    </aside>
  );
}
