import {
  certificacionesService,
  clientesService,
  contratosService,
  cuentasService,
  dependenciasService,
  etapasProyectoService,
  facturasServicioService,
  monedaService,
  ofertasService,
  personaEtapaService,
  personaLiquidacionService,
  serviciosProyectoService,
  proyectosServicioService,
  suplementosService,
  tareasEtapaService,
  tiposEntidadService,
  configuracionService,
} from '../../../services/api';
import { administracionService } from '../../../services/administracion';
import type { ProyectosRepositorio } from '../domain/proyectos';

/** Adaptador temporal sobre los servicios HTTP heredados. */
export const proyectosApiRepositorio: ProyectosRepositorio = {
  getServicios: (...args) => serviciosProyectoService.getServicios(...args),
  createServicio: (data) => serviciosProyectoService.createServicio(data),
  updateServicio: (id, data) =>
    serviciosProyectoService.updateServicio(id, data),
  deleteServicio: (id) => serviciosProyectoService.deleteServicio(id),

  getProyectosServicio: (...args) => proyectosServicioService.getProyectosServicio(...args),
  getProyectoServicio: (id) => proyectosServicioService.getProyectoServicio(id),
  createProyectoServicio: (data) => proyectosServicioService.createProyectoServicio(data),
  updateProyectoServicio: (id, data) =>
    proyectosServicioService.updateProyectoServicio(id, data),
  deleteProyectoServicio: (id) => proyectosServicioService.deleteProyectoServicio(id),
  confirmarProyectoServicio: (id) => proyectosServicioService.confirmarProyectoServicio(id),
  asignarContratoProyectoServicio: (id, data) =>
    proyectosServicioService.asignarContratoProyectoServicio(id, data),

  getAllEtapas: (skip, limit) => etapasProyectoService.getAllEtapas(skip, limit),
  getEtapasByProyecto: (proyectoId) =>
    etapasProyectoService.getEtapasByProyecto(proyectoId),
  getEtapasByProyectoPaginado: (...args) => etapasProyectoService.getEtapasByProyectoPaginado(...args),
  getEtapa: (id) => etapasProyectoService.getEtapa(id),
  createEtapa: (data) => etapasProyectoService.createEtapa(data),
  updateEtapa: (id, data) => etapasProyectoService.updateEtapa(id, data),
  concluirTrabajoEtapa: (id, motivo) => etapasProyectoService.concluirTrabajo(id, motivo),
  deleteEtapa: (id) => etapasProyectoService.deleteEtapa(id),

  getTareasByEtapa: (etapaId) =>
    tareasEtapaService.getTareasByEtapa(etapaId),
  createTareaEtapa: (data) => tareasEtapaService.createTareaEtapa(data),
  updateTareaEtapa: (id, data) =>
    tareasEtapaService.updateTareaEtapa(id, data),
  deleteTareaEtapa: (id) => tareasEtapaService.deleteTareaEtapa(id),

  getPersonasByEtapa: (etapaId) =>
    personaEtapaService.getPersonasByEtapa(etapaId),
  getClientesByEtapa: (...args) => personaEtapaService.getClientesByEtapa(...args),
  createPersonaEtapa: (data) => personaEtapaService.createPersonaEtapa(data),
  updatePersonaEtapa: (etapaId, personaId, monedaId, data) => personaEtapaService.updatePersonaEtapa(etapaId, personaId, monedaId, data),
  deletePersonaEtapa: (etapaId, personaId) =>
    personaEtapaService.deletePersonaEtapa(etapaId, personaId),

  getFacturasServicio: (...args) =>
    facturasServicioService.getFacturasServicio(...args),
  getFacturaServicio: (id) => facturasServicioService.getFacturaServicio(id),
  createFacturaServicio: (data) =>
    facturasServicioService.createFacturaServicio(data),
  updateFacturaServicio: (id, data) =>
    facturasServicioService.updateFacturaServicio(id, data),
  deleteFacturaServicio: (id) =>
    facturasServicioService.deleteFacturaServicio(id),
  validarPagoEtapa: (etapaId) =>
    facturasServicioService.validarPagoEtapa(etapaId),
  getItemsByFactura: (facturaId) =>
    facturasServicioService.getItemsByFactura(facturaId),
  aprobarFacturaServicio: (id) =>
    facturasServicioService.aprobarFacturaServicio(id),
  versionesFacturaServicio: (id) =>
    facturasServicioService.versionesFacturaServicio(id),
  compararVersionesFacturaServicio: (id, desde, hasta) =>
    facturasServicioService.compararVersionesFacturaServicio(id, desde, hasta),

  getOfertas: (...args) => ofertasService.getOfertas(...args),
  createOferta: (data) => ofertasService.createOferta(data),
  updateOferta: (id, data) => ofertasService.updateOferta(id, data),
  deleteOferta: (id) => ofertasService.deleteOferta(id),
  getItemsByOferta: (ofertaId) =>
    ofertasService.getItemsByOferta(ofertaId),
  confirmarOferta: (id, tipo) => ofertasService.confirmarOferta(id, tipo),
  aceptarOferta: (id, motivo) => ofertasService.aceptarOferta(id, motivo),
  crearNuevaVersionOferta: (id, data) => ofertasService.crearNuevaVersionOferta(id, data),
  rechazarOferta: (id, motivo) => ofertasService.rechazarOferta(id, motivo),
  obtenerAuditoriaDocumental: (entidadTipo, entidadId) =>
    ofertasService.obtenerAuditoriaDocumental(entidadTipo, entidadId),

  getCertificaciones: (...args) =>
    certificacionesService.getCertificaciones(...args),
  getCertificacion: (id) => certificacionesService.getCertificacion(id),
  getCertificacionesByEtapa: (idEtapa) =>
    certificacionesService.getCertificacionesByEtapa(idEtapa),
  createCertificacion: (data) =>
    certificacionesService.createCertificacion(data),
  updateCertificacion: (id, data) =>
    certificacionesService.updateCertificacion(id, data),
  deleteCertificacion: (id) =>
    certificacionesService.deleteCertificacion(id),

  getLiquidaciones: (...args) =>
    personaLiquidacionService.getLiquidaciones(...args),
  getLiquidacion: (id) => personaLiquidacionService.getLiquidacion(id),
  createLiquidacion: (data) =>
    personaLiquidacionService.createLiquidacion(data),
  updateLiquidacion: (id, data) =>
    personaLiquidacionService.updateLiquidacion(id, data),
  deleteLiquidacion: (id) =>
    personaLiquidacionService.deleteLiquidacion(id),
  confirmarLiquidacion: (id, data) =>
    personaLiquidacionService.confirmarLiquidacion(id, data),
  validarLiquidar: (idEtapa, idPersona, idMoneda) =>
    personaLiquidacionService.validarLiquidar(idEtapa, idPersona, idMoneda),
  getDisponibleLiquidar: (idEtapa, idPersona, idMoneda) =>
    personaLiquidacionService.getDisponibleLiquidar(idEtapa, idPersona, idMoneda),

  getContratos: (...args) => contratosService.getContratos(...args),
  getContrato: (id) => contratosService.getContrato(id),
  createContrato: (data) => contratosService.createContrato(data),
  getSuplementosByContrato: (...args) =>
    suplementosService.getSuplementosByContrato(...args),
  getSuplemento: (id) => suplementosService.getSuplemento(id),
  createSuplemento: (data) => suplementosService.createSuplemento(data),

  getClientes: (...args) => clientesService.getClientes(...args),
  getCliente: (id) => clientesService.getCliente(id),
  getClientesByIds: (ids) => clientesService.getClientesByIds(ids),
  createCliente: (data) => clientesService.createCliente(data),
  getPersonasNaturales: () => clientesService.getPersonasNaturales(),
  getTiposEntidad: () => tiposEntidadService.getTiposEntidad(),

  getMonedas: (...args) => monedaService.getMonedas(...args),
  getCuentasByClienteAll: (clienteId) =>
    cuentasService.getCuentasByClienteAll(clienteId),
  getCuentasByDependencia: (idDependencia) =>
    dependenciasService.getCuentasByDependencia(idDependencia),
  getEstadosContrato: () => configuracionService.getEstadosContrato(),
  getUsuarios: () => administracionService.getUsuarios(),
};
