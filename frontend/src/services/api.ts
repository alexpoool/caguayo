import { apiClient } from '@/shared/infrastructure/http/api';
import { API_BASE_URL } from '../config/api';
import { configuracionService as configService } from './administracion';

// Extrae el header X-Total-Count que mandan los GET de lista (total real de
// la BD con los mismos filtros) y lo entrega al callback onTotal.
function captureTotal(onTotal?: (t: number | null) => void) {
  return (headers: Headers) => {
    if (!onTotal) return;
    const v = parseInt(headers.get('X-Total-Count') ?? '', 10);
    onTotal(isNaN(v) ? null : v);
  };
}
import type {
  ActividadEconomica,
  ActividadEconomicaInput,
  Tributo,
  TributoInput,
  DJ08Input,
  DJ08Calculado,
  DeclaracionJurada,
} from '../types/dj08';
import type { FichaCostoInput, FichaCostoRead, FichaTarifa, FichaTarifaInput } from '../types/fichaCosto';
import type { CuentaDependenciaSesion } from '@/shared/domain/sesion';
import type {
  Productos, 
  ProductosCreate, 
  ProductosUpdate,
  ProductoConCantidad,
  Categorias,
  CategoriasCreate,
  CategoriasUpdate,
  Subcategorias,
  SubcategoriasCreate,
  SubcategoriasUpdate,
  Movimiento,
  MovimientoCreate,
  TipoMovimiento,
  Convenio,
  Anexo,
  AnexoOperacionesProducto,
  AnexoOperacionesDevolucion,
  AnexoOperacionesResultado,
  Dependencia,
  OrigenRecepcion
} from '../types/index';
import type {
  Venta,
  Cliente,
  ClienteCreate,
  ClienteUpdate,
  ClienteWithVentas,
  ClienteNatural,
  ClienteNaturalCreate,
  ClienteJuridica,
  ClienteJuridicaCreate,
  ClienteTCP,
  ClienteTCPCreate,
  TipoEntidad,
  Cuenta
} from '../types/ventas';
import type {
  Moneda,
  MonedaCreate,
  MonedaUpdate
} from '../types/moneda';
import type {
  ContratoWithDetails,
  ContratoCreate,
  ContratoUpdate,
  SuplementoWithDetails,
  SuplementoCreate,
  SuplementoUpdate,
  FacturaWithDetails,
  FacturaCreate,
  FacturaUpdate,
  OfertaTiendaWithDetails,
  OfertaTiendaCreate,
  OfertaTiendaUpdate,
  VentaEfectivoWithDetails,
  VentaEfectivoCreate,
  VentaEfectivoUpdate,
} from '../types/contrato';
import type {
  Servicio, ServicioCreate, ServicioUpdate,
  ProyectoServicio, ProyectoServicioCreate, ProyectoServicioUpdate,
  Etapa, EtapaCreate, EtapaUpdate,
  TareaEtapa, TareaEtapaCreate, TareaEtapaUpdate,
  PersonaEtapa, PersonaEtapaCreate,
  FacturaServicio, FacturaServicioCreate, FacturaServicioUpdate,
  ItemFacturaServicio,
  Oferta, OfertaCreate, OfertaUpdate, AuditoriaDocumental,
  ItemOferta,
  PersonaLiquidacion, PersonaLiquidacionCreate, PersonaLiquidacionUpdate,
  PersonaLiquidacionInput, PersonaLiquidacionInputUpdate,
  FacturaPagoValidacion, PersonaLiquidacionValidacion,
} from '../types/servicio';

export const productosService = {
  async getProductos(skip = 0, limit = 100, search?: string, onTotal?: (t: number | null) => void): Promise<Productos[]> {
    let url = `/productos?skip=${skip}&limit=${limit}`;
    if (search && search.trim()) {
      url += `&search=${encodeURIComponent(search.trim())}`;
    }
    return apiClient.get<Productos[]>(url, undefined, captureTotal(onTotal));
  },

  async getProducto(id: number): Promise<Productos> {
    return apiClient.get<Productos>(`/productos/${id}`);
  },

  async createProducto(data: ProductosCreate): Promise<Productos> {
    return apiClient.post<Productos>('/productos', data);
  },

  async updateProducto(id: number, data: ProductosUpdate): Promise<Productos> {
    return apiClient.put<Productos>(`/productos/${id}`, data);
  },

  async deleteProducto(id: number): Promise<void> {
    return apiClient.delete<void>(`/productos/${id}`);
  },

  async searchProductos(nombre: string): Promise<Productos[]> {
    return apiClient.get<Productos[]>(`/productos/search/${encodeURIComponent(nombre)}`);
  },

  // Nuevos métodos para movimientos
  async getProductosByAnexo(anexoId: number): Promise<ProductoConCantidad[]> {
    return apiClient.get<ProductoConCantidad[]>(`/productos/anexo/${anexoId}`);
  },

  async getProductosByFactura(facturaId: number): Promise<ProductoConCantidad[]> {
    return apiClient.get<ProductoConCantidad[]>(`/productos/factura/${facturaId}`);
  },

  async getProductosConStock(): Promise<ProductoConCantidad[]> {
    return apiClient.get<ProductoConCantidad[]>('/productos/con-stock');
  },

  async getProductosConStockItemAnexo(): Promise<ProductoConCantidad[]> {
    return apiClient.get<ProductoConCantidad[]>('/productos/con-stock-item-anexo');
  },

  async getNextCodigo(idSubcategoria: number): Promise<{ codigo: string }> {
    return apiClient.get<{ codigo: string }>(`/productos/next-codigo/${idSubcategoria}`);
  }
};

export const categoriasService = {
  async getCategorias(skip = 0, limit = 100): Promise<Categorias[]> {
    return apiClient.get<Categorias[]>(`/categorias?skip=${skip}&limit=${limit}`);
  },

  async getCategoria(id: number): Promise<Categorias> {
    return apiClient.get<Categorias>(`/categorias/${id}`);
  },

  async createCategoria(data: CategoriasCreate): Promise<Categorias> {
    return apiClient.post<Categorias>('/categorias', data);
  },

  async updateCategoria(id: number, data: CategoriasUpdate): Promise<Categorias> {
    return apiClient.put<Categorias>(`/categorias/${id}`, data);
  },

  async deleteCategoria(id: number): Promise<void> {
    return apiClient.delete<void>(`/categorias/${id}`);
  }
};

export const clientesService = {
  async getClientes(
    skip = 0,
    limit = 1000,
    tipoRelacion?: string,
    search?: string,
    onTotal?: (t: number | null) => void,
    filtros?: {
      tipoPersona?: "NATURAL" | "JURIDICA" | "TCP";
      idTipoEntidad?: number;
    },
  ): Promise<Cliente[]> {
    const params = new URLSearchParams({
      skip: String(skip),
      limit: String(limit),
    });
    if (tipoRelacion) {
      params.append("tipo_relacion", tipoRelacion);
    }
    if (search) {
      params.append("search", search);
    }
    if (filtros?.tipoPersona) {
      params.append("tipo_persona", filtros.tipoPersona);
    }
    if (filtros?.idTipoEntidad) {
      params.append("id_tipo_entidad", String(filtros.idTipoEntidad));
    }
    return apiClient.get<Cliente[]>(`/clientes?${params.toString()}`, undefined, captureTotal(onTotal));
  },

  async getClientesByIds(ids: number[]): Promise<Cliente[]> {
    if (ids.length === 0) return [];
    const uniqueIds = [...new Set(ids)];
    const chunks: number[][] = [];
    for (let index = 0; index < uniqueIds.length; index += 100) {
      chunks.push(uniqueIds.slice(index, index + 100));
    }
    const pages = await Promise.all(chunks.map((chunk) => {
      const params = new URLSearchParams();
      chunk.forEach((id) => params.append('ids', String(id)));
      return apiClient.get<Cliente[]>(`/clientes/por-ids?${params.toString()}`);
    }));
    return pages.flat();
  },

  async getCliente(id: number): Promise<Cliente> {
    return apiClient.get<Cliente>(`/clientes/${id}`);
  },

  async getClienteWithVentas(id: number): Promise<ClienteWithVentas> {
    const [cliente, ventas] = await Promise.all([
      apiClient.get<Cliente>(`/clientes/${id}`),
      apiClient.get<Venta[]>(`/ventas/cliente/${id}`)
    ]);
    return { ...cliente, ventas };
  },

  async createCliente(data: ClienteCreate): Promise<Cliente> {
    return apiClient.post<Cliente>('/clientes', data);
  },

  async updateCliente(id: number, data: ClienteUpdate): Promise<Cliente> {
    return apiClient.put<Cliente>(`/clientes/${id}`, data);
  },

  async deleteCliente(id: number): Promise<void> {
    return apiClient.delete<void>(`/clientes/${id}`);
  },

  async buscarClienteByCedula(cedulaRif: string): Promise<Cliente[]> {
    return apiClient.get<Cliente[]>(`/clientes/search?nit=${encodeURIComponent(cedulaRif)}`);
  },

  async getPersonasNaturales(): Promise<ClienteNatural[]> {
    return apiClient.get<ClienteNatural[]>('/clientes/naturales');
  }
};

