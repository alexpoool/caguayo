import { useState, useEffect, useMemo, useRef } from 'react';
import type { CasosUsoProyectos } from '../application/casos-uso';
import type { AuditoriaDocumental } from '@/types/servicio';
import { useAuth } from '@/shared/ui/auth';
import { useQueryClient } from '@tanstack/react-query';
import { Button, Input, Label, DateInput, Card, Table, TableHeader, TableBody, TableRow, TableHead, TableCell, ConfirmModal, ModalOverlay, FormModal,
  CreateButton, IconButton, MobileRecordCard,
} from '@/shared/ui/components';
import { SignToggle } from '@/shared/ui/components/SignToggle';

import type { Etapa, TareaEtapa, ItemFacturaServicio, Certificacion, Oferta, OfertaCreate, OfertaUpdate, ItemOferta, FacturaServicio } from '../domain/proyectos';
import type { Cuenta, Cliente } from '../domain/proyectos';
import type { Moneda } from '../domain/proyectos';
import { Trash2, Edit, ArrowLeft, Search, FileText, X, Eye, DollarSign, Hash, ChevronDown, Printer, ListChecks, Loader2, CheckCircle2, XCircle, History } from 'lucide-react';
import { getFacturaServicioDocument } from './facturaDocumento';
import toast from 'react-hot-toast';
import { useNavigate, useSearchParams, useLocation } from 'react-router-dom';

import { formatCifra } from '@/utils/decimal';
import { useInfiniteList } from '@/shared/ui/hooks/useInfiniteList';
import { fetchCatalogInBatches } from './utils/paginated-cache';
import { useMonedaContratoDeEtapa } from './hooks/useMonedaContrato';
import { formatFecha, toISODateLocal} from '@/utils/fecha';

type View = 'list' | 'form';

const OFERTA_FORM_ID = 'oferta-form';

