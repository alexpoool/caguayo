import { useState, useEffect, useMemo, useRef, useLayoutEffect, useDeferredValue } from 'react';
import type { CasosUsoProyectos } from '../application/casos-uso';
import { createPortal } from 'react-dom';
import { Button, Input, Label, DateInput, Card, CardContent, Table, TableHeader, TableBody, TableRow, TableHead, TableCell, ConfirmModal, ModalOverlay, FormModal,
  CreateButton, IconButton, MobileRecordCard,
} from '@/shared/ui/components';

import type { Etapa, EtapaCreate, EtapaUpdate } from '../domain/proyectos';
import type { Moneda } from '../domain/proyectos';
import { Trash2, Edit, ArrowLeft, Search, Layers, DollarSign, Tag, X, FileText, Users, CheckSquare, Menu } from 'lucide-react';
import toast from 'react-hot-toast';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { addYears, formatFecha, toISODateLocal} from '@/utils/fecha';
import { useMonedaContrato } from './hooks/useMonedaContrato';

type View = 'list' | 'form';

type ProyectoInfo = {
  codigo_proyecto?: string;
  codigo_solicitud?: string;
  numero?: string;
  descripcion?: string;
};

const ETAPA_FORM_ID = 'etapa-form';
const LARGO_NOMBRE_ETAPA = 150;