export const tiposEntidadService = {
  async getTiposEntidad(): Promise<TipoEntidad[]> {
    return apiClient.get<TipoEntidad[]>('/tipos-entidad');
  }
};

export const clienteNaturalService = {
  async createClienteNatural(data: ClienteNaturalCreate): Promise<ClienteNatural> {
    return apiClient.post<ClienteNatural>(`/clientes/natural/${data.id_cliente}`, data);
  },

  async updateClienteNatural(id: number, data: Partial<ClienteNaturalCreate>): Promise<ClienteNatural> {
    return apiClient.put<ClienteNatural>(`/clientes/natural/${id}`, data);
  },

  async getClienteNatural(idCliente: number): Promise<ClienteNatural | null> {
    return apiClient.get<ClienteNatural>(`/clientes/natural/${idCliente}`);
  },

  async deleteClienteNatural(idCliente: number): Promise<void> {
    return apiClient.delete<void>(`/clientes/natural/${idCliente}`);
  }
};

export const clienteJuridicaService = {
  async createClienteJuridica(data: ClienteJuridicaCreate): Promise<ClienteJuridica> {
    return apiClient.post<ClienteJuridica>(`/clientes/juridica/${data.id_cliente}`, data);
  },

  async updateClienteJuridica(id: number, data: Partial<ClienteJuridicaCreate>): Promise<ClienteJuridica> {
    return apiClient.put<ClienteJuridica>(`/clientes/juridica/${id}`, data);
  },

  async getClienteJuridica(idCliente: number): Promise<ClienteJuridica | null> {
    return apiClient.get<ClienteJuridica>(`/clientes/juridica/${idCliente}`);
  },

  async deleteClienteJuridica(idCliente: number): Promise<void> {
    return apiClient.delete<void>(`/clientes/juridica/${idCliente}`);
  }
};

export const clienteTCPService = {
  async createClienteTCP(data: ClienteTCPCreate): Promise<ClienteTCP> {
    return apiClient.post<ClienteTCP>(`/clientes/tcp/${data.id_cliente}`, data);
  },

  async updateClienteTCP(id: number, data: Partial<ClienteTCPCreate>): Promise<ClienteTCP> {
    return apiClient.put<ClienteTCP>(`/clientes/tcp/${id}`, data);
  },

  async getClienteTCP(idCliente: number): Promise<ClienteTCP | null> {
    return apiClient.get<ClienteTCP>(`/clientes/tcp/${idCliente}`);
  }
};

export const cuentasService = {
  async getCuentasByClienteAll(idCliente: number): Promise<Cuenta[]> {
    return apiClient.get<Cuenta[]>(`/cuentas/by-cliente/${idCliente}`);
  },

  async getCuentasByCliente(idCliente: number): Promise<Cuenta[]> {
    return apiClient.get<Cuenta[]>(`/cuentas/by-cliente/${idCliente}`);
  },

  async createCuenta(data: Partial<Cuenta>): Promise<Cuenta> {
    return apiClient.post<Cuenta>('/cuentas', data);
  },

  async updateCuenta(id: number, data: Partial<Cuenta>): Promise<Cuenta> {
    return apiClient.put<Cuenta>(`/cuentas/${id}`, data);
  },

  async deleteCuenta(id: number): Promise<void> {
    return apiClient.delete<void>(`/cuentas/${id}`);
  }
};

export const subcategoriasService = {
  async getSubcategorias(skip = 0, limit = 100): Promise<Subcategorias[]> {
    return apiClient.get<Subcategorias[]>(`/subcategorias?skip=${skip}&limit=${limit}`);
  },

  async getSubcategoria(id: number): Promise<Subcategorias> {
    return apiClient.get<Subcategorias>(`/subcategorias/${id}`);
  },

  async createSubcategoria(data: SubcategoriasCreate): Promise<Subcategorias> {
    return apiClient.post<Subcategorias>('/subcategorias', data);
  },

  async updateSubcategoria(id: number, data: SubcategoriasUpdate): Promise<Subcategorias> {
    return apiClient.put<Subcategorias>(`/subcategorias/${id}`, data);
  },

  async deleteSubcategoria(id: number): Promise<void> {
    return apiClient.delete<void>(`/subcategorias/${id}`);
  }
};

export const monedaService = {
  async getMonedas(skip = 0, limit = 100, onTotal?: (t: number | null) => void): Promise<Moneda[]> {
    return apiClient.get<Moneda[]>(`/monedas?skip=${skip}&limit=${limit}`, undefined, captureTotal(onTotal));
  },

  async getMoneda(id: number): Promise<Moneda> {
    return apiClient.get<Moneda>(`/monedas/${id}`);
  },

  async createMoneda(data: MonedaCreate): Promise<Moneda> {
    return apiClient.post<Moneda>('/monedas', data);
  },

  async updateMoneda(id: number, data: MonedaUpdate): Promise<Moneda> {
    return apiClient.put<Moneda>(`/monedas/${id}`, data);
  },

  async deleteMoneda(id: number): Promise<void> {
    return apiClient.delete<void>(`/monedas/${id}`);
  }
};

export const movimientosService = {
  async getTiposMovimiento(): Promise<TipoMovimiento[]> {
    return apiClient.get<TipoMovimiento[]>('/movimientos/tipos');
  },

  async getMovimientos(
    skip = 0,
    limit = 100,
    tipo?: string,
    search?: string,
    onTotal?: (t: number | null) => void,
  ): Promise<Movimiento[]> {
    const params = new URLSearchParams();
    params.append('skip', skip.toString());
    params.append('limit', limit.toString());
    if (tipo) {
      params.append('tipo', tipo);
    }
    if (search) {
      params.append('search', search);
    }
    return apiClient.get<Movimiento[]>(
      `/movimientos?${params.toString()}`,
      undefined,
      captureTotal(onTotal),
    );
  },

  async getMovimientosPendientes(skip = 0, limit = 100, onTotal?: (t: number | null) => void, search?: string): Promise<Movimiento[]> {
    const params = new URLSearchParams();
    params.append('skip', skip.toString());
    params.append('limit', limit.toString());
    if (search) params.append('search', search);
    return apiClient.get<Movimiento[]>(`/movimientos/pendientes?${params.toString()}`, undefined, captureTotal(onTotal));
  },

  async createMovimiento(data: MovimientoCreate): Promise<Movimiento> {
    return apiClient.post<Movimiento>('/movimientos', data);
  },

  async confirmarMovimiento(id: number): Promise<Movimiento> {
    return apiClient.put<Movimiento>(`/movimientos/${id}/confirmar`, {});
  },

  async cancelarMovimiento(id: number): Promise<Movimiento> {
    return apiClient.put<Movimiento>(`/movimientos/${id}/cancelar`, {});
  },

  async deleteMovimiento(id: number): Promise<void> {
    return apiClient.delete<void>(`/movimientos/${id}`);
  },

  async getOrigenRecepcion(movimientoId: number): Promise<OrigenRecepcion> {
    return apiClient.get<OrigenRecepcion>(`/movimientos/${movimientoId}/origen`);
  },

  async getRecepcionesStock(): Promise<any[]> {
    return apiClient.get<any[]>('/movimientos/recepciones-stock');
  },

  async crearAjuste(data: {
    id_movimiento_origen?: number;
    id_producto?: number;
    id_dependencia_origen?: number;
    destinos: { id_dependencia: number; cantidad: number }[];
    fecha?: string;
    observacion?: string;
    codigo?: string;
  }): Promise<any[]> {
    return apiClient.post<any[]>('/movimientos/ajuste', data);
  },

  async getStockProductoDependencia(productoId: number, dependenciaId: number): Promise<{ producto_id: number; dependencia_id: number; stock: number }> {
    return apiClient.get<{ producto_id: number; dependencia_id: number; stock: number }>(
      `/movimientos/stock?producto_id=${productoId}&dependencia_id=${dependenciaId}`
    );
  },

  async getProductosPorDependencia(dependenciaId: number): Promise<ProductoConCantidad[]> {
    return apiClient.get<ProductoConCantidad[]>(
      `/movimientos/productos-por-dependencia?dependencia_id=${dependenciaId}`
    );
  }
};

