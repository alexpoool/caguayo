import { useState } from 'react';
import type { CasosUsoRrhh } from '../application/casos-uso';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { DepartamentosPage } from './DepartamentosPage';
import { PuestosPage } from './PuestosPage';
import {
  RRHH_CATALOGOS,
  type RrhhCatalogo,
  type RrhhCatalogoConfig,
} from '../domain/rrhh';
import {
  Edit,
  Trash2,
  Settings,
  Save,
  X,
  AlertCircle,
  Loader2,
  Search,
  Percent,
  Star,
} from 'lucide-react';
import toast from 'react-hot-toast';
import {PageHeader,
  
  Button,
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

/** Filas del formulario según el catálogo seleccionado. */
interface FormState {
  nombre: string;
  descripcion: string | null;
  es_porcentaje: boolean;
  valor: number;
  id_tipo_ausencia: number | null;
  porciento_a_descontar_default: number;
}

const FORM_INICIAL: FormState = {
  nombre: '',
  descripcion: '',
  es_porcentaje: false,
  valor: 5,
  id_tipo_ausencia: null,
  porciento_a_descontar_default: 100,
};

/** Escalas admitidas en el catálogo «Calificaciones» (el backend solo
 * acepta 5, 10 o 100 → escala 1–5, 1–10 o 1–100). */
const ESCALAS = [5, 10, 100];

/** Aplana cualquier catálogo a un registro para leer campos opcionales. */
const comoRegistro = (item: RrhhCatalogo): Record<string, unknown> =>
  item as unknown as Record<string, unknown>;

interface CatalogosPageProps {
  casosUso: CasosUsoRrhh;
  /** Pestaña a mostrar cuando la URL no trae `?tab=` (uso dentro de Administración). */
  tabInicial?: string;
  /** Si se indica, la pestaña se cambia fuera (por ejemplo con otra URL). */
  onCambiarTab?: (id: string) => void;
}

export function CatalogosPage({ casosUso, tabInicial, onCambiarTab }: CatalogosPageProps) {
  const queryClient = useQueryClient();
  // La pestaña vive en la URL (`?tab=`): así las tarjetas de la portada y los
  // enlaces externos abren directamente la sección pedida.
  const [searchParams, setSearchParams] = useSearchParams();
  const tabParam = searchParams.get('tab');
  const tabId = RRHH_CATALOGOS.some((c) => c.id === tabParam)
    ? (tabParam as string)
    : RRHH_CATALOGOS.some((c) => c.id === tabInicial)
      ? (tabInicial as string)
      : (RRHH_CATALOGOS.find((c) => !c.soloConfiguracion)?.id ?? RRHH_CATALOGOS[0].id);
  const config = RRHH_CATALOGOS.find((c) => c.id === tabId) as RrhhCatalogoConfig;
  // Abierto desde Administración: sin pestañas, con el nombre del catálogo.
  const embebido = Boolean(tabInicial);

  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<RrhhCatalogo | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filtroEstado, setFiltroEstado] = useState<'todos' | 'activo' | 'inactivo'>('todos');
  const [confirmModal, setConfirmModal] = useState<{
    isOpen: boolean;
    item: RrhhCatalogo | null;
  }>({ isOpen: false, item: null });

  const [form, setForm] = useState<FormState>(FORM_INICIAL);
  const [formErrors, setFormErrors] = useState<Record<string, string>>({});

  const queryKey = ['rrhh', 'catalogos', tabId, searchTerm, filtroEstado];
  const tipoAusenciaConfig = RRHH_CATALOGOS.find((c) => c.tipoAusencia)!;
  const tiposAusenciaQuery = useQuery({
    queryKey: ['rrhh', 'catalogos', 'tipos-ausencia', 'activos'],
    queryFn: () => casosUso.listarCatalogo(tipoAusenciaConfig, { limit: 500, activo: true }),
    enabled: Boolean(config.motivoAusencia),
  });

  const {
    data: items = [],
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey,
    queryFn: () =>
      casosUso.listarCatalogo(config, {
        limit: 500,
        buscar: searchTerm || undefined,
        activo:
          !config.tieneActivo || filtroEstado === 'todos'
            ? undefined
            : filtroEstado === 'activo',
      }),
    // Las pestañas con UI propia (Departamentos/Puestos) gestionan sus datos
    // con sus propias páginas: aquí no se pide nada.
    enabled: !config.custom,
  });

  const invalidate = () =>
    queryClient.invalidateQueries({ queryKey: ['rrhh', 'catalogos', tabId] });

  const cambiarTab = (id: string) => {
    if (onCambiarTab) {
      onCambiarTab(id);
    } else {
      setSearchParams({ tab: id });
    }
    setFormOpen(false);
    setEditing(null);
    setSearchTerm('');
    setFiltroEstado('todos');
    setFormErrors({});
  };

  const handleNuevo = () => {
    setEditing(null);
    setForm(FORM_INICIAL);
    setFormErrors({});
    setFormOpen(true);
  };

  const handleEditar = (item: RrhhCatalogo) => {
    setEditing(item);
    const registro = comoRegistro(item);
    setForm({
      nombre: (registro.nombre as string) ?? '',
      descripcion: (registro.descripcion as string | null) ?? '',
      es_porcentaje: (registro.es_porcentaje as boolean) ?? false,
      valor: (registro.valor as number) ?? 5,
      id_tipo_ausencia: (registro.id_tipo_ausencia as number) ?? null,
      porciento_a_descontar_default: Number(registro.porciento_a_descontar_default ?? 100),
    });
    setFormErrors({});
    setFormOpen(true);
  };

  /** Cierra el modal del formulario (crear o editar). */
  const cerrarForm = () => {
    setFormOpen(false);
    setFormErrors({});
  };

  const validar = (): boolean => {
    const errs: Record<string, string> = {};
    if (!form.nombre.trim()) errs.nombre = 'El nombre es obligatorio';
    else if (form.nombre.trim().length > config.maxNombre) {
      errs.nombre = `Máximo ${config.maxNombre} caracteres`;
    }
    if (config.motivoAusencia && !form.id_tipo_ausencia) errs.id_tipo_ausencia = 'Selecciona un tipo de ausencia';
    if (config.motivoAusencia && (form.porciento_a_descontar_default < 0 || form.porciento_a_descontar_default > 100)) errs.porciento_a_descontar_default = 'El porcentaje debe estar entre 0 y 100';
    if (config.tieneValor && !ESCALAS.includes(form.valor)) {
      errs.valor = 'La escala debe ser 1–5, 1–10 o 1–100';
    }
    setFormErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const saveMutation = useMutation({
    mutationFn: async () => {
      const payload: Record<string, unknown> = {
        nombre: form.nombre.trim(),
        descripcion: form.descripcion || null,
      };
      if (config.tienePorcentaje) payload.es_porcentaje = form.es_porcentaje;
      if (config.tieneValor) payload.valor = form.valor;
      if (config.motivoAusencia) {
        payload.id_tipo_ausencia = form.id_tipo_ausencia;
        payload.porciento_a_descontar_default = form.porciento_a_descontar_default;
      }

      if (editing) {
        return await casosUso.updateCatalogo(
          config,
          idDe(editing),
          payload
        );
      }
      return await casosUso.createCatalogo(config, payload);
    },
    onSuccess: () => {
      toast.success(editing ? 'Actualizado correctamente' : 'Creado correctamente');
      invalidate();
      setFormOpen(false);
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'No se pudo guardar';
      toast.error(msg);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => casosUso.deleteCatalogo(config, id),
    onSuccess: (res) => {
      toast.success(
        res.accion === 'eliminado'
          ? 'Eliminado correctamente'
          : 'Desactivado (estaba en uso)'
      );
      invalidate();
      setConfirmModal({ isOpen: false, item: null });
    },
    onError: (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'No se pudo eliminar';
      toast.error(msg);
    },
  });

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!validar()) return;
    saveMutation.mutate();
  };

  const idDe = (item: RrhhCatalogo) =>
    comoRegistro(item)[config.pk] as number;

  return (
    <div className="space-y-4">
      {!(embebido && config.custom) && (
        <PageHeader
          title={<span className="inline-flex items-center gap-2"><Settings className="h-5 w-5 text-brand-600" />{embebido ? config.nombre : 'Catálogos'}</span>}
          subtitle={embebido ? config.descripcion : 'Catálogos generales del módulo de Recursos Humanos.'}
          actions={!config.custom ? <CreateButton label="Nuevo" onClick={handleNuevo} size="sm" /> : undefined}
        />
      )}

      {/* Catálogos de ausencias disponibles desde Administración. */}
      {embebido && (
        <div className="flex flex-wrap gap-2 border-b border-gray-200 pb-2">
          {RRHH_CATALOGOS.filter((cat) => cat.soloConfiguracion).map((cat) => (
            <button
              key={cat.id}
              type="button"
              onClick={() => cambiarTab(cat.id)}
              aria-current={cat.id === tabId ? 'page' : undefined}
              className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                cat.id === tabId
                  ? 'bg-brand-600 text-white'
                  : 'text-gray-600 hover:bg-gray-100'
              }`}
            >
              {cat.nombre}
            </button>
          ))}
        </div>
      )}

      {/* Pestañas por catálogo (solo en el módulo RRHH) */}
      {!embebido && (
        <div className="flex flex-wrap gap-2 border-b border-gray-200 pb-2">
          {RRHH_CATALOGOS.filter((cat) => !cat.soloConfiguracion).map((cat) => (
            <button
              key={cat.id}
              type="button"
              onClick={() => cambiarTab(cat.id)}
              className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                cat.id === tabId
                  ? 'bg-brand-600 text-white'
                  : 'text-gray-600 hover:bg-gray-100'
              }`}
            >
              {cat.nombre}
            </button>
          ))}
        </div>
      )}

      {/* Barra de búsqueda y acción */}
      {!config.custom && (
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative w-full min-w-0 flex-1 sm:w-auto sm:min-w-[200px]">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
            <Input
              placeholder={`Buscar en ${config.nombre.toLowerCase()}...`}
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="pl-9"
            />
          </div>
          {config.tieneActivo && (
            <select
              value={filtroEstado}
              onChange={(e) =>
                setFiltroEstado(e.target.value as typeof filtroEstado)
              }
              className="rounded-md border border-gray-300 px-3 py-2 text-sm"
            >
              <option value="todos">Todos</option>
              <option value="activo">Activos</option>
              <option value="inactivo">Inactivos</option>
            </select>
          )}
        </div>
      )}

      {/* Contenido: pestañas con UI propia o CRUD genérico */}
      {config.custom === 'departamentos' ? (
        <DepartamentosPage casosUso={casosUso} />
      ) : config.custom === 'puestos' ? (
        <PuestosPage casosUso={casosUso} />
      ) : (
        <Card>
          <CardContent>
            {isLoading ? (
              <LoadingRows />
            ) : isError ? (
              <ErrorState
                mensaje={error instanceof Error ? error.message : undefined}
                onReintentar={refetch}
              />
            ) : items.length === 0 ? (
              <EmptyState
                mensaje={
                  searchTerm
                    ? 'No se encontraron resultados con esa búsqueda.'
                    : `Aún no hay registros. Crea el primero con el botón «Nuevo».`
                }
              />
            ) : (
              <>
              <div className="space-y-3 md:hidden">
                {items.map((item) => {
                  const registro = comoRegistro(item);
                  return (
                    <MobileRecordCard
                      key={idDe(item)}
                      title={registro.nombre as string}
                      subtitle={(registro.descripcion as string | null) || 'Sin descripción'}
                      icon={<Settings className="h-4 w-4" />}
                      badges={
                        <>
                          {config.tieneValor && (
                            <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-700">
                              <Star className="h-3 w-3" />
                              {registro.valor as number}
                            </span>
                          )}
                          {config.tienePorcentaje && (
                            <span
                              className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                                registro.es_porcentaje
                                  ? 'bg-brand-50 text-brand-700'
                                  : 'bg-gray-100 text-gray-600'
                              }`}
                            >
                              {registro.es_porcentaje ? (
                                <>
                                  <Percent className="h-3 w-3" /> Porcentaje
                                </>
                              ) : (
                                'Fijo'
                              )}
                            </span>
                          )}
                          {config.tieneActivo && (
                            <EstadoBadge activo={registro.activo as boolean} />
                          )}
                        </>
                      }
                      fields={[
                        { label: 'Descripción', value: (registro.descripcion as string | null) || '—' },
                        ...(config.motivoAusencia ? [
                          { label: 'Tipo', value: (registro.tipo_ausencia_nombre as string) || '—' },
                          { label: 'Descuento predeterminado', value: `${registro.porciento_a_descontar_default}%` },
                        ] : []),
                        ...(config.tieneValor
                          ? [{ label: 'Valor', value: registro.valor as number }]
                          : []),
                      ]}
                      onOpen={() => handleEditar(item)}
                      openLabel={`Editar ${registro.nombre as string}`}
                      actions={
                        <>
                          <IconButton
                            label="Editar registro"
                            icon={<Edit className="h-4 w-4" />}
                            className="text-brand-600"
                            onClick={() => handleEditar(item)}
                          />
                          <IconButton
                            label="Eliminar registro"
                            icon={<Trash2 className="h-4 w-4" />}
                            variant="danger"
                            onClick={() => setConfirmModal({ isOpen: true, item })}
                          />
                        </>
                      }
                    />
                  );
                })}
              </div>

              <div className="hidden md:block">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Nombre</TableHead>
                    <TableHead>Descripción</TableHead>
                    {config.motivoAusencia && <TableHead>Tipo</TableHead>}
                    {config.motivoAusencia && <TableHead className="text-center">Descuento</TableHead>}
                    {config.tieneValor && (
                      <TableHead className="text-center">Valor</TableHead>
                    )}
                    {config.tienePorcentaje && (
                      <TableHead className="text-center">Tipo</TableHead>
                    )}
                    {config.tieneActivo && (
                      <TableHead className="text-center">Estado</TableHead>
                    )}
                    <TableHead className="text-right">Acciones</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {items.map((item) => {
                    const registro = comoRegistro(item);
                    return (
                      <TableRow key={idDe(item)}>
                        <TableCell className="font-medium text-gray-900">
                          {registro.nombre as string}
                        </TableCell>
                        <TableCell className="max-w-[280px] truncate text-gray-500">
                          {(registro.descripcion as string | null) || '—'}
                        </TableCell>
                        {config.motivoAusencia && <TableCell>{(registro.tipo_ausencia_nombre as string) || '—'}</TableCell>}
                        {config.motivoAusencia && <TableCell className="text-center">{Number(registro.porciento_a_descontar_default).toLocaleString('es-ES')}%</TableCell>}
                        {config.tieneValor && (
                          <TableCell className="text-center">
                            <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-xs font-semibold text-amber-700">
                              <Star className="h-3 w-3" />
                              {registro.valor as number}
                            </span>
                          </TableCell>
                        )}
                        {config.tienePorcentaje && (
                          <TableCell className="text-center">
                            <span
                              className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold ${
                                registro.es_porcentaje
                                  ? 'bg-brand-50 text-brand-700'
                                  : 'bg-gray-100 text-gray-600'
                              }`}
                            >
                              {registro.es_porcentaje ? (
                                <>
                                  <Percent className="h-3 w-3" /> Porcentaje
                                </>
                              ) : (
                                'Fijo'
                              )}
                            </span>
                          </TableCell>
                        )}
                        {config.tieneActivo && (
                          <TableCell className="text-center">
                            <EstadoBadge activo={registro.activo as boolean} />
                          </TableCell>
                        )}
                        <TableCell>
                          <div className="flex items-center justify-end gap-1">
                            <ActionButton titulo="Editar" onClick={() => handleEditar(item)}>
                              <Edit className="h-4 w-4" />
                            </ActionButton>
                            <ActionButton
                              titulo="Eliminar"
                              danger
                              onClick={() => setConfirmModal({ isOpen: true, item })}
                            >
                              <Trash2 className="h-4 w-4" />
                            </ActionButton>
                          </div>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
              </div>
              </>
            )}
          </CardContent>
        </Card>
      )}

      {/* Formulario de catálogo (crear y editar) en modal cuadrado */}
      <Modal
        isOpen={formOpen}
        onClose={cerrarForm}
        className="!max-w-2xl overflow-hidden !rounded-none [&>button.absolute]:hidden"
      >
        <div className="sticky top-0 z-10 flex items-center gap-3 border-b bg-gradient-to-r from-brand-50 to-brand-100 px-6 py-4 pr-12">
          <div className="rounded-lg bg-gradient-to-br from-brand-500 to-brand-600 p-2">
            <Settings className="h-5 w-5 text-white" />
          </div>
          <div className="min-w-0">
            <h2 className="truncate text-lg font-bold text-gray-900">
              {editing
                ? `Editar: ${editing.nombre}`
                : `Nuevo registro en ${config.nombre}`}
            </h2>
          </div>
          <button
            type="button"
            onClick={cerrarForm}
            title="Cerrar"
            aria-label="Cerrar"
            className="absolute right-4 top-1/2 -translate-y-1/2 rounded-full p-1 text-gray-400 transition-colors hover:bg-brand-100 hover:text-gray-600"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        <form onSubmit={onSubmit} className="space-y-6 px-6 py-5">
              <div className="space-y-2">
                <Label htmlFor="nombre">Nombre *</Label>
                <Input
                  id="nombre"
                  value={form.nombre}
                  onChange={(e) => setForm({ ...form, nombre: e.target.value })}
                  placeholder="Nombre del registro"
                  maxLength={config.maxNombre}
                  className={formErrors.nombre ? 'border-red-500' : ''}
                />
                {formErrors.nombre ? (
                  <p className="flex items-center gap-1 text-xs text-red-600">
                    <AlertCircle className="h-3 w-3" />
                    {formErrors.nombre}
                  </p>
                ) : (
                  <p className="text-xs text-gray-400">
                    {form.nombre.length}/{config.maxNombre} caracteres
                  </p>
                )}
              </div>

              {config.motivoAusencia && (
                <div className="space-y-2">
                  <Label htmlFor="id_tipo_ausencia">Tipo de ausencia *</Label>
                  <select id="id_tipo_ausencia" value={form.id_tipo_ausencia ?? ''} onChange={(e) => setForm({ ...form, id_tipo_ausencia: e.target.value ? Number(e.target.value) : null })} className="h-10 w-full rounded-md border border-gray-300 bg-white px-3 text-sm">
                    <option value="">Seleccionar tipo</option>
                    {(tiposAusenciaQuery.data || []).map((tipo) => <option key={comoRegistro(tipo).id as number} value={comoRegistro(tipo).id as number}>{comoRegistro(tipo).nombre as string}</option>)}
                  </select>
                  {formErrors.id_tipo_ausencia && <p className="text-xs text-red-600">{formErrors.id_tipo_ausencia}</p>}
                </div>
              )}
              {config.motivoAusencia && (
                <div className="space-y-2">
                  <Label htmlFor="porciento_a_descontar_default">Descuento predeterminado (%) *</Label>
                  <Input id="porciento_a_descontar_default" type="number" min={0} max={100} step={0.01} value={form.porciento_a_descontar_default} onChange={(e) => setForm({ ...form, porciento_a_descontar_default: Number(e.target.value) })} />
                  {formErrors.porciento_a_descontar_default && <p className="text-xs text-red-600">{formErrors.porciento_a_descontar_default}</p>}
                </div>
              )}

              <div className="space-y-2">
                <Label htmlFor="descripcion">Descripción</Label>
                <textarea
                  id="descripcion"
                  value={form.descripcion || ''}
                  onChange={(e) =>
                    setForm({ ...form, descripcion: e.target.value })
                  }
                  placeholder="Qué representa este registro (opcional)"
                  rows={3}
                  className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
                />
              </div>

              {config.tienePorcentaje && (
                <div className="flex items-center gap-2">
                  <input
                    id="es_porcentaje"
                    type="checkbox"
                    checked={form.es_porcentaje}
                    onChange={(e) =>
                      setForm({ ...form, es_porcentaje: e.target.checked })
                    }
                    className="h-4 w-4 rounded border-gray-300"
                  />
                  <Label htmlFor="es_porcentaje">
                    Se aplica como porcentaje del salario
                  </Label>
                </div>
              )}

              {config.tieneValor && (
                <div className="space-y-2">
                  <Label htmlFor="valor">Escala de puntuación *</Label>
                  <select
                    id="valor"
                    value={form.valor}
                    onChange={(e) =>
                      setForm({ ...form, valor: Number(e.target.value) })
                    }
                    className={`flex h-10 w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-transparent disabled:cursor-not-allowed disabled:opacity-50 ${
                      formErrors.valor ? 'border-red-500' : ''
                    }`}
                  >
                    {ESCALAS.map((v) => (
                      <option key={v} value={v}>
                        Escala 1–{v}
                      </option>
                    ))}
                  </select>
                  {formErrors.valor && (
                    <p className="flex items-center gap-1 text-xs text-red-600">
                      <AlertCircle className="h-3 w-3" />
                      {formErrors.valor}
                    </p>
                  )}
                </div>
              )}

              <div className="sticky bottom-0 -mx-6 flex items-center gap-2 border-t bg-white px-6 pb-1 pt-4">
                <Button
                  type="submit"
                  disabled={saveMutation.isPending}
                  className="gap-2 bg-gradient-to-r from-brand-500 to-brand-600 hover:from-brand-600 hover:to-brand-700 text-white shadow-lg hover:shadow-xl transition-all duration-300"
                >
                  {saveMutation.isPending ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Save className="h-4 w-4" />
                  )}
                  {editing ? 'Guardar cambios' : 'Crear registro'}
                </Button>
              </div>
            </form>
      </Modal>

      <ConfirmModal
        isOpen={confirmModal.isOpen}
        title={`Eliminar ${config.nombre.toLowerCase().replace(/s$/, '')}`}
        message={
          confirmModal.item
            ? `¿Seguro que quieres eliminar «${
                comoRegistro(confirmModal.item).nombre as string
              }»? Si está en uso se desactivará en su lugar.`
            : ''
        }
        type="danger"
        onConfirm={() =>
          confirmModal.item && deleteMutation.mutate(idDe(confirmModal.item))
        }
        onClose={() => setConfirmModal({ isOpen: false, item: null })}
      />
    </div>
  );
}