function SearchSelect({
  label,
  placeholder,
  items,
  selectedId,
  getLabel,
  getId,
  onSelect,
  disabled = false,
}: {
  label: string;
  placeholder: string;
  items: any[];
  selectedId: number | null;
  getLabel: (item: any) => string;
  getId: (item: any) => number;
  onSelect: (id: number | null) => void;
  disabled?: boolean;
}) {
  const [search, setSearch] = useState('');
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener('mousedown', handleClick);
    return () => document.removeEventListener('mousedown', handleClick);
  }, []);

  const filtered = search
    ? items.filter(i => getLabel(i).toLowerCase().includes(search.toLowerCase()))
    : items;

  const selectedItem = selectedId ? items.find(i => getId(i) === selectedId) : null;

  return (
    <div className="relative" ref={ref}>
      <Label className="text-sm font-medium">{label}</Label>
      {selectedItem ? (
        <div className="mt-1 flex items-center gap-2 px-3 py-2 bg-brand-50 border border-brand-200 rounded-lg">
          <span className="flex-1 text-sm text-brand-800 font-medium truncate">{getLabel(selectedItem)}</span>
          {!disabled && (
            <button onClick={() => { onSelect(null); setSearch(''); }} className="p-0.5 hover:bg-brand-200 rounded">
              <X className="h-3.5 w-3.5 text-brand-600" />
            </button>
          )}
        </div>
      ) : (
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 h-4 w-4" />
          <input
            className="w-full mt-1 pl-9 pr-8 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none text-sm bg-white"
            placeholder={placeholder}
            value={search}
            onChange={(e) => { setSearch(e.target.value); setOpen(true); }}
            onFocus={() => setOpen(true)}
            disabled={disabled}
          />
          <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 h-4 w-4 pointer-events-none" />
        </div>
      )}
      {open && !selectedItem && filtered.length > 0 && (
        <div className="absolute z-10 w-full mt-1 bg-white border border-gray-300 rounded-lg shadow-lg max-h-48 overflow-y-auto">
          {filtered.slice(0, 20).map(item => (
            <button
              key={getId(item)}
              className="w-full text-left px-3 py-2 text-sm hover:bg-brand-50 flex items-center gap-2"
              onClick={() => { onSelect(getId(item)); setSearch(''); setOpen(false); }}
            >
              <span className="truncate">{getLabel(item)}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

const mapOfertaItems = (items: ItemOferta[]): ItemFacturaServicio[] =>
  items.map(oi => ({
    id_item_factura_servicio: oi.id_item_oferta,
    id_factura_servicio: oi.id_oferta,
    id_tarea_etapa: oi.id_tarea_etapa,
    codigo_extendido: oi.codigo_extendido,
    concepto: oi.concepto,
    unidad_medida: oi.unidad_medida,
    cantidad: oi.cantidad,
    precio: oi.precio,
    ajuste_porciento: oi.ajuste_porciento,
    ajuste_valor: oi.ajuste_valor,
  }));

const toFacturaDoc = (o: Oferta): FacturaServicio => ({
  id_factura_servicio: o.id_oferta,
  id_etapa: o.id_etapa,
  id_certificacion: o.id_certificacion,
  alcance: o.alcance,
  codigo_factura: o.codigo_oferta,
  id_moneda: o.id_moneda,
  fecha: o.fecha,
  descripcion: o.descripcion,
  importe: o.importe,
  pagado: 0,
  observaciones: o.observaciones,
  cuenta_factura: o.cuenta_factura,
  id_usuario: o.id_usuario,
  estado: o.estado,
});

export function OfertasPage({ casosUso }: { casosUso: CasosUsoProyectos }) {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const etapaParam = searchParams.get('etapa');
  const solicitudParam = searchParams.get('solicitud');
  const [view, setView] = useState<View>('list');

  const [solicitudes, setSolicitudes] = useState<any[]>([]);
  const [etapas, setEtapas] = useState<Etapa[]>([]);
  const [etapasSolicitud, setEtapasSolicitud] = useState<Etapa[]>([]);
  const [cargandoEtapasSolicitud, setCargandoEtapasSolicitud] = useState<boolean>(() => Boolean(solicitudParam));
  const [monedas, setMonedas] = useState<Moneda[]>([]);
  const monedasPorId = useMemo(
    () => new Map(monedas.map((m) => [m.id_moneda, m])),
    [monedas],
  );
  const [currentEtapa, setCurrentEtapa] = useState<Etapa | null>(null);

  const loadMoreRef = useRef<HTMLDivElement>(null);

  const queryClient = useQueryClient();

  const {
    items: ofertas,
    total: totalOfertas,
    isLoading: isLoadingOfertas,
    isFetchingMore,
    refresh,
    hasMore,
    loadMore,
    searchTerm,
    setSearch: setSearchTerm,
  } = useInfiniteList<Oferta>({
    queryKeyBase: 'ofertas',
    queryFn: (skip, limit, search, onTotal) =>
      casosUso.getOfertas(skip, limit, undefined, onTotal, search),
    extraQueryKeyParams: [etapaParam, solicitudParam],
  });

  useEffect(() => {
    if (!hasMore || isFetchingMore) return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting && hasMore) {
          loadMore();
        }
      },
      { threshold: 0.1 },
    );
    if (loadMoreRef.current) observer.observe(loadMoreRef.current);
    return () => observer.disconnect();
  }, [hasMore, isFetchingMore, loadMore]);

  const [selectedSolicitudId, setSelectedSolicitudId] = useState<number | null>(solicitudParam ? Number(solicitudParam) : null);
  const [selectedEtapaId, setSelectedEtapaId] = useState<number | null>(etapaParam ? Number(etapaParam) : null);

  const [editingId, setEditingId] = useState<number | null>(null);
  const [isVersioning, setIsVersioning] = useState(false);
  const [formData, setFormData] = useState<Record<string, any>>({});
  const [isSaving, setIsSaving] = useState(false);

  // Moneda del contrato de la etapa seleccionada: fija, no se puede cambiar
  const { data: monedaContrato } = useMonedaContratoDeEtapa(casosUso, selectedEtapaId);
  useEffect(() => {
    if (monedaContrato) setFormData(prev => ({ ...prev, id_moneda: monedaContrato }));
  }, [monedaContrato]);

  const [filtroEtapa] = useState<number | null>(etapaParam ? Number(etapaParam) : null);
  const [detailModal, setDetailModal] = useState<{ isOpen: boolean; item: Oferta | null }>({ isOpen: false, item: null });
  const [auditEntries, setAuditEntries] = useState<AuditoriaDocumental[]>([]);
  const [auditModalOpen, setAuditModalOpen] = useState(false);

  useEffect(() => {
    if (searchParams.has('_')) {
      setView('list');
      setEditingId(null);
      navigate(location.pathname, { replace: true });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams]);

  const [confirmModal, setConfirmModal] = useState<{
    isOpen: boolean;
    title: string;
    message: string;
    onConfirm: () => void;
    type: 'danger' | 'warning' | 'info';
    confirmText?: string;
  }>({
    isOpen: false,
    title: '',
    message: '',
    onConfirm: () => { },
    type: 'danger'
  });

  const [confirmarOfertaModal, setConfirmarOfertaModal] = useState<{ isOpen: boolean; item: Oferta | null }>({
    isOpen: false,
    item: null
  });

  const [tareasDeEtapa, setTareasDeEtapa] = useState<TareaEtapa[]>([]);
  const [selectedTareas, setSelectedTareas] = useState<number[]>([]);
  const [tareaModifiers, setTareaModifiers] = useState<Record<number, { cantidad: number; precio: number; ajuste_porciento: number; ajuste_valor: number }>>({});
  const [certificacionesDeEtapa, setCertificacionesDeEtapa] = useState<Certificacion[]>([]);
  const [selectedCertificacion, setSelectedCertificacion] = useState<number | null>(null);
  const [certAjustePorciento, setCertAjustePorciento] = useState<number>(0);
  const [certAjusteValor, setCertAjusteValor] = useState<number>(0);

  const [cuentasDependencia, setCuentasDependencia] = useState<any[]>([]);
  const { user } = useAuth();
  const dependenciaId = user?.dependencia?.id_dependencia;

  useEffect(() => {
    if (dependenciaId) {
      casosUso.getCuentasByDependencia(dependenciaId)
        .then(setCuentasDependencia)
        .catch(() => {
          setCuentasDependencia([]);
          toast.error('Error al cargar cuentas de la dependencia');
        });
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dependenciaId]);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadInitialData(); }, []);

  useEffect(() => {
    if (solicitudParam) {
      loadEtapasBySolicitud(Number(solicitudParam));
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [solicitudParam]);

  useEffect(() => {
    if (selectedEtapaId) {
      const etapa = etapas.find(e => e.id_etapa === selectedEtapaId);
      if (etapa?.tipo_etapa === 'CERTIFICACIONES') {
        setTareasDeEtapa([]);
        casosUso.getCertificacionesByEtapa(selectedEtapaId)
          .then(setCertificacionesDeEtapa)
          .catch(() => setCertificacionesDeEtapa([]));
      } else {
        setFormData(prev => ({ ...prev, descripcion: etapa?.descripcion || '' }));
        setCertificacionesDeEtapa([]);
        setSelectedCertificacion(null);
        setCertAjustePorciento(0);
        setCertAjusteValor(0);
        casosUso.getTareasByEtapa(selectedEtapaId)
          .then(setTareasDeEtapa)
          .catch(() => setTareasDeEtapa([]));
      }
    } else {
      setTareasDeEtapa([]);
      setSelectedTareas([]);
      setCertificacionesDeEtapa([]);
      setSelectedCertificacion(null);
      setCertAjustePorciento(0);
      setCertAjusteValor(0);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedEtapaId, etapas]);

  useEffect(() => {
    if (selectedCertificacion) {
      const cert = certificacionesDeEtapa.find(c => c.id_certificacion === selectedCertificacion);
      if (cert) {
        setFormData(prev => ({
          ...prev,
          importe: cert.a_cobrar,
          descripcion: [cert.constructor, cert.obra, cert.objeto_obra].filter(Boolean).join(', ')
        }));
      }
    }
  }, [selectedCertificacion, certificacionesDeEtapa]);

  const loadInitialData = async () => {
    try {
      const [monedasRes, solicitudesRes, etapasRes] = await Promise.all([
        fetchCatalogInBatches(queryClient, ['proyectos', 'monedas'], (skip, limit) => casosUso.getMonedas(skip, limit)),
        fetchCatalogInBatches(queryClient, ['proyectos', 'solicitudes'], (skip, limit) => casosUso.getProyectosServicio(skip, limit)),
        fetchCatalogInBatches(queryClient, ['proyectos', 'etapas'], (skip, limit) => casosUso.getAllEtapas(skip, limit))
      ]);
      setMonedas(monedasRes);
      setSolicitudes(solicitudesRes);
      setEtapas(etapasRes);
      if (etapaParam) {
        const etapaData = await casosUso.getEtapa(Number(etapaParam));
        setCurrentEtapa(etapaData);
      }
    } catch (error) { console.error('Error:', error); }
  };

  const loadEtapasBySolicitud = async (solicitudId: number) => {
    setCargandoEtapasSolicitud(true);
    try {
      const etapasData = await casosUso.getEtapasByProyecto(solicitudId);
      setEtapasSolicitud(etapasData);
    } catch (error) { console.error('Error:', error); setEtapasSolicitud([]); }
    finally { setCargandoEtapasSolicitud(false); }
  };

  useEffect(() => {
    if (solicitudParam && view === 'list') {
      loadEtapasBySolicitud(Number(solicitudParam));
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [view, solicitudParam]);

  const handleSave = async () => {
    setIsSaving(true);
    try {
      const etapa = selectedEtapaId ? etapas.find(e => e.id_etapa === selectedEtapaId) : null;
      const esCertificaciones = etapa?.tipo_etapa === 'CERTIFICACIONES';

      if (solicitudParam && !selectedEtapaId) {
        toast.error('Esta solicitud no tiene etapas. Cree una etapa primero.');
        return;
      }

      if (esCertificaciones) {
        if (certificacionesDeEtapa.length === 0) {
          toast.error('No hay certificaciones registradas para esta etapa');
          return;
        }
        if (!selectedCertificacion) {
          toast.error('Debe seleccionar una certificación');
          return;
        }
      } else {
        if (tareasDeEtapa.length === 0) {
          toast.error('No hay tareas registradas para esta etapa');
          return;
        }
        if (selectedTareas.length === 0) {
          toast.error('Debe seleccionar al menos una tarea');
          return;
        }
      }

      if (etapa && etapa.valor > 0) {
        let importeCalculado = 0;
        if (esCertificaciones && selectedCertificacion) {
          const cert = certificacionesDeEtapa.find(c => c.id_certificacion === selectedCertificacion);
          if (cert) importeCalculado = Number(cert.a_cobrar);
        } else if (selectedTareas.length > 0) {
          importeCalculado = selectedTareas.reduce((sum, tareaId) => {
            const tarea = tareasDeEtapa.find(t => t.id_tarea_etapa === tareaId);
            if (!tarea) return sum;
            const mod = tareaModifiers[tareaId];
            const cant = mod?.cantidad ?? Number(tarea.cantidad || 0);
            const prec = mod?.precio ?? Number(tarea.precio_ajustado || 0);
            return sum + (cant * prec);
          }, 0);
        }
        if (importeCalculado > Number(etapa.valor)) {
          toast.error(`El importe de la oferta (${formatCifra(importeCalculado)}) no puede ser mayor al valor de la etapa (${formatCifra(etapa.valor)})`);
          return;
        }
      }
      const modifiers = Object.keys(tareaModifiers).length > 0 ? { tarea_modifiers: tareaModifiers } : {};
      const certAjustes = esCertificaciones ? { ajuste_porciento: certAjustePorciento, ajuste_valor: certAjusteValor } : {};

      if (editingId && !formData.motivo?.trim()) {
        toast.error('Indique el motivo del cambio para dejarlo registrado en la trazabilidad.');
        return;
      }

      if (editingId) {
        const data: OfertaUpdate = {
          id_etapa: formData.id_etapa ? Number(formData.id_etapa) : undefined,
          id_certificacion: selectedCertificacion || undefined,
          alcance: 'TOTAL',
          id_moneda: monedaContrato ?? (formData.id_moneda ? Number(formData.id_moneda) : undefined),
          fecha: formData.fecha,
          descripcion: formData.descripcion,
          observaciones: formData.observaciones,
          motivo: formData.motivo,
          cuenta_factura: formData.cuenta_factura || undefined,
          tareas_seleccionadas: selectedTareas.length > 0 ? selectedTareas : undefined
        };
        if (isVersioning) {
          await casosUso.crearNuevaVersionOferta(editingId, { ...data, ...modifiers, ...certAjustes });
        } else {
          await casosUso.updateOferta(editingId, { ...data, ...modifiers, ...certAjustes });
        }
      } else {
        const data: OfertaCreate = {
          id_etapa: selectedEtapaId || (etapaParam ? Number(etapaParam) : undefined),
          id_certificacion: selectedCertificacion || undefined,
          alcance: 'TOTAL',
          id_moneda: monedaContrato ?? (formData.id_moneda ? Number(formData.id_moneda) : undefined),
          fecha: formData.fecha || toISODateLocal(),
          descripcion: formData.descripcion,
          observaciones: formData.observaciones,
          cuenta_factura: formData.cuenta_factura || undefined,
          tareas_seleccionadas: selectedTareas
        };
        await casosUso.createOferta({ ...data, ...modifiers, ...certAjustes });
      }
      toast.success(isVersioning ? 'Nueva versión propuesta; requiere aprobación' : editingId ? 'Actualizado' : 'Creado');
      setView('list');
      resetForm();
      refresh();
    } catch (error: any) { toast.error(error.message || 'Error'); }
    finally { setIsSaving(false); }
  };

  const handleDelete = async (item: Oferta) => {
    setConfirmModal({
      isOpen: true,
      title: '¿Cancelar oferta?',
      message: `¿Está seguro de cancelar la oferta "${item.codigo_oferta || 'Sin código'}"?`,
      onConfirm: async () => {
        try {
          await casosUso.deleteOferta(item.id_oferta);
          toast.success('Oferta cancelada');
          refresh();
        } catch (error: any) { toast.error(error.message || 'Error'); }
      },
      type: 'danger'
    });
  };

  const handleAccept = (item: Oferta) => {
    if (item.estado !== 'PENDIENTE' && item.estado !== 'BORRADOR') return;
    setConfirmModal({
      isOpen: true,
      title: '¿Aceptar oferta?',
      message: 'La aceptación congelará esta versión. Después podrá generarse una única prefactura o factura completa.',
      confirmText: 'Aceptar oferta',
      type: 'info',
      onConfirm: async () => {
        try {
          await casosUso.aceptarOferta(item.id_oferta);
          toast.success('Oferta aceptada y versión registrada');
          refresh();
        } catch (error: any) { toast.error(error.message || 'Error'); }
      },
    });
  };

  const handleViewAudit = async (item: Oferta) => {
    try {
      const entries = await casosUso.obtenerAuditoriaDocumental('OFERTA', item.id_oferta);
      setAuditEntries(entries);
      setAuditModalOpen(true);
    } catch (error: any) {
      toast.error(error.message || 'No se pudo cargar el historial');
    }
  };

  const handleReject = async (item: Oferta) => {
    const motivo = window.prompt('Indique el motivo del rechazo de la oferta:');
    if (!motivo?.trim()) return;
    try {
      await casosUso.rechazarOferta(item.id_oferta, motivo.trim());
      toast.success('Oferta rechazada y motivo registrado');
      refresh();
    } catch (error: any) { toast.error(error.message || 'Error'); }
  };

  const handleConfirm = (item: Oferta) => {
    if (item.estado !== 'ACEPTADA' || item.documento_emitido) return;
    setConfirmarOfertaModal({ isOpen: true, item });
  };

  const ejecutarConfirmarOferta = async (tipo: 'FACTURA' | 'PREFACTURA') => {
    const item = confirmarOfertaModal.item;
    if (!item) return;
    setConfirmarOfertaModal({ isOpen: false, item: null });
    try {
      await casosUso.confirmarOferta(item.id_oferta, tipo);
      toast.success(tipo === 'PREFACTURA' ? 'Oferta confirmada como Pre-factura' : 'Oferta confirmada como Factura');
      refresh();
      queryClient.invalidateQueries({ queryKey: ['facturas-servicio'] });
    } catch (error: any) { toast.error(error.message || 'Error'); }
  };

  const resetForm = () => {
    setFormData({ fecha: toISODateLocal() });
    setEditingId(null);
    setIsVersioning(false);
    setTareasDeEtapa([]);
    setSelectedTareas([]);
    setSelectedCertificacion(null);
    setCertAjustePorciento(0);
    setCertAjusteValor(0);
    if (!etapaParam && !solicitudParam) {
      setSelectedSolicitudId(null);
      setSelectedEtapaId(null);
    }
  };

  const openForm = async (item?: Oferta, versioning = false) => {
    setIsVersioning(Boolean(item && versioning));
    if (item) {
      setEditingId(item.id_oferta);
      setFormData({
        codigo_oferta: item.codigo_oferta,
        id_moneda: item.id_moneda,
        fecha: item.fecha,
        descripcion: item.descripcion,
        observaciones: item.observaciones,
        motivo: '',
        cuenta_factura: item.cuenta_factura || ''
      });
      setSelectedCertificacion(item.id_certificacion ?? null);
      if (item.id_etapa) {
        setSelectedEtapaId(item.id_etapa);
        try {
          const etapaOferta = etapas.find(e => e.id_etapa === item.id_etapa);
          if (etapaOferta?.tipo_etapa === 'CERTIFICACIONES') {
            const certificaciones = await casosUso.getCertificacionesByEtapa(item.id_etapa);
            setCertificacionesDeEtapa(certificaciones);
            setTareasDeEtapa([]);
            setSelectedTareas([]);
          } else {
            const [tareas, ofertaItems] = await Promise.all([
              casosUso.getTareasByEtapa(item.id_etapa),
              casosUso.getItemsByOferta(item.id_oferta)
            ]);
            setTareasDeEtapa(tareas);
            setSelectedTareas(ofertaItems.map((fi: ItemOferta) => fi.id_tarea_etapa).filter((id): id is number => id != null));
          }
        } catch (e) {
          console.error('Error loading offer details:', e);
        }
      }
    } else {
      resetForm();
      if (etapaParam) {
        setSelectedEtapaId(Number(etapaParam));
        if (currentEtapa) {
          setFormData(prev => ({
            ...prev,
            id_moneda: currentEtapa.id_moneda,
            descripcion: currentEtapa.descripcion || ''
          }));
        }
        const etapa = etapas.find(e => e.id_etapa === Number(etapaParam));
        if (etapa?.tipo_etapa === 'CERTIFICACIONES') {
          casosUso.getCertificacionesByEtapa(Number(etapaParam))
            .then(setCertificacionesDeEtapa)
            .catch(() => setCertificacionesDeEtapa([]));
        } else {
          casosUso.getTareasByEtapa(Number(etapaParam))
            .then(setTareasDeEtapa)
            .catch(() => setTareasDeEtapa([]));
        }
      } else if (solicitudParam) {
        const etapa = etapasSolicitud.find(e => e.id_proyecto_servicio === Number(solicitudParam));
        if (etapa) {
          setSelectedEtapaId(etapa.id_etapa);
          setFormData(prev => ({
            ...prev,
            id_moneda: etapa.id_moneda,
            descripcion: etapa.descripcion || ''
          }));
        }
      }
    }
    setView('form');
  };

  const handleSelectSolicitud = (id: number | null) => {
    setSelectedSolicitudId(id);
    setSelectedEtapaId(null);
    setSelectedTareas([]);
    if (id) loadEtapasBySolicitud(id);
  };

  const handleSelectEtapa = (id: number | null) => {
    setSelectedTareas([]);
    setSelectedCertificacion(null);
    setCertAjustePorciento(0);
    setCertAjusteValor(0);
    setSelectedEtapaId(id);
    if (id) {
      const etapa = etapas.find(e => e.id_etapa === id);
      if (etapa?.id_moneda) {
        setFormData(prev => ({ ...prev, id_moneda: etapa.id_moneda }));
      }
    }
  };

  const filteredOfertas = useMemo(() => {
    let result: Oferta[] = [...ofertas];

    if (filtroEtapa) {
      result = result.filter(o => o.id_etapa === filtroEtapa);
    }

    if (solicitudParam) {
      const etapaIds = etapasSolicitud.map(e => e.id_etapa).filter(Boolean);
      result = result.filter(o => o.id_etapa && etapaIds.includes(o.id_etapa));
    }

    return result;
  }, [ofertas, filtroEtapa, solicitudParam, etapasSolicitud]);

  const getMonedaSymbol = (id?: number) => {
    if (!id) return '';
    const m = monedas.find(mo => mo.id_moneda === id);
    return m?.simbolo || '';
  };

  const getEtapaName = (id?: number) => {
    if (!id) return 'N/A';
    const e = etapas.find(et => et.id_etapa === id);
    return e?.nombre_etapa || `Etapa #${e?.numero_etapa || 'N/A'}`;
  };

  const getFormTitle = () => {
    if (isVersioning) return 'Proponer nueva versión de oferta';
    const prefix = editingId ? 'Editar' : 'Nueva';
    return `${prefix} Oferta`;
  };

  const loadItemsForDoc = async (item: Oferta): Promise<ItemFacturaServicio[]> => {
    const ofertaItems = await casosUso.getItemsByOferta(item.id_oferta);
    return mapOfertaItems(ofertaItems);
  };

  const openDocument = async (item: Oferta, print: boolean) => {
    const printWindow = window.open('', '_blank');
    if (!printWindow) {
      toast.error('Bloqueador de popups detectado. Permita ventanas emergentes para este sitio.');
      return;
    }

    const etapaFactura = etapas.find(e => e.id_etapa === item.id_etapa);
    const solicitudFactura = solicitudes.find(s => s.id_proyecto_servicio === etapaFactura?.id_proyecto_servicio);
    const clienteId = solicitudFactura?.id_cliente;

    let clientesData: Cliente[] = [];
    if (clienteId) {
      try {
        clientesData = [await casosUso.getCliente(clienteId)];
      } catch (e) {
        console.error('Error loading cliente:', e);
      }
    }

    let cuentasCliente: Cuenta[] = [];
    if (clienteId) {
      try {
        cuentasCliente = await casosUso.getCuentasByClienteAll(clienteId);
      } catch (e) {
        console.error('Error loading cliente cuentas:', e);
      }
    }

    let contratoNombre = '';
    if (solicitudFactura?.id_contrato) {
      try {
        const contrato = await casosUso.getContrato(solicitudFactura.id_contrato);
        contratoNombre = contrato.nombre || '';
      } catch (e) {
        console.error('Error loading contrato:', e);
      }
    }

    const cuentaFactura = item.cuenta_factura ? cuentasDependencia.find(c => c.numero_cuenta === item.cuenta_factura) : null;
    const cuentaSel = cuentaFactura || cuentasDependencia[0] || null;

    const facturaDoc = toFacturaDoc(item);

    if (item.id_certificacion) {
      try {
        const certificacion = await casosUso.getCertificacion(item.id_certificacion);
        const html = getFacturaServicioDocument(
          facturaDoc, etapas, [], solicitudes, '', '', cuentaSel || null, clientesData, cuentasCliente, monedas, contratoNombre, certificacion, 'OFERTA', user
        );
        printWindow.document.open();
        printWindow.document.write(html);
        printWindow.document.close();
        if (print) printWindow.print();
        return;
      } catch (e) {
        console.error('Error loading certificacion:', e);
      }
    }

    let itemsFactura: ItemFacturaServicio[] = [];
    try {
      itemsFactura = await loadItemsForDoc(item);
    } catch (e) {
      console.error('Error loading items:', e);
    }

    const html = getFacturaServicioDocument(
      facturaDoc, etapas, itemsFactura, solicitudes, '', '', cuentaSel || null, clientesData, cuentasCliente, monedas, contratoNombre, undefined, 'OFERTA', user
    );
    printWindow.document.open();
    printWindow.document.write(html);
    printWindow.document.close();
    if (print) printWindow.print();
  };

  const renderList = () => (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div className="flex items-center gap-4">
          {etapaParam && (
            <Button variant="outline" onClick={() => navigate('/proyectos/etapas')} className="gap-2">
              <ArrowLeft className="h-4 w-4" />
            </Button>
          )}
          <div className="p-3 bg-gradient-to-br from-amber-400 to-orange-500 rounded-xl shadow-lg animate-bounce-subtle">
            <FileText className="h-8 w-8 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Ofertas</h1>
            <p className="text-gray-500 mt-1">
              {currentEtapa ? `Etapa: ${currentEtapa.nombre_etapa || `#${currentEtapa.numero_etapa}`}` : 'Gestión de ofertas de servicio'}
              {` · ${(filtroEtapa || solicitudParam || searchTerm) ? filteredOfertas.length : (totalOfertas ?? filteredOfertas.length)} oferta(s)`}
            </p>
          </div>
        </div>
        <CreateButton label="Nueva Oferta" onClick={() => openForm()} />
      </div>

      <div className="relative max-w-md">
        <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 h-4 w-4" />
        <Input
          placeholder="Buscar por código..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="pl-10"
        />
      </div>

      <div className="space-y-3 md:hidden">
        {isLoadingOfertas || (solicitudParam && cargandoEtapasSolicitud) ? (
          <div className="flex items-center justify-center gap-2 rounded-xl border border-gray-200 bg-white py-10 text-gray-500">
            <Loader2 className="h-5 w-5 animate-spin" />
            Cargando...
          </div>
        ) : filteredOfertas.length === 0 ? (
          <div className="rounded-xl border border-gray-200 bg-white py-10 text-center text-gray-500">
            {searchTerm
              ? 'No se encontraron ofertas que coincidan con la búsqueda'
              : 'No hay ofertas pendientes'}
          </div>
        ) : (
          filteredOfertas.map((item) => {
            const confirmada = item.estado === 'ACEPTADA' || item.estado === 'CONFIRMADA';
            return (
              <MobileRecordCard
                key={item.id_oferta}
                title={`Oferta ${item.codigo_oferta || 'sin código'}`}
                subtitle={getEtapaName(item.id_etapa)}
                icon={<FileText className="h-4 w-4" />}
                badges={
                  <>
                    <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-700">
                      <Hash className="h-3 w-3" />
                      {item.codigo_oferta || 'N/A'}
                    </span>
                    <span
                      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${
                        confirmada
                          ? 'bg-green-100 text-green-800'
                          : 'bg-amber-100 text-amber-800'
                      }`}
                    >
                      {item.estado || 'PENDIENTE'}
                    </span>
                  </>
                }
                fields={[
                  { label: 'Etapa', value: getEtapaName(item.id_etapa) },
                  {
                    label: 'Importe',
                    value: `${getMonedaSymbol(item.id_moneda)} ${formatCifra(item.importe)}`,
                  },
                ]}
                onOpen={() => setDetailModal({ isOpen: true, item })}
                openLabel={`Ver detalle de la oferta ${item.codigo_oferta || item.id_oferta}`}
                actions={
                  <>
                    {(item.estado === 'PENDIENTE' || item.estado === 'BORRADOR') && (
                      <IconButton
                        label="Aceptar oferta"
                        icon={<CheckCircle2 className="h-4 w-4" />}
                        className="text-green-600"
                        onClick={() => handleAccept(item)}
                      />
                    )}
                    {(item.estado === 'PENDIENTE' || item.estado === 'BORRADOR') && (
                      <IconButton
                        label="Rechazar oferta"
                        icon={<XCircle className="h-4 w-4" />}
                        className="text-red-600"
                        onClick={() => handleReject(item)}
                      />
                    )}
                    {item.estado === 'ACEPTADA' && !item.documento_emitido && (
                      <IconButton
                        label="Generar factura o prefactura"
                        icon={<FileText className="h-4 w-4" />}
                        className="text-blue-600"
                        onClick={() => handleConfirm(item)}
                      />
                    )}
                    {item.estado === 'ACEPTADA' && !item.documento_emitido && (
                      <IconButton
                        label="Proponer nueva versión"
                        icon={<Edit className="h-4 w-4" />}
                        className="text-amber-600"
                        onClick={() => openForm(item, true)}
                      />
                    )}
                    {item.estado === 'ACEPTADA' && !item.documento_emitido && (
                      <IconButton
                        label="Cancelar oferta aceptada"
                        icon={<Trash2 className="h-4 w-4" />}
                        variant="danger"
                        onClick={() => handleDelete(item)}
                      />
                    )}
                    <IconButton
                      label="Ver documento"
                      icon={<Eye className="h-4 w-4" />}
                      className="text-brand-600"
                      onClick={() => openDocument(item, false)}
                    />
                    <IconButton
                      label="Imprimir oferta"
                      icon={<Printer className="h-4 w-4" />}
                      onClick={() => openDocument(item, true)}
                    />
                    {(item.estado === 'PENDIENTE' || item.estado === 'BORRADOR') && (
                      <IconButton
                        label="Editar oferta"
                        icon={<Edit className="h-4 w-4" />}
                        className="text-green-600"
                        onClick={() => openForm(item)}
                      />
                    )}
                    {(item.estado === 'PENDIENTE' || item.estado === 'BORRADOR') && (
                      <IconButton
                        label="Cancelar oferta"
                        icon={<Trash2 className="h-4 w-4" />}
                        variant="danger"
                        onClick={() => handleDelete(item)}
                      />
                    )}
                  </>
                }
              />
            );
          })
        )}
      </div>

      <Card className="hidden overflow-hidden shadow-sm border-gray-200 md:block">
        <div className="overflow-x-auto">
          <Table>
            <TableHeader className="bg-gradient-to-r from-amber-50 to-orange-50">
              <TableRow>
                <TableHead>
                  <div className="flex items-center gap-2">
                    <Hash className="h-4 w-4 text-amber-600" />
                    Código
                  </div>
                </TableHead>
                <TableHead>
                  <div className="flex items-center gap-2">
                    <ListChecks className="h-4 w-4 text-amber-600" />
                    Etapa
                  </div>
                </TableHead>
                <TableHead>
                  <div className="flex items-center gap-2">
                    <DollarSign className="h-4 w-4 text-amber-600" />
                    Importe
                  </div>
                </TableHead>
                <TableHead className="text-right">Acciones</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {isLoadingOfertas || (solicitudParam && cargandoEtapasSolicitud) ? (
                <TableRow>
                  <TableCell colSpan={4} className="text-center py-12 text-gray-500">
                    <div className="flex items-center justify-center gap-2">
                      <Loader2 className="h-5 w-5 animate-spin" />
                      Cargando...
                    </div>
                  </TableCell>
                </TableRow>
              ) : filteredOfertas.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={4} className="text-center py-12 text-gray-500">
                    {searchTerm
                      ? 'No se encontraron ofertas que coincidan con la búsqueda'
                      : 'No hay ofertas pendientes'}
                  </TableCell>
                </TableRow>
              ) : (
                filteredOfertas.map((item) => {
                  return (
                    <TableRow key={item.id_oferta} className="hover:bg-gray-50/50 transition-colors cursor-pointer" onClick={() => setDetailModal({ isOpen: true, item })}>
                      <TableCell>
                        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 bg-amber-50 text-amber-700 rounded text-sm font-mono font-medium">
                          <Hash className="h-3 w-3" />
                          {item.codigo_oferta || 'N/A'}
                        </span>
                      </TableCell>
                      <TableCell className="font-medium text-gray-900">
                        {getEtapaName(item.id_etapa)}
                      </TableCell>
                      <TableCell className="font-medium text-gray-900">
                        {getMonedaSymbol(item.id_moneda)} {formatCifra(item.importe)}
                      </TableCell>
                      <TableCell className="text-right" onClick={(e) => e.stopPropagation()}>
                        <div className="flex justify-end gap-2">
                          {(item.estado === 'PENDIENTE' || item.estado === 'BORRADOR') && (
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => handleAccept(item)}
                              className="text-green-600 hover:text-green-800 hover:bg-green-50 h-8 w-8"
                              title="Aceptar oferta"
                            >
                              <CheckCircle2 className="h-4 w-4" />
                            </Button>
                          )}
                          {(item.estado === 'PENDIENTE' || item.estado === 'BORRADOR') && (
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => handleReject(item)}
                              className="text-red-600 hover:text-red-800 hover:bg-red-50 h-8 w-8"
                              title="Rechazar oferta"
                            >
                              <XCircle className="h-4 w-4" />
                            </Button>
                          )}
                          {item.estado === 'ACEPTADA' && !item.documento_emitido && (
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => handleConfirm(item)}
                              className="text-blue-600 hover:text-blue-800 hover:bg-blue-50 h-8 w-8"
                              title="Generar factura o prefactura"
                            >
                              <FileText className="h-4 w-4" />
                            </Button>
                          )}
                          {item.estado === 'ACEPTADA' && !item.documento_emitido && (
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => openForm(item, true)}
                              className="text-amber-600 hover:text-amber-800 hover:bg-amber-50 h-8 w-8"
                              title="Proponer nueva versión"
                            >
                              <Edit className="h-4 w-4" />
                            </Button>
                          )}
                          {item.estado === 'ACEPTADA' && !item.documento_emitido && (
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => handleDelete(item)}
                              className="text-red-600 hover:text-red-800 hover:bg-red-50 h-8 w-8"
                              title="Cancelar oferta aceptada"
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          )}
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => openDocument(item, false)}
                            className="text-brand-600 hover:text-brand-800 hover:bg-brand-50 h-8 w-8"
                            title="Ver documento"
                          >
                            <Eye className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => openDocument(item, true)}
                            className="text-gray-600 hover:text-gray-800 hover:bg-gray-50 h-8 w-8"
                            title="Imprimir"
                          >
                            <Printer className="h-4 w-4" />
                          </Button>
                          {(item.estado === 'PENDIENTE' || item.estado === 'BORRADOR') && (
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => openForm(item)}
                              className="text-green-600 hover:text-green-800 hover:bg-green-50 h-8 w-8"
                              title="Editar"
                            >
                              <Edit className="h-4 w-4" />
                            </Button>
                          )}
                          {(item.estado === 'PENDIENTE' || item.estado === 'BORRADOR') && (
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => handleDelete(item)}
                              className="text-red-600 hover:text-red-800 hover:bg-red-50 h-8 w-8"
                              title="Cancelar oferta"
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          )}
                        </div>
                      </TableCell>
                    </TableRow>
                  );
                })
              )}
            </TableBody>
          </Table>
        </div>
      </Card>
      <div ref={loadMoreRef} className="flex justify-center py-2">
        {isFetchingMore && (
          <div className="flex items-center gap-2 text-gray-500">
            <Loader2 className="h-5 w-5 animate-spin" />
            <span>Cargando más...</span>
          </div>
        )}
      </div>
    </div>
  );

  const renderForm = () => (
    <form
      id={OFERTA_FORM_ID}
      onSubmit={(e) => { e.preventDefault(); handleSave(); }}
      className="p-4 md:p-6"
    >
      <div className="space-y-6">
          {!etapaParam && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <SearchSelect
                label="Proyecto"
                placeholder="Buscar proyecto..."
                items={solicitudes}
                selectedId={selectedSolicitudId}
                getLabel={(s) => s.codigo_proyecto || `Solicitud #${s.id_proyecto_servicio}`}
                getId={(s) => s.id_proyecto_servicio}
                onSelect={handleSelectSolicitud}
                disabled={!!solicitudParam}
              />
              <SearchSelect
                label="Etapa"
                placeholder={selectedSolicitudId ? 'Buscar etapa...' : 'Primero seleccione una solicitud'}
                items={etapasSolicitud}
                selectedId={selectedEtapaId}
                getLabel={(e) => e.nombre_etapa || `Etapa #${e.numero_etapa}`}
                getId={(e) => e.id_etapa}
                onSelect={handleSelectEtapa}
                disabled={!!solicitudParam || !selectedSolicitudId}
              />
              {solicitudParam && etapasSolicitud.length === 0 && (
                <div className="md:col-span-2 bg-amber-50 border border-amber-200 rounded-lg px-4 py-3 text-sm text-amber-700">
                  Esta solicitud no tiene etapas. Cree una etapa primero en la página de Etapas.
                </div>
              )}
            </div>
          )}

          {(tareasDeEtapa.length > 0) && (
            <div className="mt-6 border-t pt-6">
              <Label className="text-base font-semibold flex items-center gap-2 mb-3">
                <ListChecks className="h-5 w-5 text-amber-600" />
                Tareas de la Etapa
              </Label>
              <div className="border border-gray-200 rounded-lg overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-3 py-2 text-left w-10"></th>
                      <th className="px-3 py-2 text-left">Concepto</th>
                      <th className="px-3 py-2 text-center w-20">Und</th>
                      <th className="px-3 py-2 text-right w-24">Cantidad</th>
                      <th className="px-3 py-2 text-right w-24">Precio</th>
                      <th className="px-3 py-2 text-right w-20">Ajuste(%)</th>
                      <th className="px-3 py-2 text-right w-28">Ajuste($)</th>
                      <th className="px-3 py-2 text-right w-28">Importe</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {tareasDeEtapa.map((tarea) => {
                      const mod = tareaModifiers[tarea.id_tarea_etapa];
                      const cant = mod?.cantidad ?? Number(tarea.cantidad || 0);
                      const prec = mod?.precio ?? Number(tarea.precio_ajustado || 0);
                      const importe = cant * prec;
                      const isSelected = selectedTareas.includes(tarea.id_tarea_etapa);
                      const isFacturada = tarea.facturada && !isSelected;
                      return (
                        <tr key={tarea.id_tarea_etapa} className={`hover:bg-gray-50 transition-colors ${isFacturada ? 'opacity-50 bg-gray-50' : ''}`}>
                          <td className="px-3 py-2">
                            <input
                              type="checkbox"
                              checked={isSelected}
                              disabled={tarea.facturada && !isSelected}
                              onChange={(e) => {
                                if (e.target.checked) {
                                  setSelectedTareas(prev => [...prev, tarea.id_tarea_etapa]);
                                  setTareaModifiers(prev => ({
                                    ...prev,
                                    [tarea.id_tarea_etapa]: {
                                      cantidad: Number(tarea.cantidad || 0),
                                      precio: Number(tarea.precio_ajustado || 0),
                                      ajuste_porciento: 0,
                                      ajuste_valor: 0
                                    }
                                  }));
                                } else {
                                  setSelectedTareas(prev => prev.filter(id => id !== tarea.id_tarea_etapa));
                                  setTareaModifiers(prev => {
                                    const next = { ...prev };
                                    delete next[tarea.id_tarea_etapa];
                                    return next;
                                  });
                                }
                              }}
                              className="rounded border-gray-300 text-amber-600 focus:ring-amber-500"
                            />
                          </td>
                          <td className="px-3 py-2">
                            <span className="font-medium text-gray-900">{tarea.concepto_modificado || 'N/A'}</span>
                            {isFacturada && <span className="ml-2 text-xs text-gray-400">(ya facturada)</span>}
                          </td>
                          <td className="px-3 py-2 text-center text-gray-600">{tarea.unidad_medida || '-'}</td>
                          <td className="px-3 py-2 text-right">
                            {isSelected ? (
                              <input
                                type="number"
                                step="0.01"
                                className="w-20 text-right px-2 py-1 border border-gray-300 rounded focus:ring-2 focus:ring-amber-500 outline-none"
                                value={cant}
                                onChange={(e) => setTareaModifiers(prev => ({
                                  ...prev,
                                  [tarea.id_tarea_etapa]: { ...prev[tarea.id_tarea_etapa], cantidad: Number(e.target.value) || 0 }
                                }))}
                              />
                            ) : (
                              <span className="text-gray-900">{formatCifra(tarea.cantidad)}</span>
                            )}
                          </td>
                          <td className="px-3 py-2 text-right">
                            {isSelected ? (
                              <input
                                type="number"
                                step="0.01"
                                className="w-20 text-right px-2 py-1 border border-gray-300 rounded focus:ring-2 focus:ring-amber-500 outline-none"
                                value={prec}
                                onChange={(e) => setTareaModifiers(prev => ({
                                  ...prev,
                                  [tarea.id_tarea_etapa]: { ...prev[tarea.id_tarea_etapa], precio: Number(e.target.value) || 0 }
                                }))}
                              />
                            ) : (
                              <span className="text-gray-900">{getMonedaSymbol(formData.id_moneda)} {formatCifra(tarea.precio_ajustado)}</span>
                            )}
                          </td>
                          <td className="px-3 py-2 text-right">
                            {isSelected ? (
                              <div className="flex items-center justify-end gap-1">
                                <SignToggle
                                  value={mod?.ajuste_porciento ?? 0}
                                  onChange={(val) => setTareaModifiers(prev => ({
                                    ...prev,
                                    [tarea.id_tarea_etapa]: { ...prev[tarea.id_tarea_etapa], ajuste_porciento: val }
                                  }))}
                                />
                                  <input
                                    type="number"
                                    step="0.01"
                                    placeholder="0.00"
                                    className="w-16 text-right px-2 py-1 border border-gray-300 rounded focus:ring-2 focus:ring-amber-500 outline-none"
                                    value={mod?.ajuste_porciento ? Math.abs(mod.ajuste_porciento) : ''}
                                    onChange={(e) => {
                                      const val = e.target.value;
                                      const sign = (mod?.ajuste_porciento ?? 0) >= 0 ? 1 : -1;
                                      setTareaModifiers(prev => ({
                                        ...prev,
                                        [tarea.id_tarea_etapa]: { ...prev[tarea.id_tarea_etapa], ajuste_porciento: val ? Number(val) * sign : 0 }
                                      }));
                                    }}
                                  />
                              </div>
                            ) : (
                              <span className="text-gray-500">-</span>
                            )}
                          </td>
                          <td className="px-3 py-2 text-right">
                            {isSelected ? (
                              <div className="flex items-center justify-end gap-1">
                                <SignToggle
                                  value={mod?.ajuste_valor ?? 0}
                                  onChange={(val) => setTareaModifiers(prev => ({
                                    ...prev,
                                    [tarea.id_tarea_etapa]: { ...prev[tarea.id_tarea_etapa], ajuste_valor: val }
                                  }))}
                                />
                                <input
                                  type="number"
                                  step="0.01"
                                  placeholder="0.00"
                                  className="w-20 text-right px-2 py-1 border border-gray-300 rounded focus:ring-2 focus:ring-amber-500 outline-none"
                                  value={mod?.ajuste_valor ? Math.abs(mod.ajuste_valor) : ''}
                                  onChange={(e) => {
                                    const val = e.target.value;
                                    const sign = (mod?.ajuste_valor ?? 0) >= 0 ? 1 : -1;
                                    setTareaModifiers(prev => ({
                                      ...prev,
                                      [tarea.id_tarea_etapa]: { ...prev[tarea.id_tarea_etapa], ajuste_valor: val ? Number(val) * sign : 0 }
                                    }));
                                  }}
                                />
                              </div>
                            ) : (
                              <span className="text-gray-500">-</span>
                            )}
                          </td>
                          <td className="px-3 py-2 text-right font-medium text-gray-900">{getMonedaSymbol(formData.id_moneda)} {formatCifra(importe)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              <div className="flex justify-end mt-3">
                <div className="bg-amber-50 border border-amber-200 rounded-lg px-5 py-3 text-right">
                  <span className="text-sm text-amber-700 font-medium">Total seleccionado: </span>
                  <span className="text-lg font-bold text-amber-900">
                    {getMonedaSymbol(formData.id_moneda)} {formatCifra(tareasDeEtapa
                      .filter(t => selectedTareas.includes(t.id_tarea_etapa))
                      .reduce((sum, t) => {
                        const mod = tareaModifiers[t.id_tarea_etapa];
                        const cant = mod?.cantidad ?? Number(t.cantidad || 0);
                        const prec = mod?.precio ?? Number(t.precio_ajustado || 0);
                        return sum + (cant * prec);
                      }, 0))}
                  </span>
                </div>
              </div>
            </div>
          )}

          {(certificacionesDeEtapa.length > 0) && (
            <div className="mt-6 border-t pt-6">
              <Label className="text-base font-semibold flex items-center gap-2 mb-3">
                <FileText className="h-5 w-5 text-amber-600" />
                Certificación a Ofertar
              </Label>
              <div className="border border-gray-200 rounded-lg overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-3 py-2 text-left w-10"></th>
                      <th className="px-3 py-2 text-left">Nombre</th>
                      <th className="px-3 py-2 text-right w-28">A Cobrar</th>
                      <th className="px-3 py-2 text-right w-24">Ajuste(%)</th>
                      <th className="px-3 py-2 text-right w-28">Ajuste($)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {certificacionesDeEtapa.filter(c => !c.facturado || c.id_certificacion === selectedCertificacion).map((cert) => {
                      const isSelected = selectedCertificacion === cert.id_certificacion;
                      const isYaFacturada = cert.facturado && !isSelected;
                      return (
                        <tr key={cert.id_certificacion} className={`hover:bg-gray-50 transition-colors ${isYaFacturada ? 'opacity-50 bg-gray-50' : ''}`}>
                          <td className="px-3 py-2">
                            <input
                              type="radio"
                              checked={isSelected}
                              disabled={isYaFacturada}
                              onChange={() => {
                                if (!isYaFacturada) {
                                  setSelectedCertificacion(isSelected ? null : cert.id_certificacion);
                                  setCertAjustePorciento(isSelected ? 0 : (cert.ajuste_porciento || 0));
                                  setCertAjusteValor(isSelected ? 0 : (cert.ajuste_valor || 0));
                                }
                              }}
                              className="h-4 w-4 text-amber-600 border-gray-300 focus:ring-amber-500"
                            />
                          </td>
                          <td className="px-3 py-2">
                            <span className="font-medium text-gray-900">{cert.nombre}</span>
                            {cert.constructor || cert.obra ? (
                              <span className="text-sm text-gray-500 ml-1">{cert.constructor ? `${cert.constructor} - ` : ''}{cert.obra || ''}</span>
                            ) : null}
                            {isYaFacturada && <span className="ml-2 text-xs text-red-500 font-medium">Ya facturada</span>}
                          </td>
                          <td className="px-3 py-2 text-right font-medium text-gray-900">
                            {getMonedaSymbol(formData.id_moneda)} {formatCifra(cert.a_cobrar)}
                          </td>
                          <td className="px-3 py-2 text-right">
                            {isSelected ? (
                              <div className="flex items-center justify-end gap-1">
                                <SignToggle
                                  value={certAjustePorciento}
                                  onChange={(val) => setCertAjustePorciento(val)}
                                />
                                <input
                                  type="number"
                                  step="0.01"
                                  placeholder="0.00"
                                  className="w-16 text-right px-2 py-1 border border-gray-300 rounded focus:ring-2 focus:ring-amber-500 outline-none"
                                  value={certAjustePorciento ? Math.abs(certAjustePorciento) : ''}
                                  onChange={(e) => {
                                    const val = e.target.value;
                                    const sign = certAjustePorciento >= 0 ? 1 : -1;
                                    setCertAjustePorciento(val ? Number(val) * sign : 0);
                                  }}
                                />
                              </div>
                            ) : (
                              <span className="text-gray-500">-</span>
                            )}
                          </td>
                          <td className="px-3 py-2 text-right">
                            {isSelected ? (
                              <div className="flex items-center justify-end gap-1">
                                <SignToggle
                                  value={certAjusteValor}
                                  onChange={(val) => setCertAjusteValor(val)}
                                />
                                <input
                                  type="number"
                                  step="0.01"
                                  placeholder="0.00"
                                  className="w-20 text-right px-2 py-1 border border-gray-300 rounded focus:ring-2 focus:ring-amber-500 outline-none"
                                  value={certAjusteValor ? Math.abs(certAjusteValor) : ''}
                                  onChange={(e) => {
                                    const val = e.target.value;
                                    const sign = certAjusteValor >= 0 ? 1 : -1;
                                    setCertAjusteValor(val ? Number(val) * sign : 0);
                                  }}
                                />
                              </div>
                            ) : (
                              <span className="text-gray-500">-</span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                    {certificacionesDeEtapa.filter(c => !c.facturado).length === 0 && (
                      <tr>
                        <td colSpan={5} className="px-3 py-4 text-center text-sm text-gray-500">
                          Todas las certificaciones de esta etapa ya están facturadas
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div>
              <Label className="text-sm font-medium">Cuenta</Label>
              <select className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-amber-500 outline-none bg-white" value={formData.cuenta_factura || ''} onChange={(e: any) => {
                setFormData({
                  ...formData,
                  cuenta_factura: e.target.value
                });
              }}>
                <option value="">Seleccionar cuenta</option>
                {cuentasDependencia.map(c => <option key={c.id_cuenta} value={c.numero_cuenta}>{c.numero_cuenta} - {c.banco} ({monedasPorId.get(c.id_moneda)?.denominacion || 'N/A'})</option>)}
              </select>
            </div>
            <div>
              <Label className="text-sm font-medium">Moneda</Label>
              <Input
                readOnly
                className="mt-1 bg-gray-50 cursor-not-allowed"
                value={monedasPorId.get(Number(formData.id_moneda))?.denominacion || ''}
                placeholder="Se define por la etapa"
              />
              {monedaContrato && (
                <p className="mt-1 text-xs text-gray-500">Moneda del contrato (no se puede cambiar)</p>
              )}
            </div>
            <div>
              <Label className="text-sm font-medium">Fecha</Label>
              <DateInput value={formData.fecha || ''} onChange={(fecha: string) => setFormData({ ...formData, fecha })} className="mt-1" />
            </div>
            <div className="md:col-span-3">
              <Label className="text-sm font-medium">Descripción</Label>
              <Input value={formData.descripcion || ''} onChange={(e: any) => setFormData({ ...formData, descripcion: e.target.value })} className="mt-1" placeholder="Descripción de la oferta" />
            </div>
            <div className="md:col-span-3">
              <Label className="text-sm font-medium">Observaciones</Label>
              <Input value={formData.observaciones || ''} onChange={(e: any) => setFormData({ ...formData, observaciones: e.target.value })} className="mt-1" placeholder="Observaciones" />
            </div>
            {editingId && (
              <div className="md:col-span-3">
                <Label className="text-sm font-medium">Motivo del cambio (obligatorio)</Label>
                <Input value={formData.motivo || ''} onChange={(e: any) => setFormData({ ...formData, motivo: e.target.value })} className="mt-1" placeholder="Explique por qué se modifica la oferta" required />
              </div>
            )}
          </div>
          <div className="mt-8 pt-6 border-t" />
      </div>
      </form>
  );

  return (
    <div className="p-4 md:p-6">
      {view === 'list' && renderList()}

      <FormModal
        isOpen={view === 'form'}
        onClose={() => { setView('list'); resetForm(); }}
        title={getFormTitle()}
        subtitle="Complete los datos de la oferta de servicio"
        icon={<FileText className="h-6 w-6" />}
        size="xl"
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
              form={OFERTA_FORM_ID}
              disabled={isSaving}
              isLoading={isSaving}
              className="gap-2 bg-gradient-to-r from-amber-500 to-orange-600 hover:from-amber-600 hover:to-orange-700 text-white shadow-lg hover:shadow-xl transition-all duration-300"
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
        confirmText={confirmModal.confirmText}
        onConfirm={() => confirmModal.onConfirm()}
        onClose={() => setConfirmModal({ ...confirmModal, isOpen: false })}
      />

      {confirmarOfertaModal.isOpen && confirmarOfertaModal.item && (
        <ModalOverlay
          isOpen={true}
          onClose={() => setConfirmarOfertaModal({ isOpen: false, item: null })}
          ariaLabel="Confirmar oferta"
        >
          <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full animate-scale-in">
            <div className="p-4 md:p-6 border-b border-gray-200 bg-gradient-to-r from-amber-50 to-orange-50">
              <h3 className="text-xl font-bold text-gray-900">Emitir documento de facturación</h3>
              <p className="text-sm text-gray-500 mt-1">
                La oferta ya está aceptada. Se emitirá un único documento completo.<br/>Elige el tipo de documento.  

              </p>
            </div>
            <div className="p-4 md:p-6 flex flex-col gap-3">
              <button
                onClick={() => ejecutarConfirmarOferta('FACTURA')}
                className="w-full py-3 rounded-xl bg-gradient-to-r from-green-500 to-emerald-600 text-white font-semibold hover:from-green-600 hover:to-emerald-700 transition-colors"
              >
                Factura
              </button>
              <button
                onClick={() => ejecutarConfirmarOferta('PREFACTURA')}
                className="w-full py-3 rounded-xl bg-gradient-to-r from-brand-500 to-brand-600 text-white font-semibold hover:from-brand-600 hover:to-brand-700 transition-colors"
              >
                Pre-factura
              </button>
              <button
                onClick={() => setConfirmarOfertaModal({ isOpen: false, item: null })}
                className="w-full py-2 rounded-xl text-gray-600 hover:bg-gray-100 transition-colors"
              >
                Cancelar
              </button>
            </div>
          </div>
        </ModalOverlay>
      )}

      {detailModal.isOpen && detailModal.item && (
        <ModalOverlay
          isOpen={true}
          onClose={() => setDetailModal({ isOpen: false, item: null })}
        >
          <div className="bg-white shadow-2xl max-w-lg w-full max-h-[100dvh] overflow-auto animate-scale-in sm:max-h-[90dvh] sm:rounded-2xl">
            <div className="p-4 md:p-6 border-b border-gray-200 bg-gradient-to-r from-amber-50 to-orange-50">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-gradient-to-br from-amber-400 to-orange-500 text-white shadow-lg">
                    <FileText className="h-7 w-7" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold text-gray-900">Oferta {detailModal.item.codigo_oferta || ''}</h3>
                    <p className="text-sm text-gray-500 font-mono">{detailModal.item.descripcion || 'Sin descripción'}</p>
                  </div>
                </div>
                <button onClick={() => setDetailModal({ isOpen: false, item: null })} className="p-2 hover:bg-gray-200 rounded-full transition-colors">
                  <X className="h-6 w-6 text-gray-500" />
                </button>
              </div>
            </div>
            <div className="p-4 md:p-6 space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="bg-gradient-to-br from-amber-50 to-orange-50 p-4 rounded-xl border border-amber-100">
                  <p className="text-xs text-amber-600 uppercase tracking-wider mb-1">Importe Total</p>
                  <p className="font-bold text-amber-900 text-xl">{getMonedaSymbol(detailModal.item.id_moneda)} {formatCifra(detailModal.item.importe)}</p>
                </div>
                <div className={`p-4 rounded-xl border ${['ACEPTADA', 'CONFIRMADA'].includes(detailModal.item.estado ?? '') ? 'bg-green-50 border-green-100' : 'bg-amber-50 border-amber-100'}`}>
                  <p className={`text-xs uppercase tracking-wider mb-1 ${['ACEPTADA', 'CONFIRMADA'].includes(detailModal.item.estado ?? '') ? 'text-green-600' : 'text-amber-600'}`}>Estado</p>
                  <p className={`font-bold text-xl ${['ACEPTADA', 'CONFIRMADA'].includes(detailModal.item.estado ?? '') ? 'text-green-700' : 'text-amber-700'}`}>{detailModal.item.documento_emitido ? 'Documento emitido' : ['ACEPTADA', 'CONFIRMADA'].includes(detailModal.item.estado ?? '') ? 'Aceptada' : 'Pendiente de aceptación'}</p>
                </div>
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="bg-gray-50 p-4 rounded-xl">
                <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Alcance</p>
                <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${detailModal.item.alcance === 'TOTAL' ? 'bg-brand-100 text-brand-800' : 'bg-orange-100 text-orange-800'}`}>
                  {detailModal.item.alcance || 'N/A'}
                </span>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="bg-gray-50 p-4 rounded-xl">
                  <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Fecha</p>
                  <p className="font-bold text-gray-900">{formatFecha(detailModal.item.fecha) || 'N/A'}</p>
                </div>
              </div>
              {detailModal.item.descripcion && (
                <div className="bg-gray-50 p-4 rounded-xl">
                  <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Descripción</p>
                  <p className="text-gray-700">{detailModal.item.descripcion}</p>
                </div>
              )}
              {detailModal.item.observaciones && (
                <div className="bg-gray-50 p-4 rounded-xl">
                  <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Observaciones</p>
                  <p className="text-gray-700">{detailModal.item.observaciones}</p>
                </div>
              )}
            </div>
            <div className="p-4 md:p-6 border-t border-gray-200 bg-gray-50 flex justify-end gap-2 flex-wrap">
              <Button
                variant="outline"
                onClick={() => handleViewAudit(detailModal.item!)}
                className="gap-2"
              >
                <History className="h-4 w-4" />
                Historial
              </Button>
              <Button
                variant="outline"
                onClick={() => openDocument(detailModal.item!, false)}
                className="gap-2 text-brand-600 border-brand-200 hover:bg-brand-50"
              >
                <Eye className="h-4 w-4" />
                Ver Documento
              </Button>
              <Button
                variant="outline"
                onClick={() => openDocument(detailModal.item!, true)}
                className="gap-2 text-gray-700 border-gray-300 hover:bg-gray-100"
              >
                <Printer className="h-4 w-4" />
                Imprimir
              </Button>
              <button onClick={() => setDetailModal({ isOpen: false, item: null })} className="px-6 py-3 text-gray-700 bg-white border border-gray-300 rounded-xl hover:bg-gray-50 transition-colors font-medium">Cerrar</button>
            </div>
          </div>
        </ModalOverlay>
      )}

      {auditModalOpen && (
        <ModalOverlay isOpen={true} onClose={() => setAuditModalOpen(false)}>
          <div className="bg-white shadow-2xl max-w-3xl w-full max-h-[90dvh] overflow-auto rounded-2xl">
            <div className="p-5 border-b border-gray-200 flex items-center justify-between">
              <div>
                <h3 className="text-xl font-bold text-gray-900">Historial de la oferta</h3>
                <p className="text-sm text-gray-500">Eventos documentales registrados</p>
              </div>
              <button onClick={() => setAuditModalOpen(false)} className="p-2 hover:bg-gray-100 rounded-full">
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="p-5 space-y-4">
              {auditEntries.length === 0 ? (
                <p className="text-sm text-gray-500">No hay eventos de auditoría registrados.</p>
              ) : auditEntries.map((entry) => (
                <div key={entry.id_auditoria} className="border border-gray-200 rounded-xl p-4 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="font-semibold text-gray-900">{entry.evento}</p>
                    <span className="text-xs text-gray-500">{new Date(entry.creado_en).toLocaleString()}</span>
                  </div>
                  <p className="text-sm text-gray-600">Responsable: {entry.id_usuario ?? 'No identificado'}</p>
                  {entry.motivo && <p className="text-sm text-gray-700">Motivo: {entry.motivo}</p>}
                  <details className="text-xs">
                    <summary className="cursor-pointer font-medium text-gray-600">Ver valores anteriores y nuevos</summary>
                    <pre className="mt-2 p-3 bg-gray-50 rounded-lg overflow-auto whitespace-pre-wrap">{JSON.stringify({ anteriores: entry.valores_anteriores, nuevos: entry.valores_nuevos }, null, 2)}</pre>
                  </details>
                </div>
              ))}
            </div>
            <div className="p-4 border-t border-gray-200 flex justify-end">
              <Button variant="outline" onClick={() => setAuditModalOpen(false)}>Cerrar</Button>
            </div>
          </div>
        </ModalOverlay>
      )}
    </div>
  );
}