export const conveniosService = {
  async getConvenios(clienteId?: number, search?: string, skip = 0, limit = 100, onTotal?: (t: number | null) => void): Promise<Convenio[]> {
    const params = new URLSearchParams();
    if (clienteId) params.append('cliente_id', clienteId.toString());
    if (search) params.append('search', search);
    params.append('skip', skip.toString());
    params.append('limit', limit.toString());
    return apiClient.get<Convenio[]>(`/convenios?${params.toString()}`, undefined, captureTotal(onTotal));
  },

  async getConvenio(id: number): Promise<Convenio> {
    return apiClient.get<Convenio>(`/convenios/${id}`);
  },

  async createConvenio(data: Partial<Convenio>): Promise<Convenio> {
    return apiClient.post<Convenio>('/convenios', data);
  },

  async updateConvenio(id: number, data: Partial<Convenio>): Promise<Convenio> {
    return apiClient.patch<Convenio>(`/convenios/${id}`, data);
  },

  async deleteConvenio(id: number): Promise<void> {
    return apiClient.delete(`/convenios/${id}`);
  },

  async getConveniosSimple(): Promise<{id_convenio: number; nombre: string}[]> {
    return apiClient.get<{id_convenio: number; nombre: string}[]>('/convenios/simple');
  },

  async getAnexosByConvenio(convenioId: number): Promise<Anexo[]> {
    return apiClient.get<Anexo[]>(`/convenios/${convenioId}/anexos`);
  }
};

export const anexosService = {
  async getAnexos(convenioId?: number, search?: string, skip = 0, limit = 100, onTotal?: (t: number | null) => void): Promise<Anexo[]> {
    const params = new URLSearchParams();
    if (convenioId) params.append('convenio_id',convenioId.toString());
    if (search) params.append('search', search);
    params.append('skip', skip.toString());
    params.append('limit', limit.toString());
    return apiClient.get<Anexo[]>(`/anexos?${params.toString()}`, undefined, captureTotal(onTotal));
  },

  async getAnexo(id: number): Promise<Anexo> {
    return apiClient.get<Anexo>(`/anexos/${id}`);
  },

  async createAnexo(data: Partial<Anexo>): Promise<Anexo> {
    return apiClient.post<Anexo>('/anexos', data);
  },

  /**
   * Agregar productos nuevos y/o devolver unidades de un anexo existente.
   * Cada operacion genera un movimiento `pendiente` a confirmar despues.
   */
  async operacionesAnexo(
    id: number,
    data: {
      productos?: AnexoOperacionesProducto[];
      devoluciones?: AnexoOperacionesDevolucion[];
    },
  ): Promise<{
    id_anexo: number;
    agregados: AnexoOperacionesResultado[];
    devoluciones: AnexoOperacionesResultado[];
  }> {
    return apiClient.post(`/anexos/${id}/operaciones`, data);
  }
};

export const dependenciasService = {
  async getDependencias(search?: string, skip = 0, limit = 100): Promise<Dependencia[]> {
    const params = new URLSearchParams();
    if (search) params.append('search', search);
    params.append('skip', skip.toString());
    params.append('limit', limit.toString());
    return apiClient.get<Dependencia[]>(`/dependencias?${params.toString()}`);
  },

  async getDependencia(id: number): Promise<Dependencia> {
    return apiClient.get<Dependencia>(`/dependencias/${id}`);
  },

  async getCuentasByDependencia(idDependencia: number): Promise<CuentaDependenciaSesion[]> {
    return apiClient.get<CuentaDependenciaSesion[]>(`/dependencias/cuentas/dependencia/${idDependencia}`);
  }
};

export const contratosService = {
  async getContratos(skip = 0, limit = 10000, idCliente?: number, search?: string, onTotal?: (t: number | null) => void): Promise<ContratoWithDetails[]> {
    const params = new URLSearchParams({
      skip: String(skip),
      limit: String(limit),
    });
    if (idCliente) {
      params.append("id_cliente", String(idCliente));
    }
    if (search) {
      params.append("search", search);
    }
    return apiClient.get<ContratoWithDetails[]>(`/contratos?${params.toString()}`, undefined, captureTotal(onTotal));
  },

  async getContrato(id: number): Promise<ContratoWithDetails> {
    return apiClient.get<ContratoWithDetails>(`/contratos/${id}`);
  },

  async getItemsDisponibles(contratoId: number): Promise<any[]> {
    return apiClient.get<any[]>(`/contratos/${contratoId}/items-disponibles`);
  },

  async createContrato(data: ContratoCreate): Promise<ContratoWithDetails> {
    return apiClient.post<ContratoWithDetails>('/contratos', data);
  },

  async updateContrato(id: number, data: ContratoUpdate): Promise<ContratoWithDetails> {
    return apiClient.put<ContratoWithDetails>(`/contratos/${id}`, data);
  },

  async deleteContrato(id: number): Promise<void> {
    return apiClient.delete<void>(`/contratos/${id}`);
  }
};

export const suplementosService = {
  async getSuplementos(skip = 0, limit = 100, onTotal?: (t: number | null) => void, search?: string): Promise<SuplementoWithDetails[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (search) params.set('search', search);
    return apiClient.get<SuplementoWithDetails[]>(`/suplementos?${params}`, undefined, captureTotal(onTotal));
  },

  async getSuplementosByContrato(contratoId: number, skip = 0, limit = 100, search?: string): Promise<SuplementoWithDetails[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (search) params.set('search', search);
    return apiClient.get<SuplementoWithDetails[]>(`/suplementos/contrato/${contratoId}?${params}`);
  },

  async getSuplemento(id: number): Promise<SuplementoWithDetails> {
    return apiClient.get<SuplementoWithDetails>(`/suplementos/${id}`);
  },

  async createSuplemento(data: SuplementoCreate): Promise<SuplementoWithDetails> {
    return apiClient.post<SuplementoWithDetails>('/suplementos', data);
  },

  async updateSuplemento(id: number, data: SuplementoUpdate): Promise<SuplementoWithDetails> {
    return apiClient.put<SuplementoWithDetails>(`/suplementos/${id}`, data);
  },

  async deleteSuplemento(id: number): Promise<void> {
    return apiClient.delete<void>(`/suplementos/${id}`);
  }
};

export const facturasService = {
  async getFacturas(
    skip = 0,
    limit = 100,
    tipo: "FACTURA" | "PREFACTURA" = "FACTURA",
  ): Promise<FacturaWithDetails[]> {
    return apiClient.get<FacturaWithDetails[]>(
      `/facturas?skip=${skip}&limit=${limit}&tipo=${tipo}`,
    );
  },

  async getFacturasByContrato(
    contratoId: number,
    tipo: "FACTURA" | "PREFACTURA" = "FACTURA",
  ): Promise<FacturaWithDetails[]> {
    return apiClient.get<FacturaWithDetails[]>(
      `/facturas/contrato/${contratoId}?tipo=${tipo}`,
    );
  },

  async getProductosByFactura(facturaId: number): Promise<ProductoConCantidad[]> {
    return apiClient.get<ProductoConCantidad[]>(`/productos/factura/${facturaId}`);
  },

  async getFactura(id: number): Promise<FacturaWithDetails> {
    return apiClient.get<FacturaWithDetails>(`/facturas/${id}`);
  },

  async createFactura(data: FacturaCreate): Promise<FacturaWithDetails> {
    return apiClient.post<FacturaWithDetails>('/facturas', data);
  },

  async updateFactura(id: number, data: FacturaUpdate): Promise<FacturaWithDetails> {
    return apiClient.put<FacturaWithDetails>(`/facturas/${id}`, data);
  },

  async deleteFactura(id: number): Promise<void> {
    return apiClient.delete<void>(`/facturas/${id}`);
  },

  async rectificarFactura(id: number, data: { importe: string; motivo: string; clave_idempotencia: string }): Promise<unknown> {
    return apiClient.post(`/facturas/${id}/rectificaciones`, data);
  },

  async historialFactura(id: number): Promise<Array<{ id_auditoria: number; evento: string; motivo: string; creado_en: string; id_usuario: number; valores_anteriores?: Record<string, unknown>; valores_nuevos?: Record<string, unknown> }>> {
    return apiClient.get(`/facturas/${id}/historial`);
  },
  async versionesFactura(id: number): Promise<Array<Record<string, any>>> {
    return apiClient.get(`/facturas/${id}/versiones`);
  },
  async compararVersionesFactura(id: number, desde: number, hasta: number): Promise<Record<string, any>> {
    return apiClient.get(`/facturas/${id}/versiones/comparar?desde=${desde}&hasta=${hasta}`);
  },

  async aprobarFactura(id: number): Promise<FacturaWithDetails> {
    return apiClient.post<FacturaWithDetails>(`/facturas/${id}/aprobar`, {});
  }
};

