import { useState } from 'react';
import { formatCifra } from '@/utils/decimal';
import { Search, X, Eye } from 'lucide-react';
import { Input, Label, ModalOverlay } from '@/shared/ui/components';
import type { Productos } from '@/types';
import type { SelectedProduct } from '../hooks/useProductSelection';
import type { CasosUsoVentas } from '../../../application/casos-uso';
import { useStockVentas } from '../../hooks/useStockVentas';
import { useAuth } from '@/shared/ui/auth';
import { mul, toNumber } from '@/utils/decimal';
import { PALETA } from '@/config/paleta';

interface ProductSelectorProps {
  casosUso: CasosUsoVentas;
  selectedProducts: SelectedProduct[];
  productSearch: string;
  onProductSearchChange: (search: string) => void;
  productosFiltrados: Productos[];
  onAddProduct: (id: number, idItemAnexo?: number, idAnexo?: number) => void;
  onUpdateCantidad: (id: number, cantidad: number) => void;
  onUpdatePrecio: (id: number, precio: number) => void;
  onUpdatePrecioCompra?: (id: number, precio: number) => void;
  onRemoveProduct: (id: number) => void;
  productos: Productos[];
  total: number;
  monedas?: any[];
}

export function ProductSelector({
  casosUso,
  selectedProducts,
  productSearch,
  onProductSearchChange,
  productosFiltrados,
  onAddProduct,
  onUpdateCantidad,
  onUpdatePrecio,
  onRemoveProduct,
  productos,
  total,
  monedas,
}: ProductSelectorProps) {
  const [showAllModal, setShowAllModal] = useState(false);
  const { user } = useAuth();
  const currentDependenciaId = user?.dependencia?.id_dependencia ?? null;
  const { data: stockData = [] } = useStockVentas(casosUso, {
    idDependencia: currentDependenciaId,
  });

  // Create a map for quick stock lookup
  const stockMap = new Map<number, number>();
  stockData.forEach(item => {
    stockMap.set(item.id_producto, item.stock);
  });

  return (
    <div className="mt-4 p-4 border rounded-lg bg-gray-50">
      <Label className="mb-2 block">Productos</Label>

      {/* Lista de productos seleccionados - arriba */}
      {selectedProducts.length > 0 && (
        <div className="mb-3">
          {/* Listado móvil: tarjetas editables en lugar de la tabla ancha */}
          <div className="space-y-2 md:hidden">
            {selectedProducts.map((p) => {
              const pr = productos.find((item) => item.id_producto === p.id_producto);
              const subtotal = toNumber(mul(p.cantidad, p.precio_venta));
              const stock = p.stock_disponible ?? stockMap.get(p.id_producto) ?? 0;
              const tieneStockSuficiente = stock >= p.cantidad;

              return (
                <div key={p.id_item_anexo ?? `${p.id_producto}-${p.id_anexo ?? 1}`} className="rounded-xl border border-gray-200 bg-white p-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-semibold text-gray-900">
                        {pr?.nombre || `Producto #${p.id_producto}`}
                      </p>
                      <p className="text-xs text-gray-500">
                        {pr?.codigo || '-'} · Anexo {p.nombre_anexo || p.id_anexo || 1} · Stock {formatCifra(stock)}
                      </p>
                    </div>
                    <button
                      onClick={() => onRemoveProduct(p.id_item_anexo ?? p.id_producto)}
                      className="-m-1 rounded-lg p-2 text-gray-400 transition-colors hover:bg-red-50 hover:text-red-500"
                      aria-label={`Eliminar ${pr?.nombre || 'producto'}`}
                      title="Eliminar producto"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                  {!tieneStockSuficiente && (
                    <p className="mt-1 text-[11px] font-medium text-red-500">Stock insuficiente</p>
                  )}
                  <div className="mt-3 grid grid-cols-2 gap-2">
                    <label className="text-xs font-medium text-gray-600">
                      Cantidad
                      <Input
                        type="number"
                        min="0.01" step="0.01"
                        value={p.cantidad}
                        onChange={(e: any) =>
                          onUpdateCantidad(p.id_item_anexo ?? p.id_producto, Number(e.target.value) || 1)
                        }
                        className="mt-1 h-10 w-full text-center text-sm"
                        placeholder="Cant"
                        style={{
                          borderColor: !tieneStockSuficiente && stock > 0 ? PALETA.danger[300] : undefined,
                        }}
                      />
                    </label>
                    <label className="text-xs font-medium text-gray-600">
                      Precio
                      <Input
                        type="number"
                        step="0.01"
                        value={p.precio_venta}
                        onChange={(e: any) =>
                          onUpdatePrecio(p.id_item_anexo ?? p.id_producto, Number(e.target.value) || 0)
                        }
                        className="mt-1 h-10 w-full text-center text-sm"
                        placeholder="Precio"
                      />
                    </label>
                  </div>
                  <div className="mt-2 flex items-center justify-between text-xs text-gray-500">
                    <span>
                      Moneda:{' '}
                      {p.id_moneda
                        ? (monedas?.find((m: any) => m.id_moneda === p.id_moneda)?.denominacion || `#${p.id_moneda}`)
                        : '-'}
                    </span>
                    <span className="text-sm font-semibold tabular-nums text-gray-800">
                      ${subtotal.toFixed(2)}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="hidden overflow-x-auto overscroll-x-contain md:block">
          <table className="min-w-full border border-gray-200 rounded-lg overflow-hidden">
            <thead className="bg-gray-50">
              <tr className="divide-x divide-gray-200">
                <th className="px-4 py-2.5 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider">Producto</th>
                <th className="px-4 py-2.5 text-center text-xs font-semibold text-gray-600 uppercase tracking-wider w-28">Cantidad</th>
                <th className="px-4 py-2.5 text-center text-xs font-semibold text-gray-600 uppercase tracking-wider w-28">Precio</th>
                <th className="px-4 py-2.5 text-center text-xs font-semibold text-gray-600 uppercase tracking-wider w-16">Moneda</th>
                <th className="px-4 py-2.5 text-right text-xs font-semibold text-gray-600 uppercase tracking-wider w-28">Subtotal</th>
                <th className="px-4 py-2.5 text-center w-10"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {selectedProducts.map((p) => {
                const pr = productos.find((pr) => pr.id_producto === p.id_producto);
                const subtotal = toNumber(mul(p.cantidad, p.precio_venta));
                const stock = stockMap.get(p.id_producto) ?? 0;
                const tieneStockSuficiente = stock >= p.cantidad;

                return (
                  <tr key={p.id_producto} className="hover:bg-gray-50/80 transition-colors">
                    <td className="px-4 py-2.5 text-sm text-gray-800">
                      <div className="flex items-center gap-2">
                        <span>{pr?.nombre || `Producto #${p.id_producto}`} · Anexo {p.id_anexo ?? 1}</span>
                        {!tieneStockSuficiente && (
                          <span className="text-[11px] text-red-500 font-medium">sin stock</span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-2.5">
                      <div className="flex justify-center">
                        <Input
                          type="number"
                          min="0.01" step="0.01"
                          value={p.cantidad}
                          onChange={(e: any) =>
                            onUpdateCantidad(p.id_producto, Number(e.target.value) || 1)
                          }
                          className="w-16 h-8 text-center text-sm"
                          placeholder="Cant"
                          style={{ 
                            borderColor: !tieneStockSuficiente && stock > 0 ? PALETA.danger[300] : undefined
                          }}
                        />
                      </div>
                    </td>
                    <td className="px-4 py-2.5">
                      <div className="flex justify-center">
                        <Input
                          type="number"
                          step="0.01"
                          value={p.precio_venta}
                          onChange={(e: any) =>
                            onUpdatePrecio(p.id_producto, Number(e.target.value) || 0)
                          }
                          className="w-24 h-8 text-center text-sm"
                          placeholder="Precio"
                        />
                      </div>
                    </td>
                    <td className="px-4 py-2.5 text-center text-xs text-gray-500">
                      {p.id_moneda
                        ? (monedas?.find((m: any) => m.id_moneda === p.id_moneda)?.denominacion || `#${p.id_moneda}`)
                        : '-'}
                    </td>
                    <td className="px-4 py-2.5 text-right text-sm font-medium tabular-nums text-gray-800">
                      ${subtotal.toFixed(2)}
                    </td>
                    <td className="px-4 py-2.5 text-center">
                      <button
                        onClick={() => onRemoveProduct(p.id_producto)}
                        className="text-gray-300 hover:text-red-500 hover:bg-red-50 p-1 rounded transition-colors"
                        title="Eliminar producto"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          </div>

          {/* Total */}
          <div className="flex justify-end mt-3 pt-3 border-t border-gray-200">
            <div className="bg-gray-50 px-5 py-2.5 rounded-lg">
              <span className="text-sm text-gray-500">Total </span>
              <span className="text-lg font-bold text-gray-800 tabular-nums">${total.toFixed(2)}</span>
            </div>
          </div>
        </div>
      )}

      {/* Buscador */}
      <div className="flex gap-2 mb-2">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <Input
            placeholder="Buscar producto para agregar..."
            value={productSearch}
            onChange={(e) => onProductSearchChange(e.target.value)}
            className="pl-9"
          />
        </div>
        <button
          type="button"
          onClick={() => setShowAllModal(true)}
          className="px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-100 transition-colors text-gray-600"
          title="Ver todos los productos disponibles"
        >
          <Eye className="w-4 h-4" />
        </button>
      </div>

      {/* Lista de resultados - debajo del buscador */}
      {productSearch.trim() && (
        <div className="w-full bg-white border rounded-lg shadow-sm max-h-64 overflow-y-auto">
          {productosFiltrados.length === 0 ? (
            <div className="px-3 py-2 text-sm text-gray-500">
              No se encontraron productos
            </div>
          ) : (
            productosFiltrados.slice(0, 50).map((p) => {
              const stock = (p as any).cantidad ?? stockMap.get(p.id_producto) ?? 0;
              const stockStatus = stock === 0 ? 'text-red-500' : stock < 5 ? 'text-yellow-500' : 'text-green-500';
              const stockText = formatCifra(stock);
              
              return (
                <button
                  key={p.id_item_anexo ?? `${p.id_producto}-${p.id_anexo ?? 1}`}
                  onClick={() => {
                    onAddProduct(p.id_producto, p.id_item_anexo, p.id_anexo);
                    onProductSearchChange('');
                  }}
                  className="w-full px-3 py-2 text-left text-sm hover:bg-brand-50 flex items-center gap-3 transition-colors"
                >
                  <span className="truncate text-sm font-medium text-gray-800 min-w-0 flex-1">{p.nombre}</span>
                  <span className="text-xs text-gray-500">Anexo {p.id_anexo ?? 1}</span>
                  <span className="hidden text-xs text-gray-400 w-16 truncate sm:inline">{p.codigo || '-'}</span>
                  <span className={`text-xs font-medium w-16 text-center ${stockStatus}`}>{stockText}</span>
                  <span className="hidden text-xs text-gray-400 w-8 text-center sm:inline">{monedas?.find((m: any) => m.id_moneda === (p as any).id_moneda)?.denominacion || '-'}</span>
                  <span className="text-sm font-medium text-gray-700 tabular-nums w-24 text-right">
                    ${Number(p.precio_venta).toFixed(2)}
                  </span>
                </button>
              )
            })
          )}
        </div>
      )}

      {/* Mensaje cuando no hay productos */}
      {selectedProducts.length === 0 && !productSearch.trim() && (
        <div className="text-center py-6 text-gray-400 text-sm">
          Busca y agrega productos para continuar
        </div>
      )}

      {/* Modal de todos los productos */}
      {showAllModal && (
        <ModalOverlay
          isOpen
          onClose={() => setShowAllModal(false)}
          ariaLabel="Todos los productos disponibles"
        >
          <div className="bg-white shadow-2xl sm:max-w-2xl w-full max-h-[100dvh] sm:max-h-[80dvh] flex flex-col sm:rounded-xl">
            <div className="flex flex-wrap items-center justify-between gap-3 px-6 py-4 border-b border-gray-200">
              <h3 className="text-lg font-semibold text-gray-900">Todos los productos disponibles</h3>
              <button
                onClick={() => setShowAllModal(false)}
                className="text-gray-400 hover:text-gray-600 transition-colors p-1"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="overflow-y-auto flex-1 p-2">
              {productos.length === 0 ? (
                <div className="px-4 py-8 text-center text-sm text-gray-500">
                  No hay productos disponibles con stock
                </div>
              ) : (
                productos.map((p) => {
                  const stock = (p as any).cantidad ?? 0;
                  const stockText = formatCifra(stock);
                  const stockColor = stock === 0 ? 'text-red-500' : stock < 5 ? 'text-yellow-600' : 'text-green-600';
                  return (
                    <button
                      key={p.id_item_anexo ?? `${p.id_producto}-${p.id_anexo ?? 1}`}
                      onClick={() => {
                        onAddProduct(p.id_producto, p.id_item_anexo);
                        onProductSearchChange('');
                        setShowAllModal(false);
                      }}
                      className="w-full px-4 py-3 text-left hover:bg-brand-50 flex items-center gap-3 transition-colors rounded-lg"
                    >
                      <span className="truncate text-sm font-medium text-gray-800 min-w-0 flex-1">{p.nombre}</span>
                      <span className="hidden text-xs text-gray-400 w-16 truncate sm:inline">{p.codigo || '-'}</span>
                      <span className={`text-xs font-medium w-16 text-center ${stockColor}`}>{stockText}</span>
                      <span className="hidden text-xs text-gray-400 w-8 text-center sm:inline">{monedas?.find((m: any) => m.id_moneda === (p as any).id_moneda)?.denominacion || '-'}</span>
                      <span className="text-sm font-medium text-gray-700 tabular-nums w-24 text-right">
                        ${Number(p.precio_venta).toFixed(2)}
                      </span>
                    </button>
                  );
                })
              )}
            </div>
          </div>
        </ModalOverlay>
      )}
    </div>
  );
}
