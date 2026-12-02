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
  const [errorBandeja, setErrorBandeja] = useState<string | null>(null);
  const [bandejaBloqueada, setBandejaBloqueada] = useState(false);
  const bloqueoRef = useRef(false);
  const canalRef = useRef<CanalEnVivo | null>(null);
  const solicitudRef = useRef(0);
  const listaSolicitud = useRef(0);
  const refrescoRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const enviarRef = useRef(false);
  const confirmandoRef = useRef(new Set<string>());
  const seleccionRef = useRef<Conversacion | null>(null);

  function visible() {
    return document.visibilityState === 'visible' && document.hasFocus();
  }

  const cargarConversaciones = useCallback(async (silencioso = false) => {
    if (silencioso && bloqueoRef.current) return;
    const solicitud = ++listaSolicitud.current;
    if (!silencioso) setCargandoConversaciones(true);
    try {
      const data = await casosUso.listarConversaciones();
      if (solicitud !== listaSolicitud.current) return;
      setConversaciones(data.filter(c => c.canal === 'person_to_person'));
      bloqueoRef.current = false;
      setBandejaBloqueada(false);
      setErrorBandeja(null);
      if (!silencioso) setError(null);
    } catch (e) {
      if (solicitud !== listaSolicitud.current) return;
      const noDisponible = e instanceof Error && 'status' in e && e.status === 503;
      if (noDisponible) {
        bloqueoRef.current = true;
        setBandejaBloqueada(true);
      }
      setErrorBandeja(mensajeDeError(e));
    } finally {
      if (solicitud === listaSolicitud.current) setCargandoConversaciones(false);
    }
  }, [casosUso]);

  const refrescarResumenes = useCallback(() => {
    if (refrescoRef.current) return;
    refrescoRef.current = setTimeout(() => {
      refrescoRef.current = null;
      void cargarConversaciones(true);
    }, 250);
  }, [cargarConversaciones]);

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
          refrescarResumenes();
        }
      }
    } catch (e) {
      if (solicitud === solicitudRef.current) setError(mensajeDeError(e));
    } finally {
      confirmandoRef.current.delete(clave);
    }
  }, [casosUso, idUsuario, refrescarResumenes]);



  useEffect(() => {
    void cargarConversaciones();
  }, [cargarConversaciones]);

  useEffect(
    () => () => {
      solicitudRef.current += 1;
      listaSolicitud.current += 1;
      if (refrescoRef.current) clearTimeout(refrescoRef.current);
      refrescoRef.current = null;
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
          refrescarResumenes();
        },
        onEstado: (estado) => {
          if (solicitud !== solicitudRef.current) return;
          setEstadoCanal(estado);
          if (estado === 'conectado') {
            setError(null);
            refrescarResumenes();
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
    [casosUso, confirmar, refrescarResumenes],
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
      if (!seleccionada || !texto.trim() || enviarRef.current) return false;
      enviarRef.current = true;
      const solicitud = solicitudRef.current;
      setEnviando(true);
      try {
        const mensaje = await casosUso.enviarMensaje(seleccionada.id, texto);
        refrescarResumenes();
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
        enviarRef.current = false;
        setEnviando(false);
      }
    },
    [casosUso, seleccionada, refrescarResumenes],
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
    // El socket está limitado a la conversación activa. Actualizar la bandeja
    // con una sola petición periódica, sin abrir un socket por conversación.
    const refrescar = () => {
      if (document.visibilityState === 'visible') void cargarConversaciones(true);
    };
    const timer = setInterval(refrescar, 10_000);
    window.addEventListener('focus', refrescar);
    document.addEventListener('visibilitychange', refrescar);
    return () => {
      clearInterval(timer);
      window.removeEventListener('focus', refrescar);
      document.removeEventListener('visibilitychange', refrescar);
    };
  }, [cargarConversaciones]);

  const ocultarConversacion = useCallback(async (id: string) => {
    try {
      await casosUso.ocultarConversacion(id);
      // Invalidar una respuesta de bandeja que comenzó antes del borrado.
      listaSolicitud.current += 1;
      setConversaciones(prev => prev.filter(c => c.id !== id));
      if (seleccionRef.current?.id === id) cerrarConversacion();
      await cargarConversaciones(true);
      return true;
    } catch (e) {
      setError(mensajeDeError(e));
      return false;
    }
  }, [casosUso, cerrarConversacion, cargarConversaciones]);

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
    seleccionada: conversaciones.find((c) => c.id === seleccionada?.id) ?? seleccionada,
    mensajes,
    estadoCanal,
    cargandoConversaciones,
    cargandoMensajes,
    enviando,
    error: errorBandeja ?? error,
    bandejaBloqueada,
    cargarConversaciones,
    abrirConversacion,
    cerrarConversacion,
    ocultarConversacion,
    enviar,
    crearConversacion,
  };
}