export const ofertasTiendaService = {
  async getOfertas(
    skip = 0,
    limit = 100,
    estado?: string,
    onTotal?: (t: number | null) => void,
  ): Promise<OfertaTiendaWithDetails[]> {
    const filtroEstado = estado ? `&estado=${estado}` : '';
    return apiClient.get<OfertaTiendaWithDetails[]>(
      `/ofertas-tienda?skip=${skip}&limit=${limit}${filtroEstado}`,
      undefined,
      captureTotal(onTotal),
    );
  },

  async getOfertasByContrato(
    contratoId: number,
    estado?: string,
  ): Promise<OfertaTiendaWithDetails[]> {
    const filtroEstado = estado ? `?estado=${estado}` : '';
    return apiClient.get<OfertaTiendaWithDetails[]>(
      `/ofertas-tienda/contrato/${contratoId}${filtroEstado}`,
    );
  },

  async getOferta(id: number): Promise<OfertaTiendaWithDetails> {
    return apiClient.get<OfertaTiendaWithDetails>(`/ofertas-tienda/${id}`);
  },

  async createOferta(data: OfertaTiendaCreate): Promise<OfertaTiendaWithDetails> {
    return apiClient.post<OfertaTiendaWithDetails>('/ofertas-tienda', data);
  },

  async updateOferta(id: number, data: OfertaTiendaUpdate): Promise<OfertaTiendaWithDetails> {
    return apiClient.put<OfertaTiendaWithDetails>(`/ofertas-tienda/${id}`, data);
  },

  async deleteOferta(id: number): Promise<void> {
    return apiClient.delete<void>(`/ofertas-tienda/${id}`);
  },

  async convertirOferta(
    id: number,
    tipo: "FACTURA" | "PREFACTURA" = "FACTURA",
  ): Promise<FacturaWithDetails> {
    return apiClient.post<FacturaWithDetails>(
      `/ofertas-tienda/${id}/convertir?tipo=${tipo}`,
      {},
    );
  }
};



export const serviciosProyectoService = {
  async getServicios(skip = 0, limit = 100, onTotal?: (t: number | null) => void, search?: string): Promise<Servicio[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (search) params.set('search', search);
    return apiClient.get<Servicio[]>(`/servicios?${params}`, undefined, captureTotal(onTotal));
  },
  async createServicio(data: ServicioCreate): Promise<Servicio> {
    return apiClient.post<Servicio>('/servicios', data);
  },
  async updateServicio(id: number, data: ServicioUpdate): Promise<Servicio> {
    return apiClient.put<Servicio>(`/servicios/${id}`, data);
  },
  async deleteServicio(id: number): Promise<void> {
    return apiClient.delete<void>(`/servicios/${id}`);
  }
};

export const proyectosServicioService = {
  async getProyectosServicio(
    skip = 0,
    limit = 100,
    onTotal?: (total: number | null) => void,
    filtros?: { estado?: string; search?: string; no_confirmadas?: boolean; aprobado?: boolean }
  ): Promise<ProyectoServicio[]> {
    const qs = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (filtros?.estado) qs.set('estado', filtros.estado);
    if (filtros?.no_confirmadas !== undefined) qs.set('no_confirmadas', String(filtros.no_confirmadas));
    if (filtros?.aprobado !== undefined) qs.set('aprobado', String(filtros.aprobado));
    if (filtros?.search) qs.set('search', filtros.search);
    return apiClient.get<ProyectoServicio[]>(
      `/proyectos-servicio?${qs.toString()}`,
      undefined,
      captureTotal(onTotal),
    );
  },
  async getProyectoServicio(id: number): Promise<ProyectoServicio> {
    return apiClient.get<ProyectoServicio>(`/proyectos-servicio/${id}`);
  },
  async getProyectosServicioByCliente(clienteId: number): Promise<ProyectoServicio[]> {
    return apiClient.get<ProyectoServicio[]>(`/proyectos-servicio/cliente/${clienteId}`);
  },
  async getProyectosServicioByContrato(contratoId: number): Promise<ProyectoServicio[]> {
    return apiClient.get<ProyectoServicio[]>(`/proyectos-servicio/contrato/${contratoId}`);
  },
  async createProyectoServicio(data: ProyectoServicioCreate): Promise<ProyectoServicio> {
    return apiClient.post<ProyectoServicio>('/proyectos-servicio', data);
  },
  async updateProyectoServicio(id: number, data: ProyectoServicioUpdate): Promise<ProyectoServicio> {
    return apiClient.put<ProyectoServicio>(`/proyectos-servicio/${id}`, data);
  },
  async deleteProyectoServicio(id: number): Promise<void> {
    return apiClient.delete<void>(`/proyectos-servicio/${id}`);
  },
  async confirmarProyectoServicio(id: number): Promise<ProyectoServicio> {
    return apiClient.post<ProyectoServicio>(`/proyectos-servicio/${id}/confirmar`);
  },
  async asignarContratoProyectoServicio(
    id: number,
    data: { id_contrato: number; id_suplemento?: number },
  ): Promise<ProyectoServicio> {
    return apiClient.post<ProyectoServicio>(`/proyectos-servicio/${id}/asignar-contrato`, data);
  }
};

export const etapasProyectoService = {
  async getAllEtapas(skip = 0, limit = 100): Promise<Etapa[]> {
    return apiClient.get<Etapa[]>(`/etapas?skip=${skip}&limit=${limit}`);
  },
  async getEtapasByProyecto(proyectoId: number): Promise<Etapa[]> {
    return apiClient.get<Etapa[]>(`/etapas/proyecto/${proyectoId}`);
  },
  async getEtapasByProyectoPaginado(proyectoId: number, skip = 0, limit = 100, search?: string, onTotal?: (t: number | null) => void): Promise<Etapa[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (search) params.set('search', search);
    return apiClient.get<Etapa[]>(`/etapas/proyecto/${proyectoId}/paginado?${params.toString()}`, undefined, captureTotal(onTotal));
  },
  async getEtapa(id: number): Promise<Etapa> {
    return apiClient.get<Etapa>(`/etapas/${id}`);
  },
  async createEtapa(data: EtapaCreate): Promise<Etapa> {
    return apiClient.post<Etapa>('/etapas', data);
  },
  async updateEtapa(id: number, data: EtapaUpdate): Promise<Etapa> {
    return apiClient.put<Etapa>(`/etapas/${id}`, data);
  },
  async concluirTrabajo(id: number, motivo: string): Promise<Etapa> {
    return apiClient.post<Etapa>(`/etapas/${id}/concluir-trabajo?motivo=${encodeURIComponent(motivo)}`, {});
  },
  async deleteEtapa(id: number): Promise<void> {
    return apiClient.delete<void>(`/etapas/${id}`);
  }
};

export const tareasEtapaService = {
  async getTareasByEtapa(etapaId: number): Promise<TareaEtapa[]> {
    return apiClient.get<TareaEtapa[]>(`/tareas-etapa/etapa/${etapaId}`);
  },
  async createTareaEtapa(data: TareaEtapaCreate): Promise<TareaEtapa> {
    return apiClient.post<TareaEtapa>('/tareas-etapa', data);
  },
  async updateTareaEtapa(id: number, data: TareaEtapaUpdate): Promise<TareaEtapa> {
    return apiClient.put<TareaEtapa>(`/tareas-etapa/${id}`, data);
  },
  async deleteTareaEtapa(id: number): Promise<void> {
    return apiClient.delete<void>(`/tareas-etapa/${id}`);
  }
};

