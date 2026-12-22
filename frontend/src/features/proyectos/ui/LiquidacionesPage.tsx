import { useState, useEffect, useMemo, useRef } from 'react';
import type { CasosUsoProyectos } from '../application/casos-uso';
import { useAuth } from '@/shared/ui/auth';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { nombreMostrado } from '@/utils/nombre';
import { Button, Card, Label, Input, DateInput, Table, TableHeader, TableBody, TableRow, TableHead, TableCell, ModalOverlay, FormModal, ConfirmModal,
  CreateButton,
  IconButton,
  MobileRecordCard,
} from '@/shared/ui/components';
import { 
  Search, 
  Edit, 
  Trash2,
  Check,
  XCircle,
  FileText,
  ScrollText,
  Tag,
  DollarSign,
  Calendar,
  User,
  Calculator,
  ArrowLeft,
  Eye,
  Printer,
  Loader2,
  ChevronDown
} from 'lucide-react';

import { formatCifra } from '@/utils/decimal';


import { useInfiniteList } from '@/shared/ui/hooks/useInfiniteList';
import { useMonedaContrato, useMonedaContratoDeEtapa } from './hooks/useMonedaContrato';
import { filtrarLiquidaciones } from './filtrosLiquidacion';
import type { Usuario } from '../domain/proyectos';
import type { PersonaLiquidacionInput, PersonaLiquidacionInputUpdate, PersonaLiquidacionValidacion } from '../domain/proyectos';
import type { 
  PersonaLiquidacion,
  PersonaEtapa,
  Etapa,
  ProyectoServicio,
  Moneda,
  Cliente
} from '../domain/proyectos';
import { formatFecha, toISODateLocal} from '@/utils/fecha';
import { escapeHtml } from '@/utils/sanitize';
import { empresaActual, LOGO_EMPRESA } from '@/config/branding';

type View = 'list' | 'form';
type TabType = 'todas' | 'pendientes' | 'liquidadas';

const LIQUIDACION_FORM_ID = 'liquidacion-form';

type PagedSearchSelectProps<T> = {
  queryKeyBase: string;
  queryFn: (skip: number, limit: number, search?: string, onTotal?: (total: number | null) => void) => Promise<T[]>;
  extraQueryKeyParams?: unknown[];
  value: number | null;
  selectedLabel?: string;
  placeholder: string;
  getId: (item: T) => number;
  getLabel: (item: T) => string;
  onSelect: (item: T) => void;
};
function PagedSearchSelect<T>({ queryKeyBase, queryFn, extraQueryKeyParams = [], value, selectedLabel, placeholder, getId, getLabel, onSelect }: PagedSearchSelectProps<T>) {
  const [open, setOpen] = useState(false);
  const { items, total, isLoading, isFetchingMore, hasMore, loadMore, searchTerm, setSearch } = useInfiniteList<T>({
    queryKeyBase, queryFn, limit: 100, extraQueryKeyParams, staleTime: 5 * 60 * 1000, gcTime: 10 * 60 * 1000,
  });
  const handleScroll = (event: React.UIEvent<HTMLDivElement>) => {
    const node = event.currentTarget;
    if (node.scrollHeight - node.scrollTop - node.clientHeight < 48 && hasMore && !isFetchingMore) loadMore();
  };
  return (
    <div className="relative mt-1">
      <button type="button" onClick={() => setOpen(v => !v)} className="w-full min-h-10 flex items-center justify-between gap-2 rounded-lg border border-gray-300 bg-white px-3 py-2 text-left text-sm outline-none focus:ring-2 focus:ring-brand-500">
        <span className={value ? 'truncate text-gray-900' : 'truncate text-gray-500'}>{value ? (selectedLabel || placeholder) : placeholder}</span>
        <ChevronDown className="h-4 w-4 shrink-0 text-gray-500" />
      </button>
      {open && <div className="absolute z-50 mt-1 w-full overflow-hidden rounded-lg border border-gray-200 bg-white shadow-xl">
        <div className="border-b border-gray-100 p-2"><div className="relative">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
          <input autoFocus value={searchTerm} onChange={e => setSearch(e.target.value)} placeholder="Buscar..." className="w-full rounded-md border border-gray-200 py-2 pl-9 pr-3 text-sm outline-none focus:border-brand-400 focus:ring-1 focus:ring-brand-400" />
        </div></div>
        <div onScroll={handleScroll} className="max-h-60 overflow-y-auto py-1">
          {isLoading ? <div className="flex items-center gap-2 px-3 py-4 text-sm text-gray-500"><Loader2 className="h-4 w-4 animate-spin" /> Cargando primeros 100...</div>
          : items.length === 0 ? <p className="px-3 py-4 text-sm text-gray-500">No se encontraron resultados</p>
          : items.map(item => {
            const id = getId(item);
            return <button type="button" key={id} onClick={() => { onSelect(item); setOpen(false); setSearch(''); }} className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-sm hover:bg-brand-50">
              <span className="min-w-0 truncate">{getLabel(item)}</span>{value === id && <Check className="h-4 w-4 shrink-0 text-brand-600" />}
            </button>;
          })}
          {isFetchingMore && <div className="flex items-center justify-center gap-2 px-3 py-3 text-xs text-gray-500"><Loader2 className="h-3.5 w-3.5 animate-spin" /> Cargando más...</div>}
          {hasMore && !isFetchingMore && <button type="button" onClick={loadMore} className="w-full border-t border-gray-100 px-3 py-2 text-xs font-medium text-brand-600 hover:bg-gray-50">Cargar más ({items.length}{total !== null ? ' de ' + total : ''})</button>}
        </div>
        <div className="border-t border-gray-100 px-3 py-1.5 text-[11px] text-gray-400">Mostrando {items.length}{total !== null ? ' de ' + total : ''} · lotes de 100</div>
      </div>}
    </div>
  );
}

