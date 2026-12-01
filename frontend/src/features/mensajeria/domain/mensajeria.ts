/** Entidades y puertos de mensajería. Sin React ni HTTP. */

export interface Conversacion {
  id: string;
  titulo: string | null;
  canal: 'person_to_person' | 'person_to_agent' | string;
  creada_por: number | null;
  creada_en: string;
  actualizada_en: string;
  ultimo_mensaje_en: string | null;
  archivada: boolean;
  participantes_info?: ContactoMensajeria[];
  no_leidos?: number;
  ultimo_texto?: string | null;
  ultimo_remitente_id?: number | null;
}

export interface Mensaje {
  id: string;
  id_conversacion: string;
  id_remitente: number | null;
  tipo: string;
  contenido: string;
  datos_extra: Record<string, unknown>;
  creado_en: string;
  entregado_en: string | null;
  leido_en: string | null;
}

export type EstadoCanal = 'desconectado' | 'conectando' | 'conectado';

export interface CallbacksCanal {
  onMensaje: (mensaje: Mensaje) => void;
  onEstado: (estado: EstadoCanal) => void;
  onError?: (detalle: string) => void;
}

export interface CanalEnVivo {
  enviar: (contenido: string) => boolean;
  cerrar: () => void;
}

export interface ContactoMensajeria {
  id_usuario: number;
  nombre: string;
  alias: string;
}

export interface MensajeriaRepositorio {
  buscarContactos(consulta: string): Promise<ContactoMensajeria[]>;
  listarConversaciones(): Promise<Conversacion[]>;
  ocultarConversacion(idConversacion: string): Promise<void>;
  listarMensajes(idConversacion: string): Promise<Mensaje[]>;
  enviarMensaje(idConversacion: string, contenido: string): Promise<Mensaje>;
  marcarEntregado(idMensaje: string): Promise<Mensaje>;
  marcarLeido(idMensaje: string): Promise<Mensaje>;
  crearConversacion(titulo: string, participantes: number[]): Promise<Conversacion>;
  abrirCanal(idConversacion: string, callbacks: CallbacksCanal): CanalEnVivo;
}
