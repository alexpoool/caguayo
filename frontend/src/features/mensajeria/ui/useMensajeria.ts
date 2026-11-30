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
  for (const mensaje of [...previos, ...nuevos]) {
    const previo = porId.get(mensaje.id);
    porId.set(mensaje.id, {
      ...mensaje,
      entregado_en: previo?.entregado_en ?? mensaje.entregado_en,
      leido_en: previo?.leido_en ?? mensaje.leido_en,
    });
  }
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
  const confirmandoRef = useRef(new Set<string>());
  const seleccionRef = useRef<Conversacion | null>(null);

  function visible() {
    return document.visibilityState === 'visible' && document.hasFocus();
  }

  const confirmar = useCallback(async (mensaje: Mensaje, solicitud: number) => {
    if (mensaje.id_remitente === idUsuario || mensaje.leido_en) return;
    const clave = `${solicitud}:${mensaje.id}`;
    if (confirmandoRef.current.has(clave)) return;
    confirmandoRef.current.add(clave);
    try {
      let actual = mensaje;
      if (!actual.entregado_en) {
        actual = await casosUso.marcarEntregado(actual.id);
        if (solicitud !== solicitudRef.current) return;
        setMensajes((previos) => fusionar(previos, [actual]));
      }
      if (!actual.leido_en && solicitud === solicitudRef.current && visible()) {
        const leido = await casosUso.marcarLeido(actual.id);
        if (solicitud === solicitudRef.current) {
          setMensajes((previos) => fusionar(previos, [leido]));
        }
      }
    } catch (e) {
      if (solicitud === solicitudRef.current) setError(mensajeDeError(e));
    } finally {
      confirmandoRef.current.delete(clave);
    }
  }, [casosUso, idUsuario]);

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
      solicitudRef.current += 1;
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
      seleccionRef.current = conversacion;
      setSeleccionada(conversacion);
      setEstadoCanal('conectando');
      setMensajes([]);
      setCargandoMensajes(true);
      setError(null);

      try {
        const data = await casosUso.listarMensajes(conversacion.id);
        if (solicitud !== solicitudRef.current) return;
        setMensajes((previos) => fusionar(previos, data));

        for (const mensaje of data) {
          void confirmar(mensaje, solicitud);
        }
      } catch (e) {
        if (solicitud === solicitudRef.current) setError(mensajeDeError(e));
      } finally {
        if (solicitud === solicitudRef.current) setCargandoMensajes(false);
      }

      if (solicitud !== solicitudRef.current) return;

      canalRef.current = casosUso.abrirCanal(conversacion.id, {
        onMensaje: (mensaje) => {
          if (solicitud !== solicitudRef.current) return;
          setMensajes((previos) => fusionar(previos, [mensaje]));
          setConversaciones((previas) =>
            previas.map((c) =>
              c.id === mensaje.id_conversacion
                ? { ...c, ultimo_mensaje_en: mensaje.creado_en }
                : c,
            ),
          );
          void confirmar(mensaje, solicitud);
        },
        onEstado: (estado) => {
          if (solicitud !== solicitudRef.current) return;
          setEstadoCanal(estado);
          if (estado === 'conectado') {
            setError(null);
            void casosUso.listarMensajes(conversacion.id).then((data) => {
              if (solicitud !== solicitudRef.current) return;
              setMensajes((previos) => fusionar(previos, data));
              for (const mensaje of data) void confirmar(mensaje, solicitud);
            }).catch((e) => {
              if (solicitud === solicitudRef.current) setError(mensajeDeError(e));
            });
          }
        },
        onError: (detalle) => {
          if (solicitud === solicitudRef.current) setError(detalle);
        },
      });
    },
    [casosUso, confirmar],
  );

  useEffect(() => {
    const alVolver = () => {
      if (!visible() || !seleccionRef.current) return;
      for (const mensaje of mensajes) void confirmar(mensaje, solicitudRef.current);
    };
    document.addEventListener('visibilitychange', alVolver);
    window.addEventListener('focus', alVolver);
    return () => {
      document.removeEventListener('visibilitychange', alVolver);
      window.removeEventListener('focus', alVolver);
    };
  }, [mensajes, confirmar]);

  const enviar = useCallback(
    async (texto: string) => {
      if (!seleccionada || !texto.trim() || enviando) return false;
      const solicitud = solicitudRef.current;
      setEnviando(true);
      try {
        const mensaje = await casosUso.enviarMensaje(seleccionada.id, texto);
        if (solicitud !== solicitudRef.current) return true;
        setMensajes((previos) => fusionar(previos, [mensaje]));
        setConversaciones((previas) =>
          previas.map((c) =>
            c.id === mensaje.id_conversacion
              ? { ...c, ultimo_mensaje_en: mensaje.creado_en }
              : c,
          ),
        );
        setError(null);
        return true;
      } catch (e) {
        if (solicitud === solicitudRef.current) setError(mensajeDeError(e));
        return false;
      } finally {
        setEnviando(false);
      }
    },
    [casosUso, seleccionada, enviando],
  );

  const cerrarConversacion = useCallback(() => {
    solicitudRef.current += 1;
    canalRef.current?.cerrar();
    canalRef.current = null;
    seleccionRef.current = null;
    setSeleccionada(null);
    setMensajes([]);
    setCargandoMensajes(false);
    setEstadoCanal('desconectado');
    setError(null);
  }, []);

  useEffect(() => {
    const refrescar = () => { if (visible()) void cargarConversaciones(); };
    window.addEventListener('focus', refrescar);
    return () => window.removeEventListener('focus', refrescar);
  }, [cargarConversaciones]);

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
    cerrarConversacion,
    enviar,
    crearConversacion,
  };
}