export function LiquidacionesPage({ casosUso }: { casosUso: CasosUsoProyectos }) {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [view, setView] = useState<View>('list');
  const [activeTab, setActiveTab] = useState<TabType>('todas');
  const [editingId, setEditingId] = useState<number | null>(null);
  
  const idParam = searchParams.get('id');
  const solicitudParam = searchParams.get('solicitud');
  const etapaParam = searchParams.get('etapa');
  const personaParam = searchParams.get('persona');
  
  const [filtroPersona] = useState<number | null>(
    personaParam ? Number(personaParam) : null
  );
  const [filtroEtapa] = useState<number | null>(
    etapaParam ? Number(etapaParam) : null
  );
  
  const [selectedSolicitud, setSelectedSolicitud] = useState<number | null>(
    solicitudParam ? Number(solicitudParam) : null
  );
  const [selectedSolicitudItem, setSelectedSolicitudItem] = useState<ProyectoServicio | null>(null);
  const [selectedEtapa, setSelectedEtapa] = useState<number | null>(
    etapaParam ? Number(etapaParam) : null
  );
  const [selectedEtapaItem, setSelectedEtapaItem] = useState<Etapa | null>(null);
  const [selectedPersona, setSelectedPersona] = useState<number | null>(
    personaParam ? Number(personaParam) : null
  );
  const [selectedPersonaItem, setSelectedPersonaItem] = useState<Cliente | null>(null);
  
  const [detailModal, setDetailModal] = useState<{ isOpen: boolean; item: PersonaLiquidacion | null }>({ isOpen: false, item: null });
  
  const [confirmModal, setConfirmModal] = useState<{ isOpen: boolean; item: PersonaLiquidacion | null }>({ isOpen: false, item: null });
  const [eliminarModal, setEliminarModal] = useState<{ isOpen: boolean; item: PersonaLiquidacion | null }>({ isOpen: false, item: null });
  const [confirmData, setConfirmData] = useState({
    doc_pago_liquidacion: '',
    porcentaje_agencia: 10
  });
  
  const [validacionModal, setValidacionModal] = useState<{ isOpen: boolean; validacion: PersonaLiquidacionValidacion | null }>({ isOpen: false, validacion: null });

  const [printModal, setPrintModal] = useState<{ 
    isOpen: boolean; 
    liquidacion: PersonaLiquidacion | null; 
    autorizado_por_id: number | null; 
    autorizado_por: string; 
    cargo_autorizado: string; 
    revisado_por: string 
  }>({ 
    isOpen: false, 
    liquidacion: null, 
    autorizado_por_id: null,
    autorizado_por: '', 
    cargo_autorizado: '', 
    revisado_por: '' 
  });
  
  const [formData, setFormData] = useState({
    fecha_emision: toISODateLocal(),
    fecha_liquidacion: '',
    descripcion: '',
    id_moneda: 0,
    tipo_pago: 'TRANSFERENCIA',
    importe: 0,
    porcentaje_agencia: 10,
    tributario: 5,
    comision_bancaria: 0,
    gasto_empresa: 0,
    doc_pago_liquidacion: '',
    referencia_bancaria: '',
    factura: '',
    observacion: ''
  });

  const [selectedPago, setSelectedPago] = useState<number | null>(null);

  // Moneda del contrato: fija, no se puede cambiar
  const { data: monedaDeEtapa } = useMonedaContratoDeEtapa(casosUso, selectedEtapa);
  const { data: monedaDeSolicitud } = useMonedaContrato(casosUso, 
    selectedSolicitud,
  );
  const monedaContrato = monedaDeEtapa ?? monedaDeSolicitud;
  useEffect(() => {
    if (monedaContrato) {
      setFormData(prev => ({ ...prev, id_moneda: monedaContrato }));
    }
  }, [monedaContrato]);

  const [pagosDisponibles, setPagosDisponibles] = useState<{id_pago_factura_servicio: number; monto: number; monto_disponible: number; id_moneda?: number; fecha: string; doc_traza?: string; codigo_factura?: string}[]>([]);
  const [disponibleLiquidar, setDisponibleLiquidar] = useState<number>(0);
  const [porCobrarPersona, setPorCobrarPersona] = useState<number>(0);

  const loadMoreRef = useRef<HTMLDivElement>(null);

  const {
    items: liquidaciones,
    total: totalLiquidacionesPersona,
    isLoading,
    isFetchingMore,
    hasMore,
    loadMore,
    searchTerm,
    setSearch: setSearchTerm,
  } = useInfiniteList({
    queryKeyBase: 'persona-liquidaciones',
    queryFn: (skip, limit, search, onTotal) =>
      casosUso.getLiquidaciones(skip, limit, onTotal, search),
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

  const { data: monedas = [] } = useQuery({
    queryKey: ['monedas'],
    queryFn: () => casosUso.getMonedas(0, 100)
  });

  useEffect(() => {
    if (monedas.length === 0) return;
    const valido = monedas.some(m => m.id_moneda === formData.id_moneda);
    if (!valido) {
      setFormData(prev => ({ ...prev, id_moneda: monedas[0].id_moneda }));
    }
  }, [monedas, formData.id_moneda]);

  const idsPersonasLiquidaciones = useMemo(
    () => [...new Set(liquidaciones.map((item: PersonaLiquidacion) => item.id_persona).filter((id): id is number => Boolean(id)))],
    [liquidaciones],
  );
  const { data: personas = [] } = useQuery({
    queryKey: ['clientes-liquidaciones', idsPersonasLiquidaciones],
    queryFn: () => casosUso.getClientesByIds(idsPersonasLiquidaciones),
    enabled: view === 'list' && idsPersonasLiquidaciones.length > 0,
    staleTime: 5 * 60 * 1000,
  });

  const { data: usuarios = [] } = useQuery({
    queryKey: ['usuarios'],
    queryFn: () => casosUso.getUsuarios(),
    enabled: printModal.isOpen,
    staleTime: 5 * 60 * 1000,
  });

  useEffect(() => {
    if (idParam && Number(idParam) > 0) {
      casosUso.getLiquidacion(Number(idParam)).then((liq) => {
        if (liq) {
          openForm(liq);
        }
      }).catch(console.error);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [idParam, solicitudParam, etapaParam, personaParam]);

  useEffect(() => {
    if (selectedSolicitud && !selectedSolicitudItem) {
      void queryClient.fetchQuery({ queryKey: ['solicitud-documento', selectedSolicitud], queryFn: () => casosUso.getProyectoServicio(selectedSolicitud!), staleTime: 5 * 60 * 1000 }).then(setSelectedSolicitudItem).catch(console.error);
    }
  }, [selectedSolicitud, selectedSolicitudItem, queryClient, casosUso]);

  useEffect(() => {
    if (selectedEtapa && !selectedEtapaItem) {
      void queryClient.fetchQuery({ queryKey: ['etapa-documento', selectedEtapa], queryFn: () => casosUso.getEtapa(selectedEtapa!), staleTime: 5 * 60 * 1000 }).then(etapa => {
        setSelectedEtapaItem(etapa);
        if (etapa?.id_proyecto_servicio && !selectedSolicitud) setSelectedSolicitud(etapa.id_proyecto_servicio);
      }).catch(console.error);
    }
  }, [selectedEtapa, selectedEtapaItem, selectedSolicitud, queryClient, casosUso]);

  useEffect(() => {
    if (selectedPersona && !selectedPersonaItem) {
      void queryClient.fetchQuery({ queryKey: ['cliente', selectedPersona], queryFn: () => casosUso.getCliente(selectedPersona!), staleTime: 5 * 60 * 1000 }).then(setSelectedPersonaItem).catch(console.error);
    }
  }, [selectedPersona, selectedPersonaItem, queryClient, casosUso]);

  useEffect(() => {
    if (selectedEtapaItem?.id_moneda) setFormData(prev => ({ ...prev, id_moneda: selectedEtapaItem.id_moneda ?? prev.id_moneda }));
  }, [selectedEtapaItem]);

  useEffect(() => {
    if (selectedPersona && selectedEtapa) {
      loadPersonaEtapaCobro(selectedEtapa, selectedPersona);
      if (view === 'form') {
        cargarPagosYDisponible(selectedEtapa, selectedPersona);
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedPersona, selectedEtapa, view]);

  const createMutation = useMutation({
    mutationFn: (data: PersonaLiquidacionInput) => casosUso.createLiquidacion(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['persona-liquidaciones'] });
      queryClient.invalidateQueries({ queryKey: ['realizadores', 'datos-iniciales'] });
      toast.success('Liquidación creada correctamente');
      setView('list');
      resetForm();
    },
    onError: (error: any) => {
      toast.error(error?.message || 'Error al crear liquidación');
    }
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: PersonaLiquidacionInputUpdate }) =>
      casosUso.updateLiquidacion(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['persona-liquidaciones'] });
      queryClient.invalidateQueries({ queryKey: ['realizadores', 'datos-iniciales'] });
      toast.success('Liquidación actualizada correctamente');
      setView('list');
      resetForm();
    },
    onError: (error: any) => {
      toast.error(error?.message || 'Error al actualizar liquidación');
    }
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => casosUso.deleteLiquidacion(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['persona-liquidaciones'] });
      queryClient.invalidateQueries({ queryKey: ['realizadores', 'datos-iniciales'] });
      toast.success('Liquidación eliminada');
    },
    onError: (error: unknown) => {
      toast.error((error as Error)?.message || 'Error al eliminar liquidación');
    }
  });

  const confirmarMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: { devengado?: number; tributario?: number; comision_bancaria?: number; gasto_empresa?: number; porcentaje_agencia?: number } }) =>
      casosUso.confirmarLiquidacion(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['persona-liquidaciones'] });
      queryClient.invalidateQueries({ queryKey: ['realizadores', 'datos-iniciales'] });
      toast.success('Liquidación confirmada');
      setConfirmModal({ isOpen: false, item: null });
      setConfirmData({ doc_pago_liquidacion: '', porcentaje_agencia: 10 });
    },
    onError: (error: any) => {
      toast.error(error?.message || 'Error al confirmar liquidación');
    }
  });

  const handleConfirmar = (item: PersonaLiquidacion) => {
    setConfirmModal({ isOpen: true, item });
    setConfirmData({ doc_pago_liquidacion: '', porcentaje_agencia: 10 });
  };

  const handleConfirmarSubmit = async () => {
    if (!confirmModal.item) return;
    const item = confirmModal.item;

    if (item.id_etapa && item.id_persona) {
      try {
        const validacion = await casosUso.validarLiquidar(item.id_etapa, item.id_persona);
        
        if (!validacion.puede_liquidar) {
          setConfirmModal({ isOpen: false, item: null });
          setValidacionModal({ isOpen: true, validacion });
          return;
        }
      } catch (error) {
        console.error('Error validando liquidación:', error);
      }
    }

    const porcentajeAgenciaLocal = confirmData.porcentaje_agencia || item.porcentaje_agencia || 10;
    const importeAgenciaLocal = Number(item.importe) * (porcentajeAgenciaLocal / 100);
    const devengado = Number(item.importe) - importeAgenciaLocal;
    
    confirmarMutation.mutate({
      id: item.id_liquidacion,
      data: {
        devengado,
        porcentaje_agencia: porcentajeAgenciaLocal,
        tributario: item.tributario || 5,
        comision_bancaria: item.comision_bancaria || 0,
        gasto_empresa: item.gasto_empresa || 0,
        doc_pago_liquidacion: confirmData.doc_pago_liquidacion || undefined
      } as any
    });
  };

  const resetForm = () => {
    setFormData({
      fecha_emision: toISODateLocal(),
      fecha_liquidacion: '',
      descripcion: '',
      id_moneda: monedas[0]?.id_moneda ?? 0,
      tipo_pago: 'TRANSFERENCIA',
      importe: 0,
      porcentaje_agencia: 10,
      tributario: 5,
      comision_bancaria: 0,
      gasto_empresa: 0,
      doc_pago_liquidacion: '',
      referencia_bancaria: '',
      factura: '',
      observacion: ''
    });
    setEditingId(null);
    setSelectedSolicitud(null); setSelectedSolicitudItem(null);
    setSelectedEtapa(null); setSelectedEtapaItem(null);
    setSelectedPersona(null); setSelectedPersonaItem(null);
    setSelectedPago(null);
    setPagosDisponibles([]);
    setDisponibleLiquidar(0);
    setPorCobrarPersona(0);
  };

  const obtenerPersonasEtapa = (idEtapa: number) =>
    queryClient.fetchQuery({
      queryKey: ['personas-etapa', idEtapa],
      queryFn: () => casosUso.getPersonasByEtapa(idEtapa),
      staleTime: 60 * 1000,
    });

  const calculateImporteGestion = () => {
    const importe = Number(formData.importe) || 0;
    const porcentaje = Number(formData.porcentaje_agencia) || 0;
    return importe * (porcentaje / 100);
  };

  const calculateDevengado = () => {
    const importe = Number(formData.importe) || 0;
    const importe_agencia = calculateImporteGestion();
    return importe - importe_agencia;
  };

  const calculateTributarioMonto = () => {
    const devengado = calculateDevengado();
    const tributario = Number(formData.tributario) || 0;
    return devengado * (tributario / 100);
  };

  const calculateSubtotal = () => {
    const devengado = calculateDevengado();
    const tributario_monto = calculateTributarioMonto();
    return devengado - tributario_monto;
  };

  const calculateNetoPagar = () => {
    const subtotal = calculateSubtotal();
    const gasto_empresa = Number(formData.gasto_empresa) || 0;
    const comision = Number(formData.comision_bancaria) || 0;
    return subtotal - gasto_empresa - comision;
  };

  const loadPersonaEtapaCobro = async (idEtapa: number, idPersona: number) => {
    try {
      const personasEtapa = await obtenerPersonasEtapa(idEtapa);
      const personaEtapa = personasEtapa.find((p: PersonaEtapa) => p.id_persona === idPersona);
      if (personaEtapa) {
        setPorCobrarPersona(Number(personaEtapa.por_cobrar) || 0);
      } else {
        setPorCobrarPersona(0);
      }
    } catch (error) {
      console.error('Error loading persona etapa:', error);
      setPorCobrarPersona(0);
    }
  };

  const handleSolicitudChange = (solicitud: ProyectoServicio) => {
    setSelectedSolicitud(solicitud.id_proyecto_servicio);
    setSelectedSolicitudItem(solicitud);
    setSelectedEtapa(null); setSelectedEtapaItem(null);
    setSelectedPersona(null); setSelectedPersonaItem(null);
    setSelectedPago(null); setPagosDisponibles([]); setDisponibleLiquidar(0);
    setFormData(prev => ({ ...prev, importe: 0 }));
  };

  const handleEtapaChange = (etapa: Etapa) => {
    setSelectedEtapa(etapa.id_etapa); setSelectedEtapaItem(etapa);
    setSelectedPersona(null); setSelectedPersonaItem(null);
    setSelectedPago(null); setPagosDisponibles([]); setDisponibleLiquidar(0);
    setFormData(prev => ({ ...prev, importe: 0, descripcion: etapa.descripcion || '', id_moneda: etapa.id_moneda ?? prev.id_moneda }));
  };

  const handlePersonaChange = (persona: Cliente) => {
    setSelectedPersona(persona.id_cliente); setSelectedPersonaItem(persona);
    setSelectedPago(null); setPagosDisponibles([]); setDisponibleLiquidar(0);
    setFormData(prev => ({ ...prev, importe: 0 }));
  };

  const cargarPagosYDisponible = async (idEtapa: number, idPersona: number) => {
    if (!idEtapa || !idPersona || idEtapa <= 0 || idPersona <= 0) {
      setPagosDisponibles([]);
      setDisponibleLiquidar(0);
      return;
    }
    try {
      const [pagosData, disponibleData] = await Promise.all([
        casosUso.getPagosDisponibles(idEtapa),
        casosUso.getDisponibleLiquidar(idEtapa, idPersona),
      ]);

      setPagosDisponibles(pagosData);
      setDisponibleLiquidar(disponibleData.disponible);

      if (!selectedPago && pagosData.length > 0) {
        const pago = pagosData[0];
        setSelectedPago(pago.id_pago_factura_servicio);
        const montoDisponible = Number(pago.monto_disponible);
        setFormData(prev => ({ ...prev, importe: Math.min(montoDisponible, disponibleData.disponible || montoDisponible), factura: pago.codigo_factura || prev.factura }));
      }
    } catch (error) {
      console.error('Error cargando pagos disponibles:', error);
      toast.error('Error al cargar pagos disponibles');
    }
  };

  const handlePagoChange = (pagoId: number | null) => {
    setSelectedPago(pagoId || null);
    
    if (pagoId) {
      const pago = pagosDisponibles.find(p => p.id_pago_factura_servicio === pagoId);
      if (pago) {
        const montoDisponible = Number(pago.monto_disponible);
        setFormData(prev => ({ ...prev, importe: Math.min(montoDisponible, porCobrarPersona || montoDisponible), factura: pago.codigo_factura || '' }));
      }
    }
  };

  const openForm = (item?: PersonaLiquidacion) => {
    if (item) {
      setEditingId(item.id_liquidacion);
      setFormData({
        fecha_emision: item.fecha_emision,
        fecha_liquidacion: item.fecha_liquidacion || '',
        descripcion: item.descripcion || '',
        id_moneda: item.id_moneda || (monedas[0]?.id_moneda ?? 0),
        tipo_pago: item.tipo_pago || 'TRANSFERENCIA',
        importe: item.importe || 0,
        porcentaje_agencia: item.porcentaje_agencia || 10,
        tributario: item.tributario || 5,
        comision_bancaria: item.comision_bancaria || 0,
        gasto_empresa: item.gasto_empresa || 0,
        doc_pago_liquidacion: item.doc_pago_liquidacion || '',
        referencia_bancaria: item.referencia_bancaria || '',
        factura: item.factura || '',
        observacion: item.observacion || ''
      });
      if (item.id_etapa && item.id_persona) {
        setSelectedSolicitud(null); setSelectedSolicitudItem(null);
        setSelectedEtapa(item.id_etapa); setSelectedEtapaItem(null);
        setSelectedPersona(item.id_persona); setSelectedPersonaItem(null);
        setSelectedPago(item.id_pago ?? null);
      }
    } else {
      resetForm();
      if (solicitudParam && etapaParam && personaParam) {
        setSelectedSolicitud(Number(solicitudParam));
        setSelectedEtapa(Number(etapaParam));
        setSelectedPersona(Number(personaParam));
        setSelectedSolicitudItem(null); setSelectedEtapaItem(null); setSelectedPersonaItem(null);
      }
    }
    setView('form');
  };

  const isSaving = createMutation.isPending || updateMutation.isPending;

  const handleSave = async () => {
    if (!selectedEtapa || !selectedPersona) {
      toast.error('Debe seleccionar una etapa y una persona');
      return;
    }

    if (!formData.id_moneda) {
      toast.error('Debe seleccionar una moneda');
      return;
    }

    try {
      const validacion = await casosUso.validarLiquidar(selectedEtapa, selectedPersona);
      
      if (!validacion.puede_liquidar) {
        setValidacionModal({ isOpen: true, validacion });
        return;
      }
    } catch (error) {
      console.error('Error validando liquidación:', error);
    }

    const baseData: any = {
      id_etapa: selectedEtapa,
      id_persona: selectedPersona,
      id_pago: selectedPago,
      importe: Number(formData.importe) || undefined,
      fecha_emision: formData.fecha_emision || toISODateLocal(),
      fecha_liquidacion: formData.fecha_liquidacion || undefined,
      descripcion: formData.descripcion || undefined,
      id_moneda: monedaContrato || formData.id_moneda || undefined,
      tipo_pago: formData.tipo_pago,
      porcentaje_agencia: Number(formData.porcentaje_agencia) || 10,
      tributario: Number(formData.tributario) || 5,
      comision_bancaria: Number(formData.comision_bancaria) || 0,
      gasto_empresa: Number(formData.gasto_empresa) || 0,
      referencia_bancaria: formData.referencia_bancaria || undefined,
      factura: formData.factura || undefined,
      observacion: formData.observacion || undefined
    };

    if (editingId) {
      updateMutation.mutate({ id: editingId, data: baseData });
    } else {
      createMutation.mutate(baseData as PersonaLiquidacionInput);
    }
  };

  const getPersonaNombre = (id?: number) => {
    if (!id) return 'N/A';
    const persona = selectedPersonaItem?.id_cliente === id ? selectedPersonaItem : personas.find((p: Cliente) => p.id_cliente === id);
    return persona ? nombreMostrado(persona) : `Persona #${id}`;
  };

  const getMonedaSimbolo = (id?: number) => {
    if (!id) return '';
    const moneda = monedas.find((m: Moneda) => m.id_moneda === id);
    return moneda ? moneda.simbolo : '';
  };

  const generatePersonaLiquidacionHTML = async (liquidacion: PersonaLiquidacion, autorizadoPor: string, cargoAutorizado: string, revisadoPor: string, nombreCertificacion?: string, solicitudDocumento?: ProyectoServicio) => {
    const solicitud = solicitudDocumento;
    const moneda = monedas.find((m: Moneda) => m.id_moneda === liquidacion.id_moneda);
    const realizadorResumen = selectedPersonaItem?.id_cliente === liquidacion.id_persona ? selectedPersonaItem : personas.find((p: Cliente) => p.id_cliente === liquidacion.id_persona);
    const [realizador, clienteProyecto] = await Promise.all([
      liquidacion.id_persona
        ? queryClient.fetchQuery({
            queryKey: ['cliente-documento-realizador', liquidacion.id_persona],
            queryFn: () => casosUso.getCliente(liquidacion.id_persona!),
            staleTime: 5 * 60 * 1000,
          }).catch(() => realizadorResumen)
        : Promise.resolve(realizadorResumen),
      solicitud?.id_cliente
        ? queryClient.fetchQuery({
            queryKey: ['cliente-documento-proyecto', solicitud.id_cliente],
            queryFn: () => casosUso.getCliente(solicitud.id_cliente!),
            staleTime: 5 * 60 * 1000,
          }).catch(() => undefined)
        : Promise.resolve(undefined),
    ]);
    let idContrato = solicitud?.id_contrato;
    if (!idContrato && solicitud?.id_suplemento) {
      const suplemento = await queryClient.fetchQuery({
        queryKey: ['suplemento-documento', solicitud.id_suplemento],
        queryFn: () => casosUso.getSuplemento(solicitud.id_suplemento!),
        staleTime: 5 * 60 * 1000,
      }).catch(() => undefined);
      idContrato = suplemento?.id_contrato;
    }
    const [contrato, suplementosIniciales] = await Promise.all([
      idContrato
        ? queryClient.fetchQuery({
            queryKey: ['contrato-documento', idContrato],
            queryFn: () => casosUso.getContrato(idContrato!),
            staleTime: 5 * 60 * 1000,
          }).catch(() => undefined)
        : Promise.resolve(undefined),
      idContrato
        ? queryClient.fetchQuery({
            queryKey: ['suplementos-documento', idContrato, 0],
            queryFn: () => casosUso.getSuplementosByContrato(idContrato!, 0, 100),
            staleTime: 5 * 60 * 1000,
          }).catch(() => [])
        : Promise.resolve([]),
    ]);
    const codigoContrato = contrato?.codigo || 'N/A';
    const codigoProyecto = solicitud?.codigo_proyecto || solicitud?.codigo_solicitud || solicitud?.numero || '';
    const simboloContrato = contrato?.moneda?.simbolo || moneda?.simbolo || '';
    let valorContratoTotal = Number(contrato?.monto || 0);
    valorContratoTotal += suplementosIniciales.reduce(
      (total, suplemento) => total + Number(suplemento.monto || 0), 0,
    );
    let skipSuplementos = suplementosIniciales.length;
    let paginaSuplementos = suplementosIniciales;
    while (idContrato && paginaSuplementos.length === 100) {
      paginaSuplementos = await queryClient.fetchQuery({
        queryKey: ['suplementos-documento', idContrato, skipSuplementos],
        queryFn: () => casosUso.getSuplementosByContrato(idContrato!, skipSuplementos, 100),
        staleTime: 5 * 60 * 1000,
      });
      valorContratoTotal += paginaSuplementos.reduce(
        (total, suplemento) => total + Number(suplemento.monto || 0), 0,
      );
      skipSuplementos += paginaSuplementos.length;
    }
    const valorContrato = contrato ? `${formatCifra(valorContratoTotal)} ${simboloContrato}`.trim() : 'N/A';
    
    const confectionadoPor = user ? `${user.nombre || ''} ${user.primer_apellido || ''}`.trim() : '';
    const cargoUsuario = user?.cargo || '';
    
    const empresa = user?.dependencia;
    const empresaNombre = empresa?.nombre || 'Empresa';
    const empresaDireccion = empresa?.direccion || '';
    const empresaTelefono = empresa?.telefono || '';
    const empresaEmail = empresa?.email || '';
    const empresaReeup = empresa?.reeup || '';
    const marcaEmpresa = empresaActual();
    const nombreEmpresaMarca = marcaEmpresa.nombre || 'Empresa';
    
    const nombreRealizador = nombreMostrado(realizador) || 'N/A';
    const realizadorNatural = realizador?.cliente_natural;
    const nombreRealizadorCompleto = realizadorNatural
      ? [realizadorNatural.nombre, realizadorNatural.primer_apellido, realizadorNatural.segundo_apellido].filter(Boolean).join(' ')
      : nombreRealizador;
    const realizadorEsNatural = realizador?.tipo_persona === 'NATURAL' || Boolean(realizadorNatural);
    const codigoRealizador = realizadorEsNatural
      ? realizadorNatural?.carnet_identidad
      : realizador?.cliente_juridica?.codigo_reup;
    const etiquetaCodigoRealizador = realizadorEsNatural ? 'CI' : 'REUP';
    const cuentaRealizador = realizador?.cuentas?.[0]
      ? [realizador.cuentas[0].banco, realizador.cuentas[0].numero_cuenta].filter(Boolean).join(' - ')
      : 'N/A';

    const clienteNatural = clienteProyecto?.cliente_natural;
    const nombreClienteCompleto = clienteProyecto
      ? (clienteNatural
          ? [clienteNatural.nombre, clienteNatural.primer_apellido, clienteNatural.segundo_apellido].filter(Boolean).join(' ')
          : nombreMostrado(clienteProyecto))
      : 'N/A';
    const clienteProyectoEsNatural = clienteProyecto?.tipo_persona === 'NATURAL' || Boolean(clienteNatural);
    const codigoClienteProyecto = clienteProyectoEsNatural
      ? clienteNatural?.carnet_identidad
      : clienteProyecto?.cliente_juridica?.codigo_reup;
    const etiquetaCodigoClienteProyecto = clienteProyectoEsNatural ? 'CI' : 'REUP';
    const cuentaCliente = clienteProyecto?.cuentas?.[0]
      ? [clienteProyecto.cuentas[0].banco, clienteProyecto.cuentas[0].numero_cuenta].filter(Boolean).join(' - ')
      : 'N/A';

    const nombreMoneda = moneda?.denominacion || '';

    const descripcionLiquidacion = liquidacion?.descripcion || '';
    const observacionLiquidacion = escapeHtml(liquidacion?.observacion || '');
    const referenciaBancaria = liquidacion?.referencia_bancaria || '';
    const facturaLiquidacion = liquidacion?.factura || '';

    // Mantener todos los cálculos en valores numéricos y formatear solo al imprimir.
    const importeNumero = Number(liquidacion.importe || 0);
    const porcentajeAgenciaLocal = Number(liquidacion.porcentaje_agencia || 10);
    const importeAgenciaNumero = Number(liquidacion.importe_agencia ?? (importeNumero * porcentajeAgenciaLocal / 100));
    const devengadoNumero = Number(liquidacion.devengado ?? (importeNumero - importeAgenciaNumero));
    const tributario = Number(liquidacion.tributario || 5);
    const tributarioMontoNumero = Number(liquidacion.tributario_monto ?? (devengadoNumero * tributario / 100));
    const comisionBancariaNumero = Number(liquidacion.comision_bancaria || 0);
    const gastoEmpresaNumero = Number(liquidacion.gasto_empresa || 0);
    const subtotalNumero = devengadoNumero - tributarioMontoNumero;
    const netoPagarNumero = Number(liquidacion.neto_pagar ?? (subtotalNumero - comisionBancariaNumero - gastoEmpresaNumero));
    const importe = formatCifra(importeNumero);
    const importeAgenciaLocal = formatCifra(importeAgenciaNumero);
    const devengado = formatCifra(devengadoNumero);
    const tributarioMonto = formatCifra(tributarioMontoNumero);
    const comisionBancaria = formatCifra(comisionBancariaNumero);
    const gastoEmpresa = formatCifra(gastoEmpresaNumero);
    const subtotal = formatCifra(subtotalNumero);
    const netoPagar = formatCifra(netoPagarNumero);

    const direccionRealizador = [realizador?.direccion, realizador?.municipio?.nombre, realizador?.provincia?.nombre].filter(Boolean).join(', ');
    const direccionCliente = [clienteProyecto?.direccion, clienteProyecto?.municipio?.nombre, clienteProyecto?.provincia?.nombre].filter(Boolean).join(', ');
    const cuentaRealizadorTexto = cuentaRealizador || 'N/A';
    const cuentaClienteTexto = cuentaCliente || 'N/A';

    const fechaLiquidacion = formatFecha(liquidacion.fecha_liquidacion) || 'N/A';
    
    return `<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=yes">
    <title>Liquidación | ${liquidacion.numero}</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { background: #dbdbdb; display: flex; justify-content: center; align-items: center; min-height: 100vh; font-family: Verdana, Geneva, sans-serif; padding: 40px 20px; }
        .documento { max-width: 920px; width: 100%; background: white; box-shadow: 0 12px 28px rgba(0, 0, 0, 0.2); padding: 1.5rem 1.5rem 2.5rem 1.5rem; border-radius: 4px; }
        .texto { font-family: Verdana, Geneva, sans-serif; font-size: 10pt; line-height: 1.15; color: #111; }
        .header-tcp { display: flex; justify-content: space-between; align-items: center; margin-bottom: 0; gap: 15px; }
        .header-logo { display: flex; align-items: center; gap: 10px; min-width: 120px; }
        .header-logo img { width: 160px; height: 160px; object-fit: contain; background: transparent; mix-blend-mode: multiply; }
        .header-center { text-align: center; flex: 1; }
        .tcp-title { font-size: 16pt; font-weight: 800; letter-spacing: 0.5px; text-transform: uppercase; color: black; }
        .nombre-titular { font-size: 11pt; font-weight: bold; margin-top: 6px; }
        .direccion-contacto { font-size: 9pt; margin-top: 5px; line-height: 1.2; }
        .telefonos { font-size: 9pt; font-weight: 500; margin-top: 3px; }
        .email { font-size: 9pt; color: black; }
        .header-box { width: 300px; flex: 0 0 300px; border: 2px solid black; background: white; padding: 12px 14px; min-width: 0; border-radius: 4px; }
        .header-box-title { font-size: 13pt; font-weight: 800; text-transform: uppercase; color: black; margin-bottom: 6px; border-bottom: 1px solid black; padding-bottom: 4px; }
        .header-box-row { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; font-size: 10pt; margin-bottom: 3px; text-align: right; }
        .header-box-row strong { flex: 0 0 auto; font-weight: 700; text-align: left; }
        .header-box-row.total-final { font-weight: 800; font-size: 10pt; border-top: 1px solid #000; margin-top: 6px; padding-top: 6px; }
        .fila-fechas { display: flex; justify-content: space-between; margin: 18px 0 12px 0; border-bottom: none; padding-bottom: 12px; }
        .bloque-fecha { font-weight: 600; font-size: 10pt; }
        .info-personas { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; margin-top: 12px; margin-bottom: 16px; }
        .info-proyecto { background: white; padding: 10px 12px; border: 1px solid #111; border-radius: 3px; font-size: 10pt; min-width: 0; box-sizing: border-box; }
        .info-proyecto-title { display: grid; grid-template-columns: 1fr auto 1fr; align-items: baseline; gap: 8px; font-size: 11pt; font-weight: 800; text-transform: uppercase; text-align: center; background: #4b5563; color: #fff; padding: 5px 8px; margin: -10px -12px 8px; border-radius: 2px 2px 0 0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
        .info-proyecto-title > span:first-child { grid-column: 2; }
        .info-proyecto-code { grid-column: 3; justify-self: end; font-size: 10pt; font-weight: 700; text-transform: none; white-space: nowrap; }
        .info-proyecto-row { margin-bottom: 4px; }
        .datos-persona { line-height: 1.25; min-width: 0; overflow: visible; overflow-wrap: anywhere; } .datos-persona > div { display: block; max-width: 100%; min-width: 0; white-space: normal; overflow: visible; overflow-wrap: anywhere; word-break: normal; }
        .datos-persona > .fila-nombre-codigo { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; }
        .datos-persona > .fila-nombre-codigo > span:first-child { min-width: 0; }
        .datos-persona > .fila-nombre-codigo > span:last-child { flex: 0 0 auto; white-space: nowrap; text-align: right; }
        .datos-persona > div { margin-bottom: 2px; }
        .cuenta-persona { margin-top: 5px; }
        .descripcion-resumen { display: flex; align-items: flex-start; justify-content: space-between; gap: 24px; margin-top: 12px; margin-bottom: 18px; }
        .texto-descripcion { flex: 1 1 auto; min-width: 0; font-size: 10pt; line-height: 1.25; overflow-wrap: anywhere; }
        .texto-descripcion strong { font-weight: 800; }
        .resumen-derecha { flex: 0 0 270px; margin-top: 0; }
        .observaciones-documento { display: block; width: 100%; min-width: 0; height: auto; max-height: none; margin: 8px 0 12px; padding: 0; border: 0; font-size: 10pt; line-height: 1.2; text-align: left; white-space: pre-wrap; overflow: visible; overflow-wrap: anywhere; word-break: break-word; }
        .resumen-derecha { display: flex; justify-content: flex-end; margin-top: 0; }
        .cuadro-totales { width: 270px; flex: 0 0 270px; border: 2px solid #111; border-radius: 4px; background: white; padding: 12px 15px; font-size: 10pt; font-family: Verdana, Geneva, sans-serif; box-sizing: border-box; }
        .linea-total { display: flex; justify-content: space-between; gap: 10px; margin-bottom: 5px; }
        .linea-total span:last-child { text-align: right; white-space: nowrap; }
        .total-final { font-weight: 800; font-size: 11pt; border-top: 1px solid #000; margin-top: 8px; padding-top: 6px; }
        .devengado-total-row { font-weight: bold; border-top: 1px solid #333; margin-top: 6px; padding-top: 4px; }
        .firmas { display: flex; flex-direction: column; gap: 20px; margin-top: 32px; margin-bottom: 16px; }
        .fila-nombres { display: flex; justify-content: space-between; gap: 20px; }
        .fila-firmas { display: flex; justify-content: space-between; gap: 20px; }
        .bloque-firma { flex: 1; padding-top: 8px; font-size: 10pt; text-align: left; }
        .bloque-firma p { margin: 2px 0; }
        .cargo { font-size: 10pt; color: #2c2c2c; }
        .nota-revisado { margin-top: 18px; font-size: 10pt; text-align: right; border-top: 1px solid #ddd; padding-top: 8px; font-style: italic; }
        @media screen and (max-width: 650px) { .documento { padding: 1rem; } .cuadro-totales { width: 100%; flex-basis: auto; } .firmas { flex-direction: column; gap: 20px; } .fila-nombres { flex-direction: column; gap: 20px; } .fila-firmas { flex-direction: column; gap: 20px; } .header-tcp { flex-direction: column; } .header-box { width: 100%; flex-basis: auto; margin-top: 15px; } .descripcion-resumen { flex-direction: column; } .resumen-derecha { width: 100%; flex-basis: auto; } .info-personas { grid-template-columns: 1fr; } }
        /* Las firmas ocupan una zona reservada en cada página impresa.
           El footer permanece dentro del área imprimible para evitar recortes. */
        @page { size: A4; margin: 18mm 8mm 22mm; }
        @media print {
          html, body { width: auto !important; min-width: 0 !important; margin: 0 !important; padding: 0 !important; }
          body { background: white; display: block; min-height: 0; }
          .documento { box-sizing: border-box; max-width: none; width: 100%; margin: 0; box-shadow: none; border-radius: 0; padding: 0; }
          .print-header { position: static; inset: auto; z-index: auto; width: 100%; background: white; padding: 0; break-after: avoid-page; page-break-after: avoid; }
          /* Cabecera dimensionada para el ancho imprimible A4: evita que el
             cuadro de Liquidación desborde el papel o quede recortado. */
          .header-tcp { display: grid; grid-template-columns: 90px minmax(0, 1fr) 250px; gap: 8px; align-items: start; width: 100%; min-width: 0; break-inside: avoid-page; page-break-inside: avoid; }
          .header-logo { min-width: 0; width: 90px; }
          .header-logo img { display: block; width: 90px; height: 90px; max-width: 100%; object-fit: contain; }
          .header-center { min-width: 0; overflow-wrap: anywhere; }
          .tcp-title { font-size: 14pt; letter-spacing: 0; overflow-wrap: anywhere; }
          .nombre-titular { font-size: 11pt; }
          .direccion-contacto, .telefonos, .email { font-size: 10pt; overflow-wrap: anywhere; }
          .header-box { box-sizing: border-box; width: 250px; min-width: 0; flex: none; padding: 9px 10px; break-inside: avoid-page; page-break-inside: avoid; }
          .header-box-title { font-size: 12pt; }
          .header-box-row { gap: 4px; font-size: 10pt; line-height: 1.2; overflow-wrap: anywhere; }
          .header-box-row strong { flex: 0 1 auto; }
          .info-personas { display: grid; grid-template-columns: minmax(0, 1fr); gap: 8px; break-inside: auto; }
          .info-proyecto { min-width: 0; break-inside: avoid-page; page-break-inside: avoid; }
          .info-proyecto-title { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
          /* Grid sustituye al flex en impresión para estabilizar la paginación. */
          .descripcion-resumen { display: grid; grid-template-columns: minmax(0, 1fr) 240px; align-items: start; gap: 12px; margin: 10px 0 12px; break-inside: auto; page-break-inside: auto; }
          .texto-descripcion { min-width: 0; overflow: visible; overflow-wrap: anywhere; }
          .resumen-derecha { display: flex; justify-content: flex-end; width: 100%; min-width: 0; }
          .cuadro-totales { box-sizing: border-box; width: 240px; max-width: 100%; flex: 0 1 240px; padding: 9px 10px; }
          .documento, .observaciones-documento { height: auto !important; max-height: none !important; overflow: visible !important; }
          /* Mantener las observaciones completas en una página cuando sea posible.
             Si no caben en el espacio restante, el navegador las inicia en la siguiente. */
          .observaciones-documento { display: block; box-sizing: border-box; width: 100%; min-width: 0; margin: 8px 0 12px; padding: 0; border: 0; font-size: 10pt; line-height: 1.2; white-space: pre-wrap; overflow-wrap: anywhere; word-break: break-word; break-inside: avoid-page; page-break-inside: avoid; orphans: 2; widows: 2; }
          /* El footer fijo se repite en cada página impresa; el margen inferior
             de @page reserva su espacio y evita que tape el contenido. */
          .print-footer { position: fixed; left: 0; right: 0; bottom: 0; z-index: 10; display: block; width: auto; margin: 0; padding: 0 0 3mm; background: white; }
          .firmas { display: flex; flex-direction: column; margin: 0; gap: 3mm; break-inside: avoid; page-break-inside: avoid; }
          .fila-firmas { display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8mm !important; margin-top: 0 !important; break-inside: avoid-page; page-break-inside: avoid; }
          .bloque-firma { min-width: 0; padding-top: 0; break-inside: avoid-page; page-break-inside: avoid; }
          .bloque-firma div[style*="border-bottom"] { margin-top: 8px !important; }
          .bloque-firma p { margin: 2px 0; }
        }
    </style>
</head>
<body>
<div class="documento texto">
    <div class="print-header">
    <div class="header-tcp">
        <div class="header-logo">
            <img src="${LOGO_EMPRESA}" alt="Logo empresa" />
        </div>
        <div class="header-center">
            <div class="tcp-title">${marcaEmpresa.razonSocial.toUpperCase()}</div>
            <div class="nombre-titular">${empresaNombre}</div>
            <div class="direccion-contacto">${empresaDireccion}</div>
            <div class="telefonos">Tel: ${empresaTelefono}</div>
            <div class="email">${empresaEmail}</div>
            ${empresaReeup ? `<div class="direccion-contacto" style="margin-top: 2px;">Código: ${empresaReeup}</div>` : ''}
        </div>
        <div class="header-box">
            <div class="header-box-title">Liquidación</div>
            <div class="header-box-row"><strong>Número:</strong> ${liquidacion.numero || 'N/A'}</div>
            <div class="header-box-row"><strong>Moneda:</strong> ${nombreMoneda || 'N/A'}</div>
            <div class="header-box-row"><strong>Fecha:</strong> ${fechaLiquidacion}</div>
            <div class="header-box-row" style="border-top: 1px solid black; padding-top: 4px; margin-top: 4px;"><strong>Código contrato:</strong> ${codigoContrato}</div>
            <div class="header-box-row"><strong>Valor:</strong> ${valorContrato}</div>
            <div class="header-box-row"><strong>Factura:</strong> ${facturaLiquidacion || 'N/A'}</div>
            <div class="header-box-row"><strong>Ref. pago:</strong> ${referenciaBancaria || 'N/A'}</div>
        </div>
    </div>
    </div>

    <div class="info-personas">
        <div class="info-proyecto">
            <div class="info-proyecto-title"><span>Realizador</span></div>
            <div class="info-proyecto-row datos-persona">
                <div class="fila-nombre-codigo"><span><strong>Nombre:</strong> ${nombreRealizadorCompleto || 'N/A'}</span>${codigoRealizador ? `<span>${etiquetaCodigoRealizador}: ${codigoRealizador}</span>` : ''}</div>
                <div><strong>Dirección:</strong> ${direccionRealizador || 'N/A'}</div>
            </div>
            <div class="info-proyecto-row cuenta-persona"><strong>Cuenta bancaria:</strong> ${cuentaRealizadorTexto}</div>
        </div>
        <div class="info-proyecto">
            <div class="info-proyecto-title"><span>Proyecto</span>${codigoProyecto ? `<span class="info-proyecto-code">${codigoProyecto}</span>` : '<span></span>'}</div>
            <div class="info-proyecto-row datos-persona">
                <div class="fila-nombre-codigo nombre-cliente-documento"><span><strong>Nombre:</strong> ${nombreClienteCompleto || 'N/A'}</span>${codigoClienteProyecto ? `<span>${etiquetaCodigoClienteProyecto}: ${codigoClienteProyecto}</span>` : ''}</div>
                <div><strong>Dirección:</strong> ${direccionCliente || 'N/A'}</div>
            </div>
            <div class="info-proyecto-row cuenta-persona"><strong>Cuenta bancaria:</strong> ${cuentaClienteTexto}</div>
        </div>
    </div>

    <div class="descripcion-resumen">
        <div class="texto-descripcion">${descripcionLiquidacion ? `<strong>Descripción:</strong> ${descripcionLiquidacion}` : ''}</div>
        <div class="resumen-derecha">
            <div class="cuadro-totales">
                <div class="linea-total"><span>Importe:</span><span>${importe}</span></div>
                <div class="linea-total"><span>Importe ${nombreEmpresaMarca} (${porcentajeAgenciaLocal}%):</span><span>${importeAgenciaLocal}</span></div>
                <div class="linea-total devengado-total-row"><span>Devengado:</span><span>${devengado}</span></div>
                <div class="linea-total"><span>Tributario (${tributario}%):</span><span>${tributarioMonto}</span></div>
                <div class="linea-total"><span>Subtotal:</span><span>${subtotal}</span></div>
                <div class="linea-total"><span>Comisión bancaria:</span><span>${comisionBancaria}</span></div>
                <div class="linea-total"><span>Gasto de empresa:</span><span>${gastoEmpresa}</span></div>
                <div class="linea-total total-final"><span>Neto a pagar:</span><span>${netoPagar}</span></div>
            </div>
        </div>
    </div>
    ${observacionLiquidacion ? `<div class="observaciones-documento"><strong>Observaciones:</strong> ${observacionLiquidacion}</div>` : ''}

    <div class="print-footer">
    <div class="firmas">
        <div class="fila-firmas" style="display: flex; justify-content: space-between; gap: 40px;">
            <div class="bloque-firma" style="flex: 1;">
                <p><strong>Confeccionado por:</strong></p>
                <p>${confectionadoPor}</p>
                <p class="cargo">${cargoUsuario}</p>
                <div style="border-bottom: 1px solid #222; margin-top: 30px;"></div>
                <p style="margin-top: 4px;">Firma</p>
            </div>
            <div class="bloque-firma" style="flex: 1;">
                <p><strong>Realizador:</strong></p>
                <p>${nombreRealizador}</p>
                <br>
                <div style="border-bottom: 1px solid #222; margin-top: 30px;"></div>
                <p style="margin-top: 4px;">Firma</p>
            </div>
        </div>
        <div class="fila-firmas" style="display: flex; justify-content: space-between; gap: 40px; margin-top: 30px;">
            <div class="bloque-firma" style="flex: 1;">
                <p><strong>Autorizado por:</strong></p>
                <p>${autorizadoPor || ' '}</p>
                <p class="cargo">${cargoAutorizado || ' '}</p>
                <br>
                <div style="border-bottom: 1px solid #222; margin-top: 30px;"></div>
                <p style="margin-top: 4px;">Firma</p>
            </div>
            <div class="bloque-firma" style="flex: 1;">
                <p><strong>Revisado por:</strong></p>
                <p>${revisadoPor || ''}</p>
                <p>Economia SA</p>
                <div style="border-bottom: 1px solid #222; margin-top: 30px;"></div>
                <p style="margin-top: 4px;">Firma</p>
            </div>
        </div>
    </div>
    </div>
</div>
</body>
</html>`;
  };

  const cargarDatosDocumento = async (liquidacion: PersonaLiquidacion) => {
    const etapaDocumento = liquidacion.id_etapa
      ? await queryClient.fetchQuery({
          queryKey: ['etapa-documento', liquidacion.id_etapa],
          queryFn: () => casosUso.getEtapa(liquidacion.id_etapa!),
          staleTime: 5 * 60 * 1000,
        }).catch(() => undefined)
      : undefined;
    const [solicitudDocumento, certificaciones] = await Promise.all([
      etapaDocumento?.id_proyecto_servicio
        ? queryClient.fetchQuery({
            queryKey: ['solicitud-documento', etapaDocumento.id_proyecto_servicio],
            queryFn: () => casosUso.getProyectoServicio(etapaDocumento.id_proyecto_servicio),
            staleTime: 5 * 60 * 1000,
          }).catch(() => undefined)
        : Promise.resolve(undefined),
      etapaDocumento?.tipo_etapa === 'CERTIFICACIONES'
        ? queryClient.fetchQuery({
            queryKey: ['certificaciones-documento', etapaDocumento.id_etapa],
            queryFn: () => casosUso.getCertificacionesByEtapa(etapaDocumento.id_etapa),
            staleTime: 5 * 60 * 1000,
          }).catch(() => [])
        : Promise.resolve([]),
    ]);
    return {
      solicitudDocumento,
      nombreCertificacion: certificaciones[0]?.nombre,
    };
  };

  const mostrarCargaDocumento = (ventana: Window) => {
    ventana.document.open();
    ventana.document.write(
      '<!doctype html><html lang="es"><meta charset="utf-8"><title>Preparando liquidación</title><body style="font-family:Arial,sans-serif;padding:32px;color:#334155"><p>Preparando documento de liquidación...</p></body></html>',
    );
    ventana.document.close();
  };

  const mostrarErrorDocumento = (ventana: Window) => {
    ventana.document.body.innerHTML =
      '<main style="font-family:Arial,sans-serif;padding:32px;color:#991b1b"><h2>No se pudo preparar el documento</h2><p>Vuelva a intentarlo. Si el problema continúa, revise la conexión con el servidor.</p></main>';
  };

  const esperarDocumentoListoParaImprimir = async (ventana: Window) => {
    const documento = ventana.document;
    const imagenes = Array.from(documento.images);
    await Promise.all(imagenes.map((imagen) => {
      if (imagen.complete) return Promise.resolve();
      return new Promise<void>((resolve) => {
        imagen.addEventListener('load', () => resolve(), { once: true });
        imagen.addEventListener('error', () => resolve(), { once: true });
      });
    }));
    if (documento.fonts?.ready) await documento.fonts.ready;
    await new Promise<void>((resolve) => {
      ventana.requestAnimationFrame(() => ventana.requestAnimationFrame(() => resolve()));
    });
  };

  const handlePrint = async () => {
    if (!printModal.liquidacion) return;
    const ventana = window.open('', '_blank');
    if (!ventana) {
      toast.error('Bloqueador de popups detectado. Permita ventanas emergentes para este sitio.');
      return;
    }
    mostrarCargaDocumento(ventana);
    try {
      const liquidacion = printModal.liquidacion;
      const datos = await cargarDatosDocumento(liquidacion);
      const html = await generatePersonaLiquidacionHTML(
        liquidacion,
        printModal.autorizado_por,
        printModal.cargo_autorizado || '',
        printModal.revisado_por,
        datos.nombreCertificacion,
        datos.solicitudDocumento,
      );
      ventana.document.open();
      ventana.document.write(html);
      ventana.document.close();
      await esperarDocumentoListoParaImprimir(ventana);
      ventana.focus();
      ventana.print();
      setPrintModal({ isOpen: false, liquidacion: null, autorizado_por_id: null, autorizado_por: '', cargo_autorizado: '', revisado_por: '' });
    } catch (error) {
      mostrarErrorDocumento(ventana);
      toast.error('No se pudo preparar el documento de liquidación');
      console.error('Error al generar documento de liquidación:', error);
    }
  };

  const handleViewDocument = async (liquidacion: PersonaLiquidacion) => {
    const ventana = window.open('', '_blank');
    if (!ventana) {
      toast.error('Bloqueador de popups detectado. Permita ventanas emergentes para este sitio.');
      return;
    }
    mostrarCargaDocumento(ventana);
    try {
      const datos = await cargarDatosDocumento(liquidacion);
      const html = await generatePersonaLiquidacionHTML(
        liquidacion,
        '',
        '',
        '',
        datos.nombreCertificacion,
        datos.solicitudDocumento,
      );
      ventana.document.open();
      ventana.document.write(html);
      ventana.document.close();
    } catch (error) {
      mostrarErrorDocumento(ventana);
      toast.error('No se pudo preparar el documento de liquidación');
      console.error('Error al previsualizar documento de liquidación:', error);
    }
  };

  const filteredLiquidaciones = useMemo(
    () =>
      filtrarLiquidaciones(liquidaciones, {
        activeTab,
        filtroEtapa,
        filtroPersona,
      }),
    [liquidaciones, activeTab, filtroEtapa, filtroPersona],
  );

  return (
    <div className="space-y-6">
      {view === 'list' && (
      <>
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
            <div className="flex items-center gap-4">
              {(filtroPersona || filtroEtapa) && (
                <Button variant="outline" onClick={() => navigate(filtroEtapa ? `/proyectos/realizadores?etapa=${filtroEtapa}` : '/proyectos/realizadores')} className="gap-2">
                  <ArrowLeft className="h-4 w-4" />
                  Volver a Realizadores
                </Button>
              )}
              <div className="p-3 bg-gradient-to-br from-brand-500 to-brand-600 rounded-xl shadow-lg animate-bounce-subtle">
                <ScrollText className="h-8 w-8 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">Liquidaciones</h1>
                <p className="text-gray-500 mt-1">
                  Gestión de liquidaciones a realizadores
                  {filtroEtapa || filtroPersona || searchTerm || activeTab !== 'todas'
                    ? ` (${filteredLiquidaciones.length} filtradas)`
                    : ` (${totalLiquidacionesPersona ?? liquidaciones.length} registradas)`}
                </p>
              </div>
            </div>
            <CreateButton
              label={
                !!filtroPersona && !!filtroEtapa && porCobrarPersona <= 0
                  ? 'Liquidado'
                  : 'Nueva Liquidación'
              }
              onClick={() => openForm()}
              disabled={!!(filtroPersona && filtroEtapa) && porCobrarPersona <= 0}
              className="shadow-lg hover:shadow-xl"
            />
          </div>

          <div className="flex gap-4 border-b">
            {(['todas', 'pendientes', 'liquidadas'] as TabType[]).map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-4 py-2 font-medium transition-colors ${
                  activeTab === tab
                    ? 'text-brand-600 border-b-2 border-brand-600'
                    : 'text-gray-500 hover:text-gray-700'
                }`}
              >
                {tab.charAt(0).toUpperCase() + tab.slice(1)}
              </button>
            ))}
          </div>

          <div className="flex gap-4 items-center">
            <div className="relative flex-1 max-w-md">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <input
                type="text"
                placeholder="Buscar liquidaciones..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pl-10 pr-4 py-2 border rounded-lg focus:ring-2 focus:ring-brand-500 focus:border-transparent"
              />
            </div>
          </div>

          <div className="space-y-3 md:hidden">
            {isLoading ? (
              <div className="rounded-xl border border-gray-200 bg-white px-4 py-12 text-center text-gray-500">Cargando...</div>
            ) : filteredLiquidaciones.length === 0 ? (
              <div className="rounded-xl border border-gray-200 bg-white px-4 py-12 text-center text-gray-500">No hay liquidaciones</div>
            ) : (
              filteredLiquidaciones.map((liquidacion: PersonaLiquidacion) => (
                <MobileRecordCard
                  key={liquidacion.id_liquidacion}
                  title={liquidacion.numero || `#${liquidacion.id_liquidacion}`}
                  subtitle={getPersonaNombre(liquidacion.id_persona)}
                  icon={<Tag className="h-4 w-4" />}
                  badges={
                    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                      liquidacion.confirmado ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'
                    }`}>
                      {liquidacion.confirmado ? 'Confirmada' : 'Pendiente'}
                    </span>
                  }
                  fields={[
                    { label: 'Fecha', value: formatFecha(liquidacion.fecha_emision) },
                    { label: 'Importe', value: `${getMonedaSimbolo(liquidacion.id_moneda)} ${formatCifra(liquidacion.importe)}` },
                    { label: 'Neto pagar', value: `${getMonedaSimbolo(liquidacion.id_moneda)} ${formatCifra(liquidacion.neto_pagar)}` },
                  ]}
                  onOpen={() => setDetailModal({ isOpen: true, item: liquidacion })}
                  openLabel={`Ver detalle de la liquidación ${liquidacion.numero || liquidacion.id_liquidacion}`}
                  actions={
                    <>
                      {!liquidacion.confirmado && (
                        <IconButton
                          label="Confirmar liquidación"
                          icon={<Check className="h-4 w-4" />}
                          onClick={() => handleConfirmar(liquidacion)}
                        />
                      )}
                      <IconButton
                        label="Ver documento"
                        icon={<Eye className="h-4 w-4" />}
                        onClick={() => handleViewDocument(liquidacion)}
                      />
                      <IconButton
                        label="Imprimir liquidación"
                        icon={<Printer className="h-4 w-4" />}
                        onClick={() => setPrintModal({
                          isOpen: true,
                          liquidacion: liquidacion,
                          autorizado_por_id: null,
                          autorizado_por: '',
                          cargo_autorizado: '',
                          revisado_por: ''
                        })}
                      />
                      <IconButton
                        label="Editar liquidación"
                        icon={<Edit className="h-4 w-4" />}
                        onClick={() => openForm(liquidacion)}
                      />
                      <IconButton
                        label="Eliminar liquidación"
                        icon={<Trash2 className="h-4 w-4" />}
                        variant="danger"
                        onClick={() => setEliminarModal({ isOpen: true, item: liquidacion })}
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
                    <TableHead>
                      <div className="flex items-center gap-2">
                        <Tag className="h-4 w-4 text-brand-600" />
                        Número
                      </div>
                    </TableHead>
                    <TableHead>
                      <div className="flex items-center gap-2">
                        <User className="h-4 w-4 text-brand-600" />
                        Persona
                      </div>
                    </TableHead>
                    <TableHead>
                      <div className="flex items-center gap-2">
                        <Calendar className="h-4 w-4 text-brand-600" />
                        Fecha
                      </div>
                    </TableHead>
                    <TableHead>
                      <div className="flex items-center gap-2">
                        <DollarSign className="h-4 w-4 text-brand-600" />
                        Importe
                      </div>
                    </TableHead>
                    <TableHead>Neto Pagar</TableHead>
                    <TableHead>Estado</TableHead>
                    <TableHead className="text-right">Acciones</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {isLoading ? (
                    <TableRow>
                      <TableCell colSpan={7} className="text-center py-8 text-gray-500">Cargando...</TableCell>
                    </TableRow>
                  ) : filteredLiquidaciones.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={7} className="text-center py-12 text-gray-500">No hay liquidaciones</TableCell>
                    </TableRow>
                  ) : (
                    filteredLiquidaciones.map((liquidacion: PersonaLiquidacion) => (
                      <TableRow 
                        key={liquidacion.id_liquidacion} 
                        className="hover:bg-gray-50/50 transition-colors cursor-pointer" 
                        onClick={() => setDetailModal({ isOpen: true, item: liquidacion })}
                      >
                        <TableCell>
                          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 bg-brand-50 text-brand-700 rounded text-sm font-mono font-medium">
                            <Tag className="h-3 w-3" />
                            {liquidacion.numero || `#${liquidacion.id_liquidacion}`}
                          </span>
                        </TableCell>
                        <TableCell>{getPersonaNombre(liquidacion.id_persona)}</TableCell>
                        <TableCell className="text-gray-900">{formatFecha(liquidacion.fecha_emision)}</TableCell>
                        <TableCell className="font-medium text-gray-900">
                          {getMonedaSimbolo(liquidacion.id_moneda)} {formatCifra(liquidacion.importe)}
                        </TableCell>
                        <TableCell className="font-medium text-green-700">
                          {getMonedaSimbolo(liquidacion.id_moneda)} {formatCifra(liquidacion.neto_pagar)}
                        </TableCell>
                        <TableCell>
                          <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                            liquidacion.confirmado ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'
                          }`}>
                            {liquidacion.confirmado ? 'Confirmada' : 'Pendiente'}
                          </span>
                        </TableCell>
                        <TableCell className="text-right" onClick={(e) => e.stopPropagation()}>
                          <div className="flex justify-end gap-1">
                            {!liquidacion.confirmado && (
                              <Button
                                variant="ghost"
                                size="icon"
                                onClick={() => handleConfirmar(liquidacion)}
                                className="text-green-600 hover:text-green-800 hover:bg-green-50 h-8 w-8"
                                title="Confirmar liquidación"
                              >
                                <Check className="h-4 w-4" />
                              </Button>
                            )}
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => handleViewDocument(liquidacion)}
                              className="text-brand-600 hover:text-brand-800 hover:bg-brand-50 h-8 w-8"
                              title="Ver documento"
                            >
                              <Eye className="h-4 w-4" />
                            </Button>
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => setPrintModal({ 
                                isOpen: true, 
                                liquidacion: liquidacion, 
                                autorizado_por_id: null,
                                autorizado_por: '', 
                                cargo_autorizado: '', 
                                revisado_por: '' 
                              })}
                              className="text-gray-600 hover:text-gray-800 hover:bg-gray-50 h-8 w-8"
                              title="Imprimir"
                            >
                              <Printer className="h-4 w-4" />
                            </Button>
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => openForm(liquidacion)}
                              className="text-green-600 hover:text-green-800 hover:bg-green-50 h-8 w-8"
                              title="Editar"
                            >
                              <Edit className="h-4 w-4" />
                            </Button>
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() =>
                                setEliminarModal({ isOpen: true, item: liquidacion })
                              }
                              className="text-red-600 hover:text-red-800 hover:bg-red-50 h-8 w-8"
                              title="Eliminar"
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          </div>
                        </TableCell>
                      </TableRow>
                    ))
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
        </>
      )}
      <FormModal
        isOpen={view === 'form'}
        onClose={() => { setView('list'); resetForm(); }}
        title={editingId ? 'Editar Liquidación' : 'Nueva Liquidación'}
        subtitle="Complete los datos de la liquidación"
        icon={<Calculator className="h-6 w-6" />}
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
              form={LIQUIDACION_FORM_ID}
              disabled={isSaving}
              isLoading={isSaving}
              className="gap-2 bg-gradient-to-r from-brand-500 to-brand-600 hover:from-brand-600 hover:to-brand-700 text-white shadow-lg hover:shadow-xl transition-all duration-300"
            >
              Guardar
            </Button>
          </>
        }
      >
        <form
          id={LIQUIDACION_FORM_ID}
          onSubmit={(e) => { e.preventDefault(); handleSave(); }}
          className="p-4 md:p-6"
        >
          <div className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <Label>Proyecto</Label>
                  <PagedSearchSelect<ProyectoServicio>
                    queryKeyBase="liquidaciones-proyectos-aprobados"
                    queryFn={(skip, limit, search, onTotal) => casosUso.getProyectosServicio(skip, limit, onTotal, { search, aprobado: true })}
                    value={selectedSolicitud}
                    selectedLabel={selectedSolicitudItem ? (selectedSolicitudItem.codigo_proyecto || selectedSolicitudItem.codigo_solicitud || selectedSolicitudItem.numero || 'Proyecto #' + selectedSolicitudItem.id_proyecto_servicio) : undefined}
                    placeholder="Buscar proyecto aprobado..."
                    getId={item => item.id_proyecto_servicio}
                    getLabel={item => (item.codigo_proyecto || item.codigo_solicitud || item.numero || 'Proyecto #' + item.id_proyecto_servicio) + (item.descripcion ? ' · ' + item.descripcion : '')}
                    onSelect={handleSolicitudChange}
                  />
                </div>
                
                <div>
                  <Label>Etapa</Label>
                  {selectedSolicitud ? <PagedSearchSelect<Etapa>
                    queryKeyBase="liquidaciones-etapas-proyecto"
                    extraQueryKeyParams={[selectedSolicitud]}
                    queryFn={(skip, limit, search, onTotal) => casosUso.getEtapasByProyectoPaginado(selectedSolicitud!, skip, limit, search, onTotal)}
                    value={selectedEtapa}
                    selectedLabel={selectedEtapaItem ? (selectedEtapaItem.nombre_etapa || 'Etapa ' + selectedEtapaItem.numero_etapa) : undefined}
                    placeholder="Buscar etapa..."
                    getId={item => item.id_etapa}
                    getLabel={item => item.nombre_etapa || 'Etapa ' + item.numero_etapa}
                    onSelect={handleEtapaChange}
                  /> : <div className="mt-1 rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-400">Seleccione primero un proyecto</div>}
                </div>

                <div className="md:col-span-2">
                  <Label>Cliente *</Label>
                  {selectedEtapa ? <PagedSearchSelect<Cliente>
                    queryKeyBase="liquidaciones-clientes-etapa"
                    extraQueryKeyParams={[selectedEtapa]}
                    queryFn={(skip, limit, search, onTotal) => casosUso.getClientesByEtapa(selectedEtapa!, skip, limit, search, onTotal)}
                    value={selectedPersona}
                    selectedLabel={selectedPersonaItem ? nombreMostrado(selectedPersonaItem) : undefined}
                    placeholder="Buscar cliente..."
                    getId={item => item.id_cliente}
                    getLabel={item => nombreMostrado(item)}
                    onSelect={handlePersonaChange}
                  /> : <div className="mt-1 rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-400">Seleccione primero una etapa</div>}
                </div>
              </div>

          {selectedPersona && selectedEtapa && (
          <div className="border border-gray-200 rounded-lg">
            <div className="px-6 py-4 border-b bg-gray-50/50 flex items-center gap-2 text-brand-600">
              <DollarSign className="h-5 w-5" />
              <h3 className="text-lg font-semibold">Pago</h3>
            </div>
            <div className="p-4 md:p-6">
              <div>
                <Label>Pago de Factura</Label>
                {pagosDisponibles.length > 0 ? (
                <div className="mt-1 space-y-2">
                  <button type="button" onClick={() => { setSelectedPago(null); setFormData(prev => ({ ...prev, factura: '' })); }} className={`w-full text-left p-3 rounded-xl border-2 transition-all ${selectedPago === null ? 'border-brand-500 bg-brand-50' : 'border-gray-200 hover:border-brand-300'}`}>Sin asociar pago (factura manual)</button>
                  {pagosDisponibles.map((pago) => (
                    <label key={pago.id_pago_factura_servicio} className={`flex items-center gap-3 p-3 rounded-xl border-2 cursor-pointer transition-all ${
                      selectedPago === pago.id_pago_factura_servicio
                        ? 'border-brand-500 bg-brand-50 shadow-md'
                        : 'border-gray-200 hover:border-brand-300 hover:bg-brand-50/50'
                    }`}>
                      <input
                        type="radio"
                        name="pago"
                        checked={selectedPago === pago.id_pago_factura_servicio}
                        onChange={() => handlePagoChange(pago.id_pago_factura_servicio)}
                        className="h-4 w-4 text-brand-600 border-gray-300 focus:ring-brand-500"
                      />
                      <div className="flex-1 flex justify-between items-center">
                        <span className="text-sm font-medium text-gray-900">{formatFecha(pago.fecha) || 'S/N'}</span>
                        <span className="text-sm font-bold text-brand-700">{formatCifra(pago.monto_disponible)} {getMonedaSimbolo(pago.id_moneda)}</span>
                      </div>
                    </label>
                  ))}
                </div>
                ) : (
                  <p className="text-sm text-amber-700 bg-amber-50 p-3 rounded-lg mt-1">
                    No hay pagos registrados para esta etapa. Puede guardar la liquidación sin asociar un pago.
                  </p>
                )}
                {disponibleLiquidar > 0 && (
                  <div className="flex justify-between text-xs text-brand-600 mt-2 border-t pt-2">
                    <span>Disponible del pago: <strong>{selectedPago ? formatCifra(pagosDisponibles.find(p => p.id_pago_factura_servicio === selectedPago)?.monto_disponible || 0) : '0'}</strong></span>
                    <span>Por cobrar de la persona: <strong>{formatCifra(porCobrarPersona)}</strong></span>
                  </div>
                )}
              </div>
            </div>
          </div>
          )}

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <Label>Referencia de pago</Label>
                  <Input value={formData.referencia_bancaria} onChange={(e) => setFormData(prev => ({ ...prev, referencia_bancaria: e.target.value }))} className="mt-1" placeholder="Referencia de la transferencia" />
                </div>
                <div>
                  <Label>Factura</Label>
                  <Input value={formData.factura} onChange={(e) => setFormData(prev => ({ ...prev, factura: e.target.value }))} className="mt-1" placeholder="Código de factura" />
                  {selectedPago && <p className="mt-1 text-xs text-gray-500">Se completa con la factura del pago seleccionado</p>}
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <Label>Moneda</Label>
                  <select
                    value={formData.id_moneda}
                    disabled={!!monedaContrato}
                    onChange={(e) => setFormData(prev => ({ ...prev, id_moneda: Number(e.target.value) }))}
                    className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white disabled:bg-gray-50 disabled:text-gray-600 disabled:cursor-not-allowed"
                  >
                    <option value={0}>Seleccionar moneda</option>
                    {monedas.map((moneda: Moneda) => (
                      <option key={moneda.id_moneda} value={moneda.id_moneda}>
                        {moneda.denominacion}
                      </option>
                    ))}
                  </select>
                  {monedaContrato && (
                    <p className="mt-1 text-xs text-gray-500">Moneda del contrato (no se puede cambiar)</p>
                  )}
                </div>
                
                <div>
                  <Label>Tipo de Pago</Label>
                  <select
                    value={formData.tipo_pago}
                    onChange={(e) => setFormData(prev => ({ ...prev, tipo_pago: e.target.value }))}
                    className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white"
                  >
                    <option value="TRANSFERENCIA">Transferencia</option>
                    <option value="EFECTIVO">Efectivo</option>
                    <option value="CHEQUE">Cheque</option>
                  </select>
                </div>
                
                <div>
                  <Label>Fecha Emisión</Label>
                  <DateInput
                    value={formData.fecha_emision}
                    onChange={(fecha_emision) => setFormData(prev => ({ ...prev, fecha_emision }))}
                    className="mt-1"
                  />
                </div>

                <div className="md:col-span-2">
                  <Label>Descripción</Label>
                  <Input
                    value={formData.descripcion}
                    onChange={(e) => setFormData(prev => ({ ...prev, descripcion: e.target.value }))}
                    className="mt-1"
                    placeholder="Descripción de la liquidación"
                  />
                </div>
              </div>

              <div className="mt-6 pt-6 border-t">
                <div className="grid grid-cols-1 md:grid-cols-5 gap-6">
                  <div>
                    <Label>Comisión de gestión (%)</Label>
                    <Input
                      type="number"
                      step="0.01"
                      value={formData.porcentaje_agencia}
                      onChange={(e) => setFormData(prev => ({ ...prev, porcentaje_agencia: Number(e.target.value) }))}
                      className="mt-1"
                    />
                  </div>
                  <div>
                    <Label>Tributario (%)</Label>
                    <Input
                      type="number"
                      step="0.01"
                      value={formData.tributario}
                      onChange={(e) => setFormData(prev => ({ ...prev, tributario: Number(e.target.value) }))}
                      className="mt-1"
                    />
                  </div>
                  <div>
                    <Label>Comisión Bancaria</Label>
                    <Input
                      type="number"
                      step="0.01"
                      value={formData.comision_bancaria || ''}
                      onChange={(e) => setFormData(prev => ({ ...prev, comision_bancaria: e.target.value === '' ? 0 : Number(e.target.value) }))}
                      className="mt-1"
                      placeholder="0.00"
                    />
                  </div>
                  <div>
                    <Label>Gasto Empresa</Label>
                    <Input
                      type="number"
                      step="0.01"
                      value={formData.gasto_empresa || ''}
                      onChange={(e) => setFormData(prev => ({ ...prev, gasto_empresa: e.target.value === '' ? 0 : Number(e.target.value) }))}
                      className="mt-1"
                      placeholder="0.00"
                    />
                  </div>
                </div>
              </div>

              <div className="bg-brand-50 rounded-lg p-4 mt-6 border border-brand-100">
                <Label className="text-sm text-brand-600 font-medium">Importe a Liquidar</Label>
                <Input
                  type="number"
                  step="0.01"
                  value={formData.importe || ''}
                  onChange={(e) => {
                    const nuevoValor = e.target.value === '' ? 0 : Number(e.target.value);
                    const pago = pagosDisponibles.find(p => p.id_pago_factura_servicio === selectedPago);
                    const maxImporte = Math.min(
                      pago ? Number(pago.monto_disponible) : Infinity,
                      porCobrarPersona || Infinity
                    );
                    if (nuevoValor > maxImporte) {
                      toast.error(`El importe máximo a liquidar es ${formatCifra(maxImporte)}`);
                      return;
                    }
                    setFormData(prev => ({ ...prev, importe: nuevoValor }));
                  }}
                  className="mt-1 text-2xl font-bold text-brand-700"
                />
              </div>

              <div className="bg-gray-50 rounded-lg p-4 mt-6">
                <div className="mb-4 pb-4 border-b border-gray-300">
                  <h4 className="text-sm font-semibold text-gray-700 mb-3">Cálculos</h4>
                  <div className="space-y-2">
                    <div className="flex justify-between">
                      <span className="text-gray-600">Importe:</span>
                      <span className="font-medium">{formatCifra(formData.importe)}</span>
                    </div>
                    <div className="flex justify-between text-red-600">
                      <span>Importe comisión ({formData.porcentaje_agencia || 10}%):</span>
                      <span>- {formatCifra(calculateImporteGestion())}</span>
                    </div>
                    <div className="flex justify-between pt-2 border-t border-gray-300">
                      <span className="font-semibold text-gray-800">Devengado:</span>
                      <span className="font-bold text-brand-600 text-lg">{formatCifra(calculateDevengado())}</span>
                    </div>
                    <div className="flex justify-between text-red-600">
                      <span>Tributario ({Number(formData.tributario) || 5}%):</span>
                      <span>- {formatCifra(calculateTributarioMonto())}</span>
                    </div>
                    <div className="flex justify-between pt-2 border-t border-gray-300">
                      <span className="font-semibold text-gray-800">Subtotal:</span>
                      <span className="font-bold text-brand-600 text-lg">{formatCifra(calculateSubtotal())}</span>
                    </div>
                    <div className="flex justify-between text-red-600">
                      <span>Gasto Empresa:</span>
                      <span>- {formatCifra(formData.gasto_empresa)}</span>
                    </div>
                    <div className="flex justify-between text-red-600">
                      <span>Comisión:</span>
                      <span>- {formatCifra(formData.comision_bancaria)}</span>
                    </div>
                    <div className="flex justify-between pt-2 border-t border-gray-300">
                      <span className="font-semibold text-gray-800">Neto a Pagar:</span>
                      <span className="font-bold text-green-600 text-xl">{formatCifra(calculateNetoPagar())}</span>
                    </div>
                  </div>
                </div>
              </div>

              <div className="mt-6">
                <Label>Observación</Label>
                <textarea
                  value={formData.observacion}
                  onChange={(e) => setFormData(prev => ({ ...prev, observacion: e.target.value }))}
                  rows={3}
                  className="w-full mt-1 p-2 border rounded resize-none"
                  placeholder="Observaciones adicionales"
                />
              </div>

              <div className="mt-8 pt-6 border-t" />
          </div>
        </form>
      </FormModal>

      {detailModal.isOpen && detailModal.item && (
        <ModalOverlay isOpen={true} onClose={() => setDetailModal({ isOpen: false, item: null })} ariaLabel="Liquidación">
          <div className="bg-white shadow-2xl max-w-2xl w-full max-h-[100dvh] overflow-auto sm:max-h-[90dvh] sm:rounded-2xl">
            <div className="p-4 md:p-6 border-b border-gray-200 bg-gradient-to-r from-brand-50 to-brand-50">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-gradient-to-br from-brand-500 to-brand-600 text-white shadow-lg">
                    <ScrollText className="h-7 w-7" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold text-gray-900">Liquidación</h3>
                    <p className="text-sm text-gray-500 font-mono">{detailModal.item.numero || 'Sin código'}</p>
                  </div>
                </div>
                <button onClick={() => setDetailModal({ isOpen: false, item: null })} className="p-2 hover:bg-gray-200 rounded-full">
                  <XCircle className="h-6 w-6 text-gray-500" />
                </button>
              </div>
            </div>
            <div className="p-4 md:p-6 space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="bg-gradient-to-br from-brand-50 to-brand-50 p-4 rounded-xl border border-brand-100">
                  <p className="text-xs text-brand-600 uppercase tracking-wider mb-1">Persona</p>
                  <p className="font-bold text-gray-900">{getPersonaNombre(detailModal.item.id_persona)}</p>
                </div>
                <div className="bg-gradient-to-br from-green-50 to-emerald-50 p-4 rounded-xl border border-green-100">
                  <p className="text-xs text-green-600 uppercase tracking-wider mb-1">Neto a Pagar</p>
                  <p className="font-bold text-green-900 text-xl">{getMonedaSimbolo(detailModal.item.id_moneda)} {formatCifra(detailModal.item.neto_pagar)}</p>
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="bg-gray-50 p-4 rounded-xl">
                  <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Fecha Emisión</p>
                  <p className="font-bold text-gray-900">{formatFecha(detailModal.item.fecha_emision)}</p>
                </div>
                <div className="bg-gray-50 p-4 rounded-xl">
                  <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Fecha Liquidación</p>
                  <p className="font-bold text-gray-900">{formatFecha(detailModal.item.fecha_liquidacion) || '-'}</p>
                </div>
                <div className="bg-gray-50 p-4 rounded-xl">
                  <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Estado</p>
                  <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                    detailModal.item.confirmado ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'
                  }`}>
                    {detailModal.item.confirmado ? 'Confirmada' : 'Pendiente'}
                  </span>
                </div>
                <div className="bg-gray-50 p-4 rounded-xl">
                  <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Etapa</p>
                  <p className="font-bold text-gray-900">{detailModal.item.id_etapa ? `#${detailModal.item.id_etapa}` : 'N/A'}</p>
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="bg-gray-50 p-4 rounded-xl"><p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Referencia de liquidación</p><p className="font-bold text-gray-900">{detailModal.item.doc_pago_liquidacion || '-'}</p></div>
                <div className="bg-gray-50 p-4 rounded-xl"><p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Referencia de pago</p><p className="font-bold text-gray-900">{detailModal.item.referencia_bancaria || '-'}</p></div>
                <div className="bg-gray-50 p-4 rounded-xl"><p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Factura</p><p className="font-bold text-gray-900">{detailModal.item.factura || '-'}</p></div>
              </div>
              <div className="border-t pt-4">
                <h4 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
                  <DollarSign className="h-4 w-4 text-brand-600" />
                  Detalle Financiero
                </h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                  <div className="bg-brand-50 p-3 rounded-xl border border-brand-100">
                    <p className="text-xs text-brand-600 uppercase tracking-wider mb-1">Importe</p>
                    <p className="font-bold text-brand-900">{getMonedaSimbolo(detailModal.item.id_moneda)} {formatCifra(detailModal.item.importe)}</p>
                  </div>
                  <div className="bg-brand-50 p-3 rounded-xl border border-brand-100">
                    <p className="text-xs text-brand-600 uppercase tracking-wider mb-1">Devengado</p>
                    <p className="font-bold text-brand-900">{getMonedaSimbolo(detailModal.item.id_moneda)} {formatCifra(detailModal.item.devengado)}</p>
                  </div>
                  <div className="bg-brand-50 p-3 rounded-xl border border-brand-100">
                    <p className="text-xs text-brand-600 uppercase tracking-wider mb-1">Tributario</p>
                    <p className="font-bold text-brand-900">{Number(detailModal.item.tributario || 0).toFixed(2)}%</p>
                  </div>
                  <div className="bg-gray-50 p-3 rounded-xl">
                    <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Comisión</p>
                    <p className="font-bold text-gray-900">{getMonedaSimbolo(detailModal.item.id_moneda)} {formatCifra(detailModal.item.comision_bancaria)}</p>
                  </div>
                  <div className="bg-brand-50 p-3 rounded-xl border border-brand-100">
                    <p className="text-xs text-brand-600 uppercase tracking-wider mb-1">Gasto Empresa</p>
                    <p className="font-bold text-brand-900">{getMonedaSimbolo(detailModal.item.id_moneda)} {formatCifra(detailModal.item.gasto_empresa)}</p>
                  </div>
                  <div className="bg-brand-50 p-3 rounded-xl border border-brand-100 col-span-3">
                    <p className="text-xs text-brand-600 uppercase tracking-wider mb-1">Neto a Pagar</p>
                    <p className="font-bold text-brand-900 text-xl">{getMonedaSimbolo(detailModal.item.id_moneda)} {formatCifra(detailModal.item.neto_pagar)}</p>
                  </div>
                </div>
              </div>
            </div>
              <div className="p-4 md:p-6 border-t border-gray-200 bg-gray-50 flex justify-end gap-3">
              <button onClick={() => { setDetailModal({ isOpen: false, item: null }); openForm(detailModal.item!); }} className="px-6 py-3 text-white bg-gradient-to-r from-brand-500 to-brand-600 rounded-xl hover:from-brand-600 hover:to-brand-700 transition-colors font-medium">Editar</button>
              <button onClick={() => setDetailModal({ isOpen: false, item: null })} className="px-6 py-3 text-gray-700 bg-white border border-gray-300 rounded-xl hover:bg-gray-50 transition-colors font-medium">Cerrar</button>
            </div>
          </div>
        </ModalOverlay>
      )}

      {confirmModal.isOpen && confirmModal.item && (
        <ModalOverlay isOpen={true} onClose={() => { setConfirmModal({ isOpen: false, item: null }); setConfirmData({ doc_pago_liquidacion: '', porcentaje_agencia: 10 }); }} ariaLabel="Confirmar Liquidación">
          <div className="bg-white rounded-2xl shadow-2xl max-w-lg w-full">
            <div className="p-4 md:p-6 border-b border-gray-200 bg-gradient-to-r from-brand-50 to-brand-50">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-gradient-to-br from-brand-500 to-brand-600 text-white shadow-lg">
                    <Check className="h-7 w-7" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold text-gray-900">Confirmar Liquidación</h3>
                    <p className="text-sm text-gray-500 font-mono">{confirmModal.item.numero || 'Sin código'}</p>
                  </div>
                </div>
                <button onClick={() => { setConfirmModal({ isOpen: false, item: null }); setConfirmData({ doc_pago_liquidacion: '', porcentaje_agencia: 10 }); }} className="p-2 hover:bg-gray-200 rounded-full">
                  <XCircle className="h-6 w-6 text-gray-500" />
                </button>
              </div>
            </div>
            <div className="p-4 md:p-6 space-y-4">
              <div className="bg-gray-50 rounded-xl p-4">
                <p className="text-xs text-gray-500 uppercase tracking-wider mb-2">Resumen</p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <p className="text-sm text-gray-600">Persona</p>
                    <p className="font-semibold text-gray-900">{getPersonaNombre(confirmModal.item.id_persona)}</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600">Neto a Pagar</p>
                    <p className="font-semibold text-green-700">{getMonedaSimbolo(confirmModal.item.id_moneda)} {formatCifra(confirmModal.item.neto_pagar)}</p>
                  </div>
                </div>
              </div>

              <div>
                <Label>Referencia de liquidación</Label>
                <input
                  type="text"
                  value={confirmData.doc_pago_liquidacion}
                  onChange={(e) => setConfirmData(prev => ({ ...prev, doc_pago_liquidacion: e.target.value }))}
                  className="w-full mt-1 p-2 border rounded"
                  placeholder="Referencia de liquidación"
                />
              </div>
            </div>
            <div className="p-4 md:p-6 border-t border-gray-200 bg-gray-50 flex justify-end gap-3">
              <button
                onClick={handleConfirmarSubmit}
                disabled={confirmarMutation.isPending}
                className="px-6 py-3 text-white bg-gradient-to-r from-brand-500 to-brand-600 rounded-xl hover:from-brand-600 hover:to-brand-700 shadow-lg hover:shadow-xl transition-all font-medium disabled:opacity-50"
              >
                {confirmarMutation.isPending ? 'Confirmando...' : 'Confirmar'}
              </button>
              <button
                onClick={() => { setConfirmModal({ isOpen: false, item: null }); setConfirmData({ doc_pago_liquidacion: '', porcentaje_agencia: 10 }); }}
                className="px-6 py-3 text-gray-700 bg-white border border-gray-300 rounded-xl hover:bg-gray-50 transition-colors font-medium"
              >
                Cancelar
              </button>
            </div>
          </div>
        </ModalOverlay>
      )}

      {/* Confirmación de eliminación */}
      <ConfirmModal
        isOpen={eliminarModal.isOpen}
        onClose={() => setEliminarModal({ isOpen: false, item: null })}
        onConfirm={() => {
          if (eliminarModal.item) {
            if (eliminarModal.item.confirmado) {
              toast.error(
                'No se puede eliminar: la liquidación está confirmada y un pago confirmado no se puede deshacer.'
              );
              setEliminarModal({ isOpen: false, item: null });
              return;
            }
            deleteMutation.mutate(eliminarModal.item.id_liquidacion);
          }
          setEliminarModal({ isOpen: false, item: null });
        }}
        title="¿Eliminar liquidación?"
        message="Esta acción no se puede deshacer. El pago vuelve a estar disponible para liquidar."
        confirmText="Eliminar"
        type="danger"
      />

      {validacionModal.isOpen && validacionModal.validacion && (
        <ModalOverlay isOpen={true} onClose={() => setValidacionModal({ isOpen: false, validacion: null })} ariaLabel="No se puede liquidar">
          <div className="bg-white shadow-2xl max-w-2xl w-full max-h-[100dvh] overflow-auto sm:max-h-[90dvh] sm:rounded-2xl">
            <div className="p-4 md:p-6 border-b border-gray-200 bg-gradient-to-r from-red-50 to-orange-50">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-gradient-to-br from-red-500 to-orange-600 text-white shadow-lg">
                    <XCircle className="h-7 w-7" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold text-gray-900">No se puede liquidar</h3>
                    <p className="text-sm text-gray-500">Factura no pagada</p>
                  </div>
                </div>
                <button onClick={() => setValidacionModal({ isOpen: false, validacion: null })} className="p-2 hover:bg-gray-200 rounded-full">
                  <XCircle className="h-6 w-6 text-gray-500" />
                </button>
              </div>
            </div>
            <div className="p-4 md:p-6 space-y-4">
              {validacionModal.validacion.factura && (
                <>
                  <div className="bg-gray-50 rounded-xl p-4">
                    <h4 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
                      <FileText className="h-4 w-4 text-gray-600" />
                      Datos de la Factura
                    </h4>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <div>
                        <p className="text-xs text-gray-500 uppercase">Código</p>
                        <p className="font-semibold text-gray-900">{validacionModal.validacion.factura.codigo_factura || 'N/A'}</p>
                      </div>
                      <div>
                        <p className="text-xs text-gray-500 uppercase">Estado</p>
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
                          Pendiente de pago
                        </span>
                      </div>
                      <div>
                        <p className="text-xs text-gray-500 uppercase">Importe Total</p>
                        <p className="font-semibold text-gray-900">{formatCifra(validacionModal.validacion.factura.importe)}</p>
                      </div>
                      <div>
                        <p className="text-xs text-gray-500 uppercase">Pagado</p>
                        <p className="font-semibold text-green-600">{formatCifra(validacionModal.validacion.factura.pagado)}</p>
                      </div>
                      <div className="col-span-2">
                        <p className="text-xs text-gray-500 uppercase">Saldo Pendiente</p>
                        <p className="font-bold text-red-600 text-xl">{formatCifra(validacionModal.validacion.factura.saldo)}</p>
                      </div>
                    </div>
                  </div>

                  {validacionModal.validacion.factura.pagos && validacionModal.validacion.factura.pagos.length > 0 && (
                    <div className="bg-gray-50 rounded-xl p-4">
                      <h4 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
                        <DollarSign className="h-4 w-4 text-gray-600" />
                        Pagos Realizados
                      </h4>
                      <div className="space-y-2">
                        {validacionModal.validacion.factura.pagos.map((pago: any) => (
                          <div key={pago.id_pago_factura_servicio} className="flex justify-between items-center p-2 bg-white rounded-lg border">
                            <div>
                              <p className="text-sm font-medium text-gray-900">{formatFecha(pago.fecha) || 'Sin fecha'}</p>
                              <p className="text-xs text-gray-500">{getMonedaSimbolo(pago.id_moneda)}</p>
                            </div>
                            <p className="font-semibold text-green-600">{formatCifra(pago.monto)}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {(!validacionModal.validacion.factura.pagos || validacionModal.validacion.factura.pagos.length === 0) && (
                    <div className="bg-yellow-50 rounded-xl p-4 border border-yellow-200">
                      <p className="text-sm text-yellow-800">No hay pagos registrados para esta factura.</p>
                    </div>
                  )}
                </>
              )}

              <div className="bg-red-50 rounded-xl p-4 border border-red-200">
                <p className="text-sm text-red-800 font-medium">
                  {validacionModal.validacion?.mensaje || 'No hay pagos registrados para liquidar.'}
                </p>
              </div>
            </div>
            <div className="p-4 md:p-6 border-t border-gray-200 bg-gray-50 flex justify-between gap-3">
              <button
                onClick={() => navigate(`/proyectos/facturas-servicio?etapa=${validacionModal.validacion?.id_etapa}`)}
                className="px-6 py-3 text-white bg-gradient-to-r from-brand-500 to-brand-600 rounded-xl hover:from-brand-600 hover:to-brand-700 shadow-lg hover:shadow-xl transition-all font-medium"
              >
                Ir a Pagar Factura
              </button>
              <button
                onClick={() => setValidacionModal({ isOpen: false, validacion: null })}
                className="px-6 py-3 text-gray-700 bg-white border border-gray-300 rounded-xl hover:bg-gray-50 transition-colors font-medium"
              >
                Cerrar
              </button>
            </div>
          </div>
        </ModalOverlay>
      )}

      {printModal.isOpen && printModal.liquidacion && (
        <ModalOverlay isOpen={true} onClose={() => setPrintModal({ isOpen: false, liquidacion: null, autorizado_por_id: null, autorizado_por: '', cargo_autorizado: '', revisado_por: '' })} ariaLabel="Imprimir Liquidación">
          <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full animate-scale-in">
            <div className="p-4 md:p-6 border-b border-gray-200 bg-gradient-to-r from-brand-50 to-brand-50">
              <div className="flex items-center gap-3">
                <Printer className="h-6 w-6 text-brand-600" />
                <h3 className="text-xl font-bold text-gray-900">Imprimir Liquidación</h3>
              </div>
              <p className="text-sm text-gray-500 mt-2">Complete los datos para la impresión</p>
            </div>
            <div className="p-4 md:p-6 space-y-4">
              <div>
                <Label className="text-sm font-medium">Autorizado por</Label>
                <select
                  value={printModal.autorizado_por_id || ''}
                  onChange={(e) => {
                    const selectedId = e.target.value ? Number(e.target.value) : null;
                    const selectedUsuario = usuarios.find((u: Usuario) => u.id_usuario === selectedId);
                    setPrintModal({ 
                      ...printModal, 
                      autorizado_por_id: selectedId,
                      autorizado_por: selectedUsuario ? `${selectedUsuario.nombre} ${selectedUsuario.primer_apellido}`.trim() : '',
                      cargo_autorizado: selectedUsuario?.cargo || ''
                    });
                  }}
                  className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white"
                >
                  <option value="">Seleccionar usuario (opcional)</option>
                  {usuarios.map((usuario: Usuario) => (
                    <option key={usuario.id_usuario} value={usuario.id_usuario}>
                      {usuario.nombre} {usuario.primer_apellido} {usuario.segundo_apellido || ''}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <Label className="text-sm font-medium">Cargo del autorizado</Label>
                <Input 
                  value={printModal.cargo_autorizado}
                  onChange={(e) => setPrintModal({ ...printModal, cargo_autorizado: e.target.value })}
                  placeholder="Cargo del autorizado (opcional)"
                  className="mt-1"
                />
              </div>
              <div>
                <Label className="text-sm font-medium">Revisado por</Label>
                <Input 
                  value={printModal.revisado_por}
                  onChange={(e) => setPrintModal({ ...printModal, revisado_por: e.target.value })}
                  placeholder="Nombre de quien revisa (opcional)"
                  className="mt-1"
                />
              </div>
            </div>
            <div className="p-4 md:p-6 border-t border-gray-200 flex justify-end gap-3">
              <button 
                onClick={() => setPrintModal({ isOpen: false, liquidacion: null, autorizado_por_id: null, autorizado_por: '', cargo_autorizado: '', revisado_por: '' })} 
                className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 font-medium"
              >
                Cancelar
              </button>
              <button 
                onClick={handlePrint} 
                className="px-4 py-2 bg-gradient-to-r from-brand-500 to-brand-600 text-white rounded-lg hover:from-brand-600 hover:to-brand-700 shadow-lg hover:shadow-xl transition-all font-medium flex items-center gap-2"
              >
                <Printer className="h-4 w-4" />
                Imprimir
              </button>
            </div>
          </div>
        </ModalOverlay>
      )}
    </div>
  );
}
