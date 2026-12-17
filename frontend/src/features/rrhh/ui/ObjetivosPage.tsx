import { useState } from 'react';
import type { CasosUsoRrhh } from '../application/casos-uso';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate, useSearchParams } from 'react-router-dom';

import { addYears, toISODateLocal } from '@/utils/fecha';
import { type RrhhObjetivo } from '../domain/rrhh';
import {
  AlertCircle,
  ArrowLeft,
  Calendar,
  CalendarRange,
  ClipboardCheck,
  FileText,
  Hash,
  Loader2,
  Pencil,
  RefreshCw,
  Save,
  Target,
  Trash2,
  Type,
  X,
} from 'lucide-react';
import toast from 'react-hot-toast';
import {PageHeader,
  
  Button,
  DateInput,
  Input,
  Label,
  Card,
  CardContent,
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
  ConfirmModal,
  Modal,
  CreateButton,
  IconButton,
  MobileRecordCard,
 } from '@/shared/ui/components';

/** Rango del periodo (inicio – fin) en formato legible. */
function rangoFechas(inicio: string, fin: string): string {
  const fmt = (f: string) =>
    new Date(`${f}T00:00:00`).toLocaleDateString('es-CU', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    });
  return `${fmt(inicio)} – ${fmt(fin)}`;
}

/** Peso en español sin ceros sobrantes: 2.00 → «2», 2.50 → «2,5». */
const fmtPeso = (v: string | number) =>
  String(Number(Number(v).toFixed(2))).replace('.', ',');

// Degradado de la página (esmeralda), referenciado de la página de Monedas
const GRADIENTE =
  'bg-gradient-to-r from-emerald-500 to-emerald-600 hover:from-emerald-600 hover:to-emerald-700 text-white shadow-lg hover:shadow-xl hover:scale-105 active:scale-95 transition-all duration-300';

/**
 * Objetivos de un empleado, con su CRUD (siempre editable).
 *
 * Llega `?empleado_id=N` desde la tabla de empleados, desde la de
 * evaluaciones o desde el detalle de una evaluación. Se **definen** aquí
 * (nombre, periodo obligatorio y peso entero 1–100) y se **seleccionan y puntúan**
 * en la evaluación: el peso decide cuánto aporta cada objetivo al promedio
 * ponderado (0–5) de la evaluación que lo incluya.
 */