export const personaEtapaService = {
  async getPersonasByEtapa(etapaId: number): Promise<PersonaEtapa[]> {
    return apiClient.get<PersonaEtapa[]>(`/persona-etapa/etapa/${etapaId}`);
  },
  async getClientesByEtapa(etapaId: number, skip = 0, limit = 100, search?: string, onTotal?: (t: number | null) => void): Promise<Cliente[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (search) params.set('search', search);
    return apiClient.get<Cliente[]>(`/persona-etapa/etapa/${etapaId}/clientes?${params.toString()}`, undefined, captureTotal(onTotal));
  },
  async createPersonaEtapa(data: PersonaEtapaCreate): Promise<PersonaEtapa> {
    return apiClient.post<PersonaEtapa>('/persona-etapa', data);
  },
  async updatePersonaEtapa(
    etapaId: number,
    personaId: number,
    monedaId: number,
    data: { id_persona?: number; cobro?: number; por_cobrar?: number; liquidada?: boolean },
  ): Promise<PersonaEtapa> {
    return apiClient.put<PersonaEtapa>(`/persona-etapa/${etapaId}/${personaId}/${monedaId}`, data);
  },
  async deletePersonaEtapa(etapaId: number, personaId: number): Promise<void> {
    return apiClient.delete<void>(`/persona-etapa/${etapaId}/${personaId}`);
  }
};

export const facturasServicioService = {
  async getFacturasServicio(skip = 0, limit = 100, onTotal?: (t: number | null) => void, search?: string): Promise<FacturaServicio[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (search) params.set('search', search);
    return apiClient.get<FacturaServicio[]>(`/facturas-servicio?${params}`, undefined, captureTotal(onTotal));
  },
  async getFacturaServicio(id: number): Promise<FacturaServicio> {
    return apiClient.get<FacturaServicio>(`/facturas-servicio/${id}`);
  },
  async getFacturasByEtapa(etapaId: number): Promise<FacturaServicio[]> {
    return apiClient.get<FacturaServicio[]>(`/facturas-servicio/etapa/${etapaId}`);
  },
  async createFacturaServicio(data: FacturaServicioCreate): Promise<FacturaServicio> {
    return apiClient.post<FacturaServicio>('/facturas-servicio', data);
  },
  async updateFacturaServicio(id: number, data: FacturaServicioUpdate): Promise<FacturaServicio> {
    return apiClient.put<FacturaServicio>(`/facturas-servicio/${id}`, data);
  },
  async deleteFacturaServicio(id: number): Promise<void> {
    return apiClient.delete<void>(`/facturas-servicio/${id}`);
  },
  async validarPagoEtapa(etapaId: number): Promise<FacturaPagoValidacion> {
    return apiClient.get<FacturaPagoValidacion>(`/facturas-servicio/etapa/${etapaId}/validar-pago`);
  },
  async getItemsByFactura(facturaId: number): Promise<ItemFacturaServicio[]> {
    return apiClient.get<ItemFacturaServicio[]>(`/facturas-servicio/${facturaId}/items`);
  },
  async getFacturaWithItems(facturaId: number): Promise<any> {
    return apiClient.get<any>(`/facturas-servicio/${facturaId}/with-items`);
  },
  async aprobarFacturaServicio(id: number): Promise<FacturaServicio> {
    return apiClient.post<FacturaServicio>(`/facturas-servicio/${id}/aprobar`, {});
  },
  async versionesFacturaServicio(id: number): Promise<Array<Record<string, any>>> {
    return apiClient.get(`/facturas-servicio/${id}/versiones`);
  },
  async compararVersionesFacturaServicio(id: number, desde: number, hasta: number): Promise<Record<string, any>> {
    return apiClient.get(`/facturas-servicio/${id}/versiones/comparar?desde=${desde}&hasta=${hasta}`);
  }
};

export const ofertasService = {
  async getOfertas(skip = 0, limit = 100, estado?: string, onTotal?: (t: number | null) => void, search?: string): Promise<Oferta[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (estado) params.append('estado', estado);
    if (search) params.append('search', search);
    return apiClient.get<Oferta[]>(`/ofertas?${params.toString()}`, undefined, captureTotal(onTotal));
  },
  async getOferta(id: number): Promise<Oferta> {
    return apiClient.get<Oferta>(`/ofertas/${id}`);
  },
  async getOfertasByEtapa(etapaId: number): Promise<Oferta[]> {
    return apiClient.get<Oferta[]>(`/ofertas/etapa/${etapaId}`);
  },
  async createOferta(data: OfertaCreate): Promise<Oferta> {
    return apiClient.post<Oferta>('/ofertas', data);
  },
  async updateOferta(id: number, data: OfertaUpdate): Promise<Oferta> {
    return apiClient.put<Oferta>(`/ofertas/${id}`, data);
  },
  async deleteOferta(id: number): Promise<void> {
    return apiClient.delete<void>(`/ofertas/${id}`);
  },
  async getItemsByOferta(ofertaId: number): Promise<ItemOferta[]> {
    return apiClient.get<ItemOferta[]>(`/ofertas/${ofertaId}/items`);
  },
  async getOfertaWithItems(ofertaId: number): Promise<any> {
    return apiClient.get<any>(`/ofertas/${ofertaId}/with-items`);
  },
  async confirmarOferta(id: number, tipo: 'FACTURA' | 'PREFACTURA' = 'FACTURA'): Promise<FacturaServicio> {
    return apiClient.post<FacturaServicio>(`/ofertas/${id}/confirmar`, { tipo });
  },
  async aceptarOferta(id: number, motivo?: string): Promise<Oferta> {
    const query = motivo ? `?motivo=${encodeURIComponent(motivo)}` : '';
    return apiClient.post<Oferta>(`/ofertas/${id}/aceptar${query}`, {});
  },
  async crearNuevaVersionOferta(id: number, data: OfertaUpdate): Promise<Oferta> {
    return apiClient.post<Oferta>(`/ofertas/${id}/nueva-version`, data);
  },
  async rechazarOferta(id: number, motivo: string): Promise<Oferta> {
    return apiClient.post<Oferta>(`/ofertas/${id}/rechazar?motivo=${encodeURIComponent(motivo)}`, {});
  },
  async obtenerAuditoriaDocumental(entidadTipo: string, entidadId: number): Promise<AuditoriaDocumental[]> {
    return apiClient.get<AuditoriaDocumental[]>(`/ofertas/auditoria/${encodeURIComponent(entidadTipo)}/${entidadId}`);
  }
};



import type { Certificacion, CertificacionCreate, CertificacionUpdate } from '../types/servicio';

export const certificacionesService = {
  async getCertificaciones(skip = 0, limit = 100, onTotal?: (t: number | null) => void): Promise<Certificacion[]> {
    return apiClient.get<Certificacion[]>(`/certificaciones?skip=${skip}&limit=${limit}`, undefined, captureTotal(onTotal));
  },
  async getCertificacion(id: number): Promise<Certificacion> {
    return apiClient.get<Certificacion>(`/certificaciones/${id}`);
  },
  async getCertificacionesByEtapa(idEtapa: number): Promise<Certificacion[]> {
    return apiClient.get<Certificacion[]>(`/certificaciones/etapa/${idEtapa}`);
  },
  async createCertificacion(data: CertificacionCreate): Promise<Certificacion> {
    return apiClient.post<Certificacion>('/certificaciones', data);
  },
  async updateCertificacion(id: number, data: CertificacionUpdate): Promise<Certificacion> {
    return apiClient.put<Certificacion>(`/certificaciones/${id}`, data);
  },
  async deleteCertificacion(id: number): Promise<void> {
    return apiClient.delete<void>(`/certificaciones/${id}`);
  }
};

