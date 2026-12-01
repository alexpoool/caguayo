import { formatCifra } from '@/utils/decimal';
import { useState, useEffect, useMemo, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Button, Input, Label, Card, Table, TableHeader, TableBody, TableRow, TableHead, TableCell, FormModal, ConfirmModal, SearchSelect, IconButton, MobileRecordCard, ModalOverlay } from '@/shared/ui/components';
import type { SearchSelectOption } from '@/shared/ui/components';
import type { CasosUsoCompra } from '../application/casos-uso';
import type {
  Moneda,
  Producto,
  ProductosEnLiquidacion,
  ProductosEnLiquidacionCreate,
} from '../domain/compra';
import { useInfiniteList } from '@/shared/ui/hooks/useInfiniteList';
import { useDebounce } from '@/shared/ui/hooks/useDebounce';
import { Trash2, Edit, X, Search, Package, DollarSign, Boxes, Loader2 } from 'lucide-react';
import toast from 'react-hot-toast';
import { formatFecha } from '@/utils/fecha';

type View = 'list' | 'form';
type TabType = 'todas' | 'pendientes' | 'liquidadas';

const PEL_FORM_ID = 'producto-en-liquidacion-form';

export function ProductosEnLiquidacionPage({ casosUso }: { casosUso: CasosUsoCompra }) {
  const [searchParams] = useSearchParams();
  const initialProveedorId = searchParams.get('proveedor');
  const [filtroCliente] = useState<number | null>(initialProveedorId ? Number(initialProveedorId) : null);

  const [view, setView] = useState<View>('list');
  const [allProductos, setAllProductos] = useState<Producto[]>([]);
  const [productoSearch, setProductoSearch] = useState('');
  const debouncedProductoSearch = useDebounce(productoSearch, 300);
  const [loadingProductos, setLoadingProductos] = useState(false);
  const [monedas, setMonedas] = useState<Moneda[]>([]);
  const [detailModal, setDetailModal] = useState<{ isOpen: boolean; item: ProductosEnLiquidacion | null }>({ isOpen: false, item: null });

  const [activeTab, setActiveTab] = useState<TabType>('pendientes');

  const [editingId, setEditingId] = useState<number | null>(null);
  const [formData, setFormData] = useState<Partial<ProductosEnLiquidacionCreate>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isSaving, setIsSaving] = useState(false);
  const [eliminarModal, setEliminarModal] = useState<{ isOpen: boolean; id: number | null }>({ isOpen: false, id: null });

  // ── Infinite list ──────────────────────────────────────────────────────────

  const queryKeyParams = useMemo(() => [activeTab, filtroCliente], [activeTab, filtroCliente]);

  const {
    items: productos,
    isLoading,
    isFetchingMore,
    hasMore,
    loadMore,
    refresh,
    reset,
    total: totalProductosPL,
    searchTerm,
    setSearch: setSearchTerm,
  } = useInfiniteList<ProductosEnLiquidacion>({
    queryKeyBase: 'productos-liquidacion',
    extraQueryKeyParams: queryKeyParams,
    queryFn: (skip, limit, search, onTotal) => {
      if (activeTab === 'pendientes')
        return casosUso.listarProductosEnLiquidacionPendientes(skip, limit, filtroCliente ?? undefined, onTotal, search);
      if (activeTab === 'liquidadas')
        return casosUso.listarProductosEnLiquidacionLiquidadas(skip, limit, filtroCliente ?? undefined, onTotal, search);
      return casosUso.listarProductosEnLiquidacion(skip, limit, filtroCliente ?? undefined, onTotal, search);
    },
    limit: 100,
  });

  useEffect(() => { reset(); /* eslint-disable-line react-hooks/exhaustive-deps */ }, [activeTab, filtroCliente]);

  // IntersectionObserver para scroll infinito
  const loadMoreRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!hasMore || isFetchingMore) return;
    const el = loadMoreRef.current;
    if (!el) return;
    const observer = new IntersectionObserver(
      ([entry]) => { if (entry.isIntersecting) loadMore(); },
      { threshold: 0.1 },
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, [loadMore, hasMore, isFetchingMore]);

  // ── Referencia de datos (productos para select, monedas) ─────────────────

  useEffect(() => {
    casosUso.listarMonedas(0, 100).then(setMonedas).catch((error) => {
      console.error('Error en operación:', error instanceof Error ? error.message : 'Error desconocido');
    });
  }, [casosUso]);

  useEffect(() => {
    let activo = true;
    setLoadingProductos(true);
    casosUso
      .listarProductos(0, 50, debouncedProductoSearch)
      .then((prods) => {
        if (activo) setAllProductos(prods);
      })
      .catch(() => {
        if (activo) setAllProductos([]);
      })
      .finally(() => {
        if (activo) setLoadingProductos(false);
      });
    return () => {
      activo = false;
    };
  }, [debouncedProductoSearch, casosUso]);

  // El producto ya elegido debe seguir visible aunque no esté en la búsqueda.
  useEffect(() => {
    const idProducto = Number(formData.id_producto);
    if (!idProducto) return;
    if (allProductos.some((p) => p.id_producto === idProducto)) return;

    let activo = true;
    casosUso
      .obtenerProducto(idProducto)
      .then((producto) => {
        if (!activo) return;
        setAllProductos((prev) =>
          prev.some((p) => p.id_producto === producto.id_producto)
            ? prev
            : [producto, ...prev],
        );
      })
      .catch(() => undefined);

    return () => {
      activo = false;
    };
  }, [formData.id_producto, allProductos, casosUso]);

  const opcionesProductos: SearchSelectOption[] = useMemo(
    () =>
      allProductos.map((p) => ({
        value: p.id_producto,
        label: p.nombre,
        description: p.codigo ? `[${p.codigo}]` : undefined,
      })),
    [allProductos],
  );

  const handleSave = async () => {
    const newErrors: Record<string, string> = {};
    if (!formData.id_producto) newErrors.id_producto = 'Seleccione un producto';
    if (!formData.cantidad || formData.cantidad <= 0) newErrors.cantidad = 'La cantidad debe ser mayor que 0';
    if (formData.precio === undefined || formData.precio === null || formData.precio < 0) newErrors.precio = 'El precio no puede ser negativo';
    if (!formData.id_moneda) newErrors.id_moneda = 'Seleccione una moneda';
    if (!formData.tipo_compra) newErrors.tipo_compra = 'Seleccione un tipo de compra';
    setErrors(newErrors);
    if (Object.keys(newErrors).length > 0) {
      toast.error(Object.values(newErrors).join('\n• '));
      return;
    }
    setIsSaving(true);
    try {
      if (editingId) {
        await casosUso.actualizarProductoEnLiquidacion(editingId, formData);
      } else {
        await casosUso.crearProductoEnLiquidacion(formData as ProductosEnLiquidacionCreate);
      }
      toast.success(editingId ? 'Actualizado' : 'Creado');
      setView('list');
      resetForm();
      refresh();
    } catch (error: any) { toast.error(error.message || 'Error'); } finally {
      setIsSaving(false);
    }
  };

  const handleDelete = async (id: number, liquidada: boolean) => {
    if (liquidada) {
      toast.error('No se puede eliminar un producto ya liquidado');
      return;
    }
    setEliminarModal({ isOpen: true, id });
  };

  const confirmarDelete = async () => {
    if (!eliminarModal.id) return;
    try {
      await casosUso.eliminarProductoEnLiquidacion(eliminarModal.id);
      toast.success('Eliminado');
      refresh();
    } catch (error: any) { toast.error(error.message || 'Error'); }
    finally {
      setEliminarModal({ isOpen: false, id: null });
    }
  };

  const resetForm = () => { setFormData({}); setEditingId(null); };

  const openForm = (item?: ProductosEnLiquidacion) => {
    if (item) {
      setEditingId(item.id_producto_en_liquidacion);
      setFormData({ 
        id_producto: item.id_producto,
        cantidad: item.cantidad,
        precio: item.precio,
        id_moneda: item.id_moneda,
        tipo_compra: item.tipo_compra,
      });
    } else { resetForm(); }
    setView('form');
  };

  const filteredProductos = productos;

  const getTipoLabel = (tipo: string) => {
    switch (tipo) {
      case 'FACTURA': return 'Factura';
      case 'VENTA_EFECTIVO': return 'Venta Efectivo';
      case 'ANEXO': return 'Anexo';
      default: return tipo;
    }
  };

  const renderList = () => (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-gradient-to-br from-brand-500 to-brand-600 rounded shadow-lg animate-bounce-subtle">
            <Boxes className="h-5 w-5 text-white" />
          </div>
          <div className="flex items-baseline">
            <h1 className="text-xl font-bold text-gray-900">Productos en Liquidación</h1>
            <p className="text-sm text-gray-500 ml-3 hidden sm:block">
              {filteredProductos.length === productos.length
                ? `Gestión de productos (${totalProductosPL ?? productos.length} items)`
                : `Mostrando ${filteredProductos.length} de ${productos.length} productos filtrados (total en BD: ${totalProductosPL ?? productos.length})`
              }
            </p>
          </div>
        </div>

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
            {tab === 'todas' ? 'Todas' : tab === 'pendientes' ? 'Pendientes' : 'Liquidadas'}
          </button>
        ))}
      </div>

      <div className="flex gap-2">
        <div className="flex-1 relative max-w-md">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 h-4 w-4" />
          <Input
            placeholder="Buscar productos..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-10"
          />
        </div>
      </div>

      {/* Listado móvil: tarjetas en lugar de tabla ancha */}
      <div className="space-y-3 md:hidden">
        {isLoading ? (
          <div className="flex justify-center rounded-xl border border-gray-200 bg-white px-4 py-12">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-brand-600" />
          </div>
        ) : filteredProductos.length === 0 ? (
          <div className="rounded-xl border border-gray-200 bg-white px-4 py-12 text-center text-gray-500">
            {searchTerm
              ? 'No se encontraron productos que coincidan con la búsqueda'
              : 'No hay productos'}
          </div>
        ) : (
          filteredProductos.map((item) => (
            <MobileRecordCard
              key={item.id_producto_en_liquidacion}
              title={item.producto?.nombre || `${item.id_producto}`}
              subtitle={`Cantidad: ${formatCifra(item.cantidad)}`}
              icon={<Package className="h-4 w-4" />}
              badges={
                <>
                  <span className="inline-flex items-center rounded-full bg-gray-100 px-2.5 py-0.5 text-xs font-medium text-gray-800">
                    {getTipoLabel(item.tipo_compra)}
                  </span>
                  <span
                    className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${
                      item.liquidada
                        ? 'bg-green-100 text-green-800'
                        : 'bg-amber-100 text-amber-800'
                    }`}
                  >
                    {item.liquidada ? 'Liquidada' : 'Pendiente'}
                  </span>
                </>
              }
              fields={[
                {
                  label: 'Precio compra',
                  value: `$${Number(item.precio).toFixed(2)}`,
                },
                {
                  label: 'Precio venta',
                  value: `$${Number(item.producto?.precio_venta || 0).toFixed(2)}`,
                },
              ]}
              onOpen={() => setDetailModal({ isOpen: true, item })}
              openLabel={`Ver detalle de ${item.producto?.nombre || 'el producto'}`}
              actions={
                <>
                  <IconButton
                    label="Editar"
                    icon={<Edit className="h-4 w-4" />}
                    onClick={() => openForm(item)}
                    className="text-green-600 hover:bg-green-50 hover:text-green-800"
                  />
                  <IconButton
                    label={
                      item.liquidada
                        ? 'No se puede eliminar: ya está liquidada'
                        : 'Eliminar'
                    }
                    icon={<Trash2 className="h-4 w-4" />}
                    variant="danger"
                    onClick={() =>
                      handleDelete(item.id_producto_en_liquidacion, item.liquidada)
                    }
                    disabled={item.liquidada}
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
                    <Package className="h-4 w-4 text-brand-600" />
                    Producto
                  </div>
                </TableHead>
                <TableHead>Cantidad</TableHead>
                <TableHead>
                  <div className="flex items-center gap-2">
                    <DollarSign className="h-4 w-4 text-brand-600" />
                    Precio Compra
                  </div>
                </TableHead>
                <TableHead>
                  <div className="flex items-center gap-2">
                    <DollarSign className="h-4 w-4 text-brand-600" />
                    Precio Venta
                  </div>
                </TableHead>
                <TableHead>Tipo Compra</TableHead>
                <TableHead>Estado</TableHead>
                <TableHead className="text-right">Acciones</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {isLoading ? (
                <TableRow>
                  <TableCell colSpan={7} className="text-center py-8">
                    <div className="flex justify-center">
                      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-brand-600"></div>
                    </div>
                  </TableCell>
                </TableRow>
              ) : filteredProductos.length === 0 ? (
                <TableRow>
                    <TableCell colSpan={7} className="text-center py-12 text-gray-500">
                    {searchTerm ? 'No se encontraron productos que coincidan con la búsqueda' : 'No hay productos'}
                  </TableCell>
                </TableRow>
              ) : (
                filteredProductos.map((item) => (
                  <TableRow key={item.id_producto_en_liquidacion} className="hover:bg-gray-50/50 transition-colors cursor-pointer" onClick={() => setDetailModal({ isOpen: true, item })}>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        <Package className="h-4 w-4 text-brand-500" />
                        <span>{item.producto?.nombre || `${item.id_producto}`}</span>
                      </div>
                    </TableCell>
                    <TableCell className="text-gray-500">
                      {formatCifra(item.cantidad)}
                    </TableCell>
                    <TableCell className="font-medium text-green-700">
                      ${Number(item.precio).toFixed(2)}
                    </TableCell>
                    <TableCell className="font-medium text-brand-700">
                      ${Number(item.producto?.precio_venta || 0).toFixed(2)}
                    </TableCell>
                    <TableCell>
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800">
                        {getTipoLabel(item.tipo_compra)}
                      </span>
                    </TableCell>
                    <TableCell>
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${item.liquidada ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-800'}`}>
                        {item.liquidada ? 'Liquidada' : 'Pendiente'}
                      </span>
                    </TableCell>
                    <TableCell className="text-right" onClick={(e) => e.stopPropagation()}>
                      <div className="flex justify-end gap-2">
                        <IconButton
                          label="Editar"
                          icon={<Edit className="h-4 w-4" />}
                          onClick={() => openForm(item)}
                          className="text-green-600 hover:bg-green-50 hover:text-green-800"
                        />
                        <IconButton
                          label={
                            item.liquidada
                              ? 'No se puede eliminar: ya está liquidada'
                              : 'Eliminar'
                          }
                          icon={<Trash2 className="h-4 w-4" />}
                          variant="danger"
                          onClick={() =>
                            handleDelete(item.id_producto_en_liquidacion, item.liquidada)
                          }
                          disabled={item.liquidada}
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
      {hasMore && (
        <div ref={loadMoreRef} className="flex justify-center py-2">
          {isFetchingMore && (
            <div className="flex items-center gap-2 text-gray-500">
              <Loader2 className="h-5 w-5 animate-spin" />
              <span>Cargando más...</span>
            </div>
          )}
        </div>
      )}
    </div>
  );

  const renderForm = () => (
    <form
      id={PEL_FORM_ID}
      onSubmit={(e) => { e.preventDefault(); handleSave(); }}
      className="p-4 md:p-6 space-y-4"
    >
      <div>
        <Label className="text-sm font-medium">Producto *</Label>
        <SearchSelect
          className="mt-1"
          options={opcionesProductos}
          value={formData.id_producto ?? null}
          onChange={(id) => {
            setFormData({ ...formData, id_producto: id });
            setErrors((prev) => ({ ...prev, id_producto: '' }));
          }}
          onSearch={setProductoSearch}
          loading={loadingProductos}
          placeholder="Buscar y seleccionar producto…"
          emptyMessage="Sin productos"
        />
        {errors.id_producto && <p className="text-red-500 text-sm mt-1">{errors.id_producto}</p>}
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <Label className="text-sm font-medium">Cantidad *</Label>
          <Input
            type="number"
            min="0.01" step="0.01"
            value={formData.cantidad || ''}
            onChange={(e: any) => { setFormData({...formData, cantidad: Number(e.target.value)}); setErrors(prev => ({...prev, cantidad: ''})); }}
          />
          {errors.cantidad && <p className="text-red-500 text-sm mt-1">{errors.cantidad}</p>}
        </div>
        <div>
          <Label className="text-sm font-medium">Precio *</Label>
          <Input
            type="number"
            step="0.01"
            min="0"
            value={formData.precio || ''}
            onChange={(e: any) => { setFormData({...formData, precio: Number(e.target.value)}); setErrors(prev => ({...prev, precio: ''})); }}
          />
          {errors.precio && <p className="text-red-500 text-sm mt-1">{errors.precio}</p>}
        </div>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <Label className="text-sm font-medium">Moneda *</Label>
          <select
            className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white"
            value={formData.id_moneda || ''}
            onChange={(e) => { setFormData({...formData, id_moneda: Number(e.target.value)}); setErrors(prev => ({...prev, id_moneda: ''})); }}
          >
            <option value="">Seleccionar</option>
            {monedas.map(m => <option key={m.id_moneda} value={m.id_moneda}>{m.denominacion}</option>)}
          </select>
          {errors.id_moneda && <p className="text-red-500 text-sm mt-1">{errors.id_moneda}</p>}
        </div>
        <div>
          <Label className="text-sm font-medium">Tipo Compra *</Label>
          <select
            className="w-full mt-1 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 outline-none bg-white"
            value={formData.tipo_compra || ''}
            onChange={(e) => { setFormData({...formData, tipo_compra: e.target.value as any}); setErrors(prev => ({...prev, tipo_compra: ''})); }}
          >
            <option value="">Seleccionar</option>
            <option value="FACTURA">Factura</option>
            <option value="VENTA_EFECTIVO">Venta Efectivo</option>
            <option value="ANEXO">Anexo</option>
          </select>
        </div>
      </div>
    </form>
  );

  return (
    <div>
      {renderList()}

      <FormModal
        isOpen={view === 'form'}
        onClose={() => { setView('list'); resetForm(); }}
        title={`${editingId ? 'Editar' : 'Nuevo'} Producto en Liquidación`}
        icon={<Boxes className="h-6 w-6" />}
        size="lg"
        footer={
          <>
            <Button variant="outline" onClick={() => { setView('list'); resetForm(); }} disabled={isSaving}>
              Cancelar
            </Button>
            <Button
              type="submit"
              form={PEL_FORM_ID}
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

      {detailModal.isOpen && detailModal.item && (
        <ModalOverlay
          isOpen
          onClose={() => setDetailModal({ isOpen: false, item: null })}
          ariaLabel="Detalle del producto en liquidación"
        >
          <div className="bg-white shadow-2xl w-full sm:max-w-lg max-h-[100dvh] sm:max-h-[90dvh] overflow-auto sm:rounded-2xl animate-scale-in">
            <div className="p-4 md:p-6 border-b border-gray-200 bg-gradient-to-r from-brand-50 to-brand-50">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-xl bg-gradient-to-br from-brand-500 to-brand-600 text-white shadow-lg">
                    <Boxes className="h-7 w-7" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold text-gray-900">{detailModal.item.producto?.nombre || 'Producto'}</h3>
                    <p className="text-sm text-gray-500 font-mono">{detailModal.item.codigo || 'Sin código'}</p>
                  </div>
                </div>
                <button onClick={() => setDetailModal({ isOpen: false, item: null })} className="p-2 hover:bg-gray-200 rounded-full transition-colors">
                  <X className="h-6 w-6 text-gray-500" />
                </button>
              </div>
            </div>
            <div className="p-4 md:p-6 space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="bg-gradient-to-br from-green-50 to-emerald-50 p-4 rounded-xl border border-green-100">
                  <p className="text-xs text-green-600 uppercase tracking-wider mb-1">Precio de Compra</p>
                  <p className="font-bold text-green-900 text-xl">${Number(detailModal.item.precio).toFixed(2)}</p>
                </div>
                <div className="bg-gradient-to-br from-brand-50 to-brand-50 p-4 rounded-xl border border-brand-100">
                  <p className="text-xs text-brand-600 uppercase tracking-wider mb-1">Precio de Venta</p>
                  <p className="font-bold text-brand-900 text-xl">${Number(detailModal.item.producto?.precio_venta || 0).toFixed(2)}</p>
                </div>
                <div className="bg-gradient-to-br from-orange-50 to-amber-50 p-4 rounded-xl border border-orange-100">
                  <p className="text-xs text-orange-600 uppercase tracking-wider mb-1">Cantidad</p>
                  <p className="font-bold text-orange-900 text-xl">{formatCifra(detailModal.item.cantidad)}</p>
                </div>
                <div className="bg-gray-50 p-4 rounded-xl">
                  <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Tipo Compra</p>
                  <p className="font-bold text-gray-900">{getTipoLabel(detailModal.item.tipo_compra)}</p>
                </div>
                <div className="bg-gradient-to-br from-brand-50 to-pink-50 p-4 rounded-xl border border-brand-100">
                  <p className="text-xs text-brand-600 uppercase tracking-wider mb-1">Fecha</p>
                  <p className="font-bold text-gray-900">{formatFecha(detailModal.item.fecha)}</p>
                </div>
                <div className="bg-gray-50 p-4 rounded-xl">
                  <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Moneda</p>
                  <p className="font-bold text-gray-900">{detailModal.item.moneda?.denominacion || 'N/A'}</p>
                </div>
              </div>
              <div className="bg-gradient-to-br from-brand-50 to-brand-50 p-4 rounded-xl border border-brand-100">
                <p className="text-xs text-brand-600 uppercase tracking-wider mb-1">Total (Precio Venta × Cantidad)</p>
                <p className="font-bold text-brand-900 text-2xl">${Number((detailModal.item.producto?.precio_venta || 0) * detailModal.item.cantidad).toFixed(2)}</p>
              </div>
              <div className="bg-gray-50 p-4 rounded-xl">
                <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Estado</p>
                <span className={`inline-flex px-2.5 py-0.5 rounded-full text-xs font-medium ${detailModal.item.liquidada ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-800'}`}>
                  {detailModal.item.liquidada ? 'Liquidada' : 'Pendiente'}
                </span>
              </div>
            </div>
            <div className="p-4 md:p-6 border-t border-gray-200 bg-gray-50 flex justify-end">
              <button onClick={() => setDetailModal({ isOpen: false, item: null })} className="px-6 py-3 text-gray-700 bg-white border border-gray-300 rounded-xl hover:bg-gray-50 transition-colors font-medium">Cerrar</button>
            </div>
          </div>
        </ModalOverlay>
      )}

      {/* Confirmación de eliminación */}
      <ConfirmModal
        isOpen={eliminarModal.isOpen}
        onClose={() => setEliminarModal({ isOpen: false, id: null })}
        onConfirm={confirmarDelete}
        title="¿Eliminar producto?"
        message="El producto dejará de estar en liquidación. Esta acción no se puede deshacer."
        confirmText="Eliminar"
        type="danger"
      />
    </div>
  );
}
