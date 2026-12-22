// Tipos para las entidades de la base de datos

export interface Moneda {
  id_moneda: number;
  nombre: string;
  denominacion: string;
  simbolo: string;
}

export interface Categorias {
  id_categoria: number;
  nombre: string;
  descripcion?: string;
}

export interface Subcategorias {
  id_subcategoria: number;
  id_categoria: number;
  nombre: string;
  descripcion?: string;
  categoria?: Categorias;
}

export interface Productos {
  id_producto: number;
  codigo?: string;
  id_subcategoria: number;
  nombre: string;
  descripcion?: string;
  moneda_compra: number;
  precio_compra: number;
  moneda_venta: number;
  precio_venta: number;
  precio_minimo: number;
  cantidad?: number;
  stock?: number;
  id_anexo?: number;
  id_item_anexo?: number;
  id_dependencia?: number;
  nombre_dependencia?: string;
  nombre_anexo?: string;

  subcategoria?: Subcategorias;
  moneda_compra_rel?: Moneda;
  moneda_venta_rel?: Moneda;
}

export interface Ventas {
  id_venta: number;
  id_anexo: number;
  id_producto: number;
  codigo: string;
  cantidad: number;
  moneda_venta: number;
  monto: number;
  id_transaccion: number;
  id_liquidacion?: number;
  observacion?: string;
  confirmacion: boolean;
  fecha_registro: string;
  producto?: Productos;
  moneda_venta_rel?: Moneda;
}

export interface Movimiento {
  id_movimiento: number;
  id_tipo_movimiento: number;
  id_dependencia: number;
  id_producto: number;
  cantidad: number;
  fecha: string;
  observacion?: string;
  estado: string;
  codigo?: string;
  id_cliente?: number;
  precio_compra?: number;
  id_moneda_compra?: number;
  precio_venta?: number;
  id_moneda_venta?: number;
  tipo_movimiento?: TipoMovimiento;
  producto?: Productos;
  dependencia?: {
    id_dependencia: number;
    nombre: string;
  };
  cliente?: {
    id_cliente: number;
    nombre: string;
    nombre_completo?: string | null;
  };
}

export interface MovimientoCreate {
  id_tipo_movimiento: number;
  id_dependencia: number;
  id_producto: number;
  cantidad: number;
  fecha: string;
  observacion?: string;
  estado?: string;
  codigo?: string;
  id_cliente?: number;
  precio_compra?: number;
  moneda_compra?: number;
  precio_venta?: number;
  moneda_venta?: number;
  id_contrato?: number;
  id_factura?: number;
  id_anexo?: number;
  id_convenio?: number;
}

export interface TipoMovimiento {
  id_tipo_movimiento: number;
  tipo: string;
  factor: number;
}

export interface TipoProveedor {
  id_tipo_proveedor: number;
  nombre: string;
  descripcion?: string;
}

export interface TipoProveedorCreate {
  nombre: string;
  descripcion?: string;
}

export interface TipoProveedorUpdate {
  nombre?: string;
  descripcion?: string;
}

export interface TipoConvenio {
  id_tipo_convenio: number;
  nombre: string;
  descripcion?: string;
}

export interface TipoConvenioCreate {
  nombre: string;
  descripcion?: string;
}

export interface TipoConvenioUpdate {
  nombre?: string;
  descripcion?: string;
}

export interface Especialidad {
  id_especialidad: number;
  nombre: string;
  descripcion?: string | null;
  categoria?: string | null;
  activo: boolean;
  /** Artistas enlazados. Se muestra para no desactivar a ciegas. */
  artistas: number;
}

export interface EspecialidadCreate {
  nombre: string;
  descripcion?: string;
  categoria?: string;
}

export interface EspecialidadUpdate {
  nombre?: string;
  descripcion?: string;
  categoria?: string;
  activo?: boolean;
}

export interface IdentidadBase {
  base_etl: string;
  base_app: string;
  coherente: boolean;
  /** false cuando no se pudo determinar la base del ETL. No bloquea: avisa. */
  verificado: boolean;
  fuente_etl?: string | null;
  fuente_app?: string | null;
  detalle: string[];
}

export interface EstadoMigracion {
  recuentos: Record<string, number>;
  errores_migracion: number;
  revision?: string | null;
  identidad: IdentidadBase;
  operacion_en_curso: boolean;
  /** El volcado se fabrica antes con `--generar-dumps`/`--adoptar`. */
  dump_disponible: boolean;
  dump_ruta?: string | null;
  dump_motivo?: string | null;
}

export interface FaseInforme {
  letra: string;
  titulo: string;
  a_insertar: number;
  detalle: string[];
}

export interface InformeMigracion {
  ok: boolean;
  commit: boolean;
  codigo: number;
  total_a_insertar: number;
  resultado?: string | null;
  fases: FaseInforme[];
  log: string[];
}

