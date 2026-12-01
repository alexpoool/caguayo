import { API_BASE_URL } from '@/config/api';
import { apiClient, authHelpers } from '@/shared/infrastructure/http/api';
import type {
  CallbacksCanal,
  CanalEnVivo,
  Conversacion,
  ContactoMensajeria,
  Mensaje,
  MensajeriaRepositorio,
} from '../domain/mensajeria';

function construirUrlWebSocket(idConversacion: string): string | null {
  const token = authHelpers.getToken();
  if (!token || typeof window === 'undefined') return null;

  const url = new URL(API_BASE_URL, window.location.origin);
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
  url.pathname = `${url.pathname.replace(/\/+$/, '')}/mensajeria/ws/conversations/${encodeURIComponent(idConversacion)}`;
  url.search = '';
  return url.toString();
}

export function abrirCanal(idConversacion: string, callbacks: CallbacksCanal): CanalEnVivo {
  const url = construirUrlWebSocket(idConversacion);
  if (!url) {
    callbacks.onEstado('desconectado');
    callbacks.onError?.('No hay una sesión activa para abrir el canal.');
    return { enviar: () => false, cerrar: () => undefined };
  }

  let socket: WebSocket | null = null;
  let reintento: ReturnType<typeof setTimeout> | null = null;
  let cerrado = false;
  let intentos = 0;
  const urlCanal = url;
  let autorizado = false;

  function programarReconexion() {
    if (cerrado) return;
    const espera = Math.min(30_000, 1_000 * 2 ** intentos);
    intentos += 1;
    reintento = setTimeout(conectar, espera);
  }

  function conectar() {
    if (cerrado) return;
    callbacks.onEstado('conectando');
    autorizado = false;

    try {
      socket = new WebSocket(urlCanal);
    } catch {
      callbacks.onEstado('desconectado');
      callbacks.onError?.('No se pudo abrir el canal en vivo.');
      programarReconexion();
      return;
    }

    socket.onopen = () => {
      const token = authHelpers.getToken();
      if (!token) {
        socket?.close(4401, 'sin sesión');
        return;
      }
      socket?.send(JSON.stringify({ type: 'auth', token }));
    };

    socket.onmessage = (event) => {
      try {
        const data = JSON.parse(String(event.data)) as {
          type?: string;
          message?: Mensaje;
          detail?: string;
        };
        if (data.type === 'connected') {
          intentos = 0;
          autorizado = true;
          callbacks.onEstado('conectado');
        } else if (['message', 'message.created', 'message.delivered', 'message.read'].includes(data.type ?? '') && data.message) {
          callbacks.onMensaje(data.message);
        } else if (data.type === 'error' && data.detail) {
          callbacks.onError?.(data.detail);
        }
      } catch {
        callbacks.onError?.('El servidor envió un mensaje inválido.');
      }
    };

    socket.onerror = () => {
      // `onclose` programa el reintento; aquí solo se informa.
      callbacks.onError?.('Se perdió la conexión en vivo.');
    };

    socket.onclose = (event) => {
      autorizado = false;
      callbacks.onEstado('desconectado');
      if (cerrado) return;
      // 4401/4403/4404 son errores de auth/permisos: reintentar no ayuda.
      if ([4401, 4403, 4404].includes(event.code)) {
        callbacks.onError?.('La sesión o el permiso ya no son válidos.');
        return;
      }
      programarReconexion();
    };
  }

  conectar();

  return {
    enviar: (contenido: string) => {
      if (!autorizado || socket?.readyState !== WebSocket.OPEN) return false;
      socket.send(JSON.stringify({ contenido }));
      return true;
    },
    cerrar: () => {
      cerrado = true;
      if (reintento) clearTimeout(reintento);
      reintento = null;
      socket?.close(1000, 'cliente cerrado');
      socket = null;
    },
  };
}

export const mensajeriaApiRepositorio: MensajeriaRepositorio = {
  buscarContactos: (consulta) => apiClient.get<ContactoMensajeria[]>(
    `/mensajeria/contacts?q=${encodeURIComponent(consulta)}`,
  ),

  listarConversaciones: () =>
    apiClient.get<Conversacion[]>('/mensajeria/conversations?canal=person_to_person&limit=200'),

  ocultarConversacion: (id) => apiClient.delete<void>(`/mensajeria/conversations/${encodeURIComponent(id)}`),

  listarMensajes: (idConversacion) =>
    apiClient.get<Mensaje[]>(
      `/mensajeria/conversations/${encodeURIComponent(idConversacion)}/messages?limit=200`,
    ),

  enviarMensaje: (idConversacion, contenido) =>
    apiClient.post<Mensaje>(
      `/mensajeria/conversations/${encodeURIComponent(idConversacion)}/messages`,
      { contenido },
    ),

  marcarEntregado: (idMensaje) =>
    apiClient.patch<Mensaje>(
      `/mensajeria/messages/${encodeURIComponent(idMensaje)}/delivered`,
      {},
    ),

  marcarLeido: (idMensaje) =>
    apiClient.patch<Mensaje>(
      `/mensajeria/messages/${encodeURIComponent(idMensaje)}/read`,
      {},
    ),

  crearConversacion: (titulo, participantes) =>
    apiClient.post<Conversacion>('/mensajeria/conversations', {
      titulo: titulo || null,
      participantes,
    }),

  abrirCanal,
};