export const personaLiquidacionService = {
  async getLiquidaciones(skip = 0, limit = 100, onTotal?: (t: number | null) => void, search?: string): Promise<PersonaLiquidacion[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (search) params.set('search', search);
    return apiClient.get<PersonaLiquidacion[]>(`/persona-liquidacion?${params}`, undefined, captureTotal(onTotal));
  },
  async getLiquidacion(id: number): Promise<PersonaLiquidacion> {
    return apiClient.get<PersonaLiquidacion>(`/persona-liquidacion/${id}`);
  },
  async createLiquidacion(data: PersonaLiquidacionInput): Promise<PersonaLiquidacion> {
    return apiClient.post<PersonaLiquidacion>('/persona-liquidacion', data);
  },
  async updateLiquidacion(id: number, data: PersonaLiquidacionInputUpdate): Promise<PersonaLiquidacion> {
    return apiClient.put<PersonaLiquidacion>(`/persona-liquidacion/${id}`, data);
  },
  async deleteLiquidacion(id: number): Promise<void> {
    return apiClient.delete<void>(`/persona-liquidacion/${id}`);
  },
  async confirmarLiquidacion(id: number, data: {
    devengado?: number;
    porcentaje_agencia?: number;
    tributario?: number;
    comision_bancaria?: number;
    gasto_empresa?: number;
    observaciones?: string;
    doc_pago_liquidacion?: string;
  }): Promise<PersonaLiquidacion> {
    return apiClient.post<PersonaLiquidacion>(`/persona-liquidacion/${id}/confirmar`, data);
  },
  async validarLiquidar(idEtapa: number, idPersona: number, idMoneda?: number): Promise<PersonaLiquidacionValidacion> {
    const query = idMoneda ? `?id_moneda=${idMoneda}` : '';
    return apiClient.get<PersonaLiquidacionValidacion>(`/persona-liquidacion/validar/${idEtapa}/${idPersona}${query}`);
  },
  async getLiquidacionesByEtapaPersona(idEtapa: number, idPersona: number): Promise<PersonaLiquidacion[]> {
    return apiClient.get<PersonaLiquidacion[]>(`/persona-liquidacion/etapa/${idEtapa}/persona/${idPersona}`);
  },
  async getLiquidacionesByPersona(idPersona: number): Promise<PersonaLiquidacion[]> {
    return apiClient.get<PersonaLiquidacion[]>(`/persona-liquidacion/persona/${idPersona}`);
  },
  async getDisponibleLiquidar(idEtapa: number, idPersona: number, idMoneda?: number): Promise<{ disponible: number }> {
    const params = new URLSearchParams({ id_etapa: String(idEtapa), id_persona: String(idPersona) });
    if (idMoneda) params.set('id_moneda', String(idMoneda));
    return apiClient.get<{ disponible: number }>(`/persona-liquidacion/disponible?${params.toString()}`);
  }
};

export const ventasEfectivoService = {
  async getVentasEfectivo(skip = 0, limit = 100, onTotal?: (t: number | null) => void, search?: string): Promise<VentaEfectivoWithDetails[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (search) params.set('search', search);
    return apiClient.get<VentaEfectivoWithDetails[]>(`/ventas-efectivo?${params}`, undefined, captureTotal(onTotal));
  },

  async getVentaEfectivo(id: number): Promise<VentaEfectivoWithDetails> {
    return apiClient.get<VentaEfectivoWithDetails>(`/ventas-efectivo/${id}`);
  },

  async createVentaEfectivo(data: VentaEfectivoCreate): Promise<VentaEfectivoWithDetails> {
    return apiClient.post<VentaEfectivoWithDetails>('/ventas-efectivo', data);
  },

  async updateVentaEfectivo(id: number, data: VentaEfectivoUpdate): Promise<VentaEfectivoWithDetails> {
    return apiClient.put<VentaEfectivoWithDetails>(`/ventas-efectivo/${id}`, data);
  },

  async deleteVentaEfectivo(id: number): Promise<void> {
    return apiClient.delete<void>(`/ventas-efectivo/${id}`);
  }
};

export const configuracionService = configService;

export const provinciaService = {
  async getProvincias(): Promise<any[]> {
    return apiClient.get<any[]>('/dependencias/ubicaciones/provincias');
  }
};

export const municipioService = {
  async getMunicipios(provinciaId: number): Promise<any[]> {
    return apiClient.get<any[]>(`/dependencias/ubicaciones/municipios?provincia_id=${provinciaId}`);
  }
};

export const tipoConvenioService = {
  async getTiposConvenio(): Promise<any[]> {
    return apiClient.get<any[]>('/configuracion/tipos-convenios');
  }
};

export const tipoEntidadService = {
  async getTiposEntidad(): Promise<TipoEntidad[]> {
    return apiClient.get<TipoEntidad[]>('/tipos-entidad');
  },

  async createTipoEntidad(data: { nombre: string; descripcion?: string }): Promise<TipoEntidad> {
    return apiClient.post<TipoEntidad>('/tipos-entidad', data);
  },

  async updateTipoEntidad(id: number, data: { nombre?: string; descripcion?: string }): Promise<TipoEntidad> {
    return apiClient.put<TipoEntidad>(`/tipos-entidad/${id}`, data);
  },

  async deleteTipoEntidad(id: number): Promise<void> {
    await apiClient.delete<void>(`/tipos-entidad/${id}`);
  }
};

export interface ProductosEnLiquidacion {
  id_producto_en_liquidacion: number;
  codigo: string;
  id_producto: number;
  cantidad: number;
  precio: number;
  id_moneda: number;
  tipo_compra: 'FACTURA' | 'VENTA_EFECTIVO' | 'ANEXO';
  id_factura?: number;
  id_venta_efectivo?: number;
  id_anexo?: number;
  liquidada: boolean;
  fecha: string;
  fecha_liquidacion?: string;
  producto?: any;
  moneda?: any;
  anexo?: { id_anexo: number; nombre_anexo: string };
  producto_nombre?: string;
  cantidad_original?: number;
  cantidad_liquidada?: number;
}

export interface ProductosEnLiquidacionCreate {
  id_producto: number;
  cantidad: number;
  precio: number;
  id_moneda: number;
  tipo_compra: 'FACTURA' | 'VENTA_EFECTIVO' | 'ANEXO';
  id_factura?: number;
  id_venta_efectivo?: number;
  id_anexo?: number;
}

export const productosEnLiquidacionService = {
  async getProductosEnLiquidacion(skip = 0, limit = 100, clienteId?: number, onTotal?: (t: number | null) => void, search?: string): Promise<ProductosEnLiquidacion[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (clienteId) params.set('cliente_id', String(clienteId));
    if (search) params.set('search', search);
    return apiClient.get<ProductosEnLiquidacion[]>(`/productos-en-liquidacion?${params}`, undefined, captureTotal(onTotal));
  },

  async getProductosEnLiquidacionPendientes(skip = 0, limit = 100, clienteId?: number, onTotal?: (t: number | null) => void, search?: string): Promise<ProductosEnLiquidacion[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (clienteId) params.set('cliente_id', String(clienteId));
    if (search) params.set('search', search);
    return apiClient.get<ProductosEnLiquidacion[]>(`/productos-en-liquidacion/pendientes?${params}`, undefined, captureTotal(onTotal));
  },

  async getProductosEnLiquidacionLiquidadas(skip = 0, limit = 100, clienteId?: number, onTotal?: (t: number | null) => void, search?: string): Promise<ProductosEnLiquidacion[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (clienteId) params.set('cliente_id', String(clienteId));
    if (search) params.set('search', search);
    return apiClient.get<ProductosEnLiquidacion[]>(`/productos-en-liquidacion/liquidadas?${params}`, undefined, captureTotal(onTotal));
  },

  async getProductoEnLiquidacion(id: number): Promise<ProductosEnLiquidacion> {
    return apiClient.get<ProductosEnLiquidacion>(`/productos-en-liquidacion/${id}`);
  },

  async createProductoEnLiquidacion(data: ProductosEnLiquidacionCreate): Promise<ProductosEnLiquidacion> {
    return apiClient.post<ProductosEnLiquidacion>('/productos-en-liquidacion', data);
  },

  async updateProductoEnLiquidacion(id: number, data: Partial<ProductosEnLiquidacionCreate>): Promise<ProductosEnLiquidacion> {
    return apiClient.put<ProductosEnLiquidacion>(`/productos-en-liquidacion/${id}`, data);
  },

  async deleteProducto(id: number): Promise<void> {
    return apiClient.delete<void>(`/productos-en-liquidacion/${id}`);
  },

  async liquidarProducto(id: number): Promise<ProductosEnLiquidacion> {
    return apiClient.post<ProductosEnLiquidacion>(`/productos-en-liquidacion/${id}/liquidar`, {});
  },
};

export interface Liquidacion {
  id_liquidacion: number;
  codigo: string;
  id_cliente: number;
  id_convenio?: number;
  id_anexo?: number;
  id_moneda: number;
  liquidada: boolean;
  fecha_emision: string;
  fecha_liquidacion?: string;
  observaciones?: string;
  devengado: number;
  tributario: number;
  comision_bancaria: number;
  gasto_empresa: number;
  importe: number;
  neto_pagar: number;
  comision_gestion_porcentaje: number;
  comision_gestion_importe: number;
  tributario_monto: number;
  tipo_pago: string;
  cliente?: any;
  moneda?: any;
  productos_en_liquidacion?: ProductosEnLiquidacion[];
  convenio?: any;
  anexo?: any;
}

