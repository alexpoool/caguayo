import { apiClient } from '@/shared/infrastructure/http/api';

export type DevolucionPagoPayload = {
  tipo: 'PARCIAL' | 'ANULACION';
  fecha: string;
  monto: number;
  razon: string;
  reversiones: { id_distribucion: number; monto_revertido: number }[];
};

export type EntregaDevolucionPayload = {
  fecha: string;
  monto: number;
  tipo_pago: string;
  referencia?: string;
};

export const pagoDetalleService = {
  obtener: <T>(idPago: number) => apiClient.get<T>(`/pagos/${idPago}`),
  crearDevolucion: (idPago: number, payload: DevolucionPagoPayload) =>
    apiClient.post(`/pagos/${idPago}/devoluciones`, payload),
  registrarEntrega: (idDevolucion: number, payload: EntregaDevolucionPayload) =>
    apiClient.post(`/pagos/devoluciones/${idDevolucion}/entregas`, payload),
};
