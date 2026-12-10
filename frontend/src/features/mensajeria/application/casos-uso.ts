import type { MensajeriaRepositorio } from '../domain/mensajeria';

/** Casos de uso de mensajería. Orquestan el puerto, no conocen HTTP/React. */
export function crearCasosUsoMensajeria(repositorio: MensajeriaRepositorio) {
  return {
    buscarContactos: (consulta: string) => repositorio.buscarContactos(consulta.trim()),

    listarConversaciones: () => repositorio.listarConversaciones(),
    ocultarConversacion: (id: string) => repositorio.ocultarConversacion(id),

    listarMensajes: (idConversacion: string) =>
      repositorio.listarMensajes(idConversacion),

    enviarMensaje: (idConversacion: string, contenido: string) =>
      repositorio.enviarMensaje(idConversacion, contenido.trim()),

    marcarEntregado: (idMensaje: string) => repositorio.marcarEntregado(idMensaje),

    marcarLeido: (idMensaje: string) => repositorio.marcarLeido(idMensaje),

    crearConversacion: (titulo: string, participantes: number[]) =>
      repositorio.crearConversacion(titulo.trim(), participantes),

    abrirCanal: repositorio.abrirCanal,
  };
}

export type CasosUsoMensajeria = ReturnType<typeof crearCasosUsoMensajeria>;