export interface ClienteSimple {
  id_cliente: number;
  codigo: string;
  nombre: string;
  nombre_completo?: string;
}

export interface Convenio {
  id_convenio: number;
  codigo_convenio?: string;
  id_cliente: number;
  nombre_convenio: string;
  fecha: string;
  vigencia: string;
  id_tipo_convenio: number;
  cliente?: ClienteSimple;
  tipo_convenio?: TipoConvenio;
}

export interface Anexo {
  id_anexo: number;
  id_convenio: number;
  nombre_anexo: string;
  fecha: string;
  codigo_anexo?: string;
  numero_anexo?: string;
  id_dependencia?: number | null;
  comision?: number;
  dependencia_nombre?: string;
  id_producto?: number | null;
  anexo_convenio?: {
    id_convenio: number;
    nombre_convenio: string;
    codigo_anexo?: string;
  };
  items_anexo?: {
    id_item_anexo: number;
    id_producto: number;
    entrada: number;
    vendido?: number;
    precio_compra: number;
    precio_venta: number;
    id_moneda: number;
    codigo?: string;
    producto?: { id_producto: number; nombre: string; codigo?: string };
    precios?: { id_moneda: number; precio_venta: number; precio_compra?: number }[];
  }[];
}

/** Producto a agregar a un anexo existente durante la edicion. */
export interface AnexoOperacionesProducto {
  id_producto: number;
  entrada: number;
  precio_compra: number;
  precio_venta: number;
  id_moneda: number;
  precios?: { id_moneda: number; precio_venta: number; precio_compra?: number }[];
}

/** Unidades a devolver de un producto ya cargado en el anexo. */
export interface AnexoOperacionesDevolucion {
  id_item_anexo: number;
  cantidad: number;
}

export interface AnexoOperacionesResultado {
  id_item_anexo: number;
  id_movimiento: number;
  codigo?: string;
  id_producto: number;
  entrada?: number;
  cantidad?: number;
  disponible_restante?: number;
}

// Dependencia se importa desde dependencia.ts

export interface DashboardStats {
  total_productos: number;
  total_ventas: number;
  total_movimientos: number;
  total_categorias: number;
  ventas_mes_actual: number;
  productos_stock_bajo: Productos[];
}

export interface ExistenciaHibridaResponse {
  id_producto: number;
  nombre_producto: string;
  codigo?: string;
  cantidad_entrada: number;
  cantidad_salida: number;
  stock: number;
  tipo: string;
}

// Tipos para crear/actualizar
export interface ProductosCreate {
  codigo?: string;
  id_subcategoria: number;
  nombre: string;
  descripcion?: string;
  moneda_compra: number;
  precio_compra: number;
  moneda_venta: number;
  precio_venta: number;
  precio_minimo: number;
}

// Producto con cantidad disponible (para movimientos)
export interface ProductoConCantidad {
  id_producto: number;
  codigo?: string;
  nombre: string;
  descripcion?: string;
  cantidad: number;
  precio_compra?: number;
  precio_venta?: number;
  id_moneda?: number;
  moneda_simbolo?: string;
  moneda_nombre?: string;
  id_anexo?: number;
  id_dependencia?: number;
  nombre_dependencia?: string;
  nombre_anexo?: string;
  id_convenio?: number;
  id_item_anexo?: number;
  precios?: { id_moneda: number; precio_venta: number | null; precio_compra: number | null }[];
}

export interface ProductosUpdate {
  codigo?: string;
  id_subcategoria?: number;
  nombre?: string;
  descripcion?: string;
  moneda_compra?: number;
  precio_compra?: number;
  moneda_venta?: number;
  precio_venta?: number;
  precio_minimo?: number;
}

// Tipo para origen de recepción
export interface OrigenRecepcion {
  codigo: string;
  anio?: number;
  proveedor?: {
    id_cliente: number;
    nombre: string;
  };
  convenio?: {
    id_convenio: number;
    nombre: string;
  };
  anexo?: {
    id_anexo: number;
    nombre: string;
    numero: string;
  };
}

export interface CategoriasCreate {
  nombre: string;
  descripcion?: string;
}

export interface CategoriasUpdate {
  nombre?: string;
  descripcion?: string;
}

// Tipos para Subcategorias
export interface SubcategoriasCreate {
  id_categoria: number;
  nombre: string;
  descripcion?: string;
}

export interface SubcategoriasUpdate {
  id_categoria?: number;
  nombre?: string;
  descripcion?: string;
}

// Re-exportar tipos de ventas.ts
export * from './ventas';

// Re-exportar tipos de dependencia.ts
export * from './dependencia';

// Re-exportar tipos de contrato.ts
export * from './contrato';