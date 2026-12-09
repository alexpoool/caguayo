/**
 * Normaliza el prefijo del teléfono de una dependencia sin reformatear el
 * valor tecleado. El campo es texto libre: sólo se evita anteponer "53"
 * cuando el número ya trae prefijo (+53, 0053 o 53), que era lo que producía
 * valores como "53+5371234567".
 */
export function normalizarTelefono(valor: string): string {
  const telefono = valor.trim();
  if (!telefono) return telefono;
  if (/^(\+53|0053|53)/.test(telefono)) return telefono;
  return `53${telefono}`;
}