export function ObjetivosPage({ casosUso }: { casosUso: CasosUsoRrhh }) {
  const [searchParams] = useSearchParams();
  const empleadoId = Number(searchParams.get('empleado_id')) || 0;
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [formAbierto, setFormAbierto] = useState<{
    editando: RrhhObjetivo | null;
  } | null>(null);
  const [confirm, setConfirm] = useState<RrhhObjetivo | null>(null);
  const [objForm, setObjForm] = useState({
    nombre: '',
    periodo_inicio: '',
    periodo_fin: addYears(toISODateLocal(), 1),
    peso: '1',
    observaciones: '',
  });
  const [formErrors, setFormErrors] = useState<Record<string, string>>({});

  const {
    data: objetivos,
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ['rrhh', 'objetivos', 'empleado', empleadoId],
    queryFn: () => casosUso.listarObjetivos({ empleado_id: empleadoId }),
    enabled: empleadoId > 0,
  });

  const { data: empleado } = useQuery({
    queryKey: ['rrhh', 'empleados', empleadoId],
    queryFn: () => casosUso.getEmpleado(empleadoId),
    enabled: empleadoId > 0,
  });

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ['rrhh', 'objetivos'] });
    // Las fechas/bajas de objetivos mueven el alcance de las evaluaciones.
    queryClient.invalidateQueries({ queryKey: ['rrhh', 'evaluaciones'] });
    queryClient.invalidateQueries({ queryKey: ['rrhh', 'reporte'] });
  };

  const objetivoMutation = useMutation({
    mutationFn: (id: number | undefined) => {
      const payload = {
        nombre: objForm.nombre.trim(),
        periodo_inicio: objForm.periodo_inicio,
        periodo_fin: objForm.periodo_fin,
        peso: Number(String(objForm.peso).replace(',', '.')),
        observaciones: objForm.observaciones.trim() ? objForm.observaciones : null,
      };
      return id
        ? casosUso.editarObjetivo(id, payload)
        : casosUso.crearObjetivo({ ...payload, empleado_id: empleadoId });
    },
    onSuccess: () => {
      toast.success(formAbierto?.editando ? 'Objetivo actualizado' : 'Objetivo añadido');
      invalidate();
      setFormAbierto(null);
      setFormErrors({});
    },
    onError: (err: any) => toast.error(err?.message || 'No se pudo guardar el objetivo'),
  });

  const eliminarMutation = useMutation({
    mutationFn: (id: number) => casosUso.eliminarObjetivo(id),
    onSuccess: () => {
      toast.success('Objetivo eliminado');
      invalidate();
      setConfirm(null);
    },
    onError: (err: any) => toast.error(err?.message || 'No se pudo eliminar'),
  });

  const abrir = (o?: RrhhObjetivo) => {
    setFormAbierto({ editando: o ?? null });
    setObjForm({
      nombre: o?.nombre ?? '',
      periodo_inicio: o?.periodo_inicio ?? '',
      periodo_fin: o?.periodo_fin || addYears(o?.periodo_inicio || toISODateLocal(), 1),
      peso: o ? String(Number(o.peso)) : '1',
      observaciones: o?.observaciones ?? '',
    });
    setFormErrors({});
  };

  const handlePeriodoInicioChange = (iso: string) => {
    setObjForm((prev) => {
      let fin = prev.periodo_fin;
      if (iso && (!fin || fin < iso)) fin = addYears(iso, 1);
      return { ...prev, periodo_inicio: iso, periodo_fin: fin };
    });
  };

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (objetivoMutation.isPending) return;
    const errs: Record<string, string> = {};
    if (!objForm.nombre.trim()) errs.nombre = 'El nombre es obligatorio';
    if (!objForm.periodo_inicio) {
      errs.periodo_inicio = 'El periodo de inicio es obligatorio';
    }
    if (!objForm.periodo_fin) {
      errs.periodo_fin = 'El periodo de fin es obligatorio';
    }
    if (
      objForm.periodo_inicio &&
      objForm.periodo_fin &&
      objForm.periodo_fin < objForm.periodo_inicio
    ) {
      errs.periodo_fin = 'El fin no puede ser anterior al inicio';
    }
    const peso = Number(String(objForm.peso).replace(',', '.'));
    if (!Number.isInteger(peso) || peso < 1 || peso > 100) {
      errs.peso = 'El peso debe ser un número entero entre 1 y 100';
      toast.error('El peso debe ser un número entero entre 1 y 100');
    }
    if (Object.keys(errs).length) {
      setFormErrors(errs);
      return;
    }
    objetivoMutation.mutate(formAbierto?.editando?.id_objetivos);
  };

  if (!empleadoId) {
    return (
      <div className="flex flex-col items-center gap-3 py-16 text-center animate-fade-in-up">
        <div className="p-4 bg-gray-50 rounded-full">
          <Target className="h-10 w-10 text-emerald-300" />
        </div>
        <p className="max-w-sm text-sm text-gray-500">
          Esta página muestra los objetivos de un empleado concreto. Elige un
          empleado desde su listado para verlos.
        </p>
        <Button variant="outline" size="sm" onClick={() => navigate('/rrhh/empleados')}>
          <ArrowLeft className="h-4 w-4" />
          Ir a empleados
        </Button>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center h-96 gap-4 animate-fade-in-up">
        <div className="p-4 bg-gradient-to-br from-emerald-100 to-emerald-200 rounded-full animate-pulse">
          <Target className="h-12 w-12 text-emerald-600 animate-spin" />
        </div>
        <div className="text-gray-600 font-medium">Cargando objetivos...</div>
      </div>
    );
  }

  if (isError || !objetivos) {
    return (
      <div className="flex items-center justify-center h-64 animate-fade-in-up">
        <div className="text-center bg-red-50 border border-red-200 rounded-md p-4">
          <AlertCircle className="h-12 w-12 text-red-500 mx-auto mb-4" />
          <p className="font-bold text-lg mb-2 text-red-700">
            Error al cargar objetivos
          </p>
          <p className="text-red-600 mb-4">
            {(error as any)?.message || 'No se pudieron cargar los objetivos'}
          </p>
          <div className="flex justify-center gap-2">
            <Button
              onClick={() => refetch()}
              className="gap-2 bg-gradient-to-r from-red-500 to-red-600 hover:from-red-600 hover:to-red-700 text-white"
            >
              <RefreshCw className="h-4 w-4" />
              Reintentar
            </Button>
            <Button
              variant="outline"
              onClick={() => navigate('/rrhh/empleados')}
              className="gap-2"
            >
              <ArrowLeft className="h-4 w-4" />
              Volver
            </Button>
          </div>
        </div>
      </div>
    );
  }

  const nombreEmpleado =
    empleado ? `${empleado.nombre} ${empleado.apellido}`.trim() : 'empleado';

  return (
    <div className="space-y-4 animate-fade-in-up">
      <PageHeader
        title={<span className="inline-flex items-center gap-2"><Target className="h-5 w-5 text-brand-600" />Objetivos de {nombreEmpleado}</span>}
        subtitle={`${empleado?.codigo_empleado ? `${empleado.codigo_empleado} · ` : ''}${objetivos.length} objetivo${objetivos.length === 1 ? '' : 's'} · periodo y peso definen en qué evaluaciones cuentan`}
        actions={<>
          <Button variant="secondary" onClick={() => navigate('/rrhh/empleados')} className="gap-2"><ArrowLeft className="h-4 w-4" />Volver</Button>
          <Button variant="outline" onClick={() => navigate('/rrhh/evaluaciones')} title="Los objetivos se seleccionan y puntúan al calificar una evaluación" className="gap-2"><ClipboardCheck className="h-4 w-4" />Ir a evaluaciones</Button>
          <CreateButton label="Nuevo objetivo" onClick={() => abrir()} />
        </>}
      />

      <Card className="overflow-hidden hover:shadow-lg transition-shadow duration-300">
        <CardContent>
          {objetivos.length === 0 ? (
            <div className="flex flex-col items-center justify-center gap-2 py-12 text-center text-gray-400">
              <div className="p-4 bg-gray-50 rounded-full mb-2">
                <Target className="h-12 w-12 text-gray-300" />
              </div>
              <p className="text-lg font-medium mb-1">No se encontraron objetivos</p>
              <p className="text-sm mb-4">
                Define aquí los objetivos del periodo con su peso; después
                selecciónalos y puntúalos en la evaluación del empleado
              </p>
              <CreateButton label="Nuevo objetivo" onClick={() => abrir()} />
            </div>
          ) : (
            <>
            <div className="space-y-3 md:hidden">
              {objetivos.map((obj) => (
                <MobileRecordCard
                  key={obj.id_objetivos}
                  title={obj.nombre}
                  subtitle={obj.observaciones || nombreEmpleado}
                  icon={<Target className="h-4 w-4" />}
                  badges={
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
                      <Hash className="h-3 w-3" />
                      Peso {fmtPeso(obj.peso)}
                    </span>
                  }
                  fields={[
                    {
                      label: 'Empleado',
                      value: `${nombreEmpleado}${empleado?.codigo_empleado ? ` · ${empleado.codigo_empleado}` : ''}`,
                    },
                    {
                      label: 'Periodo',
                      value: rangoFechas(obj.periodo_inicio, obj.periodo_fin),
                    },
                    { label: 'Peso', value: fmtPeso(obj.peso) },
                  ]}
                  onOpen={() => abrir(obj)}
                  openLabel={`Editar objetivo ${obj.nombre}`}
                  actions={
                    <>
                      <IconButton
                        label="Editar objetivo"
                        icon={<Pencil className="h-4 w-4" />}
                        className="text-brand-600"
                        onClick={() => abrir(obj)}
                      />
                      <IconButton
                        label="Eliminar objetivo"
                        icon={<Trash2 className="h-4 w-4" />}
                        variant="danger"
                        onClick={() => setConfirm(obj)}
                      />
                    </>
                  }
                />
              ))}
            </div>

            <div className="hidden overflow-x-auto md:block">
              <Table>
                <TableHeader className="bg-gradient-to-r from-emerald-50 to-emerald-100">
                  <TableRow>
                    <TableHead>
                      <div className="flex items-center gap-2">
                        <Target className="h-4 w-4 text-emerald-500" />
                        Nombre
                      </div>
                    </TableHead>
                    <TableHead>
                      <div className="flex items-center gap-2">
                        <ClipboardCheck className="h-4 w-4 text-brand-500" />
                        Empleado
                      </div>
                    </TableHead>
                    <TableHead>
                      <div className="flex items-center gap-2">
                        <CalendarRange className="h-4 w-4 text-brand-500" />
                        Periodo
                      </div>
                    </TableHead>
                    <TableHead className="text-right">
                      <div className="flex items-center justify-end gap-2">
                        <Hash className="h-4 w-4 text-brand-500" />
                        Peso
                      </div>
                    </TableHead>
                    <TableHead className="text-right">Acciones</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {objetivos.map((obj) => (
                    <TableRow
                      key={obj.id_objetivos}
                      className="hover:bg-gray-50 transition-colors"
                    >
                      <TableCell>
                        <p className="font-medium text-gray-900">{obj.nombre}</p>
                        {obj.observaciones && (
                          <p className="mt-0.5 max-w-xl truncate text-xs text-gray-400">
                            {obj.observaciones}
                          </p>
                        )}
                      </TableCell>
                      <TableCell className="text-gray-600">
                        {nombreEmpleado}
                        {empleado?.codigo_empleado
                          ? ` · ${empleado.codigo_empleado}`
                          : ''}
                      </TableCell>
                      <TableCell className="whitespace-nowrap text-xs text-gray-500">
                        <span className="inline-flex items-center gap-1">
                          <CalendarRange className="h-3.5 w-3.5 text-gray-400" />
                          {rangoFechas(obj.periodo_inicio, obj.periodo_fin)}
                        </span>
                      </TableCell>
                      <TableCell className="text-right font-semibold tabular-nums text-gray-700">
                        {fmtPeso(obj.peso)}
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex items-center justify-end gap-2">
                          <Button
                            variant="ghost"
                            size="icon"
                            title="Editar objetivo"
                            onClick={() => abrir(obj)}
                            className="text-brand-600 hover:bg-brand-50 hover:scale-110 transition-all"
                          >
                            <Pencil className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            title="Eliminar objetivo"
                            onClick={() => setConfirm(obj)}
                            className="text-red-600 hover:bg-red-50 hover:scale-110 transition-all"
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
            </>
          )}
        </CardContent>
      </Card>

      {/* Modal de objetivo */}
      <Modal
        isOpen={formAbierto !== null}
        onClose={() => { if (!objetivoMutation.isPending) setFormAbierto(null); }}
        className="!max-w-lg overflow-hidden !rounded-none [&>button.absolute]:hidden"
      >
        {/* Cabecera con el degradado de la página */}
        <div className="sticky top-0 z-10 flex items-center gap-3 border-b bg-gradient-to-r from-emerald-50 to-emerald-100 px-6 py-4 pr-12">
          <div className="p-2 bg-gradient-to-br from-emerald-500 to-emerald-600 rounded-lg">
            <Target className="h-5 w-5 text-white" />
          </div>
          <h2 className="text-lg font-bold text-gray-900">
            {formAbierto?.editando ? 'Editar objetivo' : 'Nuevo objetivo'}
          </h2>
          <button
            type="button"
            onClick={() => setFormAbierto(null)}
            title="Cerrar"
            aria-label="Cerrar"
            className="absolute right-4 top-1/2 -translate-y-1/2 rounded-full p-1 text-gray-400 transition-colors hover:bg-emerald-100 hover:text-gray-600"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        <form onSubmit={submit} className="max-h-[min(75vh,48rem)] space-y-5 overflow-y-auto px-6 pt-5">
          <section className="space-y-4">
            <div className="border-b border-gray-100 pb-2"><h3 className="text-sm font-semibold text-gray-800">Definición del objetivo</h3><p className="text-xs text-gray-500">Describe el resultado esperado y su periodo de cumplimiento.</p></div>
            <div className="space-y-2">
              <Label
                htmlFor="obj-nombre"
                className="flex items-center gap-2 text-gray-700"
              >
                <Type className="h-4 w-4 text-brand-500" />
                Nombre *
              </Label>
              <Input
                id="obj-nombre"
                value={objForm.nombre}
                onChange={(e) => setObjForm({ ...objForm, nombre: e.target.value })}
                placeholder="Ej. Aumentar ventas del trimestre"
                className={`transition-all duration-200 focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 ${formErrors.nombre ? 'border-red-500' : ''}`}
              />
              {formErrors.nombre && (
                <p className="flex items-center gap-1 text-xs text-red-600">
                  <AlertCircle className="h-3 w-3" />
                  {formErrors.nombre}
                </p>
              )}
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label
                  htmlFor="obj-inicio"
                  className="flex items-center gap-2 text-gray-700"
                >
                  <Calendar className="h-4 w-4 text-brand-500" />
                  Periodo inicio *
                </Label>
                <DateInput
                  id="obj-inicio"
                  value={objForm.periodo_inicio}
                  onChange={(iso) => handlePeriodoInicioChange(iso)}
                  className={`transition-all duration-200 focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 ${formErrors.periodo_inicio ? 'border-red-500' : ''}`}
                />
                {formErrors.periodo_inicio && (
                  <p className="flex items-center gap-1 text-xs text-red-600">
                    <AlertCircle className="h-3 w-3" />
                    {formErrors.periodo_inicio}
                  </p>
                )}
              </div>
              <div className="space-y-2">
                <Label
                  htmlFor="obj-fin"
                  className="flex items-center gap-2 text-gray-700"
                >
                  <Calendar className="h-4 w-4 text-rose-500" />
                  Periodo fin *
                </Label>
                <DateInput
                  id="obj-fin"
                  value={objForm.periodo_fin || addYears(objForm.periodo_inicio || toISODateLocal(), 1)}
                  onChange={(iso) => setObjForm({ ...objForm, periodo_fin: iso })}
                  className={`transition-all duration-200 focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 ${formErrors.periodo_fin ? 'border-red-500' : ''}`}
                />
                {formErrors.periodo_fin && (
                  <p className="flex items-center gap-1 text-xs text-red-600">
                    <AlertCircle className="h-3 w-3" />
                    {formErrors.periodo_fin}
                  </p>
                )}
              </div>
            </div>
            </section>
            <section className="space-y-3">
              <div className="border-b border-gray-100 pb-2"><h3 className="text-sm font-semibold text-gray-800">Ponderación y seguimiento</h3><p className="text-xs text-gray-500">Define el peso y añade observaciones si son necesarias.</p></div>
            <div className="space-y-2">
              <Label
                htmlFor="obj-peso"
                className="flex items-center gap-2 text-gray-700"
              >
                <Hash className="h-4 w-4 text-brand-500" />
                Peso *
              </Label>
              <Input
                id="obj-peso"
                type="number"
                min={1}
                max={100}
                step={1}
                value={objForm.peso}
                onChange={(e) => setObjForm({ ...objForm, peso: e.target.value })}
                className={`transition-all duration-200 focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 ${formErrors.peso ? 'border-red-500' : ''}`}
              />
              {formErrors.peso && (
                <p className="flex items-center gap-1 text-xs text-red-600">
                  <AlertCircle className="h-3 w-3" />
                  {formErrors.peso}
                </p>
              )}
            </div>
            <div className="space-y-2">
              <Label
                htmlFor="obj-obs"
                className="flex items-center gap-2 text-gray-700"
              >
                <FileText className="h-4 w-4 text-amber-500" />
                Observaciones
              </Label>
              <textarea
                id="obj-obs"
                rows={3}
                value={objForm.observaciones}
                onChange={(e) => setObjForm({ ...objForm, observaciones: e.target.value })}
                className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500 transition-all duration-200"
              />
            </div>
            </section>
            {/* Pie fijo: siempre visible aunque el formulario haga scroll */}
            <div className="sticky bottom-0 -mx-6 flex items-center justify-end gap-2 border-t bg-white px-6 pb-5 pt-4">
              <Button type="button" variant="outline" onClick={() => { if (!objetivoMutation.isPending) setFormAbierto(null); }} disabled={objetivoMutation.isPending}>Cancelar</Button>
              <Button
                type="submit"
                className={`gap-2 ${GRADIENTE}`}
                disabled={objetivoMutation.isPending}
              >
                {objetivoMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Save className="h-4 w-4" />
                )}
                {formAbierto?.editando ? 'Guardar cambios' : 'Añadir objetivo'}
              </Button>
            </div>
          </form>
      </Modal>

      <ConfirmModal
        isOpen={confirm !== null}
        title="Eliminar objetivo"
        message={
          confirm
            ? `¿Seguro que quieres eliminar «${confirm.nombre}»? Sus filas en las evaluaciones se eliminarán y los promedios se recalcularán.`
            : ''
        }
        type="danger"
        onConfirm={() => confirm && eliminarMutation.mutate(confirm.id_objetivos)}
        onClose={() => setConfirm(null)}
      />
    </div>
  );
}
