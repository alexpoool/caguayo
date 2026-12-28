import { apiClient } from "@/shared/infrastructure/http/api";
import type {
  RrhhNominaVacacionesListado,
  RrhhNominaVacacionesDetalle,
  RrhhNominaVacacionesCreate,
  RrhhNominaVacacionesCandidato,
  RrhhNominaVacacionesConceptosUpdate,
  RrhhNominaVacacionesPagoItem,
  RrhhNominaVacacionesCondicionExtraRead,
} from "@/types/rrhh";

export const rrhhNominaVacacionesService = {
  listarNominasVacaciones: (params?: { estado?: string; buscar?: string }): Promise<RrhhNominaVacacionesListado[]> =>
    apiClient.get("/rrhh/nomina-vacaciones", params),
  obtenerNominaVacaciones: (id: number): Promise<RrhhNominaVacacionesDetalle> =>
    apiClient.get(`/rrhh/nomina-vacaciones/${id}`),
  crearNominaVacaciones: (data: RrhhNominaVacacionesCreate): Promise<RrhhNominaVacacionesDetalle> =>
    apiClient.post("/rrhh/nomina-vacaciones", data),
  actualizarNominaVacaciones: (id: number, data: Partial<RrhhNominaVacacionesCreate>): Promise<RrhhNominaVacacionesDetalle> =>
    apiClient.put(`/rrhh/nomina-vacaciones/${id}`, data),
  eliminarNominaVacaciones: (id: number): Promise<{ accion: string }> =>
    apiClient.delete(`/rrhh/nomina-vacaciones/${id}`),
  candidatosNominaVacaciones: (id: number): Promise<RrhhNominaVacacionesCandidato[]> =>
    apiClient.get(`/rrhh/nomina-vacaciones/${id}/candidatos`),
  guardarEmpleadosNominaVacaciones: (id: number, empleadoIds: number[]): Promise<RrhhNominaVacacionesDetalle> =>
    apiClient.put(`/rrhh/nomina-vacaciones/${id}/empleados`, { empleado_ids: empleadoIds }),
  actualizarConceptosNominaVacaciones: (id: number, empleadoId: number, data: RrhhNominaVacacionesConceptosUpdate): Promise<RrhhNominaVacacionesDetalle> =>
    apiClient.put(`/rrhh/nomina-vacaciones/${id}/empleados/${empleadoId}/conceptos`, data),
  obtenerCondicionesExtraNominaVacaciones: (id: number, empleadoId: number): Promise<RrhhNominaVacacionesCondicionExtraRead[]> =>
    apiClient.get(`/rrhh/nomina-vacaciones/${id}/empleados/${empleadoId}/condiciones-extra`),
  confirmarNominaVacaciones: (id: number): Promise<RrhhNominaVacacionesDetalle> =>
    apiClient.post(`/rrhh/nomina-vacaciones/${id}/confirmar`, {}),
  guardarPagosNominaVacaciones: (id: number, pagos: RrhhNominaVacacionesPagoItem[]): Promise<RrhhNominaVacacionesDetalle> =>
    apiClient.put(`/rrhh/nomina-vacaciones/${id}/pagos`, { pagos }),
};
