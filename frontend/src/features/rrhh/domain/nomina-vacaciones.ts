import type { CasosUsoRrhh } from '../application/casos-uso';
import type {
  RrhhNominaVacacionesListado,
  RrhhNominaVacacionesDetalle,
  RrhhNominaVacacionesCreate,
  RrhhNominaVacacionesCandidato,
  RrhhNominaVacacionesConceptosUpdate,
  RrhhNominaVacacionesPagoItem,
  RrhhNominaVacacionesCondicionExtraRead,
} from '@/types/rrhh';

export interface RrhhNominaVacacionesApi {
  listarNominasVacaciones: (params?: { estado?: string; buscar?: string }) => Promise<RrhhNominaVacacionesListado[]>;
  obtenerNominaVacaciones: (id: number) => Promise<RrhhNominaVacacionesDetalle>;
  crearNominaVacaciones: (data: RrhhNominaVacacionesCreate) => Promise<RrhhNominaVacacionesDetalle>;
  actualizarNominaVacaciones: (id: number, data: Partial<RrhhNominaVacacionesCreate>) => Promise<RrhhNominaVacacionesDetalle>;
  eliminarNominaVacaciones: (id: number) => Promise<{ accion: string }>;
  candidatosNominaVacaciones: (id: number) => Promise<RrhhNominaVacacionesCandidato[]>;
  guardarEmpleadosNominaVacaciones: (id: number, empleadoIds: number[]) => Promise<RrhhNominaVacacionesDetalle>;
  actualizarConceptosNominaVacaciones: (id: number, empleadoId: number, data: RrhhNominaVacacionesConceptosUpdate) => Promise<RrhhNominaVacacionesDetalle>;
  obtenerCondicionesExtraNominaVacaciones: (id: number, empleadoId: number) => Promise<RrhhNominaVacacionesCondicionExtraRead[]>;
  confirmarNominaVacaciones: (id: number) => Promise<RrhhNominaVacacionesDetalle>;
  guardarPagosNominaVacaciones: (id: number, pagos: RrhhNominaVacacionesPagoItem[]) => Promise<RrhhNominaVacacionesDetalle>;
}

export type CasosUsoNominaVacaciones = CasosUsoRrhh & RrhhNominaVacacionesApi;
