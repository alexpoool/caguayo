import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { crearCasosUsoMensajeria } from '../application/casos-uso';
import type {
  Conversacion,
  Mensaje,
  MensajeriaRepositorio,
} from '../domain/mensajeria';
import { MensajeriaPage } from './MensajeriaPage';

vi.mock('@/shared/ui/auth', () => ({
  useAuth: () => ({ user: { id_usuario: 1 } }),
}));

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
  contenido: 'hola desde el otro lado',
  datos_extra: {},
  creado_en: '2026-11-29T10:01:00Z',
  entregado_en: null,
  leido_en: null,
};

const repositorio: MensajeriaRepositorio = {
  buscarContactos: vi.fn().mockResolvedValue([{ id_usuario: 2, nombre: 'Ana Prueba', alias: 'ana' }]),
  listarConversaciones: vi.fn().mockResolvedValue([conversacion]),
  ocultarConversacion: vi.fn().mockResolvedValue(undefined),
  listarMensajes: vi.fn().mockResolvedValue([mensaje]),
  enviarMensaje: vi.fn().mockResolvedValue(mensaje),
  marcarEntregado: vi.fn().mockResolvedValue({ ...mensaje, entregado_en: '2026-11-29T10:01:30Z' }),
  marcarLeido: vi.fn().mockResolvedValue(mensaje),
  crearConversacion: vi.fn().mockResolvedValue(conversacion),
  abrirCanal: vi.fn(() => ({ enviar: () => true, cerrar: vi.fn() })),
};

beforeAll(() => {
  window.HTMLElement.prototype.scrollIntoView = vi.fn();
});

describe('MensajeriaPage', () => {
  it('muestra el nombre del interlocutor, vista previa y mensajes sin leer', async () => {
    vi.mocked(repositorio.listarConversaciones).mockResolvedValueOnce([{
      ...conversacion, titulo: null, no_leidos: 2, ultimo_texto: 'Vista previa',
      participantes_info: [{ id_usuario: 2, nombre: 'Ana Prueba', alias: 'ana' }],
    }]);
    render(<MensajeriaPage casosUso={crearCasosUsoMensajeria(repositorio)} />);
    fireEvent.click(await screen.findByRole('button', { name: /Ana Prueba/ }));
    expect(screen.getByLabelText('2 sin leer')).toBeInTheDocument();
    expect(screen.getByText('Vista previa')).toBeInTheDocument();
    expect(await screen.findByText('hola desde el otro lado')).toBeInTheDocument();
    expect(screen.getAllByText('Ana Prueba').length).toBeGreaterThanOrEqual(2);
  });

  it('no tiene botón de refresco y permite quitar el chat propio', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(true);
    try {
      render(<MensajeriaPage casosUso={crearCasosUsoMensajeria(repositorio)} />);
      fireEvent.click(await screen.findByText('Equipo'));
      expect(screen.queryByRole('button', { name: 'Actualizar conversaciones' })).not.toBeInTheDocument();
      fireEvent.click(screen.getByRole('button', { name: 'Quitar chat de mi bandeja' }));
      await waitFor(() => expect(repositorio.ocultarConversacion).toHaveBeenCalledWith('conv-1'));
    } finally {
      confirm.mockRestore();
    }
  });

  it('abre el formulario desde el estado vacío', async () => {
    render(<MensajeriaPage casosUso={crearCasosUsoMensajeria(repositorio)} />);
    fireEvent.click(screen.getByRole('button', { name: 'Iniciar chat' }));
    expect(screen.getByPlaceholderText('Buscar por nombre o alias')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /crear conversación/i })).toBeDisabled();
    await screen.findByText('Equipo');
  });

  it('crea una conversación seleccionando un contacto por nombre', async () => {
    render(<MensajeriaPage casosUso={crearCasosUsoMensajeria(repositorio)} />);
    fireEvent.click(await screen.findByRole('button', { name: /nueva/i }));
    fireEvent.change(screen.getByPlaceholderText('Buscar por nombre o alias'), { target: { value: 'Ana' } });
    fireEvent.click(await screen.findByRole('button', { name: /Ana Prueba/ }));
    fireEvent.click(screen.getByRole('button', { name: /crear conversación/i }));
    await waitFor(() => expect(repositorio.crearConversacion).toHaveBeenCalledWith('', [2]));
  });

  it('conserva el borrador si falla el envío', async () => {
    vi.mocked(repositorio.enviarMensaje).mockRejectedValueOnce(new Error('sin red'));
    render(<MensajeriaPage casosUso={crearCasosUsoMensajeria(repositorio)} />);
    fireEvent.click(await screen.findByText('Equipo'));
    const campo = await screen.findByPlaceholderText('Escribe un mensaje…');
    fireEvent.change(campo, { target: { value: 'Borrador importante' } });
    fireEvent.click(screen.getByRole('button', { name: /enviar/i }));
    expect(await screen.findByText('sin red')).toBeInTheDocument();
    expect(campo).toHaveValue('Borrador importante');
  });

  it('muestra la conversación y sus mensajes al seleccionarla', async () => {
    render(<MensajeriaPage casosUso={crearCasosUsoMensajeria(repositorio)} />);

    const item = await screen.findByText('Equipo');
    fireEvent.click(item);

    expect(await screen.findByText('hola desde el otro lado')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('Escribe un mensaje…')).toBeInTheDocument();
  });

  it('deshabilita el envío mientras el campo está vacío', async () => {
    render(<MensajeriaPage casosUso={crearCasosUsoMensajeria(repositorio)} />);

    fireEvent.click(await screen.findByText('Equipo'));
    await screen.findByText('hola desde el otro lado');

    expect(screen.getByRole('button', { name: /enviar/i })).toBeDisabled();
  });
});
