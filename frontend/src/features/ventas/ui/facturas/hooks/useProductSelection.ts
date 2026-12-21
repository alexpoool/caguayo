import { useState } from 'react';
import { calcularTotal } from '../utils/facturasUtils';
import type { Productos } from '@/types';

export interface SelectedProduct {
  id_producto: number;
  cantidad: number;
  precio_venta: number;
  precio_compra?: number;
  id_moneda?: number;
  id_anexo?: number;
  id_item_anexo?: number;
  nombre_anexo?: string;
  stock_disponible?: number;
  precios?: { id_moneda: number; precio_venta: number | null; precio_compra: number | null }[];
}

export function useProductSelection() {
  const [selectedProducts, setSelectedProducts] = useState<SelectedProduct[]>([]);
  const [productSearch, setProductSearch] = useState('');

  /**
   * Retorna una función que filtra productos según búsqueda
   */
  const getProductosFiltrados = (productos: Productos[]) => {
    if (!productSearch.trim()) {
      return [];
    }
    const search = productSearch.toLowerCase();
    return productos
      .filter(
        (p) =>
          p.nombre.toLowerCase().includes(search) &&
          !selectedProducts.some((sp) =>
            p.id_item_anexo != null
              ? sp.id_item_anexo === p.id_item_anexo
              : sp.id_item_anexo == null &&
                sp.id_producto === p.id_producto &&
                (sp.id_anexo ?? 1) === (p.id_anexo ?? 1)
          )
      )
      .slice(0, 10);
  };

  /**
   * Agrega un producto a la selección
   */
  const addProduct = (
    id: number,
    productos: Productos[],
    idMoneda?: number,
    idItemAnexo?: number,
    idAnexo?: number,
  ) => {
    const producto = productos.find((p: any) =>
      p.id_producto === id &&
      (idItemAnexo != null
        ? p.id_item_anexo === idItemAnexo
        : (p.id_item_anexo == null && (p.id_anexo ?? 1) === (idAnexo ?? 1)))
    );
    const yaSeleccionado = selectedProducts.some((p) =>
      producto?.id_item_anexo != null
        ? p.id_item_anexo === producto.id_item_anexo
        : p.id_item_anexo == null &&
          p.id_producto === id &&
          (p.id_anexo ?? 1) === ((producto as any)?.id_anexo ?? 1)
    );
    if (producto && !yaSeleccionado) {
      const itemMoneda = idMoneda || (producto as any)?.id_moneda;
      const itemPrecioCompra = (producto as any)?.precio_compra;
      setSelectedProducts([
        ...selectedProducts,
        {
          id_producto: id,
          cantidad: 1,
          precio_venta: producto ? Number(producto.precio_venta) : 0,
          precio_compra: producto ? Number(itemPrecioCompra || producto.precio_compra || 0) : 0,
          id_moneda: itemMoneda,
          id_anexo: (producto as any)?.id_anexo ?? 1,
          id_item_anexo: (producto as any)?.id_item_anexo,
          nombre_anexo: (producto as any)?.nombre_anexo,
          stock_disponible: Number((producto as any)?.cantidad ?? 0),
        },
      ]);
    }
  };

  /**
   * Actualiza la cantidad de un producto
   */
  const updateCantidad = (id: number, cantidad: number) => {
    setSelectedProducts(
      selectedProducts.map((p) =>
        (p.id_item_anexo ?? p.id_producto) === id ? { ...p, cantidad } : p
      )
    );
  };

  /**
   * Actualiza el precio de venta de un producto
   */
  const updatePrecioVenta = (id: number, precio: number) => {
    setSelectedProducts(
      selectedProducts.map((p) =>
        (p.id_item_anexo ?? p.id_producto) === id ? { ...p, precio_venta: precio } : p
      )
    );
  };

  /**
   * Actualiza el precio de compra de un producto
   */
  const updatePrecioCompra = (id: number, precio: number) => {
    setSelectedProducts(
      selectedProducts.map((p) =>
        (p.id_item_anexo ?? p.id_producto) === id ? { ...p, precio_compra: precio } : p
      )
    );
  };

  /**
   * Elimina un producto de la selección
   */
  const removeProduct = (id: number) => {
    setSelectedProducts(
      selectedProducts.filter((p) => (p.id_item_anexo ?? p.id_producto) !== id)
    );
  };

  /**
   * Resetea la selección de productos
   */
  const resetSelection = () => {
    setSelectedProducts([]);
    setProductSearch('');
  };

  /**
   * Obtiene el total de los productos seleccionados
   */
  const getTotal = (): number => {
    return calcularTotal(selectedProducts);
  };

  /**
   * Carga productos pre-seleccionados (al editar)
   */
  const loadSelectedProducts = (items: any[]) => {
    setSelectedProducts(
      items.map((p: any) => ({
        id_producto: p.id_producto,
        cantidad: p.cantidad,
        precio_venta: p.precio_venta || 0,
        precio_compra: p.precio_compra || 0,
        id_moneda: p.id_moneda,
        id_anexo: p.id_anexo ?? 1,
        id_item_anexo: p.id_item_anexo ?? undefined,
        nombre_anexo: p.nombre_anexo,
        precios: p.precios || [],
      }))
    );
  };

  return {
    selectedProducts,
    setSelectedProducts,
    productSearch,
    setProductSearch,
    getProductosFiltrados,
    addProduct,
    updateCantidad,
    updatePrecioVenta,
    updatePrecioCompra,
    removeProduct,
    resetSelection,
    getTotal,
    loadSelectedProducts,
  };
}
