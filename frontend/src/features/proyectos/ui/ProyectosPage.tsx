import { useState, useEffect, useMemo, useRef } from 'react';
import { useDebounce } from '@/shared/ui/hooks/useDebounce';
import type { CasosUsoProyectos } from '../application/casos-uso';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Button, Input, Label, DateInput, Card, Table, TableHeader, TableBody, TableRow, TableHead, TableCell, ConfirmModal, ModalOverlay, FormModal,
  CreateButton, IconButton, MobileRecordCard, FilterButton, FilterModal,
} from '@/shared/ui/components';
import { ClienteFormContainer as ClienteForm } from '@/app/container/terceros-cliente-form';

import type { ProyectoServicio, ProyectoServicioCreate, ProyectoServicioUpdate } from '../domain/proyectos';
import type { ContratoWithDetails, ContratoCreate, SuplementoWithDetails, SuplementoCreate } from '../domain/proyectos';
import type { Cliente } from '../domain/proyectos';
import type { Moneda } from '../domain/proyectos';
import { Plus, Trash2, Edit, Search, ClipboardList, Tag, X, Layers, CheckCircle, CheckSquare, FileText, FilePlus, Loader2, User, AlertTriangle } from 'lucide-react';
import toast from 'react-hot-toast';
import { useNavigate } from 'react-router-dom';
import { useInfiniteList } from '@/shared/ui/hooks/useInfiniteList';
import { fetchCatalogInBatches } from './utils/paginated-cache';
import { addYears, formatFecha, toISODateLocal} from '@/utils/fecha';
import { nombreMostrado } from '@/utils/nombre';

type View = 'list' | 'form';

type EstadoFiltro = 'PENDIENTE' | 'EN NEGOCIACION' | 'EN PROCESO' | 'TERMINADA' | 'CANCELADA' | 'TODAS';

const PROYECTO_FORM_ID = 'proyecto-form';

