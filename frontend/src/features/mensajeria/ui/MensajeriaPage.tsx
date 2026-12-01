import { FormEvent, useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowLeft,
  Check,
  CheckCheck,
  Search,
  Trash2,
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

function nombreInterlocutor(c: Conversacion, idUsuario: number): string {
  if (c.canal === 'person_to_agent') return 'Asistente Caguayo';
  return c.participantes_info?.filter((p) => p.id_usuario !== idUsuario)
    .map((p) => p.nombre).join(', ') || '';
}

function tituloConversacion(c: Conversacion, idUsuario: number): string {
  const interlocutor = nombreInterlocutor(c, idUsuario);
  const titulo = c.titulo?.trim();
  // Versiones anteriores guardaban el nombre del destinatario como título.
  const esNombre = c.participantes_info?.some((p) => p.nombre === titulo);
  return (!esNombre && titulo) || interlocutor || titulo || `Conversación ${c.id.slice(0, 8)}`;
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
    bandejaBloqueada,
    abrirConversacion,
    cerrarConversacion,
    ocultarConversacion,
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
  const [borrando, setBorrando] = useState(false);
  const [errorNueva, setErrorNueva] = useState<string | null>(null);
  const historialRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const historial = historialRef.current;
    if (historial) historial.scrollTop = historial.scrollHeight;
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
    .filter((c) => [tituloConversacion(c, idUsuario), nombreInterlocutor(c, idUsuario), ...(c.participantes_info?.map(p => p.alias) ?? [])].some(v => v.toLocaleLowerCase().includes(filtro.trim().toLocaleLowerCase())))
    .sort((a, b) => Date.parse(b.ultimo_mensaje_en ?? b.creada_en) - Date.parse(a.ultimo_mensaje_en ?? a.creada_en)),
    [conversaciones, filtro, idUsuario]);
  const totalNoLeidos = conversaciones.reduce((total, c) => total + (c.no_leidos ?? 0), 0);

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

  const borrarChat = async () => {
    if (!seleccionada || borrando || enviando) return;
    if (!window.confirm('¿Quitar este chat de tu bandeja? Se conserva el historial y reaparecerá al abrirlo o recibir un mensaje nuevo.')) return;
    const id = seleccionada.id;
    setBorrando(true);
    try {
      if (await ocultarConversacion(id)) {
        setBorradores(prev => {
          const next = { ...prev };
          delete next[id];
          return next;
        });
      }
    } finally {
      setBorrando(false);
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
      await crearConversacion(tituloNueva.trim(), [contacto.id_usuario]);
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
    <div className="flex h-full min-h-0 min-w-0 flex-col gap-3 overflow-hidden">
      <div className="flex shrink-0 flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900 md:text-2xl">
            Mensajería
          </h1>
          <p className="text-sm text-gray-600">
            Conversaciones internas y canal en vivo.
          </p>
        </div>
        <div
          className={`inline-flex items-center gap-2 self-start rounded-full px-3 py-1 text-xs font-semibold ${
            conectado
              ? 'bg-green-100 text-green-800'
              : 'bg-gray-100 text-gray-700'
          }`}
          role="status"
          title={estadoTexto}
        >
          {!seleccionada ? (
            <MessageCircle className="h-3.5 w-3.5" />
          ) : conectado ? (
            <Wifi className="h-3.5 w-3.5" />
          ) : (
            <WifiOff className="h-3.5 w-3.5" />
          )}
          {estadoTexto}
        </div>
      </div>

      {error && (
        <div role="alert" className="flex shrink-0 flex-wrap items-center justify-between gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
          <span className="min-w-0 break-words">{error}</span>
          {bandejaBloqueada && <button type="button" onClick={() => void cargarConversaciones()} className="rounded-md border border-red-300 bg-white px-3 py-1 font-semibold">Reintentar</button>}
        </div>
      )}

      <div className="grid min-h-0 min-w-0 flex-1 grid-cols-1 grid-rows-[minmax(0,1fr)] gap-3 md:grid-cols-[minmax(250px,320px)_minmax(0,1fr)]">
        <section className={`${seleccionada ? 'hidden md:flex' : 'flex'} min-h-0 min-w-0 flex-col overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm`}>
          <div className="flex items-center justify-between border-b border-gray-200 px-4 py-3">
            <h2 className="flex items-center gap-2 text-sm font-bold text-gray-900">
              <MessageCircle className="h-4 w-4" />
              Conversaciones
              {totalNoLeidos > 0 && <span className="rounded-full bg-brand-100 px-2 py-0.5 text-xs text-brand-700" aria-label={`${totalNoLeidos} mensajes sin leer`}>{totalNoLeidos > 99 ? '99+' : totalNoLeidos}</span>}
            </h2>
            <button
              type="button"
              disabled={bandejaBloqueada}
              onClick={() => setMostrarNueva((v) => !v)}
              className="inline-flex items-center gap-1 rounded-lg bg-brand-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
            >
              <Plus className="h-3.5 w-3.5" />
              Nueva
            </button>
          </div>

          <div className="flex gap-2 border-b border-gray-200 px-4 py-2">
            <div className="relative min-w-0 flex-1">
              <Search aria-hidden="true" className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
              <input aria-label="Buscar conversaciones" placeholder="Buscar conversaciones…" value={filtro}
              onChange={(e) => setFiltro(e.target.value)} className="w-full rounded-lg border border-gray-300 bg-white py-2 pl-9 pr-3 text-sm focus:border-brand-500 focus:outline-none" />
            </div>
          </div>

          {mostrarNueva && !bandejaBloqueada && (
            <form
              onSubmit={crear}
              className="max-h-[65%] shrink-0 space-y-2 overflow-y-auto border-b border-gray-200 bg-gray-50 px-4 py-3"
            >
              <input
                value={tituloNueva}
                onChange={(e) => setTituloNueva(e.target.value)}
                placeholder="Título (opcional)"
                aria-label="Título de conversación"
                maxLength={200}
                className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
              />
              <label className="block text-xs font-semibold text-gray-600" htmlFor="contacto-mensajeria">Destinatario</label>
              <input
                id="contacto-mensajeria"
                value={contacto ? contacto.nombre : consulta}
                onChange={(e) => { setContacto(null); setConsulta(e.target.value); setErrorNueva(null); }}
                placeholder="Buscar por nombre o alias"
                maxLength={100}
                disabled={creando}
                className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
              />
              {contacto ? (
                <p className="text-xs text-gray-600">@{contacto.alias} · seleccionado</p>
              ) : (
                <div aria-live="polite" className="max-h-40 overflow-y-auto">
                  {buscando ? <p className="text-xs text-gray-500">Buscando…</p> :
                    errorBusqueda ? <p role="alert" className="text-xs text-red-600">{errorBusqueda}</p> :
                    consulta.trim().length < 2 ? <p className="text-xs text-gray-500">Escribe al menos dos caracteres.</p> :
                    contactos.length === 0 ? <p className="text-xs text-gray-500">Sin resultados.</p> :
                    contactos.map((c) => (
                      <button key={c.id_usuario} type="button" onClick={() => setContacto(c)}
                        className="block w-full rounded-md px-2 py-2 text-left text-sm hover:bg-brand-50">
                        <span className="block font-medium">{c.nombre}</span>
                        <span className="text-xs text-gray-500">@{c.alias}</span>
                      </button>
                    ))}
                </div>
              )}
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
              <div className="flex items-center justify-center py-10 text-gray-500">
                <Loader2 className="h-5 w-5 animate-spin" />
              </div>
            ) : bandejaBloqueada ? (
              <p className="px-4 py-6 text-center text-sm text-gray-600">Mensajería no disponible para esta base de datos.</p>
            ) : visibles.length === 0 ? (
              <p className="px-4 py-8 text-center text-sm text-gray-500">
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
                        aria-current={activa ? 'true' : undefined}
                        onClick={() => void abrirConversacion(conversacion)}
                        className={`flex w-full items-center gap-3 px-4 py-3 text-left transition-colors ${
                          activa ? 'bg-brand-50' : 'hover:bg-gray-50'
                        }`}
                      >
                        <span aria-hidden="true" className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-brand-100 text-sm font-semibold text-brand-700">
                          {tituloConversacion(conversacion, idUsuario).slice(0, 2).toUpperCase()}
                        </span>
                        <span className="min-w-0 flex-1">
                        <span className="block truncate text-sm font-semibold text-gray-900">
                          {tituloConversacion(conversacion, idUsuario)}
                        </span>
                        <span className="mt-0.5 block truncate text-xs text-gray-500">
                          {conversacion.ultimo_texto
                            ? `${conversacion.ultimo_remitente_id === idUsuario ? 'Tú: ' : ''}${conversacion.ultimo_texto}`
                            : nombreInterlocutor(conversacion, idUsuario) || 'Sin mensajes'}
                        </span>
                        </span>
                        <span className="flex shrink-0 flex-col items-end gap-1">
                          <span className="text-[10px] text-gray-500">{fechaCorta(conversacion.ultimo_mensaje_en)}</span>
                          {!!conversacion.no_leidos && (
                            <span aria-label={`${conversacion.no_leidos} sin leer`} className="min-w-5 rounded-full bg-brand-600 px-1.5 py-0.5 text-center text-[10px] font-semibold text-white">
                              {conversacion.no_leidos > 99 ? '99+' : conversacion.no_leidos}
                            </span>
                          )}
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
        </section>

        <section className={`${seleccionada ? 'flex' : 'hidden md:flex'} min-h-0 min-w-0 flex-col overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm`}>
          {!seleccionada ? (
            <div className="flex min-h-0 flex-1 flex-col items-center justify-center gap-3 overflow-y-auto p-4 text-center text-gray-500">
              <div className="rounded-full bg-brand-50 p-5 text-brand-600">
                <MessageCircle className="h-10 w-10" />
              </div>
              <h2 className="text-base font-semibold text-gray-900">Tu espacio de comunicación</h2>
              <p className="max-w-xs text-sm text-gray-500">
                Elige una conversación o crea una nueva para comunicarte con tu equipo.
              </p>
              <button type="button" disabled={bandejaBloqueada} onClick={() => setMostrarNueva(true)}
                className="rounded-lg border border-brand-200 px-4 py-2 text-sm font-semibold text-brand-700 hover:bg-brand-50">
                Iniciar chat
              </button>
            </div>
          ) : (
            <>
              <header className="shrink-0 border-b border-gray-200 px-4 py-3">
                <button type="button" onClick={cerrarConversacion} className="mb-2 inline-flex items-center gap-1 text-sm text-brand-600 md:hidden">
                  <ArrowLeft className="h-4 w-4" /> Conversaciones
                </button>
                <div className="flex items-center justify-between gap-2">
                  <h2 className="min-w-0 truncate text-sm font-bold text-gray-900">
                    {tituloConversacion(seleccionada, idUsuario)}
                  </h2>
                  <button type="button" aria-label="Quitar chat de mi bandeja" title="Quitar chat de mi bandeja"
                    disabled={borrando || enviando} onClick={() => void borrarChat()}
                    className="shrink-0 rounded-lg p-2 text-gray-500 hover:bg-red-50 hover:text-red-700 disabled:opacity-50">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
                <p className="text-xs text-gray-500">
                  {nombreInterlocutor(seleccionada, idUsuario) || 'Conversación interna'}
                </p>
              </header>

              <div ref={historialRef} className="min-h-0 flex-1 space-y-3 overflow-y-auto overscroll-contain bg-gray-50 p-3">
                {cargandoMensajes ? (
                  <div className="flex justify-center py-6 text-gray-500">
                    <Loader2 className="h-5 w-5 animate-spin" />
                  </div>
                ) : mensajes.length === 0 ? (
                  <p className="py-8 text-center text-sm text-gray-500">
                    Todavía no hay mensajes.
                  </p>
                ) : (
                  mensajes.map((mensaje) => (
                    <Burbuja
                      key={mensaje.id}
                      mensaje={mensaje}
                      propio={mensaje.id_remitente === idUsuario}
                      remitente={seleccionada.participantes_info?.find(p => p.id_usuario === mensaje.id_remitente)?.nombre}
                    />
                  ))
                )}
              </div>

              <form
                onSubmit={enviarMensaje}
                className="flex shrink-0 items-center gap-2 border-t border-gray-200 p-3"
              >
                <textarea
                  rows={1}
                  value={texto}
                  onChange={(e) => setBorradores((prev) => ({ ...prev, [seleccionada.id]: e.target.value }))}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
                      e.preventDefault();
                      e.currentTarget.form?.requestSubmit();
                    }
                  }}
                  maxLength={20000}
                  disabled={enviando || seleccionada.canal === 'person_to_agent'}
                  placeholder="Escribe un mensaje…"
                  aria-label="Mensaje"
                  className="min-w-0 max-h-24 flex-1 resize-y rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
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

function Burbuja({ mensaje, propio, remitente }: { mensaje: Mensaje; propio: boolean; remitente?: string }) {
  return (
    <div className={`flex ${propio ? 'justify-end' : 'justify-start'}`}>
      <div
        className={`max-w-[85%] rounded-2xl px-4 py-2 text-sm shadow-sm ${
          propio
            ? 'rounded-br-md bg-brand-600 text-white'
            : 'rounded-bl-md border border-gray-200 bg-white text-gray-900'
        }`}
      >
        {!propio && (
          <p className="mb-0.5 text-[11px] font-semibold text-gray-500">
            {remitente || (mensaje.tipo === 'agente' ? 'Asistente Caguayo' : mensaje.tipo === 'sistema' ? 'Sistema' : 'Usuario')}
          </p>
        )}
        <p className="whitespace-pre-wrap break-words [overflow-wrap:anywhere]">{mensaje.contenido}</p>
        <p
          className={`mt-1 text-right text-[10px] ${
            propio ? 'text-white/70' : 'text-gray-400'
          }`}
        >
          {fechaCorta(mensaje.creado_en)}
          {propio && (
            <span className="ml-1 inline-flex items-center gap-1 align-middle">
              {mensaje.leido_en || mensaje.entregado_en ? <CheckCheck aria-hidden="true" className="h-3.5 w-3.5" /> : <Check aria-hidden="true" className="h-3.5 w-3.5" />}
              {mensaje.leido_en ? 'Leído' : mensaje.entregado_en ? 'Entregado' : 'Enviado'}
            </span>
          )}
        </p>
      </div>
    </div>
  );
}
