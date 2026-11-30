import { FormEvent, useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowLeft,
  RefreshCw,
  Loader2,
  MessageCircle,
  Plus,
  Send,
  Users,
  Wifi,
  WifiOff,
} from 'lucide-react';
import { useAuth } from '@/shared/ui/auth';
import type { CasosUsoMensajeria } from '../application/casos-uso';
import type { ContactoMensajeria, Conversacion, Mensaje } from '../domain/mensajeria';
import { useMensajeria } from './useMensajeria';

function fechaCorta(valor: string | null): string {
  if (!valor) return '';
  return new Date(valor).toLocaleString('es-CU', {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function tituloConversacion(c: Conversacion): string {
  return c.titulo?.trim() || `Conversación ${c.id.slice(0, 8)}`;
}

export function MensajeriaPage({ casosUso }: { casosUso: CasosUsoMensajeria }) {
  const { user } = useAuth();
  const idUsuario = user?.id_usuario ?? 0;
  const {
    conversaciones,
    seleccionada,
    mensajes,
    estadoCanal,
    cargandoConversaciones,
    cargandoMensajes,
    enviando,
    error,
    abrirConversacion,
    cerrarConversacion,
    cargarConversaciones,
    enviar,
    crearConversacion,
  } = useMensajeria(casosUso, idUsuario);

  const [borradores, setBorradores] = useState<Record<string, string>>({});
  const texto = seleccionada ? borradores[seleccionada.id] ?? '' : '';
  const [filtro, setFiltro] = useState('');
  const [mostrarNueva, setMostrarNueva] = useState(false);
  const [tituloNueva, setTituloNueva] = useState('');
  const [consulta, setConsulta] = useState('');
  const [contacto, setContacto] = useState<ContactoMensajeria | null>(null);
  const [contactos, setContactos] = useState<ContactoMensajeria[]>([]);
  const [buscando, setBuscando] = useState(false);
  const [errorBusqueda, setErrorBusqueda] = useState<string | null>(null);
  const [creando, setCreando] = useState(false);
  const [errorNueva, setErrorNueva] = useState<string | null>(null);
  const finMensajesRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    finMensajesRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [mensajes.length, seleccionada?.id]);

  useEffect(() => {
    let vigente = true;
    setContactos([]);
    setErrorBusqueda(null);
    if (!mostrarNueva || contacto || consulta.trim().length < 2) {
      setBuscando(false);
      return;
    }
    setBuscando(true);
    const timer = setTimeout(() => {
      void casosUso.buscarContactos(consulta).then((data) => {
        if (vigente) setContactos(data.filter((c) => c.id_usuario !== idUsuario));
      }).catch(() => {
        if (vigente) setErrorBusqueda('No se pudieron buscar usuarios. Inténtalo nuevamente.');
      }).finally(() => {
        if (vigente) setBuscando(false);
      });
    }, 250);
    return () => { vigente = false; clearTimeout(timer); };
  }, [casosUso, consulta, contacto, mostrarNueva, idUsuario]);

  const visibles = useMemo(() => conversaciones
    .filter((c) => tituloConversacion(c).toLocaleLowerCase().includes(filtro.trim().toLocaleLowerCase()))
    .sort((a, b) => Date.parse(b.ultimo_mensaje_en ?? b.creada_en) - Date.parse(a.ultimo_mensaje_en ?? a.creada_en)),
    [conversaciones, filtro]);

  const conectado = estadoCanal === 'conectado';
  const estadoTexto = useMemo(() => {
    if (!seleccionada) return 'Selecciona una conversación';
    if (estadoCanal === 'conectado') return 'En vivo';
    if (estadoCanal === 'conectando') return 'Conectando…';
    return 'Sin conexión en vivo';
  }, [estadoCanal, seleccionada]);

  const enviarMensaje = async (event: FormEvent) => {
    event.preventDefault();
    const limpio = texto.trim();
    if (!limpio || !seleccionada || seleccionada.canal === 'person_to_agent' || enviando) return;
    const id = seleccionada.id;
    const original = texto;
    if (await enviar(limpio)) {
      setBorradores((prev) => prev[id] === original ? { ...prev, [id]: '' } : prev);
    }
  };

  const crear = async (event: FormEvent) => {
    event.preventDefault();
    if (!contacto || contacto.id_usuario === idUsuario) {
      setErrorNueva('Selecciona un destinatario.');
      return;
    }

    setCreando(true);
    setErrorNueva(null);
    try {
      await crearConversacion(tituloNueva.trim() || contacto.nombre, [contacto.id_usuario]);
      setTituloNueva('');
      setConsulta('');
      setContacto(null);
      setMostrarNueva(false);
    } catch (e) {
      setErrorNueva(e instanceof Error ? e.message : 'No se pudo crear.');
    } finally {
      setCreando(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900 dark:text-gray-100 md:text-2xl">
            Mensajería
          </h1>
          <p className="text-sm text-gray-600 dark:text-gray-300">
            Conversaciones internas y canal en vivo.
          </p>
        </div>
        <div
          className={`inline-flex items-center gap-2 self-start rounded-full px-3 py-1 text-xs font-semibold ${
            conectado
              ? 'bg-green-100 text-green-800'
              : 'bg-gray-100 text-gray-700'
          }`}
          title={estadoTexto}
        >
          {conectado ? (
            <Wifi className="h-3.5 w-3.5" />
          ) : (
            <WifiOff className="h-3.5 w-3.5" />
          )}
          {estadoTexto}
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="grid h-[70vh] min-h-[360px] grid-cols-1 gap-4 md:grid-cols-[320px_minmax(0,1fr)]">
        <section className={`${seleccionada ? 'hidden md:flex' : 'flex'} min-h-0 flex-col rounded-xl border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 shadow-sm`}>
          <div className="flex items-center justify-between border-b border-gray-200 dark:border-gray-700 px-4 py-3">
            <h2 className="flex items-center gap-2 text-sm font-bold text-gray-900 dark:text-gray-100">
              <MessageCircle className="h-4 w-4" />
              Conversaciones
            </h2>
            <button
              type="button"
              onClick={() => setMostrarNueva((v) => !v)}
              className="inline-flex items-center gap-1 rounded-lg bg-brand-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
            >
              <Plus className="h-3.5 w-3.5" />
              Nueva
            </button>
          </div>

          <div className="flex gap-2 border-b border-gray-200 dark:border-gray-700 px-4 py-2">
            <input aria-label="Buscar conversaciones" placeholder="Buscar conversaciones…" value={filtro}
              onChange={(e) => setFiltro(e.target.value)} className="dark:bg-gray-800 dark:text-gray-100 min-w-0 flex-1 rounded-lg border border-gray-300 dark:border-gray-600 px-3 py-2 text-sm" />
            <button type="button" aria-label="Actualizar conversaciones" title="Actualizar conversaciones"
              onClick={() => void cargarConversaciones()} className="rounded-lg border border-gray-300 dark:border-gray-600 p-2 text-gray-600 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-800">
              <RefreshCw className={`h-4 w-4 ${cargandoConversaciones ? 'animate-spin' : ''}`} />
            </button>
          </div>

          {mostrarNueva && (
            <form
              onSubmit={crear}
              className="space-y-2 border-b border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-950 px-4 py-3"
            >
              <input
                value={tituloNueva}
                onChange={(e) => setTituloNueva(e.target.value)}
                placeholder="Título (opcional)"
                aria-label="Título de conversación"
                maxLength={200}
                className="dark:bg-gray-800 dark:text-gray-100 w-full rounded-lg border border-gray-300 dark:border-gray-600 px-3 py-2 text-sm"
              />
              <label className="block text-xs font-semibold text-gray-600 dark:text-gray-300" htmlFor="contacto-mensajeria">Destinatario</label>
              <input
                id="contacto-mensajeria"
                value={contacto ? contacto.nombre : consulta}
                onChange={(e) => { setContacto(null); setConsulta(e.target.value); setErrorNueva(null); }}
                placeholder="Buscar por nombre o alias"
                maxLength={100}
                disabled={creando}
                className="dark:bg-gray-800 dark:text-gray-100 w-full rounded-lg border border-gray-300 dark:border-gray-600 px-3 py-2 text-sm"
              />
              {contacto ? (
                <p className="text-xs text-gray-600 dark:text-gray-300">@{contacto.alias} · seleccionado</p>
              ) : (
                <div aria-live="polite" className="max-h-40 overflow-y-auto">
                  {buscando ? <p className="text-xs text-gray-500 dark:text-gray-400">Buscando…</p> :
                    errorBusqueda ? <p role="alert" className="text-xs text-red-600">{errorBusqueda}</p> :
                    consulta.trim().length < 2 ? <p className="text-xs text-gray-500 dark:text-gray-400">Escribe al menos dos caracteres.</p> :
                    contactos.length === 0 ? <p className="text-xs text-gray-500 dark:text-gray-400">Sin resultados.</p> :
                    contactos.map((c) => (
                      <button key={c.id_usuario} type="button" onClick={() => setContacto(c)}
                        className="block w-full rounded-md px-2 py-2 text-left text-sm hover:bg-brand-50 dark:hover:bg-brand-900">
                        <span className="block font-medium">{c.nombre}</span>
                        <span className="text-xs text-gray-500 dark:text-gray-400">@{c.alias}</span>
                      </button>
                    ))}
                </div>
              )}
              <p className="text-xs text-gray-500 dark:text-gray-400">Asistente inteligente: disponible en la Fase 2.</p>
              {errorNueva && (
                <p className="text-xs text-red-600">{errorNueva}</p>
              )}
              <button
                type="submit"
                disabled={creando || !contacto}
                className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-brand-600 px-3 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
              >
                {creando ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Users className="h-4 w-4" />
                )}
                Crear conversación
              </button>
            </form>
          )}

          <div className="min-h-0 flex-1 overflow-y-auto">
            {cargandoConversaciones ? (
              <div className="flex items-center justify-center py-10 text-gray-500 dark:text-gray-400">
                <Loader2 className="h-5 w-5 animate-spin" />
              </div>
            ) : visibles.length === 0 ? (
              <p className="px-4 py-8 text-center text-sm text-gray-500 dark:text-gray-400">
                {filtro.trim() ? 'No hay coincidencias.' : 'No hay conversaciones todavía.'}
              </p>
            ) : (
              <ul className="divide-y divide-gray-100">
                {visibles.map((conversacion) => {
                  const activa = seleccionada?.id === conversacion.id;
                  return (
                    <li key={conversacion.id}>
                      <button
                        type="button"
                        onClick={() => void abrirConversacion(conversacion)}
                        className={`w-full px-4 py-3 text-left transition-colors ${
                          activa ? 'bg-brand-50 dark:bg-brand-900' : 'hover:bg-gray-50 dark:hover:bg-gray-800'
                        }`}
                      >
                        <span className="block truncate text-sm font-semibold text-gray-900 dark:text-gray-100">
                          {tituloConversacion(conversacion)}
                        </span>
                        <span className="mt-0.5 block text-xs text-gray-500 dark:text-gray-400">
                          {conversacion.canal === 'person_to_agent'
                            ? 'Con agente'
                            : 'Persona a persona'}
                          {conversacion.ultimo_mensaje_en
                            ? ` · ${fechaCorta(conversacion.ultimo_mensaje_en)}`
                            : ''}
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
        </section>

        <section className={`${seleccionada ? 'flex' : 'hidden md:flex'} min-h-0 min-w-0 flex-col rounded-xl border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 shadow-sm`}>
          {!seleccionada ? (
            <div className="flex flex-1 flex-col items-center justify-center gap-3 p-8 text-center text-gray-500 dark:text-gray-400">
              <MessageCircle className="h-10 w-10 text-gray-300" />
              <p className="text-sm">
                Elige una conversación o crea una nueva.
              </p>
            </div>
          ) : (
            <>
              <header className="border-b border-gray-200 dark:border-gray-700 px-4 py-3">
                <button type="button" onClick={cerrarConversacion} className="mb-2 inline-flex items-center gap-1 text-sm text-brand-600 md:hidden">
                  <ArrowLeft className="h-4 w-4" /> Conversaciones
                </button>
                <h2 className="truncate text-sm font-bold text-gray-900 dark:text-gray-100">
                  {tituloConversacion(seleccionada)}
                </h2>
                <p className="text-xs text-gray-500 dark:text-gray-400">
                  {seleccionada.canal === 'person_to_agent'
                    ? 'Canal persona-agente · disponible en Fase 2'
                    : 'Canal persona-persona'}
                </p>
              </header>

              <div className="min-h-0 flex-1 space-y-3 overflow-y-auto bg-gray-50 dark:bg-gray-950 p-4">
                {cargandoMensajes ? (
                  <div className="flex justify-center py-6 text-gray-500 dark:text-gray-400">
                    <Loader2 className="h-5 w-5 animate-spin" />
                  </div>
                ) : mensajes.length === 0 ? (
                  <p className="py-8 text-center text-sm text-gray-500 dark:text-gray-400">
                    Todavía no hay mensajes.
                  </p>
                ) : (
                  mensajes.map((mensaje) => (
                    <Burbuja
                      key={mensaje.id}
                      mensaje={mensaje}
                      propio={mensaje.id_remitente === idUsuario}
                    />
                  ))
                )}
                <div ref={finMensajesRef} />
              </div>

              <form
                onSubmit={enviarMensaje}
                className="flex items-center gap-2 border-t border-gray-200 dark:border-gray-700 p-3"
              >
                <input
                  value={texto}
                  onChange={(e) => setBorradores((prev) => ({ ...prev, [seleccionada.id]: e.target.value }))}
                  maxLength={20000}
                  disabled={enviando || seleccionada.canal === 'person_to_agent'}
                  placeholder="Escribe un mensaje…"
                  aria-label="Mensaje"
                  className="dark:bg-gray-800 dark:text-gray-100 min-w-0 flex-1 rounded-lg border border-gray-300 dark:border-gray-600 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={enviando || !texto.trim() || seleccionada.canal === 'person_to_agent'}
                  className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-3 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
                >
                  {enviando ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Send className="h-4 w-4" />
                  )}
                  Enviar
                </button>
              </form>
            </>
          )}
        </section>
      </div>
    </div>
  );
}

function Burbuja({ mensaje, propio }: { mensaje: Mensaje; propio: boolean }) {
  return (
    <div className={`flex ${propio ? 'justify-end' : 'justify-start'}`}>
      <div
        className={`max-w-[85%] rounded-2xl px-4 py-2 text-sm shadow-sm ${
          propio
            ? 'rounded-br-md bg-brand-600 text-white'
            : 'rounded-bl-md border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900 text-gray-900 dark:text-gray-100'
        }`}
      >
        {!propio && (
          <p className="mb-0.5 text-[11px] font-semibold text-gray-500 dark:text-gray-400">
            Usuario {mensaje.id_remitente ?? '—'}
          </p>
        )}
        <p className="whitespace-pre-wrap break-words [overflow-wrap:anywhere]">{mensaje.contenido}</p>
        <p
          className={`mt-1 text-right text-[10px] ${
            propio ? 'text-white/70' : 'text-gray-400'
          }`}
        >
          {fechaCorta(mensaje.creado_en)}
          {propio && ` · ${mensaje.leido_en ? 'Leído' : mensaje.entregado_en ? 'Entregado' : 'Enviado'}`}
        </p>
      </div>
    </div>
  );
}