export function ProyectosPage({ casosUso }: { casosUso: CasosUsoProyectos }) {
  const navigate = useNavigate();
  const [view, setView] = useState<View>('list');

  const [editingId, setEditingId] = useState<number | null>(null);
  const [formData, setFormData] = useState<Record<string, any>>({});
  const [isSaving, setIsSaving] = useState(false);
  const [estadoFiltro, setEstadoFiltro] = useState<EstadoFiltro>('TODAS');
  const [filterOpen, setFilterOpen] = useState(false);
  const [draftEstadoFiltro, setDraftEstadoFiltro] = useState<EstadoFiltro>('TODAS');
  const [detailModal, setDetailModal] = useState<{ isOpen: boolean; item: ProyectoServicio | null }>({ isOpen: false, item: null });
  const [detailContrato, setDetailContrato] = useState<ContratoWithDetails | null>(null);
  const [detailContratoLoading, setDetailContratoLoading] = useState(false);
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

  const loadMoreRef = useRef<HTMLDivElement>(null);

  const queryClient = useQueryClient();

  // Total real de proyectosServicio en la BD. Lo manda el backend en el header
  // X-Total-Count de cada GET paginado. null = aún no llegó (fallback al conteo cargado).

  const {
    items: proyectosServicio,
    total: totalDB,
    isLoading: isLoadingProyectos,
    isError: isErrorProyectos,
    error: errorProyectos,
    isFetchingMore,
    refresh,
    hasMore,
    loadMore,
    searchTerm,
    setSearch: setSearchTerm,
  } = useInfiniteList<ProyectoServicio>({
    queryKeyBase: 'proyectosServicio-proyecto',
    queryFn: (skip, limit, search, onTotal) =>
      casosUso.getProyectosServicio(skip, limit, onTotal, {
        estado: estadoFiltro === 'TODAS' ? undefined : estadoFiltro,
        search,
      }),
    extraQueryKeyParams: [estadoFiltro],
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

  const [contratoModal, setContratoModal] = useState<{ isOpen: boolean; item: ContratoWithDetails | null; loading: boolean }>({ isOpen: false, item: null, loading: false });
  const [suplementoModal, setSuplementoModal] = useState<{ isOpen: boolean; item: SuplementoWithDetails | null; loading: boolean }>({ isOpen: false, item: null, loading: false });

  const [aprobarModal, setAprobarModal] = useState<{
    isOpen: boolean;
    proyecto: ProyectoServicio | null;
    modo: 'seleccionar' | 'crear' | 'seleccionar-suplemento' | 'crear-suplemento';
    contratos: ContratoWithDetails[];
    loadingContratos: boolean;
  }>({ isOpen: false, proyecto: null, modo: 'seleccionar', contratos: [], loadingContratos: false });

  const [suplementosPorContrato, setSuplementosPorContrato] = useState<{ [key: number]: SuplementoWithDetails[] }>({});
  const [formContrato, setFormContrato] = useState<Record<string, any>>({});
  const [clienteSearch, setClienteSearch] = useState('');
  const [showClienteDropdown, setShowClienteDropdown] = useState(false);
  const [showNuevoClienteModal, setShowNuevoClienteModal] = useState(false);
  const [nuevoClienteTarget, setNuevoClienteTarget] = useState<'form' | 'contrato'>('form');
  const clienteRef = useRef<HTMLDivElement | null>(null);
  const [clientes, setClientes] = useState<Cliente[]>([]);
  const clienteSearchDebounced = useDebounce(clienteSearch, 300);
  const [pendingClientData, setPendingClientData] = useState<any>(null);

  const hoy = toISODateLocal();

  const handleFechaProyectoChange = (fecha: string) => {
    setFormData(prev => {
      let nuevaEntrega = prev.fecha_entrega;
      if (fecha) {
        if (!prev.fecha_entrega || prev.fecha_entrega < fecha) {
          nuevaEntrega = addYears(fecha, 1);
        }
      } else {
        nuevaEntrega = '';
      }
      return { ...prev, fecha_solicitud: fecha, fecha_entrega: nuevaEntrega };
    });
  };

  const { data: clientesBusqueda = [] } = useQuery({
    queryKey: ['proyectos', 'clientes-selector', clienteSearchDebounced],
    queryFn: () => casosUso.getClientes(0, 50, undefined, clienteSearchDebounced || undefined),
    enabled: view === 'form' || showClienteDropdown,
    staleTime: 5 * 60 * 1000,
  });
  const idClienteSeleccionado = Number(formData.id_cliente);
  const { data: clienteSeleccionado } = useQuery({
    queryKey: ['proyectos', 'cliente-seleccionado', idClienteSeleccionado],
    queryFn: () => casosUso.getCliente(idClienteSeleccionado),
    enabled: view === 'form' && idClienteSeleccionado > 0,
    staleTime: 5 * 60 * 1000,
  });
  const filteredClientes = useMemo(() => {
    if (!clienteSeleccionado) return clientesBusqueda;
    return [
      clienteSeleccionado,
      ...clientesBusqueda.filter(c => c.id_cliente !== clienteSeleccionado.id_cliente),
    ];
  }, [clientesBusqueda, clienteSeleccionado]);
  const [monedas, setMonedas] = useState<Moneda[]>([]);
  const { data: estadosContrato = [] } = useQuery({
    queryKey: ['estados-contrato'],
    queryFn: () => casosUso.getEstadosContrato(),
  });
  const tiposContrato = [{ id: 1, nombre: 'SERVICIO' }, { id: 2, nombre: 'OBRA' }, { id: 3, nombre: 'MANTENIMIENTO' }, { id: 4, nombre: 'ALQUILER' }, { id: 5, nombre: 'COMPRA' }];

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (clienteRef.current && !clienteRef.current.contains(e.target as Node)) {
        setShowClienteDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const idsClientesPagina = useMemo(() => {
    const conocidos = new Set(clientes.map(cliente => cliente.id_cliente));
    return [...new Set(proyectosServicio
      .map(proyecto => proyecto.id_cliente)
      .filter((id): id is number => typeof id === 'number' && id > 0 && !conocidos.has(id)))];
  }, [proyectosServicio, clientes]);
  const { data: clientesDeProyectos = [] } = useQuery({
    queryKey: ['proyectos', 'clientes-listado', idsClientesPagina],
    queryFn: () => casosUso.getClientesByIds(idsClientesPagina),
    enabled: idsClientesPagina.length > 0,
    staleTime: 5 * 60 * 1000,
  });
  useEffect(() => {
    if (clientesDeProyectos.length) {
      setClientes(prev => {
        const merged = new Map<number, Cliente>();
        prev.forEach(cliente => merged.set(cliente.id_cliente, cliente));
        clientesDeProyectos.forEach(cliente => merged.set(cliente.id_cliente, cliente));
        return [...merged.values()];
      });
    }
  }, [clientesDeProyectos]);
  useEffect(() => {
    casosUso.getMonedas(0, 100).then(setMonedas).catch(console.error);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSave = async () => {
    setIsSaving(true);
    try {
      if (!formData.id_cliente && !pendingClientData) {
        toast.error('Debe seleccionar un cliente');
        return;
      }
      const fechaSolicitud = formData.fecha_solicitud || hoy;
      const fechaEntrega = formData.fecha_entrega || addYears(fechaSolicitud, 1);
      if (!fechaSolicitud || !fechaEntrega || fechaEntrega < fechaSolicitud) {
        toast.error('La fecha de entrega no puede ser anterior a la fecha de proyecto');
        return;
      }
      if (editingId) {
        const data: ProyectoServicioUpdate = {
          id_cliente: Number(formData.id_cliente) || undefined,
          descripcion: formData.descripcion,
          fecha_solicitud: fechaSolicitud,
          fecha_entrega: fechaEntrega,
          estado: formData.estado,
          observaciones: formData.observaciones,
          material_asumido_x: formData.material_asumido_x === 'true' || formData.material_asumido_x === true,
        };
        await casosUso.updateProyectoServicio(editingId, data);
        toast.success('Actualizado');
        setView('list');
        resetForm();
        refresh();
        queryClient.invalidateQueries({ queryKey: ['proyectosServicio-proyecto'] });
      } else {
        let clienteId = Number(formData.id_cliente) || undefined;
        if (pendingClientData) {
          const nuevoCliente = await casosUso.createCliente(pendingClientData);
          clienteId = nuevoCliente.id_cliente;
          queryClient.invalidateQueries({ queryKey: ['clientes-all'] });
          queryClient.invalidateQueries({ queryKey: ['clientes'] });
          setPendingClientData(null);
        }
        const data: ProyectoServicioCreate = {
          id_cliente: clienteId,
          descripcion: formData.descripcion,
          fecha_solicitud: fechaSolicitud,
          fecha_entrega: fechaEntrega,
          estado: 'PENDIENTE',
          observaciones: formData.observaciones,
          material_asumido_x: formData.material_asumido_x === 'true' || formData.material_asumido_x === true,
        };
        await casosUso.createProyectoServicio(data);
        toast.success('Proyecto creado. Pendiente de confirmación y aprobación.');
        resetForm();
        setView('list');
        refresh();
        queryClient.invalidateQueries({ queryKey: ['proyectosServicio-proyecto'] });
      }
    } catch (error: any) { toast.error(error.message || 'Error'); }
    finally { setIsSaving(false); }
  };

  const handleDelete = async (id: number, codigo: string) => {
    setConfirmModal({
      isOpen: true,
      title: '¿Eliminar proyecto?',
      message: `¿Está seguro de eliminar el proyecto "${codigo}"?`,
      onConfirm: async () => {
        try {
          await casosUso.deleteProyectoServicio(id);
          toast.success('Eliminado');
          refresh();
          queryClient.invalidateQueries({ queryKey: ['proyectosServicio-proyecto'] });
        } catch (error: any) { toast.error(error.message || 'Error'); }
      },
      type: 'danger'
    });
  };

  const handleCancelarProyecto = async (item: ProyectoServicio) => {
    setConfirmModal({
      isOpen: true,
      title: '¿Cancelar proyecto?',
      message: `¿Está seguro de cancelar el proyecto "${item.codigo_proyecto}"?`,
      onConfirm: async () => {
        try {
          await casosUso.updateProyectoServicio(item.id_proyecto_servicio, {
            estado: 'CANCELADA'
          });
          toast.success('Proyecto cancelado');
          refresh();
          queryClient.invalidateQueries({ queryKey: ['proyectosServicio-proyecto'] });
        } catch (error: any) { toast.error(error.message || 'Error'); }
      },
      type: 'warning'
    });
  };

  const handleTerminarProyecto = async (item: ProyectoServicio) => {
    setConfirmModal({
      isOpen: true,
      title: '¿Terminar proyecto?',
      message: `¿Está seguro de marcar como terminada el proyecto "${item.codigo_proyecto}"?`,
      onConfirm: async () => {
        try {
          await casosUso.updateProyectoServicio(item.id_proyecto_servicio, {
            estado: 'TERMINADA'
          });
          toast.success('Proyecto terminado');
          refresh();
          queryClient.invalidateQueries({ queryKey: ['proyectosServicio-proyecto'] });
        } catch (error: any) { toast.error(error.message || 'Error'); }
      },
      type: 'info'
    });
  };

  const handleToggleAprobado = async (item: ProyectoServicio) => {
    try {
      await casosUso.confirmarProyectoServicio(item.id_proyecto_servicio);
      toast.success('Proyecto confirmado y enviado a negociación');
      refresh();
      queryClient.invalidateQueries({ queryKey: ['proyectosServicio-proyecto'] });
    } catch (error: any) { toast.error(error.message || 'Error'); }
  };

  const openAprobarModal = async (proyecto: ProyectoServicio) => {
    setAprobarModal({
      isOpen: true,
      proyecto,
      modo: 'seleccionar',
      contratos: [],
      loadingContratos: true
    });
    setSuplementosPorContrato({});
    try {
      // El catálogo depende del cliente: evita descargar contratos de otros
      // clientes y reutilizar una caché global que puede estar obsoleta.
      const idCliente = Number(proyecto.id_cliente);
      const tieneCliente = Number.isInteger(idCliente) && idCliente > 0;
      const contratosQueryKey = [
        'proyectos',
        'contratos',
        tieneCliente ? idCliente : 'todos',
      ] as const;

      // Al abrir el selector se fuerza una lectura actualizada del catálogo
      // correspondiente, incluidas sus páginas y el resultado agregado.
      await queryClient.invalidateQueries({ queryKey: contratosQueryKey });

      const data = await fetchCatalogInBatches(
        queryClient,
        contratosQueryKey,
        (skip, limit) =>
          casosUso.getContratos(
            skip,
            limit,
            tieneCliente ? idCliente : undefined,
          ),
      );

      // Filtro defensivo para no mostrar contratos de otro cliente.
      const contratosDelCliente = tieneCliente
        ? data.filter((contrato) => Number(contrato.id_cliente) === idCliente)
        : data;

      setAprobarModal((prev) => ({
        ...prev,
        contratos: contratosDelCliente,
        loadingContratos: false,
      }));
    } catch {
      toast.error('Error al cargar contratos');
      setAprobarModal((prev) => ({
        ...prev,
        isOpen: false,
        loadingContratos: false,
      }));
      setPendingClientData(null);
    }
  };

  const handleAsignarContrato = async (item: ProyectoServicio) => {
    setPendingClientData(null);
    await openAprobarModal(item);
  };


  const cargarSuplementosPorContrato = async (contratoId: number) => {
    try {
      const data = await casosUso.getSuplementosByContrato(contratoId);
      setSuplementosPorContrato(prev => ({ ...prev, [contratoId]: data }));
    } catch (error: any) {
      console.error('Error al cargar suplementos:', error);
      toast.error('Error al cargar suplementos');
    }
  };

  const confirmarAprobacion = async () => {
    if (!aprobarModal.proyecto) return;
    
    try {
      // Crear cliente pendiente si existe
      let resolvedClientId = aprobarModal.proyecto.id_cliente;
      if (pendingClientData) {
        const nuevoCliente = await casosUso.createCliente(pendingClientData);
        setClientes(prev => [nuevoCliente, ...prev]);
        queryClient.invalidateQueries({ queryKey: ['clientes-all'] });
        queryClient.invalidateQueries({ queryKey: ['clientes'] });
        resolvedClientId = nuevoCliente.id_cliente;
        setPendingClientData(null);
      }

      const persistirAsignacion = async (idContrato: number, idSuplemento?: number) => {
        let proyecto = aprobarModal.proyecto;
        if (!proyecto) throw new Error('No se pudo identificar el proyecto');
        if (proyecto.estado === 'PENDIENTE') {
          proyecto = await casosUso.confirmarProyectoServicio(proyecto.id_proyecto_servicio);
        }
        await casosUso.asignarContratoProyectoServicio(proyecto.id_proyecto_servicio, {
          id_contrato: idContrato,
          ...(idSuplemento ? { id_suplemento: idSuplemento } : {}),
        });
      };
      if (aprobarModal.modo === 'crear') {
        if (!pendingClientData && !formContrato.id_cliente) {
          toast.error('Debe seleccionar un cliente');
          return;
        }
        const contratoClientId = pendingClientData ? resolvedClientId! : Number(formContrato.id_cliente);
        if (aprobarModal.proyecto.id_cliente && !pendingClientData && contratoClientId !== aprobarModal.proyecto.id_cliente) {
          toast.error('El cliente del contrato debe ser el mismo que del proyecto');
          return;
        }
        const data: ContratoCreate = {
          nombre: formContrato.nombre || `Contrato-${Date.now()}`,
          id_cliente: contratoClientId,
          id_estado: Number(formContrato.id_estado) || (estadosContrato[0]?.id_estado_contrato ?? 0),
          id_tipo_contrato: Number(formContrato.id_tipo_contrato) || 1,
          id_moneda: Number(formContrato.id_moneda) || monedas[0]?.id_moneda,
          fecha: formContrato.fecha || toISODateLocal(),
          vigencia: formContrato.vigencia || toISODateLocal(),
          proforma: formContrato.proforma,
          documento_final: formContrato.documento_final,
          monto: Number(formContrato.valor_contrato) || 0,
        };
          const nuevoContrato = await casosUso.createContrato(data);
        await persistirAsignacion(nuevoContrato.id_contrato);
        toast.success('Proyecto aprobado con nuevo contrato');
      } else if (aprobarModal.modo === 'crear-suplemento') {
        if (!formContrato.id_contrato_suplemento) {
          toast.error('Debe seleccionar un contrato');
          return;
        }
        const contratoDelSuplemento = aprobarModal.contratos.find(c => c.id_contrato === Number(formContrato.id_contrato_suplemento));
        if (!contratoDelSuplemento) {
          toast.error('No se encontró el contrato del suplemento');
          return;
        }
        if (aprobarModal.proyecto.id_cliente && contratoDelSuplemento.id_cliente !== aprobarModal.proyecto.id_cliente) {
          toast.error('El contrato seleccionado pertenece a un cliente distinto al del proyecto');
          return;
        }
        const data: SuplementoCreate = {
          id_contrato: Number(formContrato.id_contrato_suplemento),
          nombre: formContrato.nombre_suplemento || `Suplemento-${Date.now()}`,
          fecha: formContrato.fecha_suplemento || toISODateLocal(),
          fecha_vigencia: formContrato.fecha_vigencia_suplemento || toISODateLocal(),
          monto: Number(formContrato.valor_suplemento) || 0,
          documento: formContrato.documento_suplemento,
        };
        const nuevoSuplemento = await casosUso.createSuplemento(data);
        await persistirAsignacion(Number(formContrato.id_contrato_suplemento), nuevoSuplemento.id_suplemento);
        toast.success('Proyecto aprobado con nuevo suplemento');
      } else if (aprobarModal.modo === 'seleccionar-suplemento') {
        if (!formContrato.id_suplemento_seleccionado) {
          toast.error('Debe seleccionar un suplemento');
          return;
        }
        const suplementoId = Number(formContrato.id_suplemento_seleccionado);
        const contratoId = Number(formContrato.id_contrato_suple);
        const suplementos = suplementosPorContrato[contratoId] || [];
        const suplementoSeleccionado = suplementos.find(s => s.id_suplemento === suplementoId);
        if (!suplementoSeleccionado) {
          toast.error('Suplemento no encontrado');
          return;
        }
        const contratoDelSuplemento = aprobarModal.contratos.find(c => c.id_contrato === contratoId);
        if (aprobarModal.proyecto.id_cliente && contratoDelSuplemento?.id_cliente !== aprobarModal.proyecto.id_cliente) {
          toast.error('El contrato seleccionado pertenece a un cliente distinto al de el proyecto');
          return;
        }
        await persistirAsignacion(contratoId, suplementoId);
        toast.success('Proyecto aprobado con suplemento');
      } else {
        const contratoSeleccionado = aprobarModal.contratos.find(c => c.id_contrato === Number(formContrato.id_contrato_seleccionado));
        if (!contratoSeleccionado) {
          toast.error('Debe seleccionar un contrato');
          return;
        }
        if (aprobarModal.proyecto.id_cliente && contratoSeleccionado.id_cliente !== aprobarModal.proyecto.id_cliente) {
          toast.error('El contrato seleccionado pertenece a un cliente distinto al de el proyecto');
          return;
        }
        await persistirAsignacion(Number(formContrato.id_contrato_seleccionado));
        toast.success('Contrato asignado y proyecto aprobado');
      }
      setAprobarModal({ isOpen: false, proyecto: null, modo: 'seleccionar', contratos: [], loadingContratos: false });
      setFormContrato({});
      setSuplementosPorContrato({});
            setPendingClientData(null);
      setView('list');
      refresh();
      queryClient.invalidateQueries({ queryKey: ['proyectosServicio-proyecto'] });
    } catch (error: any) {
      toast.error(error.message || 'Error al aprobar');
    }
  };

  const openContratoModal = async (idContrato: number) => {
    setContratoModal({ isOpen: true, item: null, loading: true });
    try {
      const contrato = await casosUso.getContrato(idContrato);
      setContratoModal({ isOpen: true, item: contrato, loading: false });
    } catch {
      toast.error('Error al cargar contrato');
      setContratoModal({ isOpen: false, item: null, loading: false });
    }
  };

  const openDetailModal = async (item: ProyectoServicio) => {
    setDetailModal({ isOpen: true, item });
    setDetailContrato(null);
    if (!item.id_contrato) {
      setDetailContratoLoading(false);
      return;
    }
    setDetailContratoLoading(true);
    try {
      const contrato = await casosUso.getContrato(item.id_contrato);
      setDetailContrato(contrato);
    } catch {
      toast.error('No se pudo cargar la información del contrato');
    } finally {
      setDetailContratoLoading(false);
    }
  };

  const openSuplementoModal = async (idSuplemento: number) => {
    setSuplementoModal({ isOpen: true, item: null, loading: true });
    try {
      const suplemento = await casosUso.getSuplemento(idSuplemento);
      setSuplementoModal({ isOpen: true, item: suplemento, loading: false });
    } catch {
      toast.error('Error al cargar complemento');
      setSuplementoModal({ isOpen: false, item: null, loading: false });
    }
  };

  const resetForm = () => { setFormData({ fecha_solicitud: hoy, fecha_entrega: addYears(hoy, 1) }); setEditingId(null); setClienteSearch(''); setPendingClientData(null); };

  const openForm = (item?: ProyectoServicio) => {
    if (item) {
      setEditingId(item.id_proyecto_servicio);
      setFormData({
        id_cliente: item.id_cliente,
        descripcion: item.descripcion,
        fecha_solicitud: item.fecha_solicitud,
        fecha_entrega: item.fecha_entrega,
        estado: item.estado,
        observaciones: item.observaciones,
        material_asumido_x: item.material_asumido_x,
        aprobado: item.aprobado
      });
    } else { resetForm(); }
    setView('form');
  };

  // Las que la migración del legacy dejó con estado provisional. Se cuentan
  // sobre lo que se está viendo, no sobre todo: el aviso tiene que estar
  // donde uno está mirando la fila.
  const paraRevisar = useMemo(
    () => proyectosServicio.filter((s) => s.estado_por_revisar).length,
    [proyectosServicio],
  );

  // El filtrado (estado y búsqueda) ocurre en el servidor: la lista ya llega
  // filtrada y el total del header X-Total-Count la cuenta completa. Con o sin
  // filtros, el número es el de la base de datos, no el de lo cargado.
  const sinFiltros = estadoFiltro === 'TODAS' && !searchTerm;
  const totalProyectos = totalDB ?? proyectosServicio.length;

  const renderList = () => {
    return (
    <div className="space-y-6">
      {paraRevisar > 0 && (
        <div className="flex items-start gap-2 p-3 bg-amber-50 border border-amber-200 rounded-lg text-sm text-amber-900">
          <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
          <span>
            <strong>{paraRevisar}</strong> de las proyectosServicio que ves (migradas
            del legacy) quedaron en <em>EN PROCESO</em> sin que se pudiera saber
            si estaban aprobadas: el legacy no lo guarda. El triángulo ámbar
            marca cuáles. Corrige su estado cuando las revises.
          </span>
        </div>
      )}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div className="flex items-center gap-4">
          <div className="p-3 bg-gradient-to-br from-brand-500 to-brand-600 rounded-xl shadow-lg animate-bounce-subtle">
            <ClipboardList className="h-8 w-8 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Proyectos </h1>
            <p className="text-gray-500 mt-1">
              {totalProyectos} proyecto{totalProyectos !== 1 ? 's' : ''}
              {sinFiltros ? ' en la base de datos' : ''}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <FilterButton onClick={() => { setDraftEstadoFiltro(estadoFiltro); setFilterOpen(true); }} active={estadoFiltro !== 'TODAS'} />
          <CreateButton label="Nuevo Proyecto" onClick={() => openForm()} />
        </div>
      </div>

      <FilterModal
        isOpen={filterOpen}
        onClose={() => setFilterOpen(false)}
        onApply={() => { setEstadoFiltro(draftEstadoFiltro); setFilterOpen(false); }}
        onClear={() => setDraftEstadoFiltro('TODAS')}
        title="Filtros de proyectos"
      >
        <div>
          <Label htmlFor="proyectos-estado-filtro">Estado</Label>
          <select
            id="proyectos-estado-filtro"
            value={draftEstadoFiltro}
            onChange={(e) => setDraftEstadoFiltro(e.target.value as EstadoFiltro)}
            className="mt-1 w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm"
          >
            {(['TODAS', 'PENDIENTE', 'EN NEGOCIACION', 'EN PROCESO', 'TERMINADA', 'CANCELADA'] as EstadoFiltro[]).map((estado) => (
              <option key={estado} value={estado}>{estado === 'TODAS' ? 'Todos los estados' : estado}</option>
            ))}
          </select>
        </div>
      </FilterModal>

      <div className="flex gap-2">
        <div className="flex-1 relative max-w-md">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 h-4 w-4" />
          <Input
            placeholder="Buscar por cliente..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-10"
          />
        </div>
      </div>

      {isLoadingProyectos && proyectosServicio.length === 0 && (
        <div className="rounded-xl border border-gray-200 bg-white px-4 py-10 text-center text-gray-500">
          <Loader2 className="mx-auto mb-2 h-6 w-6 animate-spin" />
          Cargando proyectos...
        </div>
      )}
      {isErrorProyectos && proyectosServicio.length === 0 && (
        <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-6 text-center text-red-700">
          <p>No se pudieron cargar los proyectos: {errorProyectos?.message || 'Error de conexión'}</p>
          <Button variant="outline" className="mt-3" onClick={() => refresh()}>Reintentar</Button>
        </div>
      )}

      {/* Listado móvil: tarjetas en lugar de tabla ancha */}
      <div className="space-y-3 md:hidden">
        {proyectosServicio.length === 0 && !isLoadingProyectos && !isErrorProyectos ? (
          <div className="rounded-xl border border-gray-200 bg-white px-4 py-12 text-center text-gray-500">
            {searchTerm
              ? 'No se encontraron proyectos que coincidan con la búsqueda'
              : 'No hay proyectos'}
          </div>
        ) : (
          proyectosServicio.map((item) => (
            <MobileRecordCard
              key={item.id_proyecto_servicio}
              title={(item.aprobado && item.codigo_proyecto) ? item.codigo_proyecto : 'SOLICITUD'}
              subtitle={formatFecha(item.fecha_solicitud) || 'N/A'}
              icon={<ClipboardList className="h-4 w-4" />}
              tone={item.estado_por_revisar ? 'warning' : 'default'}
              badges={
                <>
                  {item.estado ? (
                    <span
                      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${
                        item.estado === 'TERMINADA'
                          ? 'bg-green-100 text-green-800'
                          : item.estado === 'CANCELADA'
                            ? 'bg-red-100 text-red-800'
                            : item.estado === 'EN PROCESO'
                              ? 'bg-brand-100 text-brand-800'
                              : item.estado === 'EN NEGOCIACION'
                                ? 'bg-brand-100 text-brand-800'
                                : 'bg-yellow-100 text-yellow-800'
                      }`}
                    >
                      {item.estado}
                    </span>
                  ) : (
                    <span className="text-xs text-gray-400">—</span>
                  )}
                  {item.estado_por_revisar && (
                    <span
                      className="inline-flex items-center gap-1 text-xs text-amber-700"
                      title={item.motivo_revision || 'Estado puesto a EN PROCESO por la migración del legacy.'}
                    >
                      <AlertTriangle className="h-3.5 w-3.5" />
                      Revisar estado
                    </span>
                  )}
                </>
              }
              fields={[
                {
                  label: 'Fecha',
                  value: formatFecha(item.fecha_solicitud) || 'N/A',
                },
                {
                  label: 'Proyecto',
                  value: `#${item.id_proyecto_servicio}`,
                },
              ]}
              onOpen={() => openDetailModal(item)}
              openLabel={`Ver detalle de ${item.codigo_proyecto || 'el proyecto'}`}
              actions={
                <>
                  {item.id_contrato &&
                    (item.id_suplemento ? (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => item.id_suplemento && openSuplementoModal(item.id_suplemento)}
                        className="gap-1 text-brand-600 border-brand-200 hover:bg-brand-50 hover:text-brand-700"
                      >
                        <FilePlus className="h-3.5 w-3.5" />
                        Suplemento
                      </Button>
                    ) : (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => item.id_contrato && openContratoModal(item.id_contrato)}
                        className="gap-1 text-brand-600 border-brand-200 hover:bg-brand-50 hover:text-brand-700"
                      >
                        <FileText className="h-3.5 w-3.5" />
                        Contrato
                      </Button>
                    ))}
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => navigate(`/proyectos/etapas?proyecto=${item.id_proyecto_servicio}`)}
                    className="gap-1 text-brand-600 border-brand-200 hover:bg-brand-50 hover:text-brand-700"
                  >
                    <Layers className="h-3.5 w-3.5" />
                    Etapas
                  </Button>
                  {item.estado === 'PENDIENTE' && (
                    <IconButton
                      label="Aceptar proyecto"
                      icon={<CheckCircle className="h-4 w-4" />}
                      onClick={() => handleToggleAprobado(item)}
                      className="text-green-600 hover:bg-green-50 hover:text-green-800"
                    />
                  )}
                  {item.estado === 'EN NEGOCIACION' && (
                    <IconButton
                      label="Asignar contrato"
                      icon={<FileText className="h-4 w-4" />}
                      onClick={() => handleAsignarContrato(item)}
                      className="text-brand-600 hover:bg-brand-50 hover:text-brand-800"
                    />
                  )}
                  <IconButton
                    label="Editar"
                    icon={<Edit className="h-4 w-4" />}
                    onClick={() => openForm(item)}
                    className="text-green-600 hover:bg-green-50 hover:text-green-800"
                  />
                  {item.estado === 'EN PROCESO' && (
                    <>
                      <IconButton
                        label="Cancelar"
                        icon={<X className="h-4 w-4" />}
                        onClick={() => handleCancelarProyecto(item)}
                        className="text-red-600 hover:bg-red-50 hover:text-red-800"
                      />
                      <IconButton
                        label="Terminar"
                        icon={<CheckSquare className="h-4 w-4" />}
                        onClick={() => handleTerminarProyecto(item)}
                        className="text-green-600 hover:bg-green-50 hover:text-green-800"
                      />
                    </>
                  )}
                  <IconButton
                    label="Eliminar"
                    icon={<Trash2 className="h-4 w-4" />}
                    variant="danger"
                    onClick={() => handleDelete(item.id_proyecto_servicio, (item.aprobado && item.codigo_proyecto) ? item.codigo_proyecto : 'SOLICITUD')}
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
                <TableHead><div className="flex items-center gap-2"><Tag className="h-4 w-4 text-brand-600" />Código</div></TableHead>
                <TableHead>Cliente</TableHead>
                <TableHead>Descripción</TableHead>
                <TableHead>Etapas</TableHead>
                <TableHead className="text-right">Acciones</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {proyectosServicio.length === 0 && !isLoadingProyectos && !isErrorProyectos ? (
                <TableRow>
                  <TableCell colSpan={5} className="text-center py-12 text-gray-500">
                    {searchTerm ? 'No se encontraron proyectos que coincidan con la búsqueda' : 'No hay proyectos'}
                  </TableCell>
                </TableRow>
              ) : (
                proyectosServicio.map((item) => (
                  <TableRow key={item.id_proyecto_servicio} className="hover:bg-gray-50/50 transition-colors cursor-pointer" onClick={() => openDetailModal(item)}>
                    <TableCell>
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 bg-brand-50 text-brand-700 rounded text-sm font-mono font-medium">
                        <Tag className="h-3 w-3" />
                        {(item.aprobado && item.codigo_proyecto) ? item.codigo_proyecto : 'SOLICITUD'}
                      </span>
                      {item.estado_por_revisar && (
                        <span className="inline-flex items-center ml-1 align-middle text-amber-500 cursor-help" title={item.motivo_revision || 'El estado de este proyecto fue puesto a EN PROCESO por la migración del legacy.'}>
                          <AlertTriangle className="h-3.5 w-3.5" />
                        </span>
                      )}
                    </TableCell>
                    <TableCell>
                      <span className="block max-w-[220px] truncate" title={nombreMostrado(clientes.find(c => c.id_cliente === item.id_cliente)) || 'N/A'}>
                        {nombreMostrado(clientes.find(c => c.id_cliente === item.id_cliente)) || 'N/A'}
                      </span>
                    </TableCell>
                    <TableCell>
                      <span className="block max-w-[320px] truncate" title={item.descripcion || 'N/A'}>
                        {item.descripcion || 'N/A'}
                      </span>
                    </TableCell>
                    <TableCell onClick={(e) => e.stopPropagation()}>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => navigate(`/proyectos/etapas?proyecto=${item.id_proyecto_servicio}`)}
                        className="gap-1 text-brand-600 border-brand-200 hover:bg-brand-50 hover:text-brand-700"
                      >
                        <Layers className="h-3.5 w-3.5" />
                        Etapas
                      </Button>
                    </TableCell>
                    <TableCell className="text-right" onClick={(e) => e.stopPropagation()}>
                      <div className="flex justify-end gap-2">
                        {item.estado === 'PENDIENTE' && (
                          <IconButton
                            label="Aceptar proyecto"
                            icon={<CheckCircle className="h-4 w-4" />}
                            onClick={() => handleToggleAprobado(item)}
                            className="text-green-600 hover:bg-green-50 hover:text-green-800"
                          />
                        )}
                        {item.estado === 'EN NEGOCIACION' && (
                          <IconButton
                            label="Asignar contrato"
                            icon={<FileText className="h-4 w-4" />}
                            onClick={() => handleAsignarContrato(item)}
                            className="text-brand-600 hover:bg-brand-50 hover:text-brand-800"
                          />
                        )}
                        <IconButton
                          label="Editar"
                          icon={<Edit className="h-4 w-4" />}
                          onClick={() => openForm(item)}
                          className="text-green-600 hover:bg-green-50 hover:text-green-800"
                        />
                        {item.estado === 'EN PROCESO' && (
                          <IconButton
                            label="Cancelar"
                            icon={<X className="h-4 w-4" />}
                            onClick={() => handleCancelarProyecto(item)}
                            className="text-red-600 hover:bg-red-50 hover:text-red-800"
                          />
                        )}
                        {item.estado === 'EN PROCESO' && (
                          <IconButton
                            label="Terminar"
                            icon={<CheckSquare className="h-4 w-4" />}
                            onClick={() => handleTerminarProyecto(item)}
                            className="text-green-600 hover:bg-green-50 hover:text-green-800"
                          />
                        )}
                        {item.estado === 'TERMINADA' && (
                          <IconButton
                            label="Terminada"
                            icon={<CheckSquare className="h-4 w-4" />}
                            disabled
                          />
                        )}
                        <IconButton
                          label="Eliminar"
                          icon={<Trash2 className="h-4 w-4" />}
                          variant="danger"
                          onClick={() => handleDelete(item.id_proyecto_servicio, (item.aprobado && item.codigo_proyecto) ? item.codigo_proyecto : 'SOLICITUD')}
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

      {/* Sentinel para scroll infinito: fuera de las vistas para que funcione en móvil y escritorio */}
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
  };

  const renderForm = () => (
    <form id={PROYECTO_FORM_ID} onSubmit={(e) => { e.preventDefault(); handleSave(); }} className="p-4 md:p-6">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="md:col-span-2 flex gap-2 items-start">
          <div ref={clienteRef} className="relative flex-1">
            <Label className="text-sm font-medium">Cliente *</Label>
            <div className="relative mt-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
              <input
                type="text"
                placeholder="Buscar cliente..."
                value={pendingClientData && formData.id_cliente === -1 ? pendingClientData.nombre : formData.id_cliente ? (nombreMostrado(clientes.find(c => c.id_cliente === Number(formData.id_cliente))) || '') : clienteSearch}
                disabled={!!formData.id_cliente}
                onChange={(e) => { setClienteSearch(e.target.value); setFormData({ ...formData, id_cliente: '' }); setShowClienteDropdown(true); }}
                onFocus={() => setShowClienteDropdown(true)}
                className="w-full pl-10 pr-10 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white disabled:bg-gray-100"
              />
              {(formData.id_cliente || clienteSearch) && (
                <button type="button" onClick={() => { setFormData({ ...formData, id_cliente: '' }); setClienteSearch(''); setPendingClientData(null); }} className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-red-500">
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>
            {showClienteDropdown && (
              <div className="absolute z-50 w-full mt-1 bg-white border border-gray-200 rounded-lg shadow-lg max-h-60 overflow-auto">
                {filteredClientes.length === 0 ? <div className="px-4 py-3 text-sm text-gray-500">No se encontraron resultados</div> : filteredClientes.map(c => (
                  <button key={c.id_cliente} type="button" className="w-full text-left px-4 py-2 hover:bg-brand-50 transition-colors border-b border-gray-100 last:border-b-0" onClick={() => { setFormData({ ...formData, id_cliente: c.id_cliente }); setClienteSearch(''); setShowClienteDropdown(false); }}>
                    <span className="font-medium text-gray-900">{nombreMostrado(c)}</span>
                    <span className="text-xs text-gray-400 ml-2">({c.tipo_persona})</span>
                  </button>
                ))}
              </div>
            )}
          </div>
          <div className="pt-7">
            <button type="button" onClick={() => { setNuevoClienteTarget('form'); setShowNuevoClienteModal(true); }} className="py-2 px-4 bg-brand-500 hover:bg-brand-600 text-white rounded-lg transition-colors font-medium flex items-center gap-2 whitespace-nowrap">
              <Plus className="h-4 w-4" />Nuevo Cliente
            </button>
          </div>
        </div>
        <div className="md:col-span-2">
          <Label className="text-sm font-medium">Descripción</Label>
          <Input value={formData.descripcion || ''} onChange={(e: any) => setFormData({ ...formData, descripcion: e.target.value })} className="mt-1" placeholder="Descripción del proyecto" />
        </div>
        <div>
          <Label className="text-sm font-medium">Fecha de solicitud</Label>
          <DateInput className="mt-1 focus:ring-2 focus:ring-brand-500 focus:border-brand-500" value={formData.fecha_solicitud || ''} onChange={(fecha_solicitud) => handleFechaProyectoChange(fecha_solicitud)} />
        </div>
        <div>
          <Label className="text-sm font-medium">Fecha de vigencia</Label>
          <DateInput className="mt-1 focus:ring-2 focus:ring-brand-500 focus:border-brand-500" value={formData.fecha_entrega || addYears(formData.fecha_solicitud || hoy, 1)} onChange={(fecha_entrega) => setFormData({ ...formData, fecha_entrega })} />
        </div>
        <div className="md:col-span-2">
          <Label className="text-sm font-medium">Observaciones</Label>
          <Input value={formData.observaciones || ''} onChange={(e: any) => setFormData({ ...formData, observaciones: e.target.value })} className="mt-1" placeholder="Observaciones adicionales" />
        </div>
      </div>
    </form>
  );
  return (
    <div className="p-4 md:p-6">
      {view === 'list' && renderList()}

      <FormModal
        isOpen={view === 'form'}
        onClose={() => { setView('list'); resetForm(); }}
        title={editingId ? 'Editar Proyecto' : 'Nuevo Proyecto'}
        subtitle="Complete los datos de el proyecto"
        icon={<ClipboardList className="h-6 w-6" />}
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
              form={PROYECTO_FORM_ID}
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
        <ModalOverlay isOpen={true} onClose={() => setDetailModal({ isOpen: false, item: null })} ariaLabel="Detalle de proyecto">
          <div className="relative bg-white shadow-2xl max-w-lg w-full max-h-[100dvh] overflow-auto animate-scale-in sm:max-h-[90dvh] sm:rounded-2xl border border-gray-200">
            <div className="h-1.5 bg-gradient-to-r from-brand-600 via-brand-500 to-brand-400" />
            <div className="px-5 md:px-6 pt-5 pb-4 bg-gradient-to-br from-brand-50/80 via-white to-white border-b border-gray-100">
              <div className="flex items-start justify-between gap-4">
                <div className="flex items-start gap-3 min-w-0">
                  <div className="shrink-0 mt-0.5 p-2.5 rounded-xl bg-white border border-brand-100 text-brand-600 shadow-sm">
                    <ClipboardList className="h-5 w-5" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-brand-600">Detalle del proyecto</p>
                    <h3 className="mt-1 text-xl font-bold tracking-tight text-gray-900 truncate">{(detailModal.item.aprobado && detailModal.item.codigo_proyecto) ? detailModal.item.codigo_proyecto : 'SOLICITUD'}</h3>
                    <p className="mt-1 text-xs text-gray-500 font-mono">{detailModal.item.codigo_proyecto || 'Sin código'}</p>
                  </div>
                </div>
                <button onClick={() => setDetailModal({ isOpen: false, item: null })} className="p-2 text-gray-400 hover:text-gray-700 hover:bg-white rounded-lg transition-colors" aria-label="Cerrar">
                  <X className="h-5 w-5" />
                </button>
              </div>
            </div>
            <div className="px-5 md:px-6 py-5 space-y-5">
              <section className="space-y-1.5">
                <p className="text-[11px] font-bold uppercase tracking-wider text-gray-400">Cliente</p>
                <p className="text-base font-semibold text-gray-900 leading-snug">{nombreMostrado(clientes.find(c => c.id_cliente === detailModal.item?.id_cliente)) || 'N/A'}</p>
              </section>
              <section className="space-y-1.5">
                <div className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-brand-500" />
                  <p className="text-[11px] font-bold uppercase tracking-wider text-gray-400">Descripción</p>
                </div>
                <p className="text-sm leading-relaxed text-gray-700 whitespace-pre-wrap">{detailModal.item.descripcion || 'N/A'}</p>
              </section>
              <div className="grid grid-cols-2 gap-3">
                <section className="rounded-xl border border-gray-200 bg-gray-50/70 px-3.5 py-3 space-y-1.5">
                  <p className="text-[10px] font-bold uppercase tracking-wider text-gray-400">Fecha de solicitud</p>
                  <p className="text-sm font-semibold text-gray-800">{formatFecha(detailModal.item.fecha_solicitud) || 'N/A'}</p>
                </section>
                <section className="rounded-xl border border-gray-200 bg-gray-50/70 px-3.5 py-3 space-y-1.5">
                  <p className="text-[10px] font-bold uppercase tracking-wider text-gray-400">Estado</p>
                  <span className={`inline-flex w-fit items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ${
                    detailModal.item.estado === 'TERMINADA' ? 'bg-green-100 text-green-700' :
                    detailModal.item.estado === 'CANCELADA' ? 'bg-red-100 text-red-700' :
                    detailModal.item.estado === 'EN PROCESO' || detailModal.item.estado === 'EN NEGOCIACION' ? 'bg-brand-100 text-brand-700' :
                    'bg-amber-100 text-amber-700'
                  }`}><span className="h-1.5 w-1.5 rounded-full bg-current" />{detailModal.item.estado || '—'}</span>
                </section>
              </div>
              <section className="space-y-3">
                <div className="flex items-center gap-3">
                  <h4 className="text-sm font-bold text-gray-900">Contrato</h4>
                  <div className="h-px flex-1 bg-gray-100" />
                  {detailContratoLoading && <span className="text-[11px] font-medium text-brand-600 animate-pulse">Cargando...</span>}
                </div>
                {detailContratoLoading ? <p className="text-sm text-gray-500 py-1">Cargando información del contrato...</p> : detailModal.item.id_contrato ? (
                  <div className="rounded-xl border border-brand-100 bg-brand-50/40 p-3.5 space-y-3">
                    <div className="space-y-1">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-brand-600/80">Nombre del contrato</p>
                      <p className="text-sm font-semibold text-gray-900 leading-snug">{detailContrato?.nombre || 'No disponible'}</p>
                    </div>
                    <div className="grid grid-cols-2 gap-4 border-t border-brand-100 pt-3">
                      <div className="space-y-1">
                        <p className="text-[10px] font-bold uppercase tracking-wider text-gray-400">Valor</p>
                        <p className="text-sm font-bold text-gray-900">{detailContrato ? `${detailContrato.moneda?.simbolo || '$'} ${Number(detailContrato.monto).toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : 'N/A'}</p>
                      </div>
                      <div className="space-y-1">
                        <p className="text-[10px] font-bold uppercase tracking-wider text-gray-400">Fecha</p>
                        <p className="text-sm font-semibold text-gray-800">{formatFecha(detailContrato?.fecha) || 'N/A'}</p>
                      </div>
                    </div>
                  </div>
                ) : <p className="text-sm text-gray-500 rounded-lg border border-dashed border-gray-200 px-3.5 py-3">Este proyecto todavía no tiene un contrato asignado.</p>}
              </section>
              {detailModal.item.observaciones && (
                <section className="space-y-1.5 border-l-2 border-amber-300 pl-3">
                  <p className="text-[10px] font-bold uppercase tracking-wider text-gray-400">Observaciones</p>
                  <p className="text-sm leading-relaxed text-gray-700 whitespace-pre-wrap">{detailModal.item.observaciones}</p>
                </section>
              )}
            </div>
            <div className="px-5 md:px-6 py-4 border-t border-gray-100 bg-gray-50/80 flex justify-end gap-2">
              <button onClick={() => navigate(`/proyectos/etapas?proyecto=${detailModal.item!.id_proyecto_servicio}`)} className="inline-flex items-center px-4 py-2.5 text-sm font-semibold text-white bg-brand-600 hover:bg-brand-700 rounded-lg shadow-sm hover:shadow transition-all">Ver Etapas</button>
              <button onClick={() => setDetailModal({ isOpen: false, item: null })} className="px-4 py-2.5 text-sm font-medium text-gray-600 hover:text-gray-900 hover:bg-white border border-transparent hover:border-gray-200 rounded-lg transition-colors">Cerrar</button>
            </div>
          </div>
        </ModalOverlay>
      )}

      <ModalOverlay isOpen={contratoModal.isOpen} onClose={() => setContratoModal({ isOpen: false, item: null, loading: false })} ariaLabel="Detalle del Contrato">
          <div className="bg-white shadow-2xl max-w-lg w-full max-h-[100dvh] overflow-auto animate-scale-in sm:max-h-[90dvh] sm:rounded-2xl">
            <div className="p-4 md:p-6 border-b border-gray-200 bg-gradient-to-r from-brand-50 to-brand-50">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-gradient-to-br from-brand-500 to-brand-600 text-white shadow-lg">
                    <FileText className="h-7 w-7" />
                  </div>
                    <div>
                    <h3 className="text-xl font-bold text-gray-900">Detalle del Contrato</h3>
                    <p className="text-sm text-gray-500">{contratoModal.item?.codigo || 'Cargando...'} - {contratoModal.item?.nombre || ''}</p>
                  </div>
                </div>
                <button onClick={() => setContratoModal({ isOpen: false, item: null, loading: false })} className="p-2 hover:bg-gray-200 rounded-full transition-colors">
                  <X className="h-6 w-6 text-gray-500" />
                </button>
              </div>
            </div>
            {contratoModal.loading ? (
              <div className="p-12 text-center text-gray-500">Cargando...</div>
            ) : contratoModal.item ? (
              <div className="p-4 md:p-6 space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="bg-gray-50 p-4 rounded-xl">
                    <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Nombre</p>
                    <p className="font-bold text-gray-900">{contratoModal.item.nombre}</p>
                  </div>
                  <div className="bg-gray-50 p-4 rounded-xl">
                    <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Cliente</p>
                    <p className="font-bold text-gray-900">{nombreMostrado(contratoModal.item.cliente) || 'N/A'}</p>
                  </div>
                  <div className="bg-gray-50 p-4 rounded-xl">
                    <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Monto</p>
                    <p className="font-bold text-gray-900">${Number(contratoModal.item.monto).toFixed(2)}</p>
                  </div>
                  <div className="bg-gray-50 p-4 rounded-xl">
                    <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Estado</p>
                    <p className="font-bold text-gray-900">{contratoModal.item.estado?.nombre || 'N/A'}</p>
                  </div>
                  <div className="bg-gray-50 p-4 rounded-xl">
                    <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Fecha</p>
                    <p className="font-bold text-gray-900">{formatFecha(contratoModal.item.fecha) || 'N/A'}</p>
                  </div>
                  <div className="bg-gray-50 p-4 rounded-xl">
                    <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Vigencia</p>
                    <p className="font-bold text-gray-900">{formatFecha(contratoModal.item.vigencia) || 'N/A'}</p>
                  </div>
                </div>
              </div>
            ) : null}
            <div className="p-4 md:p-6 border-t border-gray-200 bg-gray-50 flex justify-end">
              <button onClick={() => setContratoModal({ isOpen: false, item: null, loading: false })} className="px-6 py-3 text-gray-700 bg-white border border-gray-300 rounded-xl hover:bg-gray-50 transition-colors font-medium">Cerrar</button>
            </div>
          </div>
      </ModalOverlay>

      <ModalOverlay isOpen={suplementoModal.isOpen} onClose={() => setSuplementoModal({ isOpen: false, item: null, loading: false })} ariaLabel="Detalle del Suplemento">
          <div className="bg-white shadow-2xl max-w-lg w-full max-h-[100dvh] overflow-auto animate-scale-in sm:max-h-[90dvh] sm:rounded-2xl">
            <div className="p-4 md:p-6 border-b border-gray-200 bg-gradient-to-r from-brand-50 to-brand-50">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-gradient-to-br from-brand-500 to-brand-600 text-white shadow-lg">
                    <FilePlus className="h-7 w-7" />
                  </div>
                    <div>
                    <h3 className="text-xl font-bold text-gray-900">Detalle del Suplemento</h3>
                    <p className="text-sm text-gray-500">{suplementoModal.item?.codigo || 'Cargando...'} - {suplementoModal.item?.nombre || ''}</p>
                  </div>
                </div>
                <button onClick={() => setSuplementoModal({ isOpen: false, item: null, loading: false })} className="p-2 hover:bg-gray-200 rounded-full transition-colors">
                  <X className="h-6 w-6 text-gray-500" />
                </button>
              </div>
            </div>
            {suplementoModal.loading ? (
              <div className="p-12 text-center text-gray-500">Cargando...</div>
            ) : suplementoModal.item ? (
              <div className="p-4 md:p-6 space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="bg-gray-50 p-4 rounded-xl">
                    <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Nombre</p>
                    <p className="font-bold text-gray-900">{suplementoModal.item.nombre}</p>
                  </div>
                  <div className="bg-gray-50 p-4 rounded-xl">
                    <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Estado</p>
                    <p className="font-bold text-gray-900">{suplementoModal.item.estado?.nombre || 'N/A'}</p>
                  </div>
                  <div className="bg-gray-50 p-4 rounded-xl">
                    <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Monto</p>
                    <p className="font-bold text-gray-900">{Number(suplementoModal.item.monto || 0).toFixed(2)}</p>
                  </div>
                  <div className="bg-gray-50 p-4 rounded-xl">
                    <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Fecha</p>
                    <p className="font-bold text-gray-900">{formatFecha(suplementoModal.item.fecha) || 'N/A'}</p>
                  </div>
                </div>
              </div>
            ) : null}
            <div className="p-4 md:p-6 border-t border-gray-200 bg-gray-50 flex justify-end">
              <button onClick={() => setSuplementoModal({ isOpen: false, item: null, loading: false })} className="px-6 py-3 text-gray-700 bg-white border border-gray-300 rounded-xl hover:bg-gray-50 transition-colors font-medium">Cerrar</button>
            </div>
          </div>
      </ModalOverlay>

      <ModalOverlay isOpen={aprobarModal.isOpen} onClose={() => { setAprobarModal({ isOpen: false, proyecto: null, modo: 'seleccionar', contratos: [], loadingContratos: false }); setFormContrato({}); setSuplementosPorContrato({});  setPendingClientData(null); setView('list'); }} ariaLabel="Aprobar Proyecto">
          <div className="bg-white shadow-2xl max-w-3xl w-full max-h-[100dvh] overflow-auto animate-scale-in sm:max-h-[90dvh] sm:rounded-2xl">
            <div className="p-4 md:p-6 border-b border-gray-200 bg-gradient-to-r from-brand-50 to-brand-50">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-gradient-to-br from-brand-500 to-brand-600 text-white shadow-lg">
                    <CheckCircle className="h-7 w-7" />
                  </div>
                  <div>
                    <h3 className="text-xl font-bold text-gray-900">Aprobar Proyecto</h3>
                    <p className="text-sm text-gray-500">{aprobarModal.proyecto?.codigo_proyecto || 'Sin código'}</p>
                  </div>
                </div>
                <button onClick={() => { setAprobarModal({ isOpen: false, proyecto: null, modo: 'seleccionar', contratos: [], loadingContratos: false }); setFormContrato({}); setSuplementosPorContrato({});  setPendingClientData(null); setView('list'); }} className="p-2 hover:bg-gray-200 rounded-full transition-colors">
                  <X className="h-6 w-6 text-gray-500" />
                </button>
              </div>
            </div>
            <div className="p-4 md:p-6">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-2 mb-6">
                <button
                  onClick={() => setAprobarModal(prev => ({ ...prev, modo: 'seleccionar' }))}
                  className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium text-sm transition-colors ${aprobarModal.modo === 'seleccionar' ? 'bg-brand-600 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}
                >
                  <FileText className="h-4 w-4" />
                  Contrato
                </button>
                <button
                  onClick={() => {
                    setAprobarModal(prev => ({ ...prev, modo: 'crear' }));
                    setFormContrato({ fecha: toISODateLocal(), id_cliente: aprobarModal.proyecto?.id_cliente });
                    setClienteSearch('');
                  }}
                  className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium text-sm transition-colors ${aprobarModal.modo === 'crear' ? 'bg-brand-600 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}
                >
                  <Plus className="h-4 w-4" />
                  Nuevo Contrato
                </button>
                <button
                  onClick={() => setAprobarModal(prev => ({ ...prev, modo: 'seleccionar-suplemento' }))}
                  className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium text-sm transition-colors ${aprobarModal.modo === 'seleccionar-suplemento' ? 'bg-brand-600 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}
                >
                  <Layers className="h-4 w-4" />
                  Suplemento
                </button>
                <button
                  onClick={() => setAprobarModal(prev => ({ ...prev, modo: 'crear-suplemento' }))}
                  className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium text-sm transition-colors ${aprobarModal.modo === 'crear-suplemento' ? 'bg-brand-600 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}
                >
                  <Plus className="h-4 w-4" />
                  Nuevo Suplemento
                </button>
              </div>

              {aprobarModal.modo === 'seleccionar' ? (
                <div className="space-y-4">
                  {aprobarModal.loadingContratos ? (
                    <div className="text-center py-8 text-gray-500">Cargando contratos...</div>
                  ) : aprobarModal.contratos.length === 0 ? (
                    <div className="text-center py-8 text-gray-500">No hay contratos disponibles</div>
                  ) : (
                    <div>
                      <Label className="text-sm font-medium">Seleccionar Contrato</Label>
                      <select
                        className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white"
                        value={formContrato.id_contrato_seleccionado || ''}
                        onChange={(e: any) => setFormContrato({ ...formContrato, id_contrato_seleccionado: e.target.value })}
                      >
                        <option value="">Seleccionar...</option>
                        {aprobarModal.contratos.map(c => (
                          <option key={c.id_contrato} value={c.id_contrato}>
                            {c.nombre || c.codigo || `Contrato #${c.id_contrato}`} - {nombreMostrado(c.cliente) || 'Sin cliente'}
                          </option>
                        ))}
                      </select>
                    </div>
                  )}
                </div>
              ) : aprobarModal.modo === 'crear' ? (
                <div className="space-y-4">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="md:col-span-2">
                      <Label className="text-sm font-medium">Nombre del Contrato</Label>
                      <Input
                        value={formContrato.nombre || ''}
                        onChange={(e: any) => setFormContrato({ ...formContrato, nombre: e.target.value })}
                        className="mt-1"
                        placeholder="Nombre del contrato"
                      />
                    </div>
                    <div className="md:col-span-2 flex gap-2 items-start">
                      <div ref={clienteRef} className="relative flex-1">
                        <Label className="text-sm font-medium">Cliente *</Label>
                        <div className="relative mt-1">
                          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
                          <input
                            type="text"
                            placeholder="Buscar cliente..."
                            value={
                              formContrato.id_cliente
                                ? (nombreMostrado(clientes.find(c => c.id_cliente === Number(formContrato.id_cliente))) || '')
                                : clienteSearch
                            }
                            disabled={!!formContrato.id_cliente}
                            onChange={(e) => {
                              setClienteSearch(e.target.value);
                              setFormContrato({ ...formContrato, id_cliente: '' });
                              setShowClienteDropdown(true);
                            }}
                            onFocus={() => setShowClienteDropdown(true)}
                            className="w-full pl-10 pr-10 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white disabled:bg-gray-100"
                          />
                          {(aprobarModal.modo === 'crear' ? formContrato.id_cliente : (formContrato.id_cliente || clienteSearch)) && (
                            <button
                              type="button"
                              onClick={() => { setFormContrato({ ...formContrato, id_cliente: '' }); setClienteSearch(''); }}
                              className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-red-500"
                            >
                              <X className="h-4 w-4" />
                            </button>
                          )}
                        </div>
                        {showClienteDropdown && (
                          <div className="absolute z-50 w-full mt-1 bg-white border border-gray-200 rounded-lg shadow-lg max-h-60 overflow-auto">
                            {filteredClientes.length === 0 ? (
                              <div className="px-4 py-3 text-sm text-gray-500">No se encontraron resultados</div>
                            ) : (
                              filteredClientes.map(c => (
                                <button
                                  key={c.id_cliente}
                                  type="button"
                                  className="w-full text-left px-4 py-2 hover:bg-brand-50 transition-colors border-b border-gray-100 last:border-b-0"
                                  onClick={() => {
                                    setFormContrato({ ...formContrato, id_cliente: c.id_cliente });
                                    setClienteSearch('');
                                    setShowClienteDropdown(false);
                                  }}
                                >
                                  <span className="font-medium text-gray-900">{nombreMostrado(c)}</span>
                                  <span className="text-xs text-gray-400 ml-2">({c.tipo_persona})</span>
                                </button>
                              ))
                            )}
                          </div>
                        )}
                      </div>
                      <div className="pt-7">
                        {aprobarModal.modo !== 'crear' && (
                          <button
                            type="button"
                            onClick={() => { setNuevoClienteTarget('contrato'); setShowNuevoClienteModal(true); }}
                            className="py-2 px-4 bg-brand-500 hover:bg-brand-600 text-white rounded-lg transition-colors font-medium flex items-center gap-2 whitespace-nowrap"
                          >
                            <Plus className="h-4 w-4" />
                            Nuevo Cliente
                          </button>
                        )}
                      </div>
                    </div>
                    <div>
                      <Label className="text-sm font-medium">Tipo</Label>
                      <select
                        className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white"
                        value={formContrato.id_tipo_contrato || ''}
                        onChange={(e: any) => setFormContrato({ ...formContrato, id_tipo_contrato: e.target.value })}
                      >
                        {tiposContrato.map(t => <option key={t.id} value={t.id}>{t.nombre}</option>)}
                      </select>
                    </div>
                    <div>
                      <Label className="text-sm font-medium">Estado</Label>
                      <select
                        className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white"
                        value={formContrato.id_estado || ''}
                        onChange={(e: any) => setFormContrato({ ...formContrato, id_estado: e.target.value })}
                      >
                        {estadosContrato.map(e => <option key={e.id_estado_contrato} value={e.id_estado_contrato}>{e.nombre}</option>)}
                      </select>
                    </div>
                    <div>
                      <Label className="text-sm font-medium">Moneda</Label>
                      <select
                        className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white"
                        value={formContrato.id_moneda || ''}
                        onChange={(e: any) => setFormContrato({ ...formContrato, id_moneda: e.target.value })}
                      >
                        <option value="">Seleccionar</option>
                        {monedas.map(m => <option key={m.id_moneda} value={m.id_moneda}>{m.denominacion}</option>)}
                      </select>
                    </div>
                    <div>
                      <Label className="text-sm font-medium">Valor</Label>
                      <Input
                        type="number"
                        min="0"
                        step="0.01"
                        value={formContrato.valor_contrato || ''}
                        onChange={(e: any) => setFormContrato({ ...formContrato, valor_contrato: e.target.value })}
                        className="mt-1"
                        placeholder="0.00"
                      />
                    </div>
                    <div>
                      <Label className="text-sm font-medium">Fecha</Label>
                      <DateInput
                        value={formContrato.fecha || ''}
                        onChange={(fecha) => setFormContrato({ ...formContrato, fecha })}
                        className="mt-1"
                      />
                    </div>
                    <div>
                      <Label className="text-sm font-medium">Vigencia</Label>
                      <DateInput
                        value={formContrato.vigencia || ''}
                        onChange={(vigencia) => setFormContrato({ ...formContrato, vigencia })}
                        className="mt-1"
                      />
                    </div>
                    <div>
                      <Label className="text-sm font-medium">Proforma</Label>
                      <Input
                        value={formContrato.proforma || ''}
                        onChange={(e: any) => setFormContrato({ ...formContrato, proforma: e.target.value })}
                        className="mt-1"
                        placeholder="Número de proforma"
                      />
                    </div>
                    <div>
                      <Label className="text-sm font-medium">Documento Final</Label>
                      <Input
                        value={formContrato.documento_final || ''}
                        onChange={(e: any) => setFormContrato({ ...formContrato, documento_final: e.target.value })}
                        className="mt-1"
                        placeholder="Número de documento"
                      />
                    </div>
                  </div>
                </div>
              ) : aprobarModal.modo === 'seleccionar-suplemento' ? (
                <div className="space-y-4">
                  <div>
                    <Label className="text-sm font-medium">Seleccionar Contrato</Label>
                    <select
                      className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-amber-500 outline-none bg-white"
                      value={formContrato.id_contrato_suple || ''}
                      onChange={(e: any) => {
                        setFormContrato({ ...formContrato, id_contrato_suple: e.target.value, id_suplemento_seleccionado: '' });
                        if (e.target.value) {
                          cargarSuplementosPorContrato(Number(e.target.value));
                        }
                      }}
                    >
                      <option value="">Seleccionar...</option>
                      {aprobarModal.contratos.map(c => (
                        <option key={c.id_contrato} value={c.id_contrato}>
                          {c.nombre || c.codigo || `Contrato #${c.id_contrato}`} - {nombreMostrado(c.cliente) || 'Sin cliente'}
                        </option>
                      ))}
                    </select>
                  </div>
                  {formContrato.id_contrato_suple && (
                    <div>
                      <Label className="text-sm font-medium">Seleccionar Suplemento</Label>
                      <select
                        className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-amber-500 outline-none bg-white"
                        value={formContrato.id_suplemento_seleccionado || ''}
                        onChange={(e: any) => setFormContrato({ ...formContrato, id_suplemento_seleccionado: e.target.value })}
                      >
                        <option value="">Seleccionar...</option>
                        {(suplementosPorContrato[Number(formContrato.id_contrato_suple)] || []).map(s => (
                          <option key={s.id_suplemento} value={s.id_suplemento}>
                            {s.nombre || s.codigo || `Suplemento #${s.id_suplemento}`} - -
                          </option>
                        ))}
                      </select>
                      {(suplementosPorContrato[Number(formContrato.id_contrato_suple)] || []).length === 0 && (
                        <p className="text-sm text-gray-500 mt-2">No hay suplementos para este contrato</p>
                      )}
                    </div>
                  )}
                </div>
              ) : aprobarModal.modo === 'crear-suplemento' ? (
                <div className="space-y-4">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="md:col-span-2">
                      <Label className="text-sm font-medium">Contrato *</Label>
                      <select
                        className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-amber-500 outline-none bg-white"
                        value={formContrato.id_contrato_suplemento || ''}
                        onChange={(e: any) => setFormContrato({ ...formContrato, id_contrato_suplemento: e.target.value })}
                      >
                        <option value="">Seleccionar contrato</option>
                        {aprobarModal.contratos.map(c => (
                          <option key={c.id_contrato} value={c.id_contrato}>
                            {c.nombre || c.codigo || `Contrato #${c.id_contrato}`} - {nombreMostrado(c.cliente) || 'Sin cliente'}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="md:col-span-2">
                      <Label className="text-sm font-medium">Nombre del Suplemento</Label>
                      <Input
                        value={formContrato.nombre_suplemento || ''}
                        onChange={(e: any) => setFormContrato({ ...formContrato, nombre_suplemento: e.target.value })}
                        className="mt-1"
                        placeholder="Nombre del suplemento"
                      />
                    </div>
                    <div>
                      <Label className="text-sm font-medium">Fecha</Label>
                      <DateInput
                        value={formContrato.fecha_suplemento || ''}
                        onChange={(fecha_suplemento) => setFormContrato({ ...formContrato, fecha_suplemento })}
                        className="mt-1"
                      />
                    </div>
                    <div>
                      <Label className="text-sm font-medium">Fecha de vigencia *</Label>
                      <DateInput
                        value={formContrato.fecha_vigencia_suplemento || ''}
                        onChange={(fecha_vigencia_suplemento) => setFormContrato({ ...formContrato, fecha_vigencia_suplemento })}
                        className="mt-1"
                      />
                    </div>
                    <div>
                      <Label className="text-sm font-medium">Valor</Label>
                      <Input
                        type="number"
                        min="0"
                        step="0.01"
                        value={formContrato.valor_suplemento || ''}
                        onChange={(e: any) => setFormContrato({ ...formContrato, valor_suplemento: e.target.value })}
                        className="mt-1"
                        placeholder="0.00"
                      />
                    </div>
                    <div>
                      <Label className="text-sm font-medium">Documento</Label>
                      <Input
                        value={formContrato.documento_suplemento || ''}
                        onChange={(e: any) => setFormContrato({ ...formContrato, documento_suplemento: e.target.value })}
                        className="mt-1"
                        placeholder="Número de documento"
                      />
                    </div>
                  </div>
                </div>
              ) : null}
            </div>
            <div className="p-4 md:p-6 border-t border-gray-200 bg-gray-50 flex justify-end gap-3">
              <button onClick={() => { setAprobarModal({ isOpen: false, proyecto: null, modo: 'seleccionar', contratos: [], loadingContratos: false }); setFormContrato({}); setSuplementosPorContrato({});  setPendingClientData(null); setView('list'); }} className="px-6 py-3 text-gray-700 bg-white border border-gray-300 rounded-xl hover:bg-gray-50 transition-colors font-medium">Cancelar</button>
              <button onClick={confirmarAprobacion} className="px-6 py-3 text-white bg-gradient-to-r from-brand-500 to-brand-600 rounded-xl hover:from-brand-600 hover:to-brand-700 shadow-lg hover:shadow-xl transition-all font-medium">Asignar contrato</button>
            </div>
          </div>
      </ModalOverlay>

      <ModalOverlay isOpen={showNuevoClienteModal} onClose={() => setShowNuevoClienteModal(false)} ariaLabel="Nuevo Cliente">
          <div className="bg-white shadow-2xl max-w-4xl w-full max-h-[100dvh] overflow-auto animate-scale-in sm:max-h-[90dvh] sm:rounded-2xl">
            <div className="p-4 md:p-6 border-b border-gray-200 bg-gradient-to-r from-brand-50 to-brand-50">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-gradient-to-br from-brand-500 to-brand-600 text-white shadow-lg">
                    <User className="h-7 w-7" />
                  </div>
                  <div>
                    <h3 className="text-xl font-bold text-gray-900">Nuevo Cliente</h3>
                    <p className="text-sm text-gray-500">Crear nuevo cliente para el contrato</p>
                  </div>
                </div>
                <button onClick={() => setShowNuevoClienteModal(false)} className="p-2 hover:bg-gray-200 rounded-full transition-colors">
                  <X className="h-6 w-6 text-gray-500" />
                </button>
              </div>
            </div>
            <div className="p-4 md:p-6">
              <ClienteForm
                editingCliente={null}
                isProveedorView={false}
                onCancel={() => {
                  setShowNuevoClienteModal(false);
                }}
                onSubmit={async (data: any) => {
                  try {
                    setPendingClientData(data);
                    if (nuevoClienteTarget === 'form') {
                      setFormData(prev => ({ ...prev, id_cliente: -1 }));
                    } else {
                      setFormContrato(prev => ({ ...prev, id_cliente: -1 }));
                    }
                    setClienteSearch('');
                    setShowNuevoClienteModal(false);
                    toast.success('Cliente registrado (se creará al aprobar)');
                  } catch (error: any) {
                    toast.error(error.message || 'Error al registrar cliente');
                  }
                }}
              />
            </div>
          </div>
      </ModalOverlay>
    </div>
  );
}