export interface LiquidacionCreate {
  id_cliente: number;
  id_convenio?: number;
  id_anexo?: number;
  id_moneda: number;
  devengado?: number;
  tributario?: number;
  comision_bancaria?: number;
  gasto_empresa?: number;
  tipo_pago?: string;
  observaciones?: string;
  producto_ids: number[];
  comision_gestion_porcentaje?: number;
}

export interface LiquidacionConfirmar {
  tipo_pago?: string;
  devengado?: number;
  tributario?: number;
  comision_bancaria?: number;
  gasto_empresa?: number;
  observaciones?: string;
  comision_gestion_porcentaje?: number;
}

export const liquidacionService = {
  async getLiquidaciones(skip = 0, limit = 100, clienteId?: number, onTotal?: (t: number | null) => void, search?: string): Promise<Liquidacion[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (clienteId) params.set('cliente_id', String(clienteId));
    if (search) params.set('search', search);
    return apiClient.get<Liquidacion[]>(`/liquidaciones?${params}`, undefined, captureTotal(onTotal));
  },

  async getLiquidacionesPendientes(skip = 0, limit = 100, clienteId?: number, onTotal?: (t: number | null) => void, search?: string): Promise<Liquidacion[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (clienteId) params.set('cliente_id', String(clienteId));
    if (search) params.set('search', search);
    return apiClient.get<Liquidacion[]>(`/liquidaciones/pendientes?${params}`, undefined, captureTotal(onTotal));
  },

  async getLiquidacionesLiquidadas(skip = 0, limit = 100, clienteId?: number, onTotal?: (t: number | null) => void, search?: string): Promise<Liquidacion[]> {
    const params = new URLSearchParams({ skip: String(skip), limit: String(limit) });
    if (clienteId) params.set('cliente_id', String(clienteId));
    if (search) params.set('search', search);
    return apiClient.get<Liquidacion[]>(`/liquidaciones/liquidadas?${params}`, undefined, captureTotal(onTotal));
  },

  async getLiquidacion(id: number): Promise<Liquidacion> {
    return apiClient.get<Liquidacion>(`/liquidaciones/${id}`);
  },

  async getLiquidacionesByCliente(clienteId: number): Promise<Liquidacion[]> {
    return apiClient.get<Liquidacion[]>(`/liquidaciones/cliente/${clienteId}`);
  },

  async getProductosPendientesByCliente(clienteId: number, anexoId?: number, monedaId?: number): Promise<ProductosEnLiquidacion[]> {
    const params = new URLSearchParams();
    if (anexoId) params.set('anexo_id', String(anexoId));
    if (monedaId) params.set('moneda_id', String(monedaId));
    const query = params.toString();
    const url = `/liquidaciones/productos-pendientes/cliente/${clienteId}${query ? `?${query}` : ''}`;
    return apiClient.get<ProductosEnLiquidacion[]>(url);
  },

  async getItemsAnexoConEstado(clienteId: number, anexoId?: number, monedaId?: number): Promise<any[]> {
    const params = new URLSearchParams();
    if (anexoId) params.set('anexo_id', String(anexoId));
    if (monedaId) params.set('moneda_id', String(monedaId));
    const query = params.toString();
    const url = `/liquidaciones/productos-anexo/cliente/${clienteId}${query ? `?${query}` : ''}`;
    return apiClient.get<any[]>(url);
  },

  async createLiquidacion(data: LiquidacionCreate): Promise<Liquidacion> {
    return apiClient.post<Liquidacion>('/liquidaciones', data);
  },

  async updateLiquidacion(id: number, data: Partial<LiquidacionCreate>): Promise<Liquidacion> {
    return apiClient.put<Liquidacion>(`/liquidaciones/${id}`, data);
  },

  async confirmarLiquidacion(id: number, data: LiquidacionConfirmar): Promise<Liquidacion> {
    return apiClient.post<Liquidacion>(`/liquidaciones/${id}/confirmar`, data);
  },

  async deleteLiquidacion(id: number): Promise<void> {
    return apiClient.delete<void>(`/liquidaciones/${id}`);
  },

  async aprobarLiquidacion(id: number): Promise<{ success: boolean; message: string }> {
    return apiClient.patch<{ success: boolean; message: string }>(`/liquidaciones/${id}/aprobar`, {});
  },
};

export type {
  Cliente,
  ClienteCreate,
  ClienteUpdate,
  ClienteWithVentas,
  ClienteNatural,
  ClienteNaturalCreate,
  ClienteJuridica,
  ClienteJuridicaCreate,
  ClienteTCP,
  ClienteTCPCreate,
  Anexo,
  Moneda,
  MonedaCreate,
  MonedaUpdate,
  Convenio,
  Dependencia,
  Cuenta,
  TipoEntidad,
  TipoMovimiento,
  Servicio,
  ServicioCreate,
  ServicioUpdate,
  ProyectoServicio,
  ProyectoServicioCreate,
  ProyectoServicioUpdate,
  Etapa,
  EtapaCreate,
  EtapaUpdate,
  TareaEtapa,
  TareaEtapaCreate,
  TareaEtapaUpdate,
  PersonaEtapa,
  PersonaEtapaCreate,
  FacturaServicio,
  FacturaServicioCreate,
  FacturaServicioUpdate,
  PersonaLiquidacion,
  PersonaLiquidacionCreate,
  PersonaLiquidacionUpdate,
};

export const existenciaService = {
  async getExistenciasPorAnexo(idAnexo: number): Promise<any[]> {
    return apiClient.get<any[]>(`/existencias/anexo/${idAnexo}`);
  },

  async getExistenciasPorDependencia(idDependencia: number): Promise<any[]> {
    return apiClient.get<any[]>(`/existencias/dependencia/${idDependencia}`);
  },

  async getExistenciasHibridas(idDependencia?: number, idAnexo?: number): Promise<any[]> {
    const params = new URLSearchParams();
    if (idDependencia) params.append('id_dependencia', idDependencia.toString());
    if (idAnexo) params.append('id_anexo', idAnexo.toString());
    const query = params.toString() ? `?${params.toString()}` : '';
    return apiClient.get<any[]>(`/existencias/hibridas${query}`);
  },

  async getExistenciaProducto(idProducto: number, idDependencia?: number, idAnexo?: number): Promise<any> {
    const params = new URLSearchParams();
    if (idDependencia) params.append('id_dependencia', idDependencia.toString());
    if (idAnexo) params.append('id_anexo', idAnexo.toString());
    const query = params.toString() ? `?${params.toString()}` : '';
    return apiClient.get<any>(`/existencias/producto/${idProducto}${query}`);
  },

  async validarDisponibilidad(idProducto: number, cantidad: number, idDependencia?: number, idAnexo?: number): Promise<any> {
    return apiClient.post<any>('/existencias/validar', {
      id_producto: idProducto,
      cantidad,
      id_dependencia: idDependencia,
      id_anexo: idAnexo
    });
  },

  async validarMultiple(productos: {id_producto: number, cantidad: number}[], idDependencia?: number, idAnexo?: number): Promise<any> {
    return apiClient.post<any>('/existencias/validar-multiples', {
      productos,
      id_dependencia: idDependencia,
      id_anexo: idAnexo
    });
  },

  async getResumen(idDependencia?: number): Promise<any> {
    const query = idDependencia ? `?id_dependencia=${idDependencia}` : '';
    return apiClient.get<any>(`/existencias/resumen${query}`);
  },
};
export const fichasTarifasService = {
  async getTarifas(params?: { search?: string; skip?: number; limit?: number }): Promise<FichaTarifa[]> {
    const query = new URLSearchParams();
    if (params?.search) query.append('search', params.search);
    query.append('skip', String(params?.skip ?? 0));
    query.append('limit', String(params?.limit ?? 200));
    return apiClient.get<FichaTarifa[]>(`/fichas-tarifas?${query.toString()}`);
  },

  async getTarifa(id: number): Promise<FichaTarifa> {
    return apiClient.get<FichaTarifa>(`/fichas-tarifas/${id}`);
  },

  async createTarifa(data: FichaTarifaInput): Promise<FichaTarifa> {
    return apiClient.post<FichaTarifa>('/fichas-tarifas', data);
  },

  async updateTarifa(id: number, data: Partial<FichaTarifaInput>): Promise<FichaTarifa> {
    return apiClient.put<FichaTarifa>(`/fichas-tarifas/${id}`, data);
  },

  async deleteTarifa(id: number): Promise<void> {
    return apiClient.delete<void>(`/fichas-tarifas/${id}`);
  },
};

