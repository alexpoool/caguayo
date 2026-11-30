import { useQuery } from '@tanstack/react-query';
import type { CasosUsoProyectos } from '../../application/casos-uso';

async function monedaDeProyecto(
  casosUso: CasosUsoProyectos,
  proyectoId: number,
): Promise<number | null> {
  const proyecto = await casosUso.getProyectoServicio(proyectoId);
  if (!proyecto?.id_contrato) return null;
  const contrato = await casosUso.getContrato(proyecto.id_contrato);
  return contrato?.id_moneda ?? null;
}

/**
 * Resuelve la moneda del contrato asignado a una proyecto de servicio.
 *
 * Cadena: proyecto -> id_contrato -> Contrato.id_moneda
 */
export function useMonedaContrato(
  casosUso: CasosUsoProyectos,
  proyectoId?: number | null,
) {
  return useQuery<number | null>({
    queryKey: ['moneda-contrato', proyectoId],
    enabled: !!proyectoId,
    queryFn: () => monedaDeProyecto(casosUso, proyectoId!),
  });
}

/** Mismo resultado partiendo de una etapa: etapa -> proyecto -> contrato. */
export function useMonedaContratoDeEtapa(
  casosUso: CasosUsoProyectos,
  etapaId?: number | null,
) {
  return useQuery<number | null>({
    queryKey: ['moneda-contrato-etapa', etapaId],
    enabled: !!etapaId,
    queryFn: async () => {
      const etapa = await casosUso.getEtapa(etapaId!);
      if (!etapa?.id_proyectos_servicio) return null;
      return monedaDeProyecto(casosUso, etapa.id_proyectos_servicio);
    },
  });
}
