import { useState, useEffect } from 'react';
import type { CasosUsoVentas } from '../../../application/casos-uso';
import type { FacturaWithDetails } from '../../../domain/ventas';
import { useInfiniteList } from '@/shared/ui/hooks/useInfiniteList';
import { prepararFacturaParaAPI, validarFactura } from '../utils/facturasUtils';
import { toISODateLocal } from '@/utils/fecha';

export type TipoFactura = 'FACTURA' | 'PREFACTURA';

export function useFacturas(
  casosUso: CasosUsoVentas,
  tipo: TipoFactura = 'FACTURA',
  initialContratoId?: string | null,
) {
  const esPreFactura = tipo === 'PREFACTURA';
  const [editingId, setEditingId] = useState<number | null>(null);
  const [selectedContratoId, setSelectedContratoId] = useState<number | null>(
    initialContratoId ? Number(initialContratoId) : null
  );
  const [formData, setFormData] = useState<Record<string, any>>({});

  /**
   * Lista infinita de facturas o pre-facturas según el contrato seleccionado
   */
  const infinite = useInfiniteList<FacturaWithDetails>({
    queryKeyBase: esPreFactura ? 'prefacturas' : 'facturas',
    queryFn: async (skip: number, limit: number) => {
      if (selectedContratoId) {
        // getFacturasByContrato no soporta paginación; se obtienen todas de una vez
        return casosUso.listarFacturasPorContrato(selectedContratoId, tipo);
      }
      return casosUso.listarFacturas(skip, limit, tipo);
    },
    extraQueryKeyParams: [selectedContratoId, tipo],
    limit: 100,
  });

  /**
   * Resetea la lista cuando cambia el filtro de contrato
   */
  useEffect(() => {
    console.log('[useFacturas] reset triggered selectedContratoId=', selectedContratoId);
    infinite.reset();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedContratoId]);

  /**
   * Guarda una factura (crear o actualizar)
   */
  const handleSave = async (selectedProducts: any[], contratos: any[] = [], userDependenciaId?: number | null) => {
    const data = prepararFacturaParaAPI(formData, selectedProducts, selectedContratoId, contratos, userDependenciaId);
    const validacionGeneral = validarFactura(data);
    if (!validacionGeneral.valid) {
      return { success: false, message: validacionGeneral.errors.join('\n• ') };
    }
    try {
      // El backend valida el stock de cada línea contra su origen exacto.
      if (editingId) {
        await casosUso.actualizarFactura(editingId, data);
      } else {
        await casosUso.crearFactura({ ...data, tipo });
      }
      
      infinite.refresh();
      resetForm();
      const etiqueta = esPreFactura ? 'Pre-factura' : 'Factura';
      return {
        success: true,
        message: editingId ? `${etiqueta} actualizada` : `${etiqueta} creada`,
      };
    } catch (error: any) {
      return { success: false, message: error.message || 'Error al guardar factura' };
    }
  };

  /**
   * Abre el formulario para editar una factura
   */
  const openForm = (factura?: FacturaWithDetails) => {
    if (factura) {
      setEditingId(factura.id_factura);
      setFormData({
        codigo_factura: factura.codigo_factura,
        descripcion: factura.descripcion,
        observaciones: factura.observaciones,
        fecha: factura.fecha,
      });
    } else {
      resetForm();
    }
  };

  /**
   * Elimina una factura
   */
  const handleDelete = async (id: number) => {
    try {
      await casosUso.eliminarFactura(id);
      infinite.refresh();
      return { success: true, message: 'Eliminado' };
    } catch (error: any) {
      return { success: false, message: error.message || 'Error al eliminar factura' };
    }
  };

  /**
   * Aprueba una pre-factura: se convierte en factura en el backend.
   */
  const handleAprobar = async (id: number) => {
    try {
      await casosUso.aprobarFactura(id);
      infinite.refresh();
      return { success: true, message: 'Pre-factura aprobada como factura' };
    } catch (error: any) {
      return { success: false, message: error.message || 'Error al aprobar la pre-factura' };
    }
  };

  /**
   * Resetea el formulario
   */
  const resetForm = () => {
    setFormData({ fecha: toISODateLocal() });
    setEditingId(null);
  };

  return {
    facturas: infinite.items,
    isLoading: infinite.isLoading,
    isError: infinite.isError,
    error: infinite.error,
    hasMore: infinite.hasMore,
    loadMore: infinite.loadMore,
    isFetchingMore: infinite.isFetchingMore,
    refresh: infinite.refresh,
    editingId,
    setEditingId,
    selectedContratoId,
    setSelectedContratoId,
    formData,
    setFormData,
    handleSave,
    handleDelete,
    handleAprobar,
    openForm,
    resetForm,
  };
}
