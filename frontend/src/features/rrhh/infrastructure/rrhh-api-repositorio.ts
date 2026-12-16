import { monedaService } from '../../../services/api';
import { apiClient } from '@/shared/infrastructure/http/api';
import { rrhhService } from '../../../services/rrhh';
import type { RrhhRepositorio } from '../domain/rrhh';

/** Adaptador temporal sobre los servicios HTTP heredados de RRHH. */
export const rrhhApiRepositorio: RrhhRepositorio = {
  listarTiposAcreditacion: () => apiClient.get('/rrhh/acreditaciones/tipos'),
  listarCursosAcreditacion: () => apiClient.get('/rrhh/capacitacion/cursos', { activo: true }),
  listarAcreditacionesEmpleado: (empleadoId) => apiClient.get(`/rrhh/acreditaciones/empleados/${empleadoId}`),
  crearAcreditacionEmpleado: (empleadoId, data) => apiClient.post(`/rrhh/acreditaciones/empleados/${empleadoId}`, data),
  actualizarAcreditacion: (id, data) => apiClient.put(`/rrhh/acreditaciones/${id}`, data),
  validarAcreditacion: (id) => apiClient.post(`/rrhh/acreditaciones/${id}/validar`, {}),
  rechazarAcreditacion: (id) => apiClient.post(`/rrhh/acreditaciones/${id}/rechazar`, {}),
  listarCompetenciasEmpleado: (empleadoId) => apiClient.get(`/rrhh/competencias/empleados/${empleadoId}`),
  sincronizarCompetenciasPuesto: (empleadoId) => apiClient.post(`/rrhh/competencias/empleados/${empleadoId}/sincronizar-puesto`, {}),
  listarCatalogoCompetencias: () => apiClient.get('/rrhh/competencias/catalogo', { activo: true }),
  listarEscalasCompetencias: () => apiClient.get('/rrhh/competencias/escalas'),
  listarNivelesCompetencia: (escalaId) => apiClient.get(`/rrhh/competencias/escalas/${escalaId}/niveles`),
  listarHistorialCompetenciasEmpleado: (empleadoId) => apiClient.get(`/rrhh/competencias/empleados/${empleadoId}/historial`),
  registrarCompetenciaEmpleado: (empleadoId, data) => apiClient.post(`/rrhh/competencias/empleados/${empleadoId}`, data),
  actualizarValoracionCompetencia: (id, data) => apiClient.put(`/rrhh/competencias/valoraciones/${id}`, data),
  ...rrhhService,
  getMonedas: (skip, limit, onTotal) =>
    monedaService.getMonedas(skip, limit, onTotal),
};