// ── Subcomponentes ─────────────────────────────────────────────────────────

function ActionButton({
  children,
  onClick,
  titulo,
  danger,
}: {
  children: React.ReactNode;
  onClick: () => void;
  titulo: string;
  danger?: boolean;
}) {
  return (
    <button
      type="button"
      title={titulo}
      onClick={onClick}
      className={`rounded-md p-1.5 transition-all ${
        danger
          ? 'text-red-600 hover:bg-red-50 hover:scale-110'
          : 'text-brand-600 hover:bg-brand-50 hover:scale-110'
      }`}
    >
      {children}
    </button>
  );
}

function EstadoBadge({ activo }: { activo: boolean }) {
  return (
    <span
      className={`inline-block rounded-full px-2 py-0.5 text-xs font-semibold ${
        activo ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'
      }`}
    >
      {activo ? 'Activo' : 'Inactivo'}
    </span>
  );
}

function LoadingRows() {
  return (
    <div className="space-y-2 py-4">
      {[...Array(4)].map((_, i) => (
        <div key={i} className="h-10 animate-pulse rounded-md bg-gray-100" />
      ))}
    </div>
  );
}

function EmptyState({ mensaje }: { mensaje: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 py-12 text-center">
      <Settings className="h-10 w-10 text-gray-300" />
      <p className="max-w-sm text-sm text-gray-500">{mensaje}</p>
    </div>
  );
}

function ErrorState({
  mensaje,
  onReintentar,
}: {
  mensaje?: string;
  onReintentar: () => void;
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-12 text-center">
      <AlertCircle className="h-10 w-10 text-red-400" />
      <p className="text-sm text-gray-600">
        {mensaje || 'No se pudieron cargar los registros'}
      </p>
      <Button variant="outline" size="sm" onClick={onReintentar}>
        Reintentar
      </Button>
    </div>
  );
}
