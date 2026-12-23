import { useEffect, useMemo, useRef, useState } from 'react';
import type { CasosUsoRrhh } from '../application/casos-uso';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate, useParams } from 'react-router-dom';

import {
  COLOR_ESTADO_NOMINA,
  ETIQUETA_ESTADO_NOMINA,
  type RrhhNominaCandidato,
  type RrhhNominaEmpleadoRead,
} from '../domain/rrhh';
import {
  AlertCircle,
  ArrowLeft,
  Building2,
  Check,
  CheckCircle2,
  CircleDollarSign,
  Loader2,
  MoreVertical,
  MinusCircle,
  Pencil,
  Percent,
  Save,
  Users,
  Wallet,
} from 'lucide-react';
import toast from 'react-hot-toast';
import {
  PageHeader,
  Button,
  Card,
  CardContent,
  CardHeader,
  ConfirmModal,
  ModalOverlay,
} from '@/shared/ui/components';
import { NominaFormModal } from './NominaPage';
import { getCachedNumberFormat } from '@/utils/formato';

const fmtMoneda = (v: number | string | null | undefined) =>
  v === null || v === undefined || v === ''
    ? '—'
    : getCachedNumberFormat('es-CU', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      }).format(Number(v));

const fmtNumero = (v: number | string | null | undefined) =>
  v === null || v === undefined || v === ''
    ? '—'
    : getCachedNumberFormat('es-CU', { maximumFractionDigits: 4 }).format(
        Number(v)
      );

const fmtDiasVacaciones = (v: number | string | null | undefined) =>
  v === null || v === undefined || v === ''
    ? '—'
    : getCachedNumberFormat('es-CU', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      }).format(Number(v));

/** `2026-10-01` → `01/10/2026`. Devuelve el original si no es una fecha ISO. */
const fmtFecha = (v: string | null | undefined) => {
  if (!v) return '—';
  const [anio, mes, dia] = v.split('-');
  if (!anio || !mes || !dia) return v;
  return `${dia}/${mes}/${anio}`;
};

/** A cobrar = salario base + horas extras del periodo. */
const aCobrar = (fila: {
  salario_base: number | string;
  horas_extras: number | string;
}) => Number(fila.salario_base) + Number(fila.horas_extras);

interface GrupoFilas<T> {
  clave: string;
  nombre: string;
  filas: T[];
}

function agruparPorDepartamento<
  T extends {
    departamento_id: number | null;
    departamento_nombre: string | null;
  },
>(filas: T[]): GrupoFilas<T>[] {
  const mapa = new Map<string, GrupoFilas<T>>();
  for (const fila of filas) {
    const clave =
      fila.departamento_id === null ? 'sin' : String(fila.departamento_id);
    const grupo = mapa.get(clave) ?? {
      clave,
      nombre: fila.departamento_nombre ?? 'Sin departamento',
      filas: [],
    };
    grupo.filas.push(fila);
    mapa.set(clave, grupo);
  }
  return [...mapa.values()].sort((a, b) =>
    a.nombre.localeCompare(b.nombre, 'es')
  );
}

const COLUMNAS =
  'md:grid-cols-[1.25rem_minmax(0,1.7fr)_minmax(0,1.1fr)_repeat(10,minmax(0,1fr))]';
const COLUMNAS_DETALLE = 'md:grid-cols-[1.25rem_minmax(0,1.7fr)_minmax(0,1.1fr)_repeat(9,minmax(0,1fr))]';

