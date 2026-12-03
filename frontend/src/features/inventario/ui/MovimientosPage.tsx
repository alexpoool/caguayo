import { formatCifra } from '@/utils/decimal';
import { useState, useEffect, useRef } from 'react';
import { useQuery } from '@tanstack/react-query';
import type { TipoMovimiento } from '../domain/inventario';
import type { CasosUsoInventario } from '../application/casos-uso';
import { useMovimientos } from './useMovimientos';
import { nombreMostrado } from '@/utils/nombre';
import { MovimientoRecepcionForm, PrecioExtraForm } from './movimientos/MovimientoForm';
import { MovimientoAjusteForm } from './movimientos/MovimientoAjusteForm';
import {
  Truck,
  AlertCircle,
  Gift,
  RotateCcw,
  Package,
  Search,
  RefreshCw,
  Trash2,
  X,
  TrendingUp,
  TrendingDown,
  Calendar,
  MapPin,
  Building,
  FileText,
  ClipboardList,
  Hash,
  CheckCircle,
  ArrowRightLeft,
} from 'lucide-react';
import {
  Button,
  Input,
  Card,
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
  FormModal,
  IconButton,
  MobileRecordCard,
  ModalOverlay,
} from '@/shared/ui/components';
import { formatFecha, formatFechaHora } from '@/utils/fecha';

type TipoFiltro = 'todos';

const MOVIMIENTO_FORM_ID = 'movimiento-form';
const AJUSTE_FORM_ID = 'movimiento-ajuste-form';

