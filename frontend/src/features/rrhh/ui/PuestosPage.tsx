import { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import type { CasosUsoRrhh } from '../application/casos-uso';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import type { RrhhPuesto, RrhhPuestoCreate, RrhhPuestoListado } from '../domain/rrhh';
import {
  Edit,
  Trash2,
  Briefcase,
  Save,
  X,
  AlertCircle,
  Loader2,
  Search,
  BookOpen,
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
  FilterButton,
  FilterModal,
 } from '@/shared/ui/components';
import { getCachedNumberFormat } from '@/utils/formato';

const fmtMoneda = (v: number | null | undefined) =>
  v === null || v === undefined
    ? '—'
    : getCachedNumberFormat('es-CU', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      }).format(v);

export function PuestosPage({ casosUso }: { casosUso: CasosUsoRrhh }) {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const departamentoInicial = Number(searchParams.get('departamento_id'));
  const filtroInicial = Number.isInteger(departamentoInicial) && departamentoInicial > 0 ? departamentoInicial : ''; 
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<RrhhPuesto | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filtroDepto, setFiltroDepto] = useState<number | ''>(filtroInicial);
  const [filterOpen, setFilterOpen] = useState(false);
  const [draftFiltroDepto, setDraftFiltroDepto] = useState<number | ''>('');
  const [confirmModal, setConfirmModal] = useState<{
    isOpen: boolean;
    puesto: RrhhPuesto | null;
  }>({ isOpen: false, puesto: null });

  const [formData, setFormData] = useState<RrhhPuestoCreate>({
    nombre: '',
    descripcion: '',
    departamento_id: null,
    salario_minimo: null,
    salario_maximo: null,
  });
  const [formErrors, setFormErrors] = useState<Record<string, string>>({});

  const {
    data: departamentos = [],
    isLoading: cargandoDepartamentos,
    isError: errorDepartamentos,
    refetch: recargarDepartamentos,
  } = useQuery({
    queryKey: ['rrhh', 'departamentos', 'para-filtro'],
    queryFn: () => casosUso.listarDepartamentos({ limit: 500, activo: true }),
  });

  const {
    data: puestos = [],
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ['rrhh', 'puestos', searchTerm, filtroDepto],
    queryFn: () =>
      casosUso.listarPuestos({
        limit: 500,
        buscar: searchTerm || undefined,
        departamento_id: filtroDepto === '' ? undefined : filtroDepto,
      }),
  });

  const invalidate = () =>
    queryClient.invalidateQueries({ queryKey: ['rrhh', 'puestos'] });

  const handleNuevo = () => {
    setEditing(null);
    setFormData({
      nombre: '',
      descripcion: '',
      departamento_id: filtroDepto === '' ? null : filtroDepto,
      salario_minimo: null,
      salario_maximo: null,
    });
    setFormErrors({});
    setFormOpen(true);
  };

  const handleEditar = (p: RrhhPuesto) => {
    setEditing(p);
    setFormData({
      nombre: p.nombre,
      descripcion: p.descripcion,
      departamento_id: p.departamento_id,
      salario_minimo: p.salario_minimo,
      salario_maximo: p.salario_maximo,
      activo: p.activo,
    });
    setFormErrors({});
    setFormOpen(true);
  };

  /** Cierra el modal del formulario (crear o editar). */
  const cerrarForm = () => {
    if (saveMutation.isPending) return;
    setFormOpen(false);
    setFormErrors({});
  };

  const validar = (): boolean => {
    const errs: Record<string, string> = {};
    if (!formData.nombre?.trim()) errs.nombre = 'El nombre es obligatorio';
    const min = formData.salario_minimo;
    const max = formData.salario_maximo;
    if (min !== null && min !== undefined && max !== null && max !== undefined && max < min) {
      errs.salario_maximo = 'El salario máximo no puede ser menor que el mínimo';
    }
    setFormErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const saveMutation = useMutation({
    mutationFn: async () => {
      if (editing) {
        return await casosUso.updatePuesto(editing.id_puesto, formData);
      }
      return await casosUso.createPuesto(formData);
    },
    onSuccess: () => {
      toast.success(editing ? 'Puesto actualizado' : 'Puesto creado');
      invalidate();
      setFormOpen(false);
    },
    onError: (err: any) => toast.error(err?.message || 'No se pudo guardar'),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => casosUso.deletePuesto(id),
    onSuccess: (res) => {
      toast.success(
        res.accion === 'eliminado'
          ? 'Puesto eliminado'
          : 'Puesto desactivado (tiene empleados asignados)'
      );
      invalidate();
      setConfirmModal({ isOpen: false, puesto: null });
    },
    onError: (err: any) => toast.error(err?.message || 'No se pudo eliminar'),
  });

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (saveMutation.isPending || !validar()) return;
    saveMutation.mutate();
  };

  return (
    <div className="space-y-4">
      <PageHeader
        title={<span className="inline-flex items-center gap-2"><Briefcase className="h-5 w-5 text-brand-600" />Puestos</span>}
        subtitle="Puestos de trabajo y sus rangos salariales"
        actions={<CreateButton label="Nuevo" onClick={handleNuevo} size="sm" />}
      />

      <div className="flex flex-wrap items-center gap-2">
        <div className="relative min-w-[12rem] max-w-md flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
          <Input
            placeholder="Buscar puesto por nombre..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-9"
          />
        </div>
        <div className="ml-auto"><FilterButton onClick={() => { setDraftFiltroDepto(filtroDepto); setFilterOpen(true); }} active={filtroDepto !== ''} /></div>
      </div>
      <FilterModal
        isOpen={filterOpen}
        onClose={() => setFilterOpen(false)}
        onApply={() => { setFiltroDepto(draftFiltroDepto); setFilterOpen(false); }}
        onClear={() => setDraftFiltroDepto('')}
        title="Filtros de puestos"
      >
        <div>
          <Label htmlFor="puestos-departamento-filtro">Departamento</Label>
          <select id="puestos-departamento-filtro" value={draftFiltroDepto} onChange={(e) => setDraftFiltroDepto(e.target.value === '' ? '' : Number(e.target.value))} className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm">
            <option value="">Todos los departamentos</option>
            {departamentos.map((d) => <option key={d.id_departamento} value={d.id_departamento}>{d.nombre}</option>)}
          </select>
        </div>
      </FilterModal>

      <Card>
          <CardContent>
            {isLoading ? (
              <LoadingRows />
            ) : isError ? (
              <ErrorState mensaje={(error as any)?.message} onReintentar={refetch} />
            ) : puestos.length === 0 ? (
              <EmptyState
                mensaje={
                  searchTerm
                    ? 'No se encontraron puestos con ese nombre'
                    : 'Aún no hay puestos. Crea el primero con el botón «Nuevo puesto».'
                }
              />
            ) : (
              <>
                <div className="space-y-3 md:hidden">
                  {puestos.map((p: RrhhPuestoListado) => (
                    <MobileRecordCard
                      key={p.id_puesto}
                      title={p.nombre}
                      subtitle={p.departamento_nombre || 'Sin departamento'}
                      icon={<Briefcase className="h-4 w-4" />}
                      badges={<EstadoBadge activo={p.activo} />}
                      fields={[
                        { label: 'Descripción', value: p.descripcion || '—' },
                        { label: 'Empleados', value: p.total_empleados },
                        { label: 'Salario mínimo', value: fmtMoneda(p.salario_minimo) },
                        { label: 'Salario máximo', value: fmtMoneda(p.salario_maximo) },
                      ]}
                      actions={
                        <>
                          <IconButton
                            label="Gestionar competencias del puesto"
                            icon={<BookOpen className="h-4 w-4" />}
                            onClick={() => navigate(`/rrhh/puestos/${p.id_puesto}/competencias`)}
                          />
                          <IconButton
                            label="Editar puesto"
                            icon={<Edit className="h-4 w-4" />}
                            onClick={() => handleEditar(p)}
                          />
                          <IconButton
                            label="Eliminar puesto"
                            icon={<Trash2 className="h-4 w-4" />}
                            variant="danger"
                            onClick={() => setConfirmModal({ isOpen: true, puesto: p })}
                          />
                        </>
                      }
                    />
                  ))}
                </div>
                <div className="hidden md:block">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Nombre</TableHead>
                    <TableHead>Descripción</TableHead>
                    <TableHead>Departamento</TableHead>
                    <TableHead className="text-right">Salario mínimo</TableHead>
                    <TableHead className="text-right">Salario máximo</TableHead>
                    <TableHead className="text-center">Empleados</TableHead>
                    <TableHead className="text-center">Estado</TableHead>
                    <TableHead className="text-right">Acciones</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {puestos.map((p: RrhhPuestoListado) => (
                    <TableRow key={p.id_puesto}>
                      <TableCell className="font-medium text-gray-900">{p.nombre}</TableCell>
                      <TableCell className="max-w-[200px] truncate text-gray-500">
                        {p.descripcion || '—'}
                      </TableCell>
                      <TableCell className="text-gray-600">
                        {p.departamento_nombre || 'Sin departamento'}
                      </TableCell>
                      <TableCell className="text-right tabular-nums">
                        {fmtMoneda(p.salario_minimo)}
                      </TableCell>
                      <TableCell className="text-right tabular-nums">
                        {fmtMoneda(p.salario_maximo)}
                      </TableCell>
                      <TableCell className="text-center text-gray-600">
                        {p.total_empleados}
                      </TableCell>
                      <TableCell className="text-center">
                        <EstadoBadge activo={p.activo} />
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center justify-end gap-1">
                          <ActionButton titulo="Gestionar competencias del puesto" onClick={() => navigate(`/rrhh/puestos/${p.id_puesto}/competencias`)}>
                            <BookOpen className="h-4 w-4" />
                          </ActionButton>
                          <ActionButton titulo="Editar" onClick={() => handleEditar(p)}>
                            <Edit className="h-4 w-4" />
                          </ActionButton>
                          <ActionButton
                            titulo="Eliminar"
                            danger
                            onClick={() => setConfirmModal({ isOpen: true, puesto: p })}
                          >
                            <Trash2 className="h-4 w-4" />
                          </ActionButton>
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

      {/* Formulario de puesto (crear y editar) en modal cuadrado */}
      <Modal
        isOpen={formOpen}
        onClose={cerrarForm}
        className="!max-w-2xl overflow-hidden !rounded-none [&>button.absolute]:hidden"
      >
        <div className="sticky top-0 z-10 flex items-center gap-3 border-b bg-gradient-to-r from-brand-50 to-brand-100 px-6 py-4 pr-12">
          <div className="rounded-lg bg-gradient-to-br from-brand-500 to-brand-600 p-2">
            <Briefcase className="h-5 w-5 text-white" />
          </div>
          <div className="min-w-0">
            <h2 className="truncate text-lg font-bold text-gray-900">
              {editing ? `Editar: ${editing.nombre}` : 'Nuevo puesto'}
            </h2>
          </div>
          <button
            type="button"
            onClick={cerrarForm}
            title="Cerrar"
            aria-label="Cerrar"
            disabled={saveMutation.isPending}
            className="absolute right-4 top-1/2 -translate-y-1/2 rounded-full p-1 text-gray-400 transition-colors hover:bg-brand-100 hover:text-gray-600 disabled:opacity-40"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        <form onSubmit={onSubmit} className="max-h-[min(75vh,48rem)] space-y-6 overflow-y-auto px-6 py-5">
              <section className="space-y-4">
                <div className="border-b border-gray-100 pb-2"><h3 className="text-sm font-semibold text-gray-800">Identificación del puesto</h3><p className="text-xs text-gray-500">Nombre, descripción y ubicación organizativa.</p></div>
              <div className="space-y-2">
                <Label htmlFor="nombre">Nombre *</Label>
                <Input
                  id="nombre"
                  value={formData.nombre}
                  onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                  placeholder="Ej. Contador, Vendedor, Operario"
                  className={formErrors.nombre ? 'border-red-500' : ''}
                />
                {formErrors.nombre && (
                  <p className="flex items-center gap-1 text-xs text-red-600">
                    <AlertCircle className="h-3 w-3" />
                    {formErrors.nombre}
                  </p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="descripcion">Descripción</Label>
                <textarea
                  id="descripcion"
                  value={formData.descripcion || ''}
                  onChange={(e) =>
                    setFormData({ ...formData, descripcion: e.target.value })
                  }
                  placeholder="Responsabilidades del puesto (opcional)"
                  rows={3}
                  className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="departamento">Departamento</Label>
                <select
                  id="departamento"
                  value={formData.departamento_id ?? ''}
                  onChange={(e) =>
                    setFormData({
                      ...formData,
                      departamento_id: e.target.value === '' ? null : Number(e.target.value),
                    })
                  }
                  disabled={cargandoDepartamentos || errorDepartamentos}
                  className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm disabled:bg-gray-50"
                >
                  <option value="">{cargandoDepartamentos ? 'Cargando departamentos…' : errorDepartamentos ? 'No se pudieron cargar' : 'Sin departamento'}</option>
                  {departamentos.map((d) => (
                    <option key={d.id_departamento} value={d.id_departamento}>
                      {d.nombre}
                    </option>
                  ))}
                </select>
                {errorDepartamentos && <div className="flex items-center justify-between gap-2 text-xs text-red-600"><span>No se pudieron cargar los departamentos.</span><Button type="button" variant="ghost" size="sm" onClick={() => recargarDepartamentos()}>Reintentar</Button></div>}
              </div>

              </section>
              <section className="space-y-3">
                <div className="border-b border-gray-100 pb-2"><h3 className="text-sm font-semibold text-gray-800">Rango salarial</h3><p className="text-xs text-gray-500">Los importes son opcionales y se expresan con dos decimales.</p></div>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="salario_minimo">Salario mínimo</Label>
                  <Input
                    id="salario_minimo"
                    type="number"
                    step="0.01"
                    min="0"
                    value={formData.salario_minimo ?? ''}
                    onChange={(e) =>
                      setFormData({
                        ...formData,
                        salario_minimo: e.target.value === '' ? null : Number(e.target.value),
                      })
                    }
                    placeholder="0.00"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="salario_maximo">Salario máximo</Label>
                  <Input
                    id="salario_maximo"
                    type="number"
                    step="0.01"
                    min="0"
                    value={formData.salario_maximo ?? ''}
                    onChange={(e) =>
                      setFormData({
                        ...formData,
                        salario_maximo: e.target.value === '' ? null : Number(e.target.value),
                      })
                    }
                    placeholder="0.00"
                    className={formErrors.salario_maximo ? 'border-red-500' : ''}
                  />
                  {formErrors.salario_maximo && (
                    <p className="flex items-center gap-1 text-xs text-red-600">
                      <AlertCircle className="h-3 w-3" />
                      {formErrors.salario_maximo}
                    </p>
                  )}
                </div>
              </div>

              </section>
              <div className="sticky bottom-0 -mx-6 flex items-center justify-end gap-2 border-t bg-white px-6 pb-1 pt-4">
                <Button type="button" variant="outline" onClick={cerrarForm} disabled={saveMutation.isPending}>Cancelar</Button>
                <Button type="submit" disabled={saveMutation.isPending}>
                  {saveMutation.isPending ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Save className="h-4 w-4" />
                  )}
                  {editing ? 'Guardar cambios' : 'Crear puesto'}
                </Button>
              </div>
            </form>
      </Modal>

      <ConfirmModal
        isOpen={confirmModal.isOpen}
        title="Eliminar puesto"
        message={
          confirmModal.puesto
            ? `¿Seguro que quieres eliminar «${confirmModal.puesto.nombre}»? Si tiene empleados asignados se desactivará en su lugar.`
            : ''
        }
        type="danger"
        onConfirm={() =>
          confirmModal.puesto && deleteMutation.mutate(confirmModal.puesto.id_puesto)
        }
        onClose={() => setConfirmModal({ isOpen: false, puesto: null })}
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
      className={`rounded-md p-1.5 transition-colors ${
        danger
          ? 'text-gray-400 hover:bg-red-50 hover:text-red-600'
          : 'text-gray-400 hover:bg-gray-100 hover:text-gray-700'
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
      <Briefcase className="h-10 w-10 text-gray-300" />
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
        {mensaje || 'No se pudieron cargar los puestos'}
      </p>
      <Button variant="outline" size="sm" onClick={onReintentar}>
        Reintentar
      </Button>
    </div>
  );
}
