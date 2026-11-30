import { useCallback, useEffect, useRef, useState } from 'react';
import type { CasosUsoMensajeria } from '../application/casos-uso';
import type {
  CanalEnVivo,
  Conversacion,
  EstadoCanal,
  Mensaje,
} from '../domain/mensajeria';

function ordenar(msgs: Mensaje[]): Mensaje[] {
  return [...msgs].sort(
    (a, b) => new Date(a.creado_en).getTime() - new Date(b.creado_en).getTime(),
  );
}

function fusionar(previos: Mensaje[], nuevos: Mensaje[]): Mensaje[] {
  const porId = new Map<string, Mensaje>();
  for (const mensaje of [...previos, ...nuevos]) porId.set(mensaje.id, mensaje);
  return ordenar([...porId.values()]);
}

function mensajeDeError(error: unknown): string {
  return error instanceof Error ? error.message : 'Ocurrió un error inesperado.';
}

export function useMensajeria(
  casosUso: CasosUsoMensajeria,
  idUsuario: number,
) {
  const [conversaciones, setConversaciones] = useState<Conversacion[]>([]);
  const [seleccionada, setSeleccionada] = useState<Conversacion | null>(null);
  const [mensajes, setMensajes] = useState<Mensaje[]>([]);
  const [estadoCanal, setEstadoCanal] = useState<EstadoCanal>('desconectado');
  const [cargandoConversaciones, setCargandoConversaciones] = useState(true);
  const [cargandoMensajes, setCargandoMensajes] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const canalRef = useRef<CanalEnVivo | null>(null);
  const solicitudRef = useRef(0);

  const cargarConversaciones = useCallback(async () => {
    setCargandoConversaciones(true);
    try {
      const data = await casosUso.listarConversaciones();
      setConversaciones(data);
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setCargandoConversaciones(false);
    }
  }, [casosUso]);

  useEffect(() => {
    void cargarConversaciones();
  }, [cargarConversaciones]);

  useEffect(
    () => () => {
      canalRef.current?.cerrar();
      canalRef.current = null;
    },
    [],
  );

  const abrirConversacion = useCallback(
    async (conversacion: Conversacion) => {
      const solicitud = solicitudRef.current + 1;
      solicitudRef.current = solicitud;

      canalRef.current?.cerrar();
      canalRef.current = null;
      setSeleccionada(conversacion);
      setMensajes([]);
      setCargandoMensajes(true);
      setError(null);

      try {
        const data = await casosUso.listarMensajes(conversacion.id);
        if (solicitud !== solicitudRef.current) return;
        setMensajes(ordenar(data));

        const ultimoAjeno = [...data]
          .reverse()
          .find((m) => m.id_remitente !== idUsuario && !m.leido_en);
        if (ultimoAjeno) {
          void casosUso.marcarLeido(ultimoAjeno.id).catch(() => undefined);
        }
      } catch (e) {
        if (solicitud === solicitudRef.current) setError(mensajeDeError(e));
      } finally {
        if (solicitud === solicitudRef.current) setCargandoMensajes(false);
      }

      if (solicitud !== solicitudRef.current) return;

      canalRef.current = casosUso.abrirCanal(conversacion.id, {
        onMensaje: (mensaje) => {
          setMensajes((previos) => fusionar(previos, [mensaje]));
          setConversaciones((previas) =>
            previas.map((c) =>
              c.id === mensaje.id_conversacion
                ? { ...c, ultimo_mensaje_en: mensaje.creado_en }
                : c,
            ),
          );
          if (mensaje.id_remitente !== idUsuario) {
            void casosUso.marcarLeido(mensaje.id).catch(() => undefined);
          }
        },
        onEstado: (estado) => {
          setEstadoCanal(estado);
          if (estado === 'conectado') setError(null);
        },
        onError: (detalle) => setError(detalle),
      });
    },
    [casosUso, idUsuario],
  );

  const enviar = useCallback(
    async (texto: string) => {
      if (!seleccionada || !texto.trim()) return;
      setEnviando(true);
      try {
        const mensaje = await casosUso.enviarMensaje(seleccionada.id, texto);
        setMensajes((previos) => fusionar(previos, [mensaje]));
        setConversaciones((previas) =>
          previas.map((c) =>
            c.id === mensaje.id_conversacion
              ? { ...c, ultimo_mensaje_en: mensaje.creado_en }
              : c,
          ),
        );
        setError(null);
      } catch (e) {
        setError(mensajeDeError(e));
      } finally {
        setEnviando(false);
      }
    },
    [casosUso, seleccionada],
  );

  const crearConversacion = useCallback(
    async (titulo: string, participantes: number[]) => {
      const conversacion = await casosUso.crearConversacion(
        titulo,
        participantes,
      );
      await cargarConversaciones();
      await abrirConversacion(conversacion);
      return conversacion;
    },
    [abrirConversacion, cargarConversaciones, casosUso],
  );

  return {
    conversaciones,
    seleccionada,
    mensajes,
    estadoCanal,
    cargandoConversaciones,
    cargandoMensajes,
    enviando,
    error,
    cargarConversaciones,
    abrirConversacion,
    enviar,
    crearConversacion,
  };
}
