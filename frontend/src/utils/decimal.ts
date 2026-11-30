import Decimal from 'decimal.js';

// Configure for financial precision (default 20 significant digits is fine)
Decimal.set({ precision: 20, rounding: Decimal.ROUND_HALF_UP });

/**
 * Safe decimal multiplication
 */
export const mul = (a: number | string | Decimal, b: number | string | Decimal): Decimal => {
  return new Decimal(a).mul(b);
};

/**
 * Safe decimal addition
 */
export const add = (a: number | string | Decimal, b: number | string | Decimal): Decimal => {
  return new Decimal(a).add(b);
};

/**
 * Safe decimal subtraction
 */
export const sub = (a: number | string | Decimal, b: number | string | Decimal): Decimal => {
  return new Decimal(a).sub(b);
};

/**
 * Safe decimal division
 */
export const div = (a: number | string | Decimal, b: number | string | Decimal): Decimal => {
  return new Decimal(a).div(b);
};

/**
 * Convert a percentage (e.g. 10 for 10%) to a decimal multiplier
 */
export const percentToMultiplier = (percent: number): Decimal => {
  return new Decimal(percent).div(100);
};

/**
 * Format a Decimal to a fixed number of decimal places string
 */
export const roundToTwoDecimals = (value: number | string | Decimal): Decimal => {
  return new Decimal(value).toDecimalPlaces(2, Decimal.ROUND_HALF_UP);
};

export const toFixed = (d: Decimal, places: number = 2): string => {
  return d.toFixed(places);
};

/**
 * Format a business amount or quantity with two decimal places by default.
 */
export const formatCifra = (value: number | string | Decimal | null | undefined, maxDecimals: number = 2): string => {
  if (value === null || value === undefined || value === '') return '0.00';
  const d = new Decimal(value);
  if (d.isNaN()) return '0.00';
  return d.toFixed(maxDecimals);
};

/**
 * Convert a Decimal to a number (for API calls that expect number)
 */
export const toNumber = (d: Decimal): number => {
  return d.toNumber();
};


/**
 * Campos de negocio que el contrato de Caguayo persiste a dos decimales.
 * Los identificadores, códigos y contadores técnicos no forman parte de esta
 * lista y conservan su valor entero.
 */
const BUSINESS_DECIMAL_FIELDS = new Set([
  'cantidad', 'entrada', 'vendido', 'saldo',
  'precio', 'precio_compra', 'precio_venta', 'precio_minimo',
  'precio_unitario', 'precio_acordado', 'precio_ajustado',
  'subtotal', 'total', 'monto', 'monto_total', 'monto_pagado',
  'salario', 'salario_minimo', 'salario_maximo', 'salario_base',
  'salario_neto', 'horas_a_trabajar', 'dias_a_trabajar', 'horas_extras',
  'tasa', 'importe', 'pagado', 'cobro', 'por_cobrar',
  'devengado', 'deducciones', 'bonificaciones', 'impuesto',
  'neto_a_cobrar', 'comision', 'comision_bancaria',
  'comision_gestion_porcentaje', 'comision_gestion_importe',
  'tributario', 'tributario_monto', 'gasto_empresa',
  'ajuste_porciento', 'ajuste_valor',
]);

/**
 * Normaliza campos de negocio antes de serializar una petición. Excluye las
 * rutas y propiedades de Ficha de Costo para preservar su precisión.
 */
export function normalizeBusinessPayload<T>(value: T, endpoint = ''): T {
  if (/(^|[/_-])fichas?([/_-]|$)/i.test(endpoint)) return value;

  const visit = (current: unknown, key?: string): unknown => {
    if (Array.isArray(current)) return current.map((item) => visit(item));
    if (current && typeof current === 'object') {
      return Object.fromEntries(
        Object.entries(current).map(([childKey, childValue]) => [
          childKey,
          /^ficha_/i.test(childKey) ? childValue : visit(childValue, childKey),
        ]),
      );
    }
    if (
      key &&
      BUSINESS_DECIMAL_FIELDS.has(key) &&
      (typeof current === 'number' || typeof current === 'string') &&
      String(current).trim() !== ''
    ) {
      try {
        const decimal = new Decimal(String(current));
        if (decimal.isFinite()) {
          return decimal.toDecimalPlaces(2, Decimal.ROUND_HALF_UP).toFixed(2);
        }
      } catch {
        // El backend debe informar sobre entradas que no sean números válidos.
      }
    }
    return current;
  };

  return visit(value) as T;
}