export function EtapasPage({ casosUso }: { casosUso: CasosUsoProyectos }) {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const proyectoId = searchParams.get('proyecto');
  const [view, setView] = useState<View>('list');

  const hoy = toISODateLocal();

  const [etapas, setEtapas] = useState<Etapa[]>([]);
  const [monedas, setMonedas] = useState<Moneda[]>([]);
  const [proyectoInfo, setProyectoInfo] = useState<ProyectoInfo | null>(null);
  const proyectoIdRef = useRef(proyectoId);

  const [editingId, setEditingId] = useState<number | null>(null);
  const [formData, setFormData] = useState<Record<string, any>>({});
  const [isSaving, setIsSaving] = useState(false);

  // Moneda del contrato de la proyecto: se usa fija y no se puede cambiar
  const { data: monedaContrato } = useMonedaContrato(casosUso, proyectoId ? Number(proyectoId) : null);
  useEffect(() => {
    if (monedaContrato) {
      setFormData(prev => ({ ...prev, id_moneda: monedaContrato }));
    }
  }, [monedaContrato]);
  const [searchTerm, setSearchTerm] = useState('');
  const deferredSearchTerm = useDeferredValue(searchTerm);
  const [detailModal, setDetailModal] = useState<{ isOpen: boolean; item: Etapa | null }>({ isOpen: false, item: null });
  const [confirmModal, setConfirmModal] = useState<{
    isOpen: boolean;
    title: string;
    message: string;
    onConfirm: () => void;
    type: 'danger' | 'warning' | 'info';
  }>({
    isOpen: false,
    title: '',
    message: '',
    onConfirm: () => {},
    type: 'danger'
  });

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadInitialData(); }, []);

  const cargarProyectoInfo = async (): Promise<ProyectoInfo | null> => {
    const id = proyectoId;
    if (!id) return null;
    try {
      const s = await casosUso.getProyectoServicio(Number(id));
      if (proyectoIdRef.current !== id) return null;
      const info: ProyectoInfo = {
        codigo_proyecto: s.codigo_proyecto,
        codigo_solicitud: s.codigo_solicitud,
        numero: s.numero,
        descripcion: s.descripcion,
      };
      setProyectoInfo(info);
      return info;
    } catch {
      if (proyectoIdRef.current === id) setProyectoInfo(null);
      return null;
    }
  };

  useEffect(() => {
    proyectoIdRef.current = proyectoId;
    setProyectoInfo(null);
    if (proyectoId) cargarProyectoInfo();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [proyectoId]);

  const [menu, setMenu] = useState<{ id: number; x: number; y: number; anchor: { top: number; left: number; right: number; bottom: number } } | null>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const MARGIN = 8;

  useLayoutEffect(() => {
    if (!menu || !menuRef.current) return;
    const m = menuRef.current.getBoundingClientRect();
    let x = menu.x;
    let y = menu.y;
    if (x + m.width > window.innerWidth - MARGIN) {
      x = Math.max(MARGIN, menu.anchor.right - m.width);
    }
    if (y + m.height > window.innerHeight - MARGIN) {
      y = Math.max(MARGIN, menu.anchor.top - m.height - 4);
    }
    if (x !== menu.x || y !== menu.y) {
      setMenu((prev) => (prev ? { ...prev, x, y } : null));
    }
  }, [menu]);

  useEffect(() => {
    if (!menu) return;
    const onDocClick = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) setMenu(null);
    };
    const onEsc = (e: KeyboardEvent) => { if (e.key === 'Escape') setMenu(null); };
    const onScrollOrResize = () => setMenu(null);
    document.addEventListener('click', onDocClick);
    document.addEventListener('keydown', onEsc);
    window.addEventListener('scroll', onScrollOrResize, true);
    window.addEventListener('resize', onScrollOrResize);
    return () => {
      document.removeEventListener('click', onDocClick);
      document.removeEventListener('keydown', onEsc);
      window.removeEventListener('scroll', onScrollOrResize, true);
      window.removeEventListener('resize', onScrollOrResize);
    };
  }, [menu]);

  const loadInitialData = async () => {
    try {
      const monedasRes = await casosUso.getMonedas(0, 100);
      setMonedas(monedasRes);
    } catch (error) { console.error('Error:', error); }
  };

  const loadEtapas = async () => {
    if (!proyectoId) return;
    try { const data = await casosUso.getEtapasByProyecto(Number(proyectoId)); setEtapas(data); }
    catch (error) { console.error('Error:', error); }
  };

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { if (view === 'list' && proyectoId) loadEtapas(); }, [view, proyectoId]);

  const handleFechaEntregaChange = (fecha_entrega: string) => {
    setFormData(prev => {
      let nuevaPago = prev.fecha_pago;
      if (fecha_entrega) {
        if (!prev.fecha_pago || prev.fecha_pago < fecha_entrega) {
          nuevaPago = addYears(fecha_entrega, 1);
        }
      } else {
        nuevaPago = '';
      }
      return { ...prev, fecha_entrega, fecha_pago: nuevaPago };
    });
  };

  const handleSave = async () => {
    setIsSaving(true);
    try {
      const fechaEntrega = formData.fecha_entrega || hoy;
      const fechaPago = formData.fecha_pago || addYears(fechaEntrega, 1);
      if (fechaPago < fechaEntrega) {
        toast.error('La fecha de pago debe ser mayor o igual a la fecha de entrega');
        return;
      }
      if (editingId) {
        const data: EtapaUpdate = {
          nombre_etapa: formData.nombre_etapa,
          fecha_entrega: fechaEntrega,
          fecha_pago: fechaPago,
          descripcion: formData.descripcion,
          valor: formData.valor ? Number(formData.valor) : undefined,
          id_moneda: monedaContrato ?? (formData.id_moneda ? Number(formData.id_moneda) : undefined),
          pagada: formData.pagada === 'true' || formData.pagada === true,
          tipo_etapa: formData.tipo_etapa || 'TAREAS'
        };
        await casosUso.updateEtapa(editingId, data);
      } else {
        const data: EtapaCreate = {
          id_proyecto_servicio: Number(proyectoId),
          nombre_etapa: formData.nombre_etapa,
          fecha_entrega: fechaEntrega,
          fecha_pago: fechaPago,
          descripcion: formData.descripcion,
          valor: formData.valor ? Number(formData.valor) : 0,
          id_moneda: monedaContrato ?? (formData.id_moneda ? Number(formData.id_moneda) : undefined),
          pagada: formData.pagada === 'true' || formData.pagada === true,
          tipo_etapa: formData.tipo_etapa || 'TAREAS'
        };
        await casosUso.createEtapa(data);
      }
      toast.success(editingId ? 'Actualizado' : 'Creado');
      setView('list');
      resetForm();
      loadEtapas();
    } catch (error: any) { toast.error(error.message || 'Error'); }
    finally { setIsSaving(false); }
  };

  const handleDelete = async (id: number, nombre: string) => {
    setConfirmModal({
      isOpen: true,
      title: '¿Eliminar etapa?',
      message: `¿Está seguro de eliminar la etapa "${nombre}"?`,
      onConfirm: async () => {
        try {
          await casosUso.deleteEtapa(id);
          toast.success('Eliminado');
          loadEtapas();
        } catch (error: any) { toast.error(error.message || 'Error'); }
      },
      type: 'danger'
    });
  };

  const handleConcluirTrabajo = async (item: Etapa) => {
    const motivo = window.prompt('Indique el motivo o referencia de la conclusión del trabajo:');
    if (!motivo?.trim()) return;
    try {
      const actualizada = await casosUso.concluirTrabajoEtapa(item.id_etapa, motivo.trim());
      toast.success('Trabajo declarado concluido y registrado en auditoría');
      await loadEtapas();
      setDetailModal({ isOpen: true, item: actualizada });
    } catch (error: any) { toast.error(error.message || 'Error'); }
  };

  const resetForm = () => { setFormData({}); setEditingId(null); };

  const openForm = (item?: Etapa) => {
    if (item) {
      setEditingId(item.id_etapa);
      setFormData({
        numero_etapa: item.numero_etapa,
        nombre_etapa: item.nombre_etapa,
        fecha_entrega: item.fecha_entrega,
        fecha_pago: item.fecha_pago || addYears(item.fecha_entrega || hoy, 1),
        descripcion: item.descripcion,
        valor: item.valor,
        id_moneda: monedaContrato ?? item.id_moneda,
        pagada: item.pagada,
        tipo_etapa: item.tipo_etapa || 'TAREAS'
      });
      setView('form');
      return;
    }

    const abrirNuevaEtapa = (info: ProyectoInfo | null) => {
      resetForm();
      setFormData({
        tipo_etapa: 'TAREAS',
        fecha_entrega: hoy,
        fecha_pago: addYears(hoy, 1),
        id_moneda: monedaContrato || '',
        nombre_etapa: (info?.descripcion || info?.codigo_proyecto || info?.codigo_solicitud || '').slice(0, LARGO_NOMBRE_ETAPA),
        descripcion: info?.descripcion || '',
      });
      setView('form');
    };

    // Si la proyecto aún no cargó, se consulta antes de abrir para que la
    // etapa nueva nazca con el nombre y la descripción del proyecto.
    if (proyectoInfo || !proyectoId) {
      abrirNuevaEtapa(proyectoInfo);
      return;
    }
    cargarProyectoInfo().then(abrirNuevaEtapa);
  };

  const filteredEtapas = useMemo(() => {
    if (!deferredSearchTerm) return etapas;
    return etapas.filter(e =>
      e.nombre_etapa?.toLowerCase().includes(deferredSearchTerm.toLowerCase()) ||
      e.descripcion?.toLowerCase().includes(deferredSearchTerm.toLowerCase()) ||
      String(e.numero_etapa).includes(deferredSearchTerm)
    );
  }, [etapas, deferredSearchTerm]);

  const getMonedaNombre = (id?: number) => {
    if (!id) return 'N/A';
    return monedas.find(m => m.id_moneda === id)?.denominacion || 'N/A';
  };

  const renderList = () => (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div className="flex items-center gap-4">
          <Button variant="outline" onClick={() => navigate('/proyectos/proyectos')} className="gap-2">
            <ArrowLeft className="h-4 w-4" />
            Proyectos
          </Button>
          <div className="p-3 bg-gradient-to-br from-brand-500 to-brand-600 rounded-xl shadow-lg animate-bounce-subtle">
            <Layers className="h-8 w-8 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Etapas</h1>
            <p className="text-gray-500 mt-1">
              {proyectoInfo ? `${proyectoInfo.codigo_proyecto || proyectoInfo.codigo_solicitud || ''} ${proyectoInfo.numero || ''}`.trim()  : 'Proyecto'} — {filteredEtapas.length} etapa{filteredEtapas.length !== 1 ? 's' : ''}
            </p>
          </div>
        </div>
        <CreateButton label="Nueva Etapa" onClick={() => openForm()} disabled={!proyectoId} />
      </div>

      {proyectoId && (
        <Card className="bg-gradient-to-r from-brand-50 to-brand-50 border-brand-200">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <Tag className="h-5 w-5 text-brand-600" />
              <div>
                <p className="text-sm text-brand-700 font-medium">Proyecto seleccionado</p>
                <p className="text-lg font-bold text-brand-900">{proyectoInfo?.codigo_proyecto || proyectoInfo?.codigo_solicitud}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      <div className="flex gap-2">
        <div className="flex-1 relative max-w-md">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 h-4 w-4" />
          <Input
            placeholder="Buscar etapas..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-10"
          />
        </div>
      </div>

      {/* Listado móvil: tarjetas en lugar de tabla ancha */}
      <div className="space-y-3 md:hidden">
        {filteredEtapas.length === 0 ? (
          <div className="rounded-xl border border-gray-200 bg-white px-4 py-12 text-center text-gray-500">
            {searchTerm
              ? 'No se encontraron etapas que coincidan con la búsqueda'
              : 'No hay etapas'}
          </div>
        ) : (
          filteredEtapas.map((item) => (
            <MobileRecordCard
              key={item.id_etapa}
              title={item.nombre_etapa || 'N/A'}
              subtitle={formatFecha(item.fecha_pago) || 'Sin fecha de pago'}
              icon={<Layers className="h-4 w-4" />}
              badges={
                item.pagada ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-green-100 px-2.5 py-0.5 text-xs font-medium text-green-800">
                    Pagada
                  </span>
                ) : (
                  <span className="inline-flex items-center rounded-full bg-yellow-100 px-2.5 py-0.5 text-xs font-medium text-yellow-800">
                    Pendiente
                  </span>
                )
              }
              fields={[
                {
                  label: 'Valor',
                  value: `$${Number(item.valor).toFixed(2)}`,
                },
                { label: 'Moneda', value: getMonedaNombre(item.id_moneda) },
                {
                  label: 'Fecha de pago',
                  value: formatFecha(item.fecha_pago) || 'N/A',
                },
              ]}
              onOpen={() => setDetailModal({ isOpen: true, item })}
              openLabel={`Ver detalle de la etapa ${item.nombre_etapa || ''}`}
              actions={
                <>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={(e) => {
                      e.stopPropagation();
                      const r = (
                        e.currentTarget as HTMLButtonElement
                      ).getBoundingClientRect();
                      setMenu(
                        menu && menu.id === item.id_etapa
                          ? null
                          : {
                              id: item.id_etapa,
                              x: r.left,
                              y: r.bottom + 4,
                              anchor: {
                                top: r.top,
                                left: r.left,
                                right: r.right,
                                bottom: r.bottom,
                              },
                            }
                      );
                    }}
                    className="gap-1 text-brand-600 border-brand-200 hover:bg-brand-50 hover:text-brand-700"
                  >
                    <Menu className="h-4 w-4" />
                    Opciones
                  </Button>
                  <IconButton
                    label="Eliminar"
                    icon={<Trash2 className="h-4 w-4" />}
                    variant="danger"
                    onClick={() =>
                      handleDelete(
                        item.id_etapa,
                        item.nombre_etapa || String(item.numero_etapa) || 'N/A'
                      )
                    }
                  />
                </>
              }
            />
          ))
        )}
      </div>

      <Card className="hidden overflow-hidden shadow-sm border-gray-200 md:block">
        <div className="overflow-x-auto">
          <Table>
            <TableHeader className="bg-gradient-to-r from-brand-50 to-brand-50">
              <TableRow>
                <TableHead>Nombre</TableHead>
                <TableHead>
                  <div className="flex items-center gap-2">
                    <DollarSign className="h-4 w-4 text-brand-600" />
                    Valor
                  </div>
                </TableHead>
                <TableHead>Moneda</TableHead>
                <TableHead>Fecha Pago</TableHead>
                <TableHead>Pagada</TableHead>
                <TableHead>Opciones</TableHead>
                <TableHead className="text-right">Acciones</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredEtapas.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7} className="text-center py-12 text-gray-500">
                    {searchTerm ? 'No se encontraron etapas que coincidan con la búsqueda' : 'No hay etapas'}
                  </TableCell>
                </TableRow>
              ) : (
                filteredEtapas.map((item) => (
                  <TableRow key={item.id_etapa} className="hover:bg-gray-50/50 transition-colors cursor-pointer" onClick={() => setDetailModal({ isOpen: true, item })}>
                    <TableCell>
                      <span className="font-medium text-gray-900">{item.nombre_etapa || 'N/A'}</span>
                    </TableCell>
                    <TableCell className="font-medium text-gray-900">
                      ${Number(item.valor).toFixed(2)}
                    </TableCell>
                    <TableCell>
                      {getMonedaNombre(item.id_moneda)}
                    </TableCell>
                    <TableCell>
                      {formatFecha(item.fecha_pago) || 'N/A'}
                    </TableCell>
                    <TableCell>
                      {item.pagada ? (
                        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                          Pagada
                        </span>
                      ) : (
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">Pendiente</span>
                      )}
                    </TableCell>
                    <TableCell onClick={(e) => e.stopPropagation()}>
                      <div className="relative inline-block">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={(e) => {
                            e.stopPropagation();
                            const r = (e.currentTarget as HTMLButtonElement).getBoundingClientRect();
                            setMenu(menu && menu.id === item.id_etapa
                              ? null
                              : { id: item.id_etapa, x: r.left, y: r.bottom + 4, anchor: { top: r.top, left: r.left, right: r.right, bottom: r.bottom } });
                          }}
                          className="gap-1 text-brand-600 border-brand-200 hover:bg-brand-50 hover:text-brand-700"
                        >
                          <Menu className="h-4 w-4" />
                        </Button>
                      </div>
                    </TableCell>
                    <TableCell className="text-right" onClick={(e) => e.stopPropagation()}>
                      <div className="flex justify-end gap-2">
                        <IconButton
                          label="Eliminar"
                          icon={<Trash2 className="h-4 w-4" />}
                          variant="danger"
                          onClick={() =>
                            handleDelete(
                              item.id_etapa,
                              item.nombre_etapa ||
                                String(item.numero_etapa) ||
                                'N/A'
                            )
                          }
                        />
                      </div>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </div>
      </Card>
    </div>
  );

  const renderForm = () => (
    <form
      id={ETAPA_FORM_ID}
      onSubmit={(e) => { e.preventDefault(); handleSave(); }}
      className="p-4 md:p-6"
    >
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <Label className="text-sm font-medium">Tipo de etapa</Label>
              <select
                className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white"
                value={formData.tipo_etapa || 'TAREAS'}
                onChange={(e: any) => setFormData({ ...formData, tipo_etapa: e.target.value })}
              >
                <option value="TAREAS">Tareas</option>
                <option value="CERTIFICACIONES">Certificaciones</option>
              </select>
            </div>
            <div>
              <Label className="text-sm font-medium">Nombre Etapa</Label>
              <Input value={formData.nombre_etapa || ''} onChange={(e: any) => setFormData({...formData, nombre_etapa: e.target.value})} className="mt-1" placeholder="Nombre de la etapa" />
            </div>
            <div>
              <Label className="text-sm font-medium">Fecha Entrega</Label>
              <DateInput
                className="mt-1 focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
                value={formData.fecha_entrega || hoy}
                onChange={(fecha_entrega) => handleFechaEntregaChange(fecha_entrega)}
              />
            </div>
            <div>
              <Label className="text-sm font-medium">Fecha Pago</Label>
              <DateInput
                className="mt-1 focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
                value={formData.fecha_pago || addYears(formData.fecha_entrega || hoy, 1)}
                onChange={(fecha_pago) => setFormData({...formData, fecha_pago})}
              />
            </div>
            <div>
              <Label className="text-sm font-medium">Valor</Label>
              <Input type="number" step="0.01" value={formData.valor || ''} onChange={(e: any) => setFormData({...formData, valor: e.target.value})} className="mt-1" placeholder="0.00" />
            </div>
            <div>
              <Label className="text-sm font-medium">Moneda</Label>
              <select
                className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white disabled:bg-gray-50 disabled:text-gray-600 disabled:cursor-not-allowed"
                value={formData.id_moneda || ''}
                disabled={!!monedaContrato}
                onChange={(e: any) => setFormData({...formData, id_moneda: e.target.value})}
              >
                <option value="">Seleccionar moneda</option>
                {monedas.map(m => <option key={m.id_moneda} value={m.id_moneda}>{m.denominacion}</option>)}
              </select>
              {monedaContrato && (
                <p className="mt-1 text-xs text-gray-500">Moneda del contrato (no se puede cambiar)</p>
              )}
            </div>
            <div className="md:col-span-2">
              <Label className="text-sm font-medium">Descripción</Label>
              <Input value={formData.descripcion || ''} onChange={(e: any) => setFormData({...formData, descripcion: e.target.value})} className="mt-1" placeholder="Descripción de la etapa" />
            </div>
          </div>
      </form>
  );

  return (
    <div className="p-4 md:p-6">
      {renderList()}

      <FormModal
        isOpen={view === 'form'}
        onClose={() => { setView('list'); resetForm(); }}
        title={editingId ? 'Editar Etapa' : 'Nueva Etapa'}
        subtitle="Complete los datos de la etapa"
        icon={<Layers className="h-6 w-6" />}
        size="lg"
        footer={
          <>
            <Button
              type="button"
              variant="outline"
              onClick={() => { setView('list'); resetForm(); }}
              disabled={isSaving}
            >
              Cancelar
            </Button>
            <Button
              type="submit"
              form={ETAPA_FORM_ID}
              disabled={isSaving}
              isLoading={isSaving}
              className="gap-2 bg-gradient-to-r from-brand-500 to-brand-600 hover:from-brand-600 hover:to-brand-700 text-white shadow-lg hover:shadow-xl transition-all duration-300"
            >
              Guardar
            </Button>
          </>
        }
      >
        {renderForm()}
      </FormModal>

      <ConfirmModal
        isOpen={confirmModal.isOpen}
        title={confirmModal.title}
        message={confirmModal.message}
        type={confirmModal.type}
        onConfirm={() => confirmModal.onConfirm()}
        onClose={() => setConfirmModal({ ...confirmModal, isOpen: false })}
      />

      {detailModal.isOpen && detailModal.item && (
        <ModalOverlay
          isOpen={true}
          onClose={() => setDetailModal({ isOpen: false, item: null })}
        >
          <div className="bg-white shadow-2xl max-w-lg w-full max-h-[100dvh] overflow-auto animate-scale-in sm:max-h-[90dvh] sm:rounded-2xl">
            <div className="p-4 md:p-6 border-b border-gray-200 bg-gradient-to-r from-brand-50 to-brand-50">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-gradient-to-br from-brand-500 to-brand-600 text-white shadow-lg">
                    <Layers className="h-7 w-7" />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="text-2xl font-bold text-gray-900">{detailModal.item.nombre_etapa || `Etapa ${detailModal.item.numero_etapa || ''}`}</h3>
                      <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                        detailModal.item.tipo_etapa === 'CERTIFICACIONES'
                          ? 'bg-brand-100 text-brand-800'
                          : 'bg-brand-100 text-brand-800'
                      }`}>
                        {detailModal.item.tipo_etapa === 'CERTIFICACIONES' ? 'Certificaciones' : 'Tareas'}
                      </span>
                    </div>
                    <p className="text-sm text-gray-500">Nº {detailModal.item.numero_etapa || 'N/A'}</p>
                  </div>
                </div>
                <button onClick={() => setDetailModal({ isOpen: false, item: null })} className="p-2 hover:bg-gray-200 rounded-full transition-colors">
                  <X className="h-6 w-6 text-gray-500" />
                </button>
              </div>
            </div>
            <div className="p-4 md:p-6 space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="bg-gradient-to-br from-brand-50 to-brand-50 p-4 rounded-xl border border-brand-100">
                  <p className="text-xs text-brand-600 uppercase tracking-wider mb-1">Valor</p>
                  <p className="font-bold text-gray-900 text-xl">${Number(detailModal.item.valor).toFixed(2)}</p>
                </div>
                <div className="bg-gradient-to-br from-green-50 to-emerald-50 p-4 rounded-xl border border-green-100">
                  <p className="text-xs text-green-600 uppercase tracking-wider mb-1">Estado Pago</p>
                  {detailModal.item.pagada ? (
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">Pagada</span>
                  ) : (
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">Pendiente</span>
                  )}
                </div>
                <div className="bg-gray-50 p-4 rounded-xl">
                  <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Moneda</p>
                  <p className="font-bold text-gray-900">{getMonedaNombre(detailModal.item.id_moneda)}</p>
                </div>
                <div className="bg-gray-50 p-4 rounded-xl">
                  <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Número Etapa</p>
                  <p className="font-bold text-gray-900">{detailModal.item.numero_etapa || 'N/A'}</p>
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="bg-gradient-to-br from-brand-50 to-brand-50 p-4 rounded-xl border border-brand-100">
                  <p className="text-xs text-brand-600 uppercase tracking-wider mb-1">Fecha Entrega</p>
                  <p className="font-bold text-gray-900">{formatFecha(detailModal.item.fecha_entrega) || 'N/A'}</p>
                </div>
                <div className="bg-gradient-to-br from-brand-50 to-brand-50 p-4 rounded-xl border border-brand-100">
                  <p className="text-xs text-brand-600 uppercase tracking-wider mb-1">Fecha Pago</p>
                  <p className="font-bold text-gray-900">{formatFecha(detailModal.item.fecha_pago) || 'N/A'}</p>
                </div>
              </div>
              {detailModal.item.descripcion && (
                <div className="bg-gray-50 p-4 rounded-xl">
                  <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Descripción</p>
                  <p className="text-gray-700">{detailModal.item.descripcion}</p>
                </div>
              )}
            </div>
            <div className="p-4 md:p-6 border-t border-gray-200 bg-gray-50 flex justify-end gap-3 flex-wrap">
 {!detailModal.item.trabajo_concluido && (
                <button
                  onClick={() => handleConcluirTrabajo(detailModal.item!)}
                  className="px-4 py-2 text-white bg-gradient-to-r from-green-600 to-emerald-600 rounded-xl hover:from-green-700 hover:to-emerald-700 transition-all font-medium text-sm"
                >
                  Declarar trabajo concluido
                </button>
              )}
                           {detailModal.item.tipo_etapa === 'CERTIFICACIONES' ? (
                <button onClick={() => navigate(`/proyectos/certificaciones?etapa=${detailModal.item!.id_etapa}`)} className="px-4 py-2 text-white bg-gradient-to-r from-brand-500 to-brand-600 rounded-xl hover:from-brand-600 hover:to-brand-700 transition-all font-medium text-sm">Certificaciones</button>
              ) : (
                <button onClick={() => navigate(`/proyectos/tareas-etapa?etapa=${detailModal.item!.id_etapa}`)} className="px-4 py-2 text-white bg-gradient-to-r from-brand-500 to-brand-600 rounded-xl hover:from-brand-600 hover:to-brand-700 transition-all font-medium text-sm">Tareas</button>
              )}
              <button onClick={() => navigate(`/proyectos/realizadores?etapa=${detailModal.item!.id_etapa}`)} className="px-4 py-2 text-white bg-gradient-to-r from-brand-500 to-brand-600 rounded-xl hover:from-brand-600 hover:to-brand-700 transition-all font-medium text-sm">Realizadores</button>
              <button onClick={() => navigate(`/proyectos/ofertas?etapa=${detailModal.item!.id_etapa}`)} className="px-4 py-2 text-white bg-gradient-to-r from-amber-500 to-orange-600 rounded-xl hover:from-amber-600 hover:to-orange-700 transition-all font-medium text-sm">Ofertas</button>
              <button onClick={() => navigate(`/proyectos/pre-facturas?etapa=${detailModal.item!.id_etapa}`)} className="px-4 py-2 text-white bg-gradient-to-r from-brand-500 to-brand-600 rounded-xl hover:from-brand-600 hover:to-brand-700 transition-all font-medium text-sm">Pre-facturas</button>
              <button onClick={() => navigate(`/proyectos/facturas-servicio?etapa=${detailModal.item!.id_etapa}`)} className="px-4 py-2 text-white bg-gradient-to-r from-brand-500 to-brand-600 rounded-xl hover:from-brand-600 hover:to-brand-700 transition-all font-medium text-sm">Facturas</button>
              <button onClick={() => setDetailModal({ isOpen: false, item: null })} className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-xl hover:bg-gray-50 transition-colors font-medium text-sm">Cerrar</button>
            </div>
          </div>
        </ModalOverlay>
      )}

      {menu && (() => {
        const et = etapas.find(e => e.id_etapa === menu.id);
        const go = (path: string) => { setMenu(null); navigate(path); };
        return createPortal(
          <div
            ref={menuRef}
            className="fixed z-[100] w-52 rounded-xl border border-gray-200 bg-white shadow-xl py-1 animate-fade-in max-h-[70vh] overflow-y-auto"
            style={{ top: menu.y, left: menu.x }}
          >
            {et?.tipo_etapa === 'CERTIFICACIONES' ? (
              <button onClick={() => go(`/proyectos/certificaciones?etapa=${menu.id}`)} className="w-full flex items-center gap-2 px-3 py-2 text-sm text-gray-700 hover:bg-brand-50 hover:text-brand-700">
                <FileText className="h-4 w-4 text-brand-600" />
                Certificaciones
              </button>
            ) : (
              <button onClick={() => go(`/proyectos/tareas-etapa?etapa=${menu.id}`)} className="w-full flex items-center gap-2 px-3 py-2 text-sm text-gray-700 hover:bg-brand-50 hover:text-brand-700">
                <CheckSquare className="h-4 w-4 text-brand-600" />
                Tareas
              </button>
            )}
            <button onClick={() => go(`/proyectos/realizadores?etapa=${menu.id}`)} className="w-full flex items-center gap-2 px-3 py-2 text-sm text-gray-700 hover:bg-brand-50 hover:text-brand-700">
              <Users className="h-4 w-4 text-brand-600" />
              Realizadores
            </button>
            <button onClick={() => go(`/proyectos/ofertas?etapa=${menu.id}`)} className="w-full flex items-center gap-2 px-3 py-2 text-sm text-gray-700 hover:bg-amber-50 hover:text-amber-700">
              <FileText className="h-4 w-4 text-amber-600" />
              Oferta
            </button>
            <button onClick={() => go(`/proyectos/pre-facturas?etapa=${menu.id}`)} className="w-full flex items-center gap-2 px-3 py-2 text-sm text-gray-700 hover:bg-brand-50 hover:text-brand-700">
              <FileText className="h-4 w-4 text-brand-600" />
              Pre-factura
            </button>
            <button onClick={() => go(`/proyectos/facturas-servicio?etapa=${menu.id}`)} className="w-full flex items-center gap-2 px-3 py-2 text-sm text-gray-700 hover:bg-brand-50 hover:text-brand-700">
              <FileText className="h-4 w-4 text-brand-600" />
              Factura
            </button>
            <div className="my-1 border-t border-gray-100" />
            <button onClick={() => { if (et) { setMenu(null); openForm(et); } }} className="w-full flex items-center gap-2 px-3 py-2 text-sm text-gray-700 hover:bg-green-50 hover:text-green-700">
              <Edit className="h-4 w-4 text-green-600" />
              Editar
            </button>
          </div>,
          document.body
        );
      })()}
    </div>
  );
}