export function MovimientosPage({ casosUso }: { casosUso: CasosUsoInventario }) {
  const [selectedTipoForm, setSelectedTipoForm] = useState<TipoMovimiento | null>(null);
  const [view, setView] = useState<'list' | 'form'>('list');
  const [tipoFiltro] = useState<TipoFiltro>('todos');
  const [detailModal, setDetailModal] = useState<{ isOpen: boolean; movimiento: any | null }>({
    isOpen: false,
    movimiento: null,
  });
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
    type: 'danger',
  });
  const loadMoreRef = useRef<HTMLDivElement>(null);
  const [, setPreciosExtraForm] = useState<PrecioExtraForm[]>([]);
  const [isSaving, setIsSaving] = useState(false);

  const { data: tiposMovimiento = [], isLoading: isLoadingTipos } = useQuery({
    queryKey: ['tipos-movimiento'],
    queryFn: () => casosUso.listarTiposMovimiento(),
    staleTime: 0,
  });

  const {
    movimientos,
    isLoading,
    isFetchingMore,
    isError,
    hasMore,
    loadMore,
    searchTerm,
    setSearch,
    deleteMovimiento,
    refresh,
    isDeleting
  } = useMovimientos(casosUso, tipoFiltro);

  useEffect(() => {
    if (!hasMore || isFetchingMore) return;

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting && hasMore) {
          loadMore();
        }
      },
      { threshold: 0.1 }
    );

    if (loadMoreRef.current) {
      observer.observe(loadMoreRef.current);
    }

    return () => observer.disconnect();
  }, [hasMore, isFetchingMore, loadMore]);

  const handleTipoSelect = (tipo: string) => {
    if (tipo === 'AJUSTE') {
      setSelectedTipoForm({
        id_tipo_movimiento: 0,
        tipo: 'AJUSTE',
        factor: 0,
      } as any);
      setView('form');
      return;
    }
    // Buscar el tipo en la lista, si no existe crear uno con la estructura mínima
    let tipoObj = tiposMovimiento.find((t: any) => t.tipo === tipo);
    
    if (!tipoObj) {
      // Crear un objeto temporal si no se ha cargado la lista
      tipoObj = {
        id_tipo_movimiento: tipo === 'RECEPCION' ? 1 : 
                           tipo === 'MERMA' ? 2 : 
                           tipo === 'DONACION' ? 3 : 4,
        tipo: tipo,
        factor: tipo === 'RECEPCION' ? 1 : -1
      };
    }
    
    setSelectedTipoForm(tipoObj);
    setView('form');
  };

  const handleFormSubmit = () => {
    setView('list');
    setSelectedTipoForm(null);
    refresh();
  };

  const handleFormCancel = () => {
    setView('list');
    setSelectedTipoForm(null);
  };

  const handleVerDetalle = (movimiento: any) => {
    setDetailModal({
      isOpen: true,
      movimiento,
    });
  };

  const handleEliminarMovimiento = (id: number) => {
    setConfirmModal({
      isOpen: true,
      title: 'Eliminar Movimiento',
      message: '¿Está seguro de que desea eliminar este movimiento? Esta acción no se puede deshacer.',
      onConfirm: async () => {
        deleteMovimiento(id);
        setConfirmModal({ ...confirmModal, isOpen: false });
      },
      type: 'danger',
    });
  };

  const getTipoConfig = (tipo: string) => {
    switch (tipo) {
      case 'compra':
        return {
          icon: Truck,
          gradient: 'from-green-500 to-emerald-600',
          bgColor: 'bg-green-50',
          borderColor: 'border-green-200',
          textColor: 'text-green-700',
          impacto: 'Entrada',
          impactoIcon: TrendingUp,
          impactoColor: 'text-green-600',
        };
      case 'venta':
        return {
          icon: TrendingDown,
          gradient: 'from-red-500 to-rose-600',
          bgColor: 'bg-red-50',
          borderColor: 'border-red-200',
          textColor: 'text-red-700',
          impacto: 'Salida',
          impactoIcon: TrendingDown,
          impactoColor: 'text-red-600',
        };
      case 'RECEPCION':
        return {
          icon: Truck,
          gradient: 'from-green-500 to-emerald-600',
          bgColor: 'bg-green-50',
          borderColor: 'border-green-200',
          textColor: 'text-green-700',
          impacto: 'Entrada',
          impactoIcon: TrendingUp,
          impactoColor: 'text-green-600',
        };
      case 'MERMA':
        return {
          icon: AlertCircle,
          gradient: 'from-red-500 to-rose-600',
          bgColor: 'bg-red-50',
          borderColor: 'border-red-200',
          textColor: 'text-red-700',
          impacto: 'Salida',
          impactoIcon: TrendingDown,
          impactoColor: 'text-red-600',
        };
      case 'DONACION':
        return {
          icon: Gift,
          gradient: 'from-brand-500 to-brand-600',
          bgColor: 'bg-brand-50',
          borderColor: 'border-brand-200',
          textColor: 'text-brand-700',
          impacto: 'Salida',
          impactoIcon: TrendingDown,
          impactoColor: 'text-red-600',
        };
      case 'DEVOLUCION':
        return {
          icon: RotateCcw,
          gradient: 'from-orange-500 to-amber-600',
          bgColor: 'bg-orange-50',
          borderColor: 'border-orange-200',
          textColor: 'text-orange-700',
          impacto: 'Salida',
          impactoIcon: TrendingDown,
          impactoColor: 'text-red-600',
        };
      case 'AJUSTE_AGREGAR':
        return {
          icon: Package,
          gradient: 'from-brand-500 to-brand-600',
          bgColor: 'bg-brand-50',
          borderColor: 'border-brand-200',
          textColor: 'text-brand-700',
          impacto: 'Entrada',
          impactoIcon: TrendingUp,
          impactoColor: 'text-green-600',
        };
      case 'AJUSTE_QUITAR':
        return {
          icon: Package,
          gradient: 'from-amber-500 to-orange-600',
          bgColor: 'bg-amber-50',
          borderColor: 'border-amber-200',
          textColor: 'text-amber-700',
          impacto: 'Salida',
          impactoIcon: TrendingDown,
          impactoColor: 'text-red-600',
        };
      default:
        return {
          icon: Package,
          gradient: 'from-gray-500 to-gray-600',
          bgColor: 'bg-gray-50',
          borderColor: 'border-gray-200',
          textColor: 'text-gray-700',
          impacto: '',
          impactoIcon: Package,
          impactoColor: 'text-gray-600',
        };
    }
  };

  if (isLoadingTipos) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-brand-600"></div>
      </div>
    );
  }

  const formConfig = getTipoConfig(selectedTipoForm?.tipo || 'RECEPCION');
  const FormIcon = formConfig.icon;

  const content = (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-gradient-to-br from-brand-500 to-brand-600 rounded shadow-lg animate-bounce-subtle">
            <ArrowRightLeft className="h-5 w-5 text-white" />
          </div>
          <div className="flex items-baseline">
            <h1 className="text-xl font-bold text-gray-900">Movimientos</h1>
            <p className="text-sm text-gray-500 ml-3 hidden sm:block">
              Gestión de movimientos de inventario ({movimientos.length} registros)
            </p>
          </div>
        </div>
      </div>

      <div className="flex flex-wrap gap-2 items-center">
        <div className="flex-1 relative max-w-md">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 h-4 w-4" />
          <Input
            type="text"
            placeholder="Buscar..."
            value={searchTerm}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-10"
          />
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            onClick={() => handleTipoSelect('RECEPCION')}
            className="gap-1 text-green-600 bg-transparent hover:bg-green-100"
          >
            <Truck className="h-4 w-4" />
            Recepción
          </Button>
          <Button
            onClick={() => handleTipoSelect('MERMA')}
            className="gap-1 text-red-600 bg-transparent hover:bg-red-100"
          >
            <AlertCircle className="h-4 w-4" />
            Merma
          </Button>
          <Button
            onClick={() => handleTipoSelect('DONACION')}
            className="gap-1 text-brand-600 bg-transparent hover:bg-brand-100"
          >
            <Gift className="h-4 w-4" />
            Donación
          </Button>
          <Button
            onClick={() => handleTipoSelect('DEVOLUCION')}
            className="gap-1 text-orange-600 bg-transparent hover:bg-orange-100"
          >
            <RotateCcw className="h-4 w-4" />
            Devolución
          </Button>
          <Button
            onClick={() => handleTipoSelect('AJUSTE')}
            className="gap-1 text-brand-600 bg-transparent hover:bg-brand-100"
          >
            <ArrowRightLeft className="h-4 w-4" />
            Ajuste
          </Button>
        </div>
      </div>

      {isError ? (
        <div className="flex items-center justify-center h-64">
          <div className="text-red-500 text-center">
            <p className="font-bold text-lg mb-2">Error al cargar movimientos</p>
            <Button onClick={refresh} className="mt-4 gap-2" variant="secondary">
              <RefreshCw className="h-4 w-4" />
              Reintentar
            </Button>
          </div>
        </div>
      ) : (
        <>
          {/* Listado móvil: tarjetas en lugar de tabla ancha */}
          <div className="space-y-3 md:hidden">
            {isLoading ? (
              <div className="rounded-xl border border-gray-200 bg-white px-4 py-12 text-center text-gray-500">
                Cargando movimientos...
              </div>
            ) : movimientos.length === 0 ? (
              <div className="rounded-xl border border-gray-200 bg-white px-4 py-12 text-center text-gray-500">
                {searchTerm
                  ? 'No se encontraron movimientos que coincidan con la búsqueda'
                  : 'No se encontraron movimientos'}
              </div>
            ) : (
              movimientos.map((mov) => {
                const config = getTipoConfig(mov.tipo_movimiento?.tipo || 'RECEPCION');
                const ImpactoIcon = config.impactoIcon;
                return (
                  <MobileRecordCard
                    key={mov.id_movimiento}
                    title={mov.producto?.nombre || 'Producto no disponible'}
                    subtitle={formatFecha(mov.fecha)}
                    icon={<Package className="h-4 w-4" />}
                    badges={
                      <>
                        <span
                          className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ${config.bgColor} ${config.impactoColor}`}
                        >
                          <ImpactoIcon className="h-3 w-3" />
                          {config.impacto}
                        </span>
                        <span className={`text-xs font-semibold ${config.textColor}`}>
                          {mov.tipo_movimiento?.tipo?.toUpperCase() || 'MOVIMIENTO'}
                        </span>
                        <span
                          className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${
                            mov.estado === 'CONFIRMADO'
                              ? 'bg-green-100 text-green-800'
                              : mov.estado === 'PENDIENTE'
                                ? 'bg-yellow-100 text-yellow-800'
                                : 'bg-gray-100 text-gray-800'
                          }`}
                        >
                          {mov.estado}
                        </span>
                      </>
                    }
                    fields={[
                      { label: 'Cantidad', value: formatCifra(mov.cantidad) },
                      {
                        label: 'Dependencia',
                        value: mov.dependencia?.nombre || 'Sin dependencia',
                      },
                    ]}
                    onOpen={() => handleVerDetalle(mov)}
                    openLabel={`Ver detalle del movimiento ${mov.id_movimiento}`}
                    actions={
                      <IconButton
                        label="Eliminar movimiento"
                        icon={<Trash2 className="h-4 w-4" />}
                        variant="danger"
                        disabled={isDeleting}
                        onClick={() => handleEliminarMovimiento(mov.id_movimiento)}
                      />
                    }
                  />
                );
              })
            )}
          </div>

          <Card className="hidden overflow-hidden shadow-sm border-gray-200 md:block">
          <div className="overflow-x-auto">
            <Table>
              <TableHeader className="bg-gradient-to-r from-brand-50 to-brand-50">
                <TableRow>
                  <TableHead>
                    <div className="flex items-center gap-2">
                      <ArrowRightLeft className="h-4 w-4 text-brand-600" />
                      Tipo
                    </div>
                  </TableHead>
                  <TableHead>
                    <div className="flex items-center gap-2">
                      <Package className="h-4 w-4 text-brand-600" />
                      Producto
                    </div>
                  </TableHead>
                  <TableHead>
                    <div className="flex items-center gap-2">
                      <Hash className="h-4 w-4 text-brand-600" />
                      Cantidad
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
                      <Building className="h-4 w-4 text-brand-600" />
                      Dependencia
                    </div>
                  </TableHead>
                  <TableHead>Estado</TableHead>
                  <TableHead className="text-right">Acciones</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {isLoading ? (
                  <TableRow>
                    <TableCell colSpan={7} className="text-center py-12 text-gray-500">
                      Cargando movimientos...
                    </TableCell>
                  </TableRow>
                ) : movimientos.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={7} className="text-center py-12 text-gray-500">
                      {searchTerm ? 'No se encontraron movimientos que coincidan con la búsqueda' : 'No se encontraron movimientos'}
                    </TableCell>
                  </TableRow>
                ) : (
                  movimientos.map((mov) => {
                    const config = getTipoConfig(mov.tipo_movimiento?.tipo || 'RECEPCION');
                    const ImpactoIcon = config.impactoIcon;
                    return (
                      <TableRow
                        key={mov.id_movimiento}
                        className="hover:bg-gray-50/50 transition-colors cursor-pointer"
                        onClick={() => handleVerDetalle(mov)}
                      >
                        <TableCell>
                          <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium ${config.bgColor} ${config.impactoColor}`}>
                            <ImpactoIcon className="h-3 w-3" />
                            {config.impacto}
                          </span>
                          <span className={`ml-2 font-semibold text-sm ${config.textColor}`}>
                            {mov.tipo_movimiento?.tipo?.toUpperCase() || 'MOVIMIENTO'}
                          </span>
                        </TableCell>
                        <TableCell>
                          <div className="flex items-center gap-2">
                            <Package className="h-4 w-4 text-gray-400" />
                            <span className="font-medium text-gray-900">{mov.producto?.nombre || 'Producto no disponible'}</span>
                          </div>
                        </TableCell>
                        <TableCell>
                          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 bg-gray-50 text-gray-700 rounded text-sm font-mono font-medium">
                            <Hash className="h-3 w-3" />
                            {formatCifra(mov.cantidad)}
                          </span>
                        </TableCell>
                        <TableCell className="text-gray-500">
                          {formatFecha(mov.fecha)}
                        </TableCell>
                        <TableCell className="text-gray-500">
                          {mov.dependencia?.nombre || 'Sin dependencia'}
                        </TableCell>
                        <TableCell>
                          <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                            mov.estado === 'CONFIRMADO'
                              ? 'bg-green-100 text-green-800'
                              : mov.estado === 'PENDIENTE'
                              ? 'bg-yellow-100 text-yellow-800'
                              : 'bg-gray-100 text-gray-800'
                          }`}>
                            {mov.estado}
                          </span>
                        </TableCell>
                        <TableCell className="text-right" onClick={(e) => e.stopPropagation()}>
                          <div className="flex justify-end gap-2">
                            <IconButton
                              label="Eliminar movimiento"
                              icon={<Trash2 className="h-4 w-4" />}
                              variant="danger"
                              onClick={() => handleEliminarMovimiento(mov.id_movimiento)}
                              disabled={isDeleting}
                            />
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
          <div ref={loadMoreRef} className="h-4" />
        </>
      )}
    </div>
  );

  const ModalConfirmacion = () => {
    if (!confirmModal.isOpen) return null;
    return (
      <ModalOverlay
        isOpen
        onClose={() => setConfirmModal({ ...confirmModal, isOpen: false })}
        ariaLabel={confirmModal.title}
      >
        <div className="bg-white shadow-2xl w-full sm:max-w-md max-h-[100dvh] sm:max-h-[90dvh] overflow-auto sm:rounded-2xl animate-scale-in">
          <div className="p-4 md:p-6">
            <h3 className="text-2xl font-bold text-gray-900 text-center mb-4">
              {confirmModal.title}
            </h3>
            <p className="text-gray-600 text-center mb-6">
              {confirmModal.message}
            </p>
            <div className="flex gap-3">
              <button
                onClick={() => setConfirmModal({ ...confirmModal, isOpen: false })}
                className="flex-1 px-4 py-3 text-gray-700 bg-gray-100 rounded-xl hover:bg-gray-200 transition-colors font-medium"
              >
                Cancelar
              </button>
              <button
                onClick={confirmModal.onConfirm}
                disabled={isDeleting}
                className="flex-1 px-4 py-3 bg-gradient-to-r from-red-500 to-red-600 text-white rounded-xl hover:from-red-600 hover:to-red-700 transition-all font-medium disabled:opacity-50"
              >
                {isDeleting ? 'Eliminando...' : 'Eliminar'}
              </button>
            </div>
          </div>
        </div>
      </ModalOverlay>
    );
  };

  const ModalDetalle = () => {
    if (!detailModal.isOpen || !detailModal.movimiento) return null;
    return (
      <ModalOverlay
        isOpen
        onClose={() => setDetailModal({ isOpen: false, movimiento: null })}
        ariaLabel="Detalle del movimiento"
      >
        <div className="bg-white shadow-2xl w-full sm:max-w-2xl max-h-[100dvh] sm:max-h-[90dvh] overflow-auto sm:rounded-2xl animate-scale-in">
          {(() => {
            const config = getTipoConfig(detailModal.movimiento?.tipo_movimiento?.tipo || 'RECEPCION');
            const Icon = config.icon;
            const ImpactoIcon = config.impactoIcon;
            return (
              <>
                <div className="p-4 md:p-6 border-b border-gray-200 bg-gradient-to-r from-brand-50 to-brand-50">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-4">
                      <div className={`p-3 rounded-xl bg-gradient-to-br ${config.gradient} text-white shadow-lg`}>
                        <Icon className="h-7 w-7" />
                      </div>
                      <div>
                        <h3 className="text-2xl font-bold text-gray-900">
                          {detailModal.movimiento?.tipo_movimiento?.tipo?.toUpperCase()}
                        </h3>
                        <p className="text-sm text-gray-500">
                          Movimiento #{detailModal.movimiento?.id_movimiento}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className={`flex items-center gap-1 text-sm font-bold px-3 py-1.5 rounded-full ${config.bgColor} ${config.impactoColor}`}>
                        <ImpactoIcon className="h-4 w-4" />
                        {config.impacto}
                      </span>
                      <button
                        onClick={() => setDetailModal({ isOpen: false, movimiento: null })}
                        className="p-2 hover:bg-gray-200 rounded-full transition-colors"
                        aria-label="Cerrar"
                        title="Cerrar"
                      >
                        <X className="h-6 w-6 text-gray-500" />
                      </button>
                    </div>
                  </div>
                </div>

                <div className="p-4 md:p-6 space-y-6">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div className="bg-gradient-to-br from-brand-50 to-brand-50 p-4 rounded-xl border border-brand-100">
                      <p className="flex items-center gap-2 text-xs text-brand-600 uppercase tracking-wider mb-1">
                        <Package className="h-3 w-3" />
                        Producto
                      </p>
                      <p className="font-bold text-gray-900">{detailModal.movimiento?.producto?.nombre || 'N/A'}</p>
                    </div>
                    <div className="bg-gradient-to-br from-orange-50 to-amber-50 p-4 rounded-xl border border-orange-100">
                      <p className="flex items-center gap-2 text-xs text-orange-600 uppercase tracking-wider mb-1">
                        <Hash className="h-3 w-3" />
                        Cantidad
                      </p>
                      <p className="font-bold text-gray-900 text-lg">{formatCifra(detailModal.movimiento?.cantidad)}</p>
                    </div>
                    <div className="bg-gradient-to-br from-brand-50 to-pink-50 p-4 rounded-xl border border-brand-100">
                      <p className="flex items-center gap-2 text-xs text-brand-600 uppercase tracking-wider mb-1">
                        <Calendar className="h-3 w-3" />
                        Fecha
                      </p>
                      <p className="font-bold text-gray-900">
                        {formatFechaHora(detailModal.movimiento?.fecha)}
                      </p>
                    </div>
                    <div className="bg-gradient-to-br from-red-50 to-rose-50 p-4 rounded-xl border border-red-100">
                      <p className="flex items-center gap-2 text-xs text-red-600 uppercase tracking-wider mb-1">
                        <MapPin className="h-3 w-3" />
                        Dependencia
                      </p>
                      <p className="font-bold text-gray-900">{detailModal.movimiento?.dependencia?.nombre || 'N/A'}</p>
                    </div>
                    <div className="bg-gradient-to-br from-gray-50 to-gray-50 p-4 rounded-xl border border-gray-100 sm:col-span-2">
                      <p className="flex items-center gap-2 text-xs text-gray-600 uppercase tracking-wider mb-1">
                        <CheckCircle className="h-3 w-3" />
                        Estado
                      </p>
                      <p className="font-bold text-gray-900">
                        <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                          detailModal.movimiento?.estado === 'CONFIRMADO' 
                            ? 'bg-green-100 text-green-800'
                            : detailModal.movimiento?.estado === 'PENDIENTE'
                            ? 'bg-yellow-100 text-yellow-800'
                            : 'bg-gray-100 text-gray-800'
                        }`}>
                          {detailModal.movimiento?.estado}
                        </span>
                      </p>
                    </div>
                  </div>

                  {detailModal.movimiento?.tipo_movimiento?.tipo === 'RECEPCION' && (
                    <div className="border-t border-gray-200 pt-6">
                      <h4 className="font-bold text-gray-900 mb-4 flex items-center gap-2">
                        <div className={`p-2 rounded-lg bg-gradient-to-br ${config.gradient} text-white`}>
                          <Truck className="h-4 w-4" />
                        </div>
                        Información del Proveedor
                      </h4>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <div className="bg-gray-50 p-4 rounded-xl">
                          <p className="flex items-center gap-2 text-xs text-gray-500 uppercase tracking-wider mb-1">
                            <Building className="h-3 w-3" />
                            Proveedor
                          </p>
                          <p className="font-bold text-gray-900">{nombreMostrado(detailModal.movimiento?.cliente) || 'N/A'}</p>
                        </div>
                        <div className="bg-gray-50 p-4 rounded-xl">
                          <p className="flex items-center gap-2 text-xs text-gray-500 uppercase tracking-wider mb-1">
                            <FileText className="h-3 w-3" />
                            Convenio
                          </p>
                          <p className="font-bold text-gray-900">{detailModal.movimiento?.convenio?.nombre_convenio || 'N/A'}</p>
                        </div>
                        <div className="bg-gray-50 p-4 rounded-xl">
                          <p className="flex items-center gap-2 text-xs text-gray-500 uppercase tracking-wider mb-1">
                            <ClipboardList className="h-3 w-3" />
                            Anexo
                          </p>
                          <p className="font-bold text-gray-900">
                            {detailModal.movimiento?.anexo
                              ? `${detailModal.movimiento.anexo.nombre_anexo} - ${detailModal.movimiento.anexo.numero_anexo}`
                              : 'N/A'}
                          </p>
                        </div>
                        <div className="bg-gray-50 p-4 rounded-xl">
                          <p className="flex items-center gap-2 text-xs text-gray-500 uppercase tracking-wider mb-1">
                            <Hash className="h-3 w-3" />
                            Código
                          </p>
                          <p className="font-bold text-gray-900 font-mono">{detailModal.movimiento?.codigo || 'N/A'}</p>
                        </div>
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-4">
                        <div className="bg-gradient-to-br from-brand-50 to-brand-50 p-4 rounded-xl border border-brand-200">
                          <p className="flex items-center gap-2 text-xs text-brand-600 uppercase tracking-wider mb-1">
                            <TrendingDown className="h-3 w-3" />
                            Precio de Compra
                          </p>
                          <p className="font-bold text-brand-900 text-xl">
                            {detailModal.movimiento?.precio_compra
                              ? `$${Number(detailModal.movimiento.precio_compra).toFixed(2)}`
                              : 'N/A'}
                          </p>
                        </div>
                        <div className="bg-gradient-to-br from-green-50 to-emerald-50 p-4 rounded-xl border border-green-200">
                          <p className="flex items-center gap-2 text-xs text-green-600 uppercase tracking-wider mb-1">
                            <TrendingUp className="h-3 w-3" />
                            Precio de Venta
                          </p>
                          <p className="font-bold text-green-900 text-xl">
                            {detailModal.movimiento?.precio_venta
                              ? `$${Number(detailModal.movimiento.precio_venta).toFixed(2)}`
                              : 'N/A'}
                          </p>
                        </div>
                      </div>
                    </div>
                  )}

                  {detailModal.movimiento?.tipo_movimiento?.tipo === 'compra' && (
                    <div className="border-t border-gray-200 pt-6">
                      <h4 className="font-bold text-gray-900 mb-4 flex items-center gap-2">
                        <div className={`p-2 rounded-lg bg-gradient-to-br ${config.gradient} text-white`}>
                          <Truck className="h-4 w-4" />
                        </div>
                        Información de Compra (Anexo)
                      </h4>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <div className="bg-gray-50 p-4 rounded-xl">
                          <p className="flex items-center gap-2 text-xs text-gray-500 uppercase tracking-wider mb-1">
                            <Building className="h-3 w-3" />
                            Proveedor
                          </p>
                          <p className="font-bold text-gray-900">{nombreMostrado(detailModal.movimiento?.cliente) || 'N/A'}</p>
                        </div>
                        <div className="bg-gray-50 p-4 rounded-xl">
                          <p className="flex items-center gap-2 text-xs text-gray-500 uppercase tracking-wider mb-1">
                            <FileText className="h-3 w-3" />
                            Cliente
                          </p>
                          <p className="font-bold text-gray-900">{nombreMostrado(detailModal.movimiento?.cliente) || 'N/A'}</p>
                        </div>
                        <div className="bg-gray-50 p-4 rounded-xl">
                          <p className="flex items-center gap-2 text-xs text-gray-500 uppercase tracking-wider mb-1">
                            <Hash className="h-3 w-3" />
                            Código
                          </p>
                          <p className="font-bold text-gray-900 font-mono">{detailModal.movimiento?.codigo || 'N/A'}</p>
                        </div>
                      </div>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-4">
                        <div className="bg-gradient-to-br from-brand-50 to-brand-50 p-4 rounded-xl border border-brand-200">
                          <p className="flex items-center gap-2 text-xs text-brand-600 uppercase tracking-wider mb-1">
                            <TrendingDown className="h-3 w-3" />
                            Precio de Compra
                          </p>
                          <p className="font-bold text-brand-900 text-xl">
                            {detailModal.movimiento?.precio_compra
                              ? `$${Number(detailModal.movimiento.precio_compra).toFixed(2)}`
                              : 'N/A'}
                          </p>
                        </div>
                        <div className="bg-gradient-to-br from-green-50 to-emerald-50 p-4 rounded-xl border border-green-200">
                          <p className="flex items-center gap-2 text-xs text-green-600 uppercase tracking-wider mb-1">
                            <TrendingUp className="h-3 w-3" />
                            Precio de Venta
                          </p>
                          <p className="font-bold text-green-900 text-xl">
                            {detailModal.movimiento?.precio_venta
                              ? `$${Number(detailModal.movimiento.precio_venta).toFixed(2)}`
                              : 'N/A'}
                          </p>
                        </div>
                      </div>
                    </div>
                  )}

                  {detailModal.movimiento?.tipo_movimiento?.tipo === 'venta' && (
                    <div className="border-t border-gray-200 pt-6">
                      <h4 className="font-bold text-gray-900 mb-4 flex items-center gap-2">
                        <div className={`p-2 rounded-lg bg-gradient-to-br ${config.gradient} text-white`}>
                          <TrendingDown className="h-4 w-4" />
                        </div>
                        Información de Venta
                      </h4>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        {detailModal.movimiento?.id_factura && (
                          <div className="bg-gray-50 p-4 rounded-xl">
                            <p className="flex items-center gap-2 text-xs text-gray-500 uppercase tracking-wider mb-1">
                              <FileText className="h-3 w-3" />
                              Factura
                            </p>
                            <p className="font-bold text-gray-900">#{detailModal.movimiento.id_factura}</p>
                          </div>
                        )}
                        {detailModal.movimiento?.id_venta_efectivo && (
                          <div className="bg-gray-50 p-4 rounded-xl">
                            <p className="flex items-center gap-2 text-xs text-gray-500 uppercase tracking-wider mb-1">
                              <TrendingDown className="h-3 w-3" />
                              Venta Efectivo
                            </p>
                            <p className="font-bold text-gray-900">#{detailModal.movimiento.id_venta_efectivo}</p>
                          </div>
                        )}
                        <div className="bg-gray-50 p-4 rounded-xl">
                          <p className="flex items-center gap-2 text-xs text-gray-500 uppercase tracking-wider mb-1">
                            <Hash className="h-3 w-3" />
                            Código
                          </p>
                          <p className="font-bold text-gray-900 font-mono">{detailModal.movimiento?.codigo || 'N/A'}</p>
                        </div>
                      </div>
                    </div>
                  )}

                  {detailModal.movimiento?.observacion && (
                    <div className="border-t border-gray-200 pt-6">
                      <h4 className="font-bold text-gray-900 mb-3 flex items-center gap-2">
                        <ClipboardList className="h-4 w-4 text-gray-500" />
                        Observación
                      </h4>
                      <p className="text-gray-700 bg-gray-50 p-4 rounded-xl border border-gray-200">
                        {detailModal.movimiento.observacion}
                      </p>
                    </div>
                  )}
                </div>

                <div className="p-4 md:p-6 border-t border-gray-200 bg-gray-50 flex justify-end">
                  <button
                    onClick={() => setDetailModal({ isOpen: false, movimiento: null })}
                    className="px-6 py-3 text-gray-700 bg-white border border-gray-300 rounded-xl hover:bg-gray-50 transition-colors font-medium"
                  >
                    Cerrar
                  </button>
                </div>
              </>
            );
          })()}
        </div>
      </ModalOverlay>
    );
  };

  return (
    <>
      {content}

      <FormModal
        isOpen={view === 'form' && !!selectedTipoForm}
        onClose={handleFormCancel}
        title={selectedTipoForm?.tipo?.toUpperCase() || 'MOVIMIENTO'}
        subtitle="Complete los datos del movimiento"
        icon={<FormIcon className="h-6 w-6" />}
        size="xl"
        footer={
          <>
            <Button
              type="button"
              variant="outline"
              onClick={handleFormCancel}
              disabled={isSaving}
            >
              Cancelar
            </Button>
            <Button
              type="submit"
              form={MOVIMIENTO_FORM_ID}
              disabled={isSaving}
              isLoading={isSaving}
              className="gap-2 bg-gradient-to-r from-brand-500 to-brand-600 hover:from-brand-600 hover:to-brand-700 text-white shadow-lg hover:shadow-xl transition-all duration-300"
            >
              Guardar
            </Button>
          </>
        }
      >
        {selectedTipoForm && (
          <MovimientoRecepcionForm
            key={selectedTipoForm.id_tipo_movimiento}
            tipoMovimiento={selectedTipoForm.tipo as 'RECEPCION' | 'MERMA' | 'DONACION' | 'DEVOLUCION'}
            formId={MOVIMIENTO_FORM_ID}
            onSubmit={handleFormSubmit}
            onPreciosChange={setPreciosExtraForm}
            onPendingChange={setIsSaving}
            casosUso={casosUso}
          />
        )}
      </FormModal>

      <FormModal
        isOpen={view === 'form' && selectedTipoForm?.tipo === 'AJUSTE'}
        onClose={handleFormCancel}
        title="AJUSTE"
        subtitle="Transferencia de productos entre dependencias"
        icon={<ArrowRightLeft className="h-6 w-6" />}
        size="xl"
        footer={
          <>
            <Button
              type="button"
              variant="outline"
              onClick={handleFormCancel}
              disabled={isSaving}
            >
              Cancelar
            </Button>
            <Button
              type="submit"
              form={AJUSTE_FORM_ID}
              disabled={isSaving}
              isLoading={isSaving}
              className="gap-2 bg-gradient-to-r from-brand-500 to-brand-600 hover:from-brand-600 hover:to-brand-700 text-white shadow-lg hover:shadow-xl transition-all duration-300"
            >
              Guardar
            </Button>
          </>
        }
      >
        <MovimientoAjusteForm
          formId={AJUSTE_FORM_ID}
          onExit={handleFormSubmit}
          onPendingChange={setIsSaving}
          casosUso={casosUso}
        />
      </FormModal>

      <ModalConfirmacion />
      <ModalDetalle />
    </>
  );
}
