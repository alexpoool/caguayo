import { useEffect, useRef, useState } from 'react';
import { facturasService } from '@/services/api';
import { CheckCircle2, Eye, Printer, Receipt, X } from 'lucide-react';
import { Button, ModalOverlay } from '@/shared/ui/components';
import { formatFecha } from '@/utils/fecha';
import { nombreMostrado } from '@/utils/nombre';
import { formatCifra } from '@/utils/decimal';
import type {
  ContratoWithDetails,
  FacturaWithDetails,
  ItemFactura,
} from '@/types/contrato';

interface FacturaDetailModalProps {
  isOpen: boolean;
  factura: FacturaWithDetails | null;
  contrato?: ContratoWithDetails | null;
  onClose: () => void;
  onViewDocument?: (factura: FacturaWithDetails) => void;
  onPrintDocument?: (factura: FacturaWithDetails) => void;
  onAprobar?: (factura: FacturaWithDetails) => void;
  onRectificada?: () => void;
}

const ESTADOS: Record<
  string,
  { label: string; card: string; text: string; sub: string }
> = {
  PENDIENTE: {
    label: 'Pendiente',
    card: 'bg-amber-50 border-amber-100',
    text: 'text-amber-700',
    sub: 'text-amber-600',
  },
  PAGADA: {
    label: 'Pagada',
    card: 'bg-green-50 border-green-100',
    text: 'text-green-700',
    sub: 'text-green-600',
  },
  ANULADA: {
    label: 'Anulada',
    card: 'bg-red-50 border-red-100',
    text: 'text-red-700',
    sub: 'text-red-600',
  },
};