export const fichasCostoService = {
  async getFichas(params?: {
    id_producto?: number;
    search?: string;
    skip?: number;
    limit?: number;
  }): Promise<FichaCostoRead[]> {
    const query = new URLSearchParams();
    if (params?.id_producto) query.append('id_producto', String(params.id_producto));
    if (params?.search) query.append('search', params.search);
    query.append('skip', String(params?.skip ?? 0));
    query.append('limit', String(params?.limit ?? 100));
    return apiClient.get<FichaCostoRead[]>(`/fichas-costo?${query.toString()}`);
  },

  async getFicha(id: number): Promise<FichaCostoRead> {
    return apiClient.get<FichaCostoRead>(`/fichas-costo/${id}`);
  },

  async getUltimaPorProducto(idProducto: number): Promise<FichaCostoRead> {
    return apiClient.get<FichaCostoRead>(`/fichas-costo/producto/${idProducto}/ultima`);
  },

  async createFicha(data: FichaCostoInput): Promise<FichaCostoRead> {
    return apiClient.post<FichaCostoRead>('/fichas-costo', data);
  },

  async updateFicha(id: number, data: Partial<FichaCostoInput>): Promise<FichaCostoRead> {
    return apiClient.put<FichaCostoRead>(`/fichas-costo/${id}`, data);
  },

  async deleteFicha(id: number): Promise<void> {
    return apiClient.delete<void>(`/fichas-costo/${id}`);
  },

  // Descarga el documento Excel de la ficha (blob autenticado).
  // Los datos de firmas se solicitan al usuario en el momento de exportar.
  async exportarExcel(
    id: number,
    firmas: { elaborado_por?: string | null; aprobado_por?: string | null; fecha_aprobacion?: string | null }
  ): Promise<{ blob: Blob; nombre: string }> {
    const token = localStorage.getItem('auth_token');
    const base = API_BASE_URL;
    const resp = await fetch(`${base}/fichas-costo/${id}/exportar`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(firmas),
    });
    if (!resp.ok) throw new Error('Error al exportar la ficha');
    const blob = await resp.blob();
    const disp = resp.headers.get('Content-Disposition') || '';
    const m = /filename\*?=(?:"([^"]+)"|([^;]+))/.exec(disp);
    const nombre = (m && (m[1] || m[2])?.replace(/"/g, '').trim()) || `FICHA ${id}.xlsx`;
    return { blob, nombre };
  },

  // Genera el PDF de la ficha (Ficha + Materiales + Mano de obra)
  async exportarPdf(
    id: number,
    firmas: { elaborado_por?: string | null; aprobado_por?: string | null; fecha_aprobacion?: string | null }
  ): Promise<{ blob: Blob; nombre: string }> {
    const token = localStorage.getItem('auth_token');
    const base = API_BASE_URL;
    const resp = await fetch(`${base}/fichas-costo/${id}/exportar-pdf`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(firmas),
    });
    if (!resp.ok) throw new Error('Error al exportar la ficha a PDF');
    const blob = await resp.blob();
    const disp = resp.headers.get('Content-Disposition') || '';
    const m = /filename\*?=(?:"([^"]+)"|([^;]+))/.exec(disp);
    const nombre = (m && (m[1] || m[2])?.replace(/"/g, '').trim()) || `FICHA ${id}.pdf`;
    return { blob, nombre };
  },
};

export const dj08Service = {
  async listarActividades(): Promise<ActividadEconomica[]> {
    return apiClient.get<ActividadEconomica[]>('/dj08/actividades');
  },
  async crearActividad(data: ActividadEconomicaInput): Promise<ActividadEconomica> {
    return apiClient.post<ActividadEconomica>('/dj08/actividades', data);
  },
  async actualizarActividad(id: number, data: ActividadEconomicaInput): Promise<ActividadEconomica> {
    return apiClient.put<ActividadEconomica>(`/dj08/actividades/${id}`, data);
  },
  async eliminarActividad(id: number): Promise<void> {
    return apiClient.delete<void>(`/dj08/actividades/${id}`);
  },

  async listarTributos(): Promise<Tributo[]> {
    return apiClient.get<Tributo[]>('/dj08/tributos');
  },
  async crearTributo(data: TributoInput): Promise<Tributo> {
    return apiClient.post<Tributo>('/dj08/tributos', data);
  },
  async actualizarTributo(id: number, data: TributoInput): Promise<Tributo> {
    return apiClient.put<Tributo>(`/dj08/tributos/${id}`, data);
  },
  async eliminarTributo(id: number): Promise<void> {
    return apiClient.delete<void>(`/dj08/tributos/${id}`);
  },

  async calcular(entrada: DJ08Input): Promise<DJ08Calculado> {
    return apiClient.post<DJ08Calculado>('/dj08/calcular', entrada);
  },

  async listarDeclaraciones(params?: {
    ano_fiscal?: number;
    estado?: string;
  }): Promise<DeclaracionJurada[]> {
    const query = new URLSearchParams();
    if (params?.ano_fiscal) query.append('ano_fiscal', String(params.ano_fiscal));
    if (params?.estado) query.append('estado', params.estado);
    const qs = query.toString();
    return apiClient.get<DeclaracionJurada[]>(`/dj08/declaraciones${qs ? `?${qs}` : ''}`);
  },

  async guardarDeclaracion(entrada: DJ08Input): Promise<DeclaracionJurada> {
    return apiClient.post<DeclaracionJurada>('/dj08/declaraciones', entrada);
  },

  async presentarDeclaracion(id: number): Promise<DeclaracionJurada> {
    return apiClient.put<DeclaracionJurada>(`/dj08/declaraciones/${id}/presentar`, {});
  },

  async eliminarDeclaracion(id: number): Promise<void> {
    return apiClient.delete<void>(`/dj08/declaraciones/${id}`);
  },

  // Descarga el PDF de la declaración (blob autenticado), mismo patrón que fichasCostoService
  async exportarPdf(entrada: DJ08Input): Promise<{ blob: Blob; nombre: string }> {
    const token = localStorage.getItem('auth_token');
    const base = API_BASE_URL;
    const resp = await fetch(`${base}/dj08/exportar-pdf`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(entrada),
    });
    if (!resp.ok) throw new Error('Error al exportar la DJ-08');
    const blob = await resp.blob();
    const disp = resp.headers.get('Content-Disposition') || '';
    const m = /filename\*?=(?:"([^"]+)"|([^;]+))/.exec(disp);
    const nombre = (m && (m[1] || m[2])?.replace(/"/g, '').trim()) || 'DJ08.pdf';
    return { blob, nombre };
  },

  // Re-exporta el PDF de una declaración guardada (desde el snapshot)
  async exportarDeclaracionPdf(id: number): Promise<{ blob: Blob; nombre: string }> {
    const token = localStorage.getItem('auth_token');
    const base = API_BASE_URL;
    const resp = await fetch(`${base}/dj08/declaraciones/${id}/exportar-pdf`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!resp.ok) throw new Error('Error al exportar la declaración');
    const blob = await resp.blob();
    const disp = resp.headers.get('Content-Disposition') || '';
    const m = /filename\*?=(?:"([^"]+)"|([^;]+))/.exec(disp);
    const nombre = (m && (m[1] || m[2])?.replace(/"/g, '').trim()) || `DJ08-${id}.pdf`;
    return { blob, nombre };
  },
};


export const estadoCuentaServiciosService = {
  async consultar(idCliente: number, filtros: {
    fecha_desde?: string;
    fecha_hasta?: string;
    id_moneda?: number;
    situacion?: string;
    tramo_antiguedad?: string;
    tipo_movimiento?: string;
    fecha_corte?: string;
    dias_tramo_1?: number;
    dias_tramo_2?: number;
    dias_tramo_3?: number;
  } = {}): Promise<any> {
    const params = new URLSearchParams();
    Object.entries(filtros).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') params.set(key, String(value));
    });
    const query = params.toString();
    return apiClient.get(
      `/clientes/${idCliente}/estado-cuenta/servicios${query ? `?${query}` : ''}`,
    );
  },
};
