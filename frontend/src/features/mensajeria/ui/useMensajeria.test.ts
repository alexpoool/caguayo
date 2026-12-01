import { act, renderHook, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { crearCasosUsoMensajeria } from '../application/casos-uso';
import type {
  CallbacksCanal,
  Conversacion,
  EstadoCanal,
  Mensaje,
  MensajeriaRepositorio,
} from '../domain/mensajeria';
import { useMensajeria } from './useMensajeria';

const conversacion: Conversacion = {
  id: 'conv-1',
  titulo: 'Equipo',
  canal: 'person_to_person',
  creada_por: 1,
  creada_en: '2026-11-29T10:00:00Z',
  actualizada_en: '2026-11-29T10:00:00Z',
  ultimo_mensaje_en: null,
  archivada: false,
};

const mensaje: Mensaje = {
  id: 'msg-1',
  id_conversacion: 'conv-1',
  id_remitente: 2,
  tipo: 'usuario',
  contenido: 'hola',
  datos_extra: {},
  creado_en: '2026-11-29T10:01:00Z',
  entregado_en: null,
  leido_en: null,
};

function crearRepositorio(overrides: Partial<MensajeriaRepositorio> = {}) {
  let callbacks: CallbacksCanal | null = null;
  const canal = { enviar: vi.fn(() => true), cerrar: vi.fn() };
  const repositorio: MensajeriaRepositorio = {
    buscarContactos: vi.fn().mockResolvedValue([{ id_usuario: 2, nombre: 'Ana Prueba', alias: 'ana' }]),
    listarConversaciones: vi.fn().mockResolvedValue([conversacion]),
  ocultarConversacion: vi.fn().mockResolvedValue(undefined),
    listarMensajes: vi.fn().mockResolvedValue([mensaje]),
    enviarMensaje: vi.fn().mockResolvedValue({ ...mensaje, id: 'msg-2', id_remitente: 1 }),
    marcarEntregado: vi.fn().mockResolvedValue({ ...mensaje, entregado_en: '2026-11-29T10:01:30Z' }),
    marcarLeido: vi.fn().mockResolvedValue({ ...mensaje, entregado_en: '2026-11-29T10:01:30Z', leido_en: '2026-11-29T10:02:00Z' }),
    crearConversacion: vi.fn().mockResolvedValue(conversacion),
    abrirCanal: vi.fn((_id: string, cb: CallbacksCanal) => {
      callbacks = cb;
      return canal;
    }),
    ...overrides,
  };
  return {
    repositorio,
    canal,
    emitir: (m: Mensaje) => callbacks?.onMensaje(m),
    estado: (e: EstadoCanal) => callbacks?.onEstado(e),
  };
}

describe('useMensajeria', () => {
  beforeEach(() => {
    vi.spyOn(document, 'hasFocus').mockReturnValue(true);
    vi.spyOn(document, 'visibilityState', 'get').mockReturnValue('visible');
  });
  afterEach(() => vi.restoreAllMocks());
  it('carga conversaciones y abre el canal al seleccionar', async () => {
    const { repositorio } = crearRepositorio();
    const casos = crearCasosUsoMensajeria(repositorio);
    const { result } = renderHook(() => useMensajeria(casos, 1));

    await waitFor(() => expect(result.current.conversaciones).toHaveLength(1));

    await act(async () => {
      await result.current.abrirConversacion(conversacion);
    });

    expect(result.current.seleccionada?.id).toBe('conv-1');
    expect(result.current.mensajes.map((m) => m.id)).toEqual([mensaje.id]);
    expect(repositorio.abrirCanal).toHaveBeenCalledWith('conv-1', expect.any(Object));
    await waitFor(() => expect(repositorio.marcarLeido).toHaveBeenCalledWith('msg-1'));
    expect(repositorio.marcarEntregado).toHaveBeenCalledWith('msg-1');
    expect(vi.mocked(repositorio.marcarEntregado).mock.invocationCallOrder[0]).toBeLessThan(
      vi.mocked(repositorio.marcarLeido).mock.invocationCallOrder[0],
    );
  });

  it('fusiona mensajes del socket sin duplicar por id', async () => {
    const { repositorio, emitir, estado } = crearRepositorio();
    const casos = crearCasosUsoMensajeria(repositorio);
    const { result } = renderHook(() => useMensajeria(casos, 1));

    await waitFor(() => expect(result.current.conversaciones).toHaveLength(1));
    await act(async () => {
      await result.current.abrirConversacion(conversacion);
    });

    act(() => {
      estado('conectado');
      emitir(mensaje);
      emitir(mensaje);
    });

    expect(result.current.estadoCanal).toBe('conectado');
    expect(result.current.mensajes).toHaveLength(1);
  });

  it('envía por REST y refleja el mensaje devuelto', async () => {
    const { repositorio } = crearRepositorio();
    const casos = crearCasosUsoMensajeria(repositorio);
    const { result } = renderHook(() => useMensajeria(casos, 1));

    await waitFor(() => expect(result.current.conversaciones).toHaveLength(1));
    await act(async () => {
      await result.current.abrirConversacion(conversacion);
    });

    await act(async () => {
      await result.current.enviar('  hola  ');
    });

    expect(repositorio.enviarMensaje).toHaveBeenCalledWith('conv-1', 'hola');
    expect(result.current.mensajes.map((m) => m.id)).toContain('msg-2');
  });

  it('actualiza la bandeja al volver al foco sin abrir otra conversación', async () => {
    const { repositorio } = crearRepositorio();
    const casos = crearCasosUsoMensajeria(repositorio);
    const { result } = renderHook(() => useMensajeria(casos, 1));
    await waitFor(() => expect(result.current.conversaciones).toHaveLength(1));
    vi.mocked(repositorio.listarConversaciones).mockResolvedValue([{ ...conversacion, no_leidos: 3 }]);
    act(() => window.dispatchEvent(new Event('focus')));
    await waitFor(() => expect(result.current.conversaciones[0].no_leidos).toBe(3));
    expect(repositorio.abrirCanal).not.toHaveBeenCalled();
  });

  it('pausa los refrescos automáticos si faltan tablas y permite reintentar', async () => {
    const error = Object.assign(new Error('Faltan migraciones'), { status: 503 });
    const listar = vi.fn().mockRejectedValue(error);
    const { repositorio } = crearRepositorio({ listarConversaciones: listar });
    const casos = crearCasosUsoMensajeria(repositorio);
    const { result } = renderHook(() => useMensajeria(casos, 1));
    await waitFor(() => expect(result.current.bandejaBloqueada).toBe(true));
    const llamadas = listar.mock.calls.length;
    act(() => window.dispatchEvent(new Event('focus')));
    expect(listar).toHaveBeenCalledTimes(llamadas);
    listar.mockResolvedValue([conversacion]);
    await act(async () => { await result.current.cargarConversaciones(); });
    expect(result.current.bandejaBloqueada).toBe(false);
    expect(result.current.error).toBeNull();
    expect(result.current.conversaciones).toHaveLength(1);
  });

  it('expone el error cuando falla la carga', async () => {
    const { repositorio } = crearRepositorio({
      listarConversaciones: vi.fn().mockRejectedValue(new Error('sin red')),
    });
    const casos = crearCasosUsoMensajeria(repositorio);
    const { result } = renderHook(() => useMensajeria(casos, 1));

    await waitFor(() => expect(result.current.error).toBe('sin red'));
    expect(result.current.cargandoConversaciones).toBe(false);
  });
});