export function FacturaDetailModal({
  isOpen,
  factura,
  contrato,
  onClose,
  onViewDocument,
  onPrintDocument,
  onAprobar,
  onRectificada,
}: FacturaDetailModalProps) {
  const [historial, setHistorial] = useState<Awaited<ReturnType<typeof facturasService.historialFactura>>>([]);
  const [versiones, setVersiones] = useState<Array<Record<string, any>>>([]);
  const [desdeVersion, setDesdeVersion] = useState('');
  const [hastaVersion, setHastaVersion] = useState('');
  const [comparacion, setComparacion] = useState<Record<string, any> | null>(null);
  const [comparando, setComparando] = useState(false);
  const [error, setError] = useState('');
  const [rectificando, setRectificando] = useState(false);
  const [importeNuevo, setImporteNuevo] = useState('');
  const [motivo, setMotivo] = useState('');
  const [guardando, setGuardando] = useState(false);
  const clave = useRef('');
  const idFactura = factura?.id_factura;
  useEffect(() => {
    if (!isOpen || !idFactura) return;
    let activo = true;
    setHistorial([]); setVersiones([]); setComparacion(null); setError(''); setRectificando(false);
    Promise.all([
      facturasService.historialFactura(idFactura),
      facturasService.versionesFactura(idFactura),
    ]).then(([rows, versionesRows]) => {
      if (activo) {
        setHistorial(rows);
        setVersiones(versionesRows);
        if (versionesRows.length >= 2) {
          setDesdeVersion(String(versionesRows[0].numero_version));
          setHastaVersion(String(versionesRows[versionesRows.length - 1].numero_version));
        }
      }
    }).catch(() => { if (activo) setError('No se pudo cargar el historial documental.'); });
    return () => { activo = false; };
  }, [isOpen, idFactura]);

  async function compararVersiones() {
    if (!factura || !desdeVersion || !hastaVersion) return;
    setComparando(true); setError('');
    try {
      const resultado = await facturasService.compararVersionesFactura(
        factura.id_factura, Number(desdeVersion), Number(hastaVersion),
      );
      setComparacion(resultado);
    } catch (e: any) {
      setError(e?.message || 'No se pudieron comparar las versiones.');
    } finally { setComparando(false); }
  }

  async function guardarRectificacion() {
    if (!factura || guardando) return;
    if (!/^\d+(\.\d{1,2})?$/.test(importeNuevo) || !motivo.trim()) {
      setError('Indique un importe válido (máximo dos decimales) y el motivo.');
      return;
    }
    setGuardando(true); setError('');
    try {
      await facturasService.rectificarFactura(factura.id_factura, {
        importe: importeNuevo, motivo: motivo.trim(), clave_idempotencia: clave.current,
      });
      setRectificando(false);
      const rows = await facturasService.historialFactura(factura.id_factura);
      setHistorial(rows);
      onRectificada?.();
    } catch (e: any) {
      setError(e?.message || 'No se pudo rectificar la factura.');
    } finally { setGuardando(false); }
  }
  if (!isOpen || !factura) return null;

  const esPreFactura = (factura.tipo || 'FACTURA').toUpperCase() === 'PREFACTURA';
  const etiqueta = esPreFactura ? 'Pre-factura' : 'Factura';
  const items = factura.items || [];
  const moneda = contrato?.moneda?.simbolo || '';

  const estadoRaw = (factura.estado || 'ACTIVA').toUpperCase();
  const monto = Number(factura.importe_vigente ?? factura.monto ?? 0);
  const pagado = Number(factura.pago_actual || 0);
  const estadoKey =
    estadoRaw === 'ANULADA'
      ? 'ANULADA'
      : monto > 0 && pagado >= monto
        ? 'PAGADA'
        : 'PENDIENTE';
  const estado = ESTADOS[estadoKey];

  return (
    <ModalOverlay isOpen={true} onClose={onClose} ariaLabel={`Detalle de ${etiqueta.toLowerCase()}`}>
      <div className="bg-white shadow-2xl max-w-3xl w-full max-h-[100dvh] overflow-auto animate-scale-in sm:max-h-[90dvh] sm:rounded-2xl">
        {/* Header */}
        <div className={`p-4 md:p-6 border-b border-gray-200 bg-gradient-to-r ${esPreFactura ? 'from-brand-50 to-brand-50' : 'from-brand-50 to-brand-50'}`}>
          <div className="flex flex-wrap items-center justify-between gap-3 gap-4">
            <div className="flex items-center gap-4 min-w-0">
              <div className={`p-3 rounded-xl text-white shadow-lg bg-gradient-to-br ${esPreFactura ? 'from-brand-500 to-brand-600' : 'from-brand-500 to-brand-600'}`}>
                <Receipt className="h-7 w-7" />
              </div>
              <div className="min-w-0">
                <h3 className="text-2xl font-bold text-gray-900 truncate">
                  {etiqueta} {factura.codigo_factura || 'Sin código'}
                </h3>
                <p className="text-sm text-gray-500 truncate">
                  {factura.descripcion || 'Sin descripción'}
                </p>
              </div>
            </div>
            <button
              onClick={onClose}
              className="p-2 hover:bg-gray-200 rounded-full transition-colors shrink-0"
              aria-label="Cerrar"
            >
              <X className="h-6 w-6 text-gray-500" />
            </button>
          </div>
        </div>

        {/* Body */}
        <div className="p-4 md:p-6 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="bg-gradient-to-br from-brand-50 to-brand-50 p-4 rounded-xl border border-brand-100">
              <p className="text-xs text-brand-600 uppercase tracking-wider mb-1">
                Monto total
              </p>
              <p className="font-bold text-brand-900 text-xl">
                {moneda} {formatCifra(monto)}
              </p>
            </div>
            <div className="bg-gradient-to-br from-green-50 to-emerald-50 p-4 rounded-xl border border-green-100">
              <p className="text-xs text-green-600 uppercase tracking-wider mb-1">
                Pago actual
              </p>
              <p className="font-bold text-green-900 text-xl">
                {moneda} {formatCifra(pagado)}
              </p>
            </div>
            <div className={`p-4 rounded-xl border ${estado.card}`}>
              <p className={`text-xs uppercase tracking-wider mb-1 ${estado.sub}`}>
                Estado
              </p>
              <p className={`font-bold text-xl ${estado.text}`}>{estado.label}</p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="bg-gray-50 p-4 rounded-xl">
              <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">
                Fecha
              </p>
              <p className="font-bold text-gray-900">
                {formatFecha(factura.fecha) || 'N/A'}
              </p>
            </div>
            <div className="bg-gray-50 p-4 rounded-xl">
              <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">
                Contrato
              </p>
              <p className="font-bold text-gray-900 truncate">
                {contrato?.nombre || `#${factura.id_contrato}`}
              </p>
            </div>
            <div className="bg-gray-50 p-4 rounded-xl">
              <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">
                Cliente
              </p>
              <p className="break-words font-bold text-gray-900">
                {nombreMostrado(contrato?.cliente) || 'N/A'}
              </p>
            </div>
          </div>

          {factura.descripcion && (
            <div className="bg-gray-50 p-4 rounded-xl">
              <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">
                Descripción
              </p>
              <p className="text-gray-700">{factura.descripcion}</p>
            </div>
          )}

          {factura.observaciones && (
            <div className="bg-gray-50 p-4 rounded-xl">
              <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">
                Observaciones
              </p>
              <p className="text-gray-700">{factura.observaciones}</p>
            </div>
          )}

          {!esPreFactura && (
            <div className="border rounded-xl p-4 space-y-3">
              <h4 className="font-semibold">Rectificaciones documentales</h4>
              {historial.filter(r => r.evento === 'RECTIFICACION').map(r => (
                <div key={r.id_auditoria} className="text-sm bg-gray-50 p-3 rounded">
                  <p>{r.creado_en} · Usuario #{r.id_usuario}</p>
                  <p>Importe anterior: {String(r.valores_anteriores?.importe ?? '')} · Rectificado: {String(r.valores_nuevos?.importe_rectificado ?? '')}</p>
                  <p>Motivo: {r.motivo}</p>
                  {Number(r.valores_nuevos?.pago_indebido || 0) > 0 && <p>Pago indebido generado: {String(r.valores_nuevos?.pago_indebido)}</p>}
                </div>
              ))}
              {estadoRaw === 'ACTIVA' && !rectificando && (
                <Button variant="outline" onClick={() => {
                  clave.current = crypto.randomUUID();
                  setImporteNuevo(String(monto)); setMotivo(''); setError(''); setRectificando(true);
                }}>Rectificar factura</Button>
              )}
              {rectificando && (
                <div className="space-y-2">
                  <label className="block">Nuevo importe
                    <input className="block border rounded p-2 w-full" value={importeNuevo} onChange={e => setImporteNuevo(e.target.value)} inputMode="decimal" disabled={guardando} />
                  </label>
                  <label className="block">Motivo obligatorio
                    <textarea className="block border rounded p-2 w-full" value={motivo} onChange={e => setMotivo(e.target.value)} disabled={guardando} />
                  </label>
                  <p className="text-sm">El documento original se conserva. Si el importe es inferior a lo cobrado, se generará un pago indebido pendiente de devolución.</p>
                  <Button onClick={guardarRectificacion} disabled={guardando}>Confirmar rectificación</Button>
                  <Button variant="outline" disabled={guardando} onClick={() => setRectificando(false)}>Cancelar</Button>
                </div>
              )}
              {error && <p role="alert" className="text-red-700">{error}</p>}
            </div>
          )}
          <div className="border rounded-xl p-4 space-y-3">
            <h4 className="font-semibold">Historial de versiones documentales</h4>
            {versiones.length === 0 ? (
              <p className="text-sm text-gray-500">No hay versiones registradas para este documento.</p>
            ) : (
              <>
                <ol className="space-y-2">
                  {versiones.map(version => (
                    <li key={version.id_factura_version} className="text-sm border-l-2 border-brand-300 pl-3 py-1">
                      <p className="font-medium">Versión {version.numero_version} · {version.tipo_evento}</p>
                      <p className="text-gray-500">{version.creado_en} · Usuario #{version.id_usuario ?? 'N/D'}</p>
                      {version.motivo && <p className="text-gray-700">{version.motivo}</p>}
                    </li>
                  ))}
                </ol>
                {versiones.length >= 2 && (
                  <div className="flex flex-wrap items-end gap-2">
                    <label className="text-sm">Desde
                      <select className="block border rounded p-2" value={desdeVersion} onChange={e => setDesdeVersion(e.target.value)}>
                        {versiones.map(v => <option key={v.numero_version} value={v.numero_version}>Versión {v.numero_version}</option>)}
                      </select>
                    </label>
                    <label className="text-sm">Hasta
                      <select className="block border rounded p-2" value={hastaVersion} onChange={e => setHastaVersion(e.target.value)}>
                        {versiones.map(v => <option key={v.numero_version} value={v.numero_version}>Versión {v.numero_version}</option>)}
                      </select>
                    </label>
                    <Button variant="outline" onClick={compararVersiones} disabled={comparando || desdeVersion === hastaVersion}>
                      {comparando ? 'Comparando…' : 'Comparar versiones'}
                    </Button>
                  </div>
                )}
                {comparacion && (
                  <div className="space-y-2 bg-gray-50 rounded-lg p-3">
                    <p className="font-medium text-sm">Diferencias: versión {comparacion.desde} → {comparacion.hasta}</p>
                    {Object.keys(comparacion.diferencias || {}).length === 0 ? (
                      <p className="text-sm text-gray-500">No se detectaron diferencias.</p>
                    ) : Object.entries(comparacion.diferencias).map(([campo, valores]: [string, any]) => (
                      <div key={campo} className="text-sm border-b last:border-0 py-1">
                        <p className="font-medium">{campo}</p>
                        <p className="text-gray-600">Anterior: {JSON.stringify(valores.anterior)}</p>
                        <p className="text-gray-800">Nuevo: {JSON.stringify(valores.nuevo)}</p>
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}
          </div>
          {/* Items */}
          <div className="border border-gray-200 rounded-xl overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-3 py-2 text-left font-medium text-gray-500 uppercase text-xs">
                    Producto
                  </th>
                  <th className="px-3 py-2 text-center font-medium text-gray-500 uppercase text-xs">
                    Cantidad
                  </th>
                  <th className="px-3 py-2 text-right font-medium text-gray-500 uppercase text-xs">
                    Precio
                  </th>
                  <th className="px-3 py-2 text-right font-medium text-gray-500 uppercase text-xs">
                    Importe
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {items.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="px-3 py-6 text-center text-gray-400">
                      Sin productos
                    </td>
                  </tr>
                ) : (
                  items.map((item: ItemFactura) => (
                    <tr key={item.id_item_factura}>
                      <td className="px-3 py-2 text-gray-900">
                        {item.producto?.nombre || `#${item.id_producto}`}
                      </td>
                      <td className="px-3 py-2 text-center text-gray-700">
                        {formatCifra(item.cantidad)}
                      </td>
                      <td className="px-3 py-2 text-right text-gray-700">
                        {formatCifra(item.precio_venta)}
                      </td>
                      <td className="px-3 py-2 text-right text-gray-900">
                        {formatCifra(
                          Number(item.cantidad || 0) * Number(item.precio_venta || 0),
                        )}
                      </td>
                    </tr>
                  ))
                )}
                {items.length > 0 && (
                  <tr className="bg-gray-50 font-semibold">
                    <td colSpan={3} className="px-3 py-2 text-right text-gray-700">
                      Total
                    </td>
                    <td className="px-3 py-2 text-right text-gray-900">
                      {formatCifra(monto)}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Footer */}
        <div className="p-4 md:p-6 border-t border-gray-200 bg-gray-50 flex flex-wrap justify-end gap-2">
          {esPreFactura && onAprobar && (
            <Button
              onClick={() => onAprobar(factura)}
              className="gap-2 bg-gradient-to-r from-emerald-500 to-green-600 hover:from-emerald-600 hover:to-green-700 text-white"
            >
              <CheckCircle2 className="h-4 w-4" />
              Aprobar como factura
            </Button>
          )}
          {onViewDocument && (
            <Button
              variant="outline"
              onClick={() => onViewDocument(factura)}
              className="gap-2 text-brand-600 border-brand-200 hover:bg-brand-50"
            >
              <Eye className="h-4 w-4" />
              Ver Documento
            </Button>
          )}
          {onPrintDocument && (
            <Button
              variant="outline"
              onClick={() => onPrintDocument(factura)}
              className="gap-2 text-gray-700 border-gray-300 hover:bg-gray-100"
            >
              <Printer className="h-4 w-4" />
              Imprimir
            </Button>
          )}
          <Button variant="outline" onClick={onClose}>
            Cerrar
          </Button>
        </div>
      </div>
    </ModalOverlay>
  );
}