export function NominaDetallePage({ casosUso }: { casosUso: CasosUsoRrhh }) {
  const { id } = useParams<{ id: string }>();
  const nominaId = Number(id);
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [editarOpen, setEditarOpen] = useState(false);
  const [conceptosEmpleado, setConceptosEmpleado] = useState<RrhhNominaCandidato | null>(null);
  const [confirmarOpen, setConfirmarOpen] = useState(false);
  const [seleccion, setSeleccion] = useState<Set<number>>(new Set());
  const inicializado = useRef<number | null>(null);

  const {
    data: detalle,
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ['rrhh', 'nomina', 'detalle', nominaId],
    queryFn: () => casosUso.obtenerNomina(nominaId),
    enabled: !Number.isNaN(nominaId),
  });

  const esPreNomina = detalle?.estado === 'pre_nomina';

  const {
    data: candidatos = [],
    isLoading: cargandoCandidatos,
    isError: errorCandidatos,
    refetch: refetchCandidatos,
  } = useQuery({
    queryKey: ['rrhh', 'nomina', 'candidatos', nominaId],
    queryFn: () => casosUso.candidatosNomina(nominaId),
    enabled: esPreNomina,
  });

  // Selección local inicial: los empleados que ya están en el lote.
  useEffect(() => {
    if (!detalle) return;
    if (inicializado.current === detalle.id) return;
    inicializado.current = detalle.id;
    setSeleccion(new Set(detalle.empleados.map((e) => e.empleado_id)));
  }, [detalle]);

  // Los candidatos confirman la selección guardada en el servidor.
  const inicializadoCandidatos = useRef<number | null>(null);
  useEffect(() => {
    if (!detalle || candidatos.length === 0) return;
    if (inicializadoCandidatos.current === detalle.id) return;
    inicializadoCandidatos.current = detalle.id;
    const ids = new Set(detalle.empleados.map((e) => e.empleado_id));
    for (const candidato of candidatos) {
      if (candidato.seleccionado) ids.add(candidato.empleado_id);
    }
    setSeleccion(ids);
  }, [detalle, candidatos]);

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ['rrhh', 'nomina'] });
  };

  const actuales = useMemo(
    () =>
      new Set((detalle?.empleados ?? []).map((empleado) => empleado.empleado_id)),
    [detalle]
  );

  const hayCambios = useMemo(() => {
    if (seleccion.size !== actuales.size) return true;
    for (const empleadoId of seleccion) {
      if (!actuales.has(empleadoId)) return true;
    }
    return false;
  }, [seleccion, actuales]);

  const guardarMutation = useMutation({
    mutationFn: () =>
      casosUso.guardarEmpleadosNomina(
        nominaId,
        [...seleccion].sort((a, b) => a - b)
      ),
    onSuccess: () => {
      toast.success('Selección guardada');
      invalidate();
    },
    onError: (err: unknown) => {
      toast.error(
        err instanceof Error ? err.message : 'No se pudo guardar la selección'
      );
    },
  });

  const conceptosMutation = useMutation({
    mutationFn: async (v: { empleadoId: number; bonificaciones: number; deducciones: number; condiciones_extra: { condicion_extra_id: number; cantidad_horas: number }[] }) => {
      // La selección visual puede incluir empleados que aún no están en
      // nomina_empleados. Persistirla antes de guardar sus conceptos.
      await casosUso.guardarEmpleadosNomina(
        nominaId,
        [...seleccion].sort((a, b) => a - b)
      );
      return casosUso.actualizarConceptosNomina(nominaId, v.empleadoId, {
        bonificaciones: v.bonificaciones,
        deducciones: v.deducciones,
        condiciones_extra: v.condiciones_extra,
      });
    },
    onSuccess: async () => {
      toast.success('Conceptos actualizados');
      setConceptosEmpleado(null);
      await queryClient.invalidateQueries({ queryKey: ['rrhh', 'nomina'] });
      await refetchCandidatos();
    },
    onError: (err: unknown) => toast.error(err instanceof Error ? err.message : 'No se pudieron actualizar los conceptos'),
  });

  const diasMutation = useMutation({
    mutationFn: async ({ empleadoId, dias }: { empleadoId: number; dias: number }) => {
      // La fila aún puede no existir si el empleado acaba de seleccionarse.
      await casosUso.guardarEmpleadosNomina(
        nominaId,
        [...seleccion].sort((a, b) => a - b)
      );
      return casosUso.actualizarConceptosNomina(nominaId, empleadoId, {
        dias_trabajados: dias,
      });
    },
    onSuccess: async () => {
      toast.success('Días trabajados actualizados');
      await queryClient.invalidateQueries({ queryKey: ['rrhh', 'nomina'] });
      await refetchCandidatos();
    },
    onError: (err: unknown) =>
      toast.error(err instanceof Error ? err.message : 'No se pudieron guardar los días trabajados'),
  });

  const confirmarMutation = useMutation({
    mutationFn: async () => {
      if (hayCambios) {
        await casosUso.guardarEmpleadosNomina(
          nominaId,
          [...seleccion].sort((a, b) => a - b)
        );
      }
      return await casosUso.confirmarNomina(nominaId);
    },
    onSuccess: () => {
      toast.success('Nómina confirmada');
      invalidate();
      setConfirmarOpen(false);
    },
    onError: (err: unknown) => {
      toast.error(
        err instanceof Error ? err.message : 'No se pudo confirmar la nómina'
      );
    },
  });

  const gruposCandidatos = useMemo(
    () => agruparPorDepartamento(candidatos),
    [candidatos]
  );

  const gruposDetalle = useMemo(
    () => agruparPorDepartamento(detalle?.empleados ?? []),
    [detalle]
  );

  const totalesSeleccion = useMemo(() => {
    const totales = {
      devengado: 0,
      impuesto: 0,
      deducciones: 0,
      neto: 0,
    };
    for (const candidato of candidatos) {
      if (!seleccion.has(candidato.empleado_id)) continue;
      totales.devengado += Number(candidato.devengado);
      totales.impuesto += Number(candidato.impuesto);
      totales.deducciones += Number(candidato.deducciones);
      totales.neto += Number(candidato.neto_a_cobrar);
    }
    return totales;
  }, [candidatos, seleccion]);

  const alternar = (empleadoId: number) => {
    setSeleccion((prev) => {
      const siguiente = new Set(prev);
      if (siguiente.has(empleadoId)) siguiente.delete(empleadoId);
      else siguiente.add(empleadoId);
      return siguiente;
    });
  };

  const marcarGrupo = (empleados: RrhhNominaCandidato[], marcar: boolean) => {
    setSeleccion((prev) => {
      const siguiente = new Set(prev);
      for (const empleado of empleados) {
        if (marcar) siguiente.add(empleado.empleado_id);
        else siguiente.delete(empleado.empleado_id);
      }
      return siguiente;
    });
  };

  if (isLoading) {
    return (
      <div className="space-y-4">
        <div className="h-8 w-64 animate-pulse rounded-md bg-gray-100" />
        <div className="h-72 animate-pulse rounded-xl bg-gray-100" />
      </div>
    );
  }

  if (isError || !detalle) {
    return (
      <div className="flex flex-col items-center gap-3 py-16 text-center">
        <AlertCircle className="h-10 w-10 text-red-400" />
        <p className="text-sm text-gray-600">
          {error instanceof Error
            ? error.message
            : 'No se pudo cargar la nómina'}
        </p>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={() => refetch()}>
            Reintentar
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => navigate('/rrhh/nomina')}
          >
            <ArrowLeft className="h-4 w-4" />
            Volver
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <PageHeader
        back={<Button variant="ghost" size="sm" onClick={() => navigate('/rrhh/nomina')} className="gap-2"><ArrowLeft className="h-4 w-4" />Volver a nóminas</Button>}
        title={<span className="inline-flex flex-wrap items-center gap-2"><Wallet className="h-5 w-5 text-brand-600" />{detalle.descripcion}<span className={`inline-block rounded-full px-2 py-0.5 text-xs font-semibold ${COLOR_ESTADO_NOMINA[detalle.estado]}`}>{ETIQUETA_ESTADO_NOMINA[detalle.estado]}</span></span>}
        subtitle={<span className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <span>Periodo {detalle.periodo_nombre || '—'}</span>
              <span className="text-gray-300">·</span>
              <span>{fmtFecha(detalle.inicio_periodo)} – {fmtFecha(detalle.fin_periodo)}</span>
              <span className="text-gray-300">·</span>
              <span>{detalle.moneda_nombre ?? 'Moneda'}{detalle.moneda_simbolo ? ` (${detalle.moneda_simbolo})` : ''} · Tasa {fmtNumero(detalle.tasa)}</span>
              <span className="text-gray-300">·</span>
              <span>Impuesto {fmtNumero(detalle.porcentaje_impuesto)}%</span>
              {detalle.metodo_pago_nombre && <><span className="text-gray-300">·</span><span>Método {detalle.metodo_pago_nombre}</span></>}
            </span>}
        actions={esPreNomina ? <>
          <Button variant="outline" size="sm" onClick={() => setEditarOpen(true)}><Pencil className="h-4 w-4" />Editar datos</Button>
          <Button variant="outline" size="sm" onClick={() => guardarMutation.mutate()} disabled={!hayCambios || guardarMutation.isPending || confirmarMutation.isPending} title={hayCambios ? 'Guardar la selección de empleados' : 'No hay cambios en la selección'}>{guardarMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}Guardar selección</Button>
          <Button size="sm" onClick={() => setConfirmarOpen(true)} disabled={seleccion.size === 0 || guardarMutation.isPending || confirmarMutation.isPending} title={seleccion.size === 0 ? 'Añade al menos un empleado para confirmar' : 'Confirmar la nómina y bloquear su edición'}>{confirmarMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />}Confirmar nómina</Button>
        </> : <Button size="sm" variant="outline" onClick={() => navigate(`/rrhh/nomina/${detalle.id}/pagos`)}><Wallet className="h-4 w-4" />Pagos</Button>}
      />


      {!esPreNomina && (
        <div className="flex items-center gap-2 rounded-lg border border-brand-100 bg-brand-50 px-4 py-3 text-sm font-medium text-brand-600">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          Nómina confirmada: solo lectura. No se pueden añadir ni quitar
          empleados.
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 lg:grid-cols-5">
        <Resumen
          titulo="Empleados"
          valor={String(detalle.cantidad_empleados)}
          icono={Users}
        />
        <Resumen
          titulo="Total devengado"
          valor={fmtMoneda(detalle.total_devengado)}
          icono={CircleDollarSign}
        />
        <Resumen
          titulo="Total impuesto"
          valor={fmtMoneda(detalle.total_impuesto)}
          icono={Percent}
        />
        <Resumen
          titulo="Total deducciones"
          valor={fmtMoneda(detalle.total_deducciones)}
          icono={MinusCircle}
        />
        <Resumen
          titulo="Neto total"
          valor={fmtMoneda(detalle.total_neto)}
          icono={Wallet}
          destacado
        />
      </div>

      <Card>
        <CardHeader className="pb-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-gray-700">
              {esPreNomina ? 'Empleados del lote' : 'Detalle por empleado'}
            </h2>
            <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-[11px] font-semibold text-brand-600 ring-1 ring-brand-100">
              {esPreNomina
                ? `${seleccion.size} seleccionado${seleccion.size === 1 ? '' : 's'}`
                : `${detalle.empleados.length} empleado${detalle.empleados.length === 1 ? '' : 's'}`}
            </span>
          </div>
          <p className="text-xs text-gray-500">
            {esPreNomina
              ? 'Marca a los empleados activos que entrarán en la nómina. Al confirmar el lote, la selección queda bloqueada.'
              : 'Importes calculados al confirmar la nómina. Solo lectura.'}
          </p>
        </CardHeader>
        <CardContent>
          {esPreNomina ? (
            errorCandidatos ? (
              <div className="flex flex-col items-center gap-2 py-8 text-center">
                <AlertCircle className="h-8 w-8 text-red-400" />
                <p className="text-sm text-gray-600">
                  No se pudieron cargar los empleados.
                </p>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => refetchCandidatos()}
                >
                  Reintentar
                </Button>
              </div>
            ) : cargandoCandidatos ? (
              <LoadingRows />
            ) : candidatos.length === 0 ? (
              <div className="flex flex-col items-center gap-2 py-10 text-center">
                <Users className="h-8 w-8 text-gray-300" />
                <p className="text-sm text-gray-500">
                  No hay empleados activos para incluir en la nómina.
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                {gruposCandidatos.map((grupo) => {
                  const ids = grupo.filas.map((fila) => fila.empleado_id);
                  const todas = ids.every((empleadoId) =>
                    seleccion.has(empleadoId)
                  );
                  const algunas = ids.some((empleadoId) =>
                    seleccion.has(empleadoId)
                  );
                  return (
                    <div
                      key={grupo.clave}
                      className="overflow-hidden rounded-lg border border-gray-200"
                    >
                      <label
                        className={`flex cursor-pointer items-center gap-3 px-4 py-3 transition-colors ${
                          todas
                            ? 'bg-brand-50'
                            : 'bg-gray-50 hover:bg-gray-100'
                        }`}
                      >
                        <input
                          type="checkbox"
                          checked={todas}
                          onChange={(e) =>
                            marcarGrupo(grupo.filas, e.target.checked)
                          }
                          className="sr-only"
                        />
                        <CheckVisual todas={todas} algunas={algunas} />
                        <Building2 className="h-4 w-4 text-gray-400" />
                        <span className="flex-1 font-semibold text-gray-800">
                          {grupo.nombre}
                        </span>
                        <span className="text-xs text-gray-500">
                          ({grupo.filas.length})
                        </span>
                      </label>

                      <Columnas conOpciones />
                      {grupo.filas.map((fila) => (
                        <FilaCandidato
                          key={fila.empleado_id}
                          fila={fila}
                          marcada={seleccion.has(fila.empleado_id)}
                          onToggle={() => alternar(fila.empleado_id)}
                          onEdit={() => setConceptosEmpleado(fila)}
                          onSaveDias={(dias) => diasMutation.mutate({ empleadoId: fila.empleado_id, dias })}
                          puedeEditar={seleccion.has(fila.empleado_id)}
                        />
                      ))}
                    </div>
                  );
                })}

                <div className="rounded-lg border border-brand-100 bg-brand-50/60 px-4 py-3">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
                    <span className="font-semibold text-brand-600">
                      Totales de la selección ({seleccion.size})
                    </span>
                    <div className="flex flex-wrap gap-x-6 gap-y-1 text-gray-700">
                      <span>
                        Devengado:{' '}
                        <strong className="tabular-nums">
                          {fmtMoneda(totalesSeleccion.devengado)}
                        </strong>
                      </span>
                      <span>
                        Impuesto:{' '}
                        <strong className="tabular-nums">
                          {fmtMoneda(totalesSeleccion.impuesto)}
                        </strong>
                      </span>
                      <span>
                        Deducciones:{' '}
                        <strong className="tabular-nums">
                          {fmtMoneda(totalesSeleccion.deducciones)}
                        </strong>
                      </span>
                      <span>
                        Neto:{' '}
                        <strong className="tabular-nums text-brand-600">
                          {fmtMoneda(totalesSeleccion.neto)}
                        </strong>
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            )
          ) : gruposDetalle.length === 0 ? (
            <div className="flex flex-col items-center gap-2 py-10 text-center">
              <Users className="h-8 w-8 text-gray-300" />
              <p className="text-sm text-gray-500">
                Esta nómina no tiene empleados.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {gruposDetalle.map((grupo) => (
                <div
                  key={grupo.clave}
                  className="overflow-hidden rounded-lg border border-gray-200"
                >
                  <div className="flex items-center gap-3 bg-gray-50 px-4 py-3">
                    <Building2 className="h-4 w-4 text-gray-400" />
                    <span className="flex-1 font-semibold text-gray-800">
                      {grupo.nombre}
                    </span>
                    <span className="text-xs text-gray-500">
                      ({grupo.filas.length})
                    </span>
                  </div>
                  <Columnas />
                  {grupo.filas.map((fila) => (
                    <FilaDetalle
                      key={fila.id_nomina_empleado}
                      fila={fila}
                    />
                  ))}
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {conceptosEmpleado && <EditarConceptosModal casosUso={casosUso} nominaId={nominaId} fila={conceptosEmpleado} isPending={conceptosMutation.isPending} onClose={() => setConceptosEmpleado(null)} onSave={(v) => conceptosMutation.mutate({ empleadoId: conceptosEmpleado.empleado_id, ...v })} />}

      <NominaFormModal
        casosUso={casosUso}
        isOpen={editarOpen}
        onClose={() => setEditarOpen(false)}
        nomina={detalle}
      />

      <ConfirmModal
        isOpen={confirmarOpen}
        title="Confirmar nómina"
        message={`¿Confirmar la nómina «${detalle.descripcion}»? Quedará bloqueada como solo lectura y no podrás añadir ni quitar empleados.`}
        confirmText="Confirmar nómina"
        type="warning"
        onConfirm={() => confirmarMutation.mutate()}
        onClose={() => setConfirmarOpen(false)}
      />
    </div>
  );
}

// ── Subcomponentes ─────────────────────────────────────────────────────────

function Resumen({
  titulo,
  valor,
  icono: Icono,
  destacado,
}: {
  titulo: string;
  valor: string;
  icono: React.ComponentType<{ className?: string }>;
  destacado?: boolean;
}) {
  return (
    <div
      className={`rounded-lg p-3 ${
        destacado ? 'bg-brand-50 ring-1 ring-brand-100' : 'bg-gray-50'
      }`}
    >
      <div className="flex items-center gap-2">
        <Icono
          className={`h-4 w-4 ${destacado ? 'text-brand-600' : 'text-gray-400'}`}
        />
        <span
          className={`text-lg font-bold tabular-nums ${
            destacado ? 'text-brand-600' : 'text-gray-700'
          }`}
        >
          {valor}
        </span>
      </div>
      <div className="text-xs text-gray-500">{titulo}</div>
    </div>
  );
}

function CheckVisual({
  todas,
  algunas,
}: {
  todas: boolean;
  algunas: boolean;
}) {
  return (
    <div
      className={`flex h-5 w-5 items-center justify-center rounded border ${
        todas
          ? 'border-brand-500 bg-brand-500'
          : algunas
            ? 'border-brand-500 bg-brand-100'
            : 'border-gray-300'
      }`}
    >
      {todas && <Check className="h-3 w-3 text-white" />}
      {algunas && !todas && (
        <div className="h-2 w-2 rounded-full bg-brand-500" />
      )}
    </div>
  );
}

function Columnas({ conOpciones = false }: { conOpciones?: boolean }) {
  return (
    <div
      className={`hidden gap-3 border-b bg-white px-4 py-2 text-[11px] font-semibold uppercase tracking-wide text-gray-500 md:grid md:items-center ${conOpciones ? COLUMNAS : COLUMNAS_DETALLE}`}
    >
      <span />
      <span>Nombre</span>
      <span>Puesto</span>
      <span className="text-right">Días trab.</span>
      <span className="text-right">A cobrar</span>
      <span className="text-right">Bon</span>
      <span className="text-right">P.A.T.</span>
      <span className="text-right">Deven</span>
      <span className="text-right">Impu</span>
      <span className="text-right">Deduc</span>
      <span className="text-right">Neto a cobrar</span>
      <span className="text-right">VAC</span>
      {conOpciones && <span className="text-right">Opciones</span>}
    </div>
  );
}

function CeldaImporte({
  etiqueta,
  valor,
  tono = 'text-gray-700',
  formateado,
}: {
  etiqueta: string;
  valor: number | string;
  tono?: string;
  formateado?: string;
}) {
  return (
    <div className={`text-right text-sm tabular-nums ${tono}`}>
      <span className="block text-[11px] font-medium uppercase tracking-wide text-gray-400 md:hidden">
        {etiqueta}
      </span>
      {formateado ?? fmtMoneda(valor)}
    </div>
  );
}

function FilaCandidato({
  fila,
  marcada,
  onToggle,
  onEdit,
  onSaveDias,
  puedeEditar,
}: {
  fila: RrhhNominaCandidato;
  marcada: boolean;
  onToggle: () => void;
  onEdit: () => void;
  onSaveDias: (dias: number) => void;
  puedeEditar: boolean;
}) {
  return (
    <div
      className={`grid grid-cols-1 gap-2 border-b border-gray-100 px-4 py-3 transition-colors last:border-b-0 hover:bg-gray-50/70 md:items-center md:gap-3 ${COLUMNAS} ${
        marcada ? 'bg-brand-50/40' : ''
      }`}
    >
      <button
        type="button"
        aria-label={marcada ? "Quitar empleado de la nómina" : "Incluir empleado en la nómina"}
        aria-pressed={marcada}
        onClick={onToggle}
        className={`flex h-5 w-5 items-center justify-center rounded border ${
          marcada
            ? 'border-brand-500 bg-brand-500'
            : 'border-gray-300 bg-white'
        }`}
      >
        {marcada && <Check className="h-3 w-3 text-white" />}
      </button>
      <div className="min-w-0">
        <p className="truncate font-medium text-gray-900">
          {fila.empleado_nombre ?? '—'}
        </p>
        <p className="truncate font-mono text-xs text-gray-500">
          {fila.empleado_codigo ?? '—'}
        </p>
      </div>
      <div className="truncate text-sm text-gray-600">
        {fila.puesto_nombre ?? '—'}
      </div>
      <div className="text-right text-sm tabular-nums">
        <span className="block text-[11px] font-medium uppercase tracking-wide text-gray-400 md:hidden">Días trab.</span>
        <input
          type="number"
          min="0"
          step="1"
          defaultValue={fila.dias_trabajados}
          disabled={!puedeEditar}
          aria-label="Días trabajados"
          onBlur={(event) => {
            const value = Number(event.currentTarget.value);
            if (Number.isInteger(value) && value >= 0 && value !== fila.dias_trabajados) {
              onSaveDias(value);
            } else {
              event.currentTarget.value = String(fila.dias_trabajados);
            }
          }}
          className="w-16 rounded border border-gray-300 px-1.5 py-1 text-right disabled:bg-gray-50 disabled:text-gray-400"
        />
      </div>
      <CeldaImporte etiqueta="A cobrar" valor={aCobrar(fila)} />
      <CeldaImporte
        etiqueta="Bon"
        valor={fila.bonificaciones}
        tono="text-green-600"
      />
      <CeldaImporte etiqueta="P.A.T." valor={fila.pat} tono="text-green-600" />
      <CeldaImporte etiqueta="Deven" valor={fila.devengado} />
      <CeldaImporte etiqueta="Impu" valor={fila.impuesto} />
      <CeldaImporte
        etiqueta="Deduc"
        valor={fila.deducciones}
        tono="text-red-600"
      />
      <CeldaImporte
        etiqueta="Neto a cobrar"
        valor={fila.neto_a_cobrar}
        tono="font-semibold text-gray-900"
      />
      <CeldaImporte etiqueta="VAC" valor={fila.vacaciones} formateado={fmtDiasVacaciones(fila.vacaciones)} tono="font-medium text-brand-700" />
      <button
        type="button"
        title={puedeEditar ? "Editar conceptos" : "Incluye al empleado en la nómina para editar sus conceptos"}
        aria-label={puedeEditar ? `Editar conceptos de ${fila.empleado_nombre ?? "empleado"}` : "Opciones no disponibles: empleado no incluido"}
        disabled={!puedeEditar}
        onClick={onEdit}
        className="inline-flex min-h-8 min-w-8 items-center justify-center justify-self-end rounded-md p-1.5 text-gray-600 hover:bg-gray-100 disabled:cursor-not-allowed disabled:opacity-40"
      >
        <MoreVertical className="h-5 w-5" />
      </button>
    </div>
  );
}

function FilaDetalle({ fila }: { fila: RrhhNominaEmpleadoRead }) {
  return (
    <div
      className={`grid grid-cols-1 gap-2 border-b border-gray-100 px-4 py-3 last:border-b-0 md:items-center md:gap-3 ${COLUMNAS_DETALLE}`}
    >
      <span />
      <div className="min-w-0">
        <p className="truncate font-medium text-gray-900">
          {fila.empleado_nombre ?? '—'}
        </p>
        <p className="truncate font-mono text-xs text-gray-500">
          {fila.empleado_codigo ?? '—'}
        </p>
      </div>
      <div className="truncate text-sm text-gray-600">
        {fila.puesto_nombre ?? '—'}
      </div>
      <CeldaImporte etiqueta="Días trab." valor={fila.dias_trabajados} />
      <CeldaImporte etiqueta="A cobrar" valor={aCobrar(fila)} />
      <CeldaImporte
        etiqueta="Bon"
        valor={fila.bonificaciones}
        tono="text-green-600"
      />
      <CeldaImporte etiqueta="P.A.T." valor={fila.pat} tono="text-green-600" />
      <CeldaImporte etiqueta="Deven" valor={fila.devengado} />
      <CeldaImporte etiqueta="Impu" valor={fila.impuesto} />
      <CeldaImporte
        etiqueta="Deduc"
        valor={fila.deducciones}
        tono="text-red-600"
      />
      <CeldaImporte
        etiqueta="Neto a cobrar"
        valor={fila.neto_a_cobrar}
        tono="font-semibold text-gray-900"
      />
      <CeldaImporte etiqueta="VAC" valor={fila.vacaciones} formateado={fmtDiasVacaciones(fila.vacaciones)} tono="font-medium text-brand-700" />
    </div>
  );
}

function EditarConceptosModal({ casosUso, nominaId, fila, isPending, onClose, onSave }: { casosUso: CasosUsoRrhh; nominaId: number; fila: RrhhNominaCandidato; isPending: boolean; onClose: () => void; onSave: (v: { bonificaciones: number; deducciones: number; condiciones_extra: { condicion_extra_id: number; cantidad_horas: number }[] }) => void }) {
  const { data: catalogo = [] } = useQuery({ queryKey: ["rrhh","nomina","condiciones-extra"], queryFn: () => casosUso.listarCondicionesExtra() });
  const { data: aplicadas = [] } = useQuery({ queryKey: ["rrhh","nomina",nominaId,"empleado",fila.empleado_id,"condiciones-extra"], queryFn: () => casosUso.obtenerCondicionesExtraNomina(nominaId,fila.empleado_id) });
  const [bonificaciones, setBonificaciones] = useState(String(fila.bonificaciones ?? 0));
  const [deducciones, setDeducciones] = useState(String(fila.deducciones ?? 0));
  const [condiciones, setCondiciones] = useState<{ condicion_extra_id: number; cantidad_horas: string }[]>([]);
  const [nuevaCondicion, setNuevaCondicion] = useState("");
  const [horas, setHoras] = useState("0");
  useEffect(() => { setCondiciones(aplicadas.map(x => ({ condicion_extra_id: x.condicion_extra_id, cantidad_horas: String(x.cantidad_horas) }))); }, [aplicadas]);
  const agregar = () => { const id = Number(nuevaCondicion); if (!id || condiciones.some(x => x.condicion_extra_id === id)) return; setCondiciones(prev => [...prev,{condicion_extra_id:id,cantidad_horas:horas}]); setNuevaCondicion(""); setHoras("0"); };
  const totalCalculado = condiciones.reduce((sum,x) => sum + Number(x.cantidad_horas) * Number(catalogo.find(c => c.id === x.condicion_extra_id)?.tarifa_x_hora ?? 0),0);
  const campo = (label: string, value: string, change: (v: string) => void) => <label className="block text-sm font-medium text-gray-700">{label}<input type="number" min="0" step="0.01" value={value} onChange={(e) => change(e.target.value)} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2" /></label>;
  return (
    <ModalOverlay
      isOpen
      onClose={onClose}
      ariaLabel={`Conceptos de ${fila.empleado_nombre ?? 'empleado'}`}
      className="items-center justify-center p-4"
    >
      <div className="w-full max-w-xl max-h-[90dvh] overflow-y-auto space-y-4 rounded-xl bg-white p-5 shadow-xl"><h2 className="font-semibold">Conceptos de {fila.empleado_nombre}</h2><p className="text-sm text-gray-500">Los ajustes manuales se conservan al recalcular la pre-nómina.</p><p className="text-xs text-gray-500">Bonificaciones calculadas: {fmtMoneda(fila.bonificaciones_calculadas)} · Deducciones calculadas: {fmtMoneda(fila.deducciones_calculadas)}</p>{campo("Bonificaciones aplicadas",bonificaciones,setBonificaciones)}{campo("Deducciones aplicadas",deducciones,setDeducciones)}<section className="space-y-2 rounded-lg border p-3"><h3 className="text-sm font-semibold">P.A.T. — condiciones extra</h3><div className="grid grid-cols-[1fr_100px_auto] gap-2"><select value={nuevaCondicion} onChange={e=>setNuevaCondicion(e.target.value)} className="min-w-0 rounded-md border px-2 py-2"><option value="">Seleccionar condición</option>{catalogo.map(c=><option key={c.id} value={c.id}>{c.nombre} · {fmtMoneda(c.tarifa_x_hora)}/h</option>)}</select><input type="number" min="0" step="0.01" value={horas} onChange={e=>setHoras(e.target.value)} className="rounded-md border px-2 py-2" aria-label="Horas"/><Button type="button" size="sm" onClick={agregar} disabled={!nuevaCondicion || Number(horas)<0}>Añadir</Button></div>{condiciones.map(c=>{const item=catalogo.find(x=>x.id===c.condicion_extra_id);return <div key={c.condicion_extra_id} className="grid grid-cols-[1fr_100px_auto] items-center gap-2 text-sm"><span>{item?.nombre ?? "Condición"} · {fmtMoneda(item?.tarifa_x_hora)}/h</span><input type="number" min="0" step="0.01" value={c.cantidad_horas} onChange={e=>setCondiciones(prev=>prev.map(x=>x.condicion_extra_id===c.condicion_extra_id?{...x,cantidad_horas:e.target.value}:x))} className="rounded-md border px-2 py-1" aria-label="Horas aplicadas"/><button type="button" onClick={()=>setCondiciones(prev=>prev.filter(x=>x.condicion_extra_id!==c.condicion_extra_id))} className="text-red-600">Quitar</button></div>})}<p className="text-right text-sm">Calculado: <strong>{fmtMoneda(totalCalculado)}</strong> · Base calculada en lote: {fmtMoneda(fila.pat_calculado)}</p></section><div className="flex justify-end gap-2"><Button variant="outline" onClick={onClose} disabled={isPending}>Cancelar</Button><Button onClick={() => onSave({bonificaciones:Number(bonificaciones),deducciones:Number(deducciones),condiciones_extra:condiciones.map(x=>({condicion_extra_id:x.condicion_extra_id,cantidad_horas:Number(x.cantidad_horas)}))})} disabled={isPending || [bonificaciones,deducciones,...condiciones.map(x=>x.cantidad_horas)].some(v => !v.trim() || !Number.isFinite(Number(v)) || Number(v)<0)}>Guardar</Button></div></div>
    </ModalOverlay>
  );
}

function LoadingRows() {
  return (
    <div className="space-y-2 py-4">
      {[...Array(5)].map((_, i) => (
        <div key={i} className="h-10 animate-pulse rounded-md bg-gray-100" />
      ))}
    </div>
  );
}
