import { FormEvent, useEffect, useMemo, useRef, useState } from 'react';
import {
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
import type { Conversacion, Mensaje } from '../domain/mensajeria';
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
    enviar,
    crearConversacion,
  } = useMensajeria(casosUso, idUsuario);

  const [texto, setTexto] = useState('');
  const [mostrarNueva, setMostrarNueva] = useState(false);
  const [tituloNueva, setTituloNueva] = useState('');
  const [participantesNueva, setParticipantesNueva] = useState('');
  const [creando, setCreando] = useState(false);
  const [errorNueva, setErrorNueva] = useState<string | null>(null);
  const finMensajesRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    finMensajesRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [mensajes.length, seleccionada?.id]);

  const conectado = estadoCanal === 'conectado';
  const estadoTexto = useMemo(() => {
    if (estadoCanal === 'conectado') return 'En vivo';
    if (estadoCanal === 'conectando') return 'Conectando…';
    return 'Sin conexión en vivo';
  }, [estadoCanal]);

  const enviarMensaje = async (event: FormEvent) => {
    event.preventDefault();
    const limpio = texto.trim();
    if (!limpio || !seleccionada) return;
    setTexto('');
    await enviar(limpio);
  };

  const crear = async (event: FormEvent) => {
    event.preventDefault();
    const ids = participantesNueva
      .split(',')
      .map((valor) => Number(valor.trim()))
      .filter((valor) => Number.isInteger(valor) && valor > 0);
    if (ids.length === 0) {
      setErrorNueva('Escribe al menos un ID de usuario.');
      return;
    }

    setCreando(true);
    setErrorNueva(null);
    try {
      await crearConversacion(tituloNueva, ids);
      setTituloNueva('');
      setParticipantesNueva('');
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

      <div className="grid min-h-[65vh] grid-cols-1 gap-4 md:grid-cols-[320px_minmax(0,1fr)]">
        <section className="flex min-h-0 flex-col rounded-xl border border-gray-200 bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-gray-200 px-4 py-3">
            <h2 className="flex items-center gap-2 text-sm font-bold text-gray-900">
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

          {mostrarNueva && (
            <form
              onSubmit={crear}
              className="space-y-2 border-b border-gray-200 bg-gray-50 px-4 py-3"
            >
              <input
                value={tituloNueva}
                onChange={(e) => setTituloNueva(e.target.value)}
                placeholder="Título (opcional)"
                className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
              />
              <input
                value={participantesNueva}
                onChange={(e) => setParticipantesNueva(e.target.value)}
                placeholder="IDs de usuarios, separados por coma"
                className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
              />
              {errorNueva && (
                <p className="text-xs text-red-600">{errorNueva}</p>
              )}
              <button
                type="submit"
                disabled={creando}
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
            ) : conversaciones.length === 0 ? (
              <p className="px-4 py-8 text-center text-sm text-gray-500">
                No hay conversaciones todavía.
              </p>
            ) : (
              <ul className="divide-y divide-gray-100">
                {conversaciones.map((conversacion) => {
                  const activa = seleccionada?.id === conversacion.id;
                  return (
                    <li key={conversacion.id}>
                      <button
                        type="button"
                        onClick={() => void abrirConversacion(conversacion)}
                        className={`w-full px-4 py-3 text-left transition-colors ${
                          activa ? 'bg-brand-50' : 'hover:bg-gray-50'
                        }`}
                      >
                        <span className="block truncate text-sm font-semibold text-gray-900">
                          {tituloConversacion(conversacion)}
                        </span>
                        <span className="mt-0.5 block text-xs text-gray-500">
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

        <section className="flex min-h-0 flex-col rounded-xl border border-gray-200 bg-white shadow-sm">
          {!seleccionada ? (
            <div className="flex flex-1 flex-col items-center justify-center gap-3 p-8 text-center text-gray-500">
              <MessageCircle className="h-10 w-10 text-gray-300" />
              <p className="text-sm">
                Elige una conversación o crea una nueva.
              </p>
            </div>
          ) : (
            <>
              <header className="border-b border-gray-200 px-4 py-3">
                <h2 className="truncate text-sm font-bold text-gray-900">
                  {tituloConversacion(seleccionada)}
                </h2>
                <p className="text-xs text-gray-500">
                  {seleccionada.canal === 'person_to_agent'
                    ? 'Canal persona-agente'
                    : 'Canal persona-persona'}
                </p>
              </header>

              <div className="min-h-0 flex-1 space-y-3 overflow-y-auto bg-gray-50 p-4">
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
                    />
                  ))
                )}
                <div ref={finMensajesRef} />
              </div>

              <form
                onSubmit={enviarMensaje}
                className="flex items-center gap-2 border-t border-gray-200 p-3"
              >
                <input
                  value={texto}
                  onChange={(e) => setTexto(e.target.value)}
                  placeholder="Escribe un mensaje…"
                  aria-label="Mensaje"
                  className="min-w-0 flex-1 rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={enviando || !texto.trim()}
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
            : 'rounded-bl-md border border-gray-200 bg-white text-gray-900'
        }`}
      >
        {!propio && (
          <p className="mb-0.5 text-[11px] font-semibold text-gray-500">
            Usuario {mensaje.id_remitente ?? '—'}
          </p>
        )}
        <p className="whitespace-pre-wrap break-words">{mensaje.contenido}</p>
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
