import { useCallback, useEffect, useMemo, useState } from 'react';
import { ArrowLeft, RefreshCw } from 'lucide-react';
import toast from 'react-hot-toast';
import { pagoDetalleService } from '../application/pago-detalle-service';
import { Button, Card, PageHeader } from '@/shared/ui/components';
import { clientesService, monedaService } from '@/services/api';
import type { Cliente } from '@/types/ventas';
import type { Moneda } from '@/types/moneda';

type Aplicacion = {
  id_distribucion: number;
  id_factura_cobro: number;
  tipo_origen: string;
  id_factura?: number | null;
  id_factura_servicio?: number | null;
  codigo_factura?: string | null;
  fecha_aplicacion?: string;
  monto_aplicado: number | string;
  importe_factura?: number | string;
  pagado_actual_factura?: number | string;
  saldo_actual_factura?: number | string;
};
type Reversion = { id_distribucion: number; monto_revertido: number | string };
type Devolucion = { reversiones: Reversion[] };
type Pago = {
  id_pago: number;
  id_cliente: number;
  id_moneda: number;
  fecha: string;
  monto: number | string;
  tipo_pago: string;
  referencia: string;
  referencia_normalizada?: string;
  id_usuario?: number;
  observaciones?: string | null;
  creado_en?: string;
  estado: string;
  monto_distribuido?: number | string;
  monto_sin_distribuir?: number | string;
  aplicaciones: Aplicacion[];
  devoluciones: Devolucion[];
};

const n = (v: number | string | undefined) => Number(v || 0);
const money = (v: number | string) => n(v).toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export function PagoDetallePage({ idPago, onBack }: { idPago: number; onBack: () => void }) {
  const [pago, setPago] = useState<Pago | null>(null);
  const [clientes, setClientes] = useState<Cliente[]>([]);
  const [monedas, setMonedas] = useState<Moneda[]>([]);
  const [loading, setLoading] = useState(false);

  const cargar = useCallback(async () => {
    setLoading(true);
    try {
      const [detalle, listaClientes, listaMonedas] = await Promise.all([
        pagoDetalleService.obtener<Pago>(idPago),
        clientesService.getClientes(0, 1000, 'CLIENTE,AMBAS').catch(() => [] as Cliente[]),
        monedaService.getMonedas(0, 100).catch(() => [] as Moneda[]),
      ]);
      setPago(detalle);
      setClientes(listaClientes);
      setMonedas(listaMonedas);
    } catch (e: any) {
      toast.error(e.message || 'No se pudo cargar el pago.');
    } finally {
      setLoading(false);
    }
  }, [idPago]);

  useEffect(() => { void cargar(); }, [cargar]);

  // Se conserva el cálculo de reversiones para mostrar el importe que sigue aplicado
  // a cada factura, pero la gestión de devoluciones no forma parte de esta vista.
  const reversado = useMemo(() => {
    const map: Record<number, number> = {};
    for (const d of pago?.devoluciones || []) {
      for (const r of d.reversiones || []) {
        map[r.id_distribucion] = (map[r.id_distribucion] || 0) + n(r.monto_revertido);
      }
    }
    return map;
  }, [pago]);

  const disponible = (a: Aplicacion) => Math.max(0, n(a.monto_aplicado) - (reversado[a.id_distribucion] || 0));
  const clienteNombre = clientes.find((cliente) => cliente.id_cliente === pago?.id_cliente)?.nombre || `Cliente #${pago?.id_cliente ?? ''}`;
  const moneda = monedas.find((item) => item.id_moneda === pago?.id_moneda);
  const monedaNombre = moneda?.simbolo || moneda?.denominacion || `Moneda #${pago?.id_moneda ?? ''}`;
  const moneyPago = (value: number | string) => `${monedaNombre} ${money(value)}`;
  const distribuido = n(pago?.monto_distribuido ?? pago?.aplicaciones?.reduce((s, a) => s + n(a.monto_aplicado), 0));
  const sinDistribuir = n(pago?.monto_sin_distribuir ?? Math.max(0, n(pago?.monto) - distribuido));

  if (loading && !pago) return <div className="p-6 text-sm text-gray-500">Cargando detalle del pago…</div>;
  if (!pago) return <div className="p-6"><Button variant="outline" onClick={onBack}>Volver</Button><p className="mt-4">No se pudo cargar el pago.</p></div>;

  return (
    <div className="space-y-5 p-4 md:p-6">
      <PageHeader
        title={`Pago #${pago.id_pago}`}
        subtitle={`Detalle del pago · ${pago.referencia}`}
        actions={<Button variant="outline" onClick={onBack}><ArrowLeft className="mr-2 h-4 w-4" />Volver a pagos</Button>}
      />

      <Card hover={false} className="p-4 md:p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-semibold">Información general</h3>
          <span className="rounded-full bg-gray-100 px-3 py-1 text-xs font-semibold text-gray-700">{pago.estado}</span>
        </div>

        <div className="grid gap-x-6 gap-y-4 text-sm sm:grid-cols-2 xl:grid-cols-3">
          <div><p className="text-gray-500">Cliente</p><b>{clienteNombre}</b><p className="text-xs text-gray-400">ID {pago.id_cliente}</p></div>
          <div><p className="text-gray-500">Fecha del pago</p><b>{pago.fecha}</b></div>
          <div><p className="text-gray-500">Moneda</p><b>{monedaNombre}</b></div>
          <div><p className="text-gray-500">Método de pago</p><b>{pago.tipo_pago}</b></div>
          <div><p className="text-gray-500">Referencia</p><b className="break-all">{pago.referencia}</b></div>
          {pago.referencia_normalizada && <div><p className="text-gray-500">Referencia normalizada</p><b className="break-all">{pago.referencia_normalizada}</b></div>}
          {pago.id_usuario && <div><p className="text-gray-500">Registrado por</p><b>Usuario #{pago.id_usuario}</b></div>}
          {pago.creado_en && <div><p className="text-gray-500">Fecha de registro</p><b>{new Date(pago.creado_en).toLocaleString('es-ES')}</b></div>}
          {pago.observaciones && <div className="sm:col-span-2 xl:col-span-3"><p className="text-gray-500">Observaciones</p><p className="whitespace-pre-wrap">{pago.observaciones}</p></div>}
        </div>

        <div className="mt-5 grid gap-3 border-t pt-4 sm:grid-cols-3">
          <div className="rounded-lg bg-gray-50 p-3">
            <p className="text-xs text-gray-500">Importe recibido</p>
            <p className="mt-1 text-lg font-semibold tabular-nums">{moneyPago(pago.monto)}</p>
          </div>
          <div className="rounded-lg bg-blue-50 p-3">
            <p className="text-xs text-gray-600">Importe distribuido</p>
            <p className="mt-1 text-lg font-semibold tabular-nums text-blue-900">{moneyPago(distribuido)}</p>
          </div>
          <div className="rounded-lg bg-gray-50 p-3">
            <p className="text-xs text-gray-500">Sin distribuir</p>
            <p className="mt-1 text-lg font-semibold tabular-nums">{moneyPago(sinDistribuir)}</p>
          </div>
        </div>
      </Card>

      <Card hover={false} className="p-4 md:p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="font-semibold">Distribuciones</h3>
            <p className="mt-1 text-xs text-gray-500">Facturas a las que se aplicó este pago y situación actual de cada una.</p>
          </div>
          <span className="rounded-full bg-gray-100 px-3 py-1 text-xs font-medium">{pago.aplicaciones.length} {pago.aplicaciones.length === 1 ? 'distribución' : 'distribuciones'}</span>
        </div>

        {!pago.aplicaciones.length ? (
          <p className="py-6 text-center text-sm text-gray-500">Este pago no tiene distribuciones registradas.</p>
        ) : (
          <>
            <div className="hidden overflow-x-auto md:block">
              <table className="w-full min-w-[950px] text-left text-sm">
                <thead className="bg-gray-50 text-xs text-gray-600">
                  <tr>
                    <th className="px-3 py-3 font-semibold">Factura</th>
                    <th className="px-3 py-3 font-semibold">Tipo</th>
                    <th className="px-3 py-3 font-semibold">Fecha de aplicación</th>
                    <th className="px-3 py-3 text-right font-semibold">Importe aplicado</th>
                    <th className="px-3 py-3 text-right font-semibold">Importe de factura</th>
                    <th className="px-3 py-3 text-right font-semibold">Pagado actual</th>
                    <th className="px-3 py-3 text-right font-semibold">Saldo actual</th>
                    <th className="px-3 py-3 text-right font-semibold">Revertido</th>
                    <th className="px-3 py-3 text-right font-semibold">Aún aplicado</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {pago.aplicaciones.map(a => (
                    <tr key={a.id_distribucion} className="align-top">
                      <td className="px-3 py-3">
                        <b>{a.codigo_factura || (a.tipo_origen === 'FACTURA_SERVICIO' ? `Factura de servicio #${a.id_factura_servicio ?? a.id_factura_cobro}` : `Factura #${a.id_factura ?? a.id_factura_cobro}`)}</b>
                        <p className="text-xs text-gray-500">Distribución #{a.id_distribucion}</p>
                      </td>
                      <td className="px-3 py-3">{a.tipo_origen === 'FACTURA_SERVICIO' ? 'Factura de servicio' : 'Factura general'}</td>
                      <td className="px-3 py-3">{a.fecha_aplicacion || '—'}</td>
                      <td className="px-3 py-3 text-right font-semibold tabular-nums">{moneyPago(a.monto_aplicado)}</td>
                      <td className="px-3 py-3 text-right tabular-nums">{moneyPago(a.importe_factura ?? 0)}</td>
                      <td className="px-3 py-3 text-right tabular-nums">{moneyPago(a.pagado_actual_factura ?? 0)}</td>
                      <td className="px-3 py-3 text-right tabular-nums">{moneyPago(a.saldo_actual_factura ?? 0)}</td>
                      <td className="px-3 py-3 text-right tabular-nums">{moneyPago(n(a.monto_aplicado) - disponible(a))}</td>
                      <td className="px-3 py-3 text-right font-medium tabular-nums">{moneyPago(disponible(a))}</td>
                    </tr>
                  ))}
                </tbody>
                <tfoot className="border-t bg-gray-50 font-semibold">
                  <tr>
                    <td className="px-3 py-3" colSpan={3}>Total aplicado en este pago</td>
                    <td className="px-3 py-3 text-right tabular-nums">{moneyPago(distribuido)}</td>
                    <td colSpan={5}></td>
                  </tr>
                </tfoot>
              </table>
            </div>

            <div className="space-y-3 md:hidden">
              {pago.aplicaciones.map(a => (
                <article key={a.id_distribucion} className="rounded-lg border p-3">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="break-words font-semibold">{a.codigo_factura || (a.tipo_origen === 'FACTURA_SERVICIO' ? `Factura de servicio #${a.id_factura_servicio ?? a.id_factura_cobro}` : `Factura #${a.id_factura ?? a.id_factura_cobro}`)}</p>
                      <p className="mt-1 text-xs text-gray-500">{a.tipo_origen === 'FACTURA_SERVICIO' ? 'Factura de servicio' : 'Factura general'} · #{a.id_distribucion}</p>
                      <p className="text-xs text-gray-500">{a.fecha_aplicacion || 'Fecha no disponible'}</p>
                    </div>
                    <b className="shrink-0 text-right tabular-nums">{moneyPago(a.monto_aplicado)}</b>
                  </div>
                  <div className="mt-3 grid grid-cols-2 gap-x-3 gap-y-2 border-t pt-3 text-sm">
                    <div><p className="text-xs text-gray-500">Importe de factura</p><b>{moneyPago(a.importe_factura ?? 0)}</b></div>
                    <div><p className="text-xs text-gray-500">Pagado actual</p><b>{moneyPago(a.pagado_actual_factura ?? 0)}</b></div>
                    <div><p className="text-xs text-gray-500">Saldo actual</p><b>{moneyPago(a.saldo_actual_factura ?? 0)}</b></div>
                    <div><p className="text-xs text-gray-500">Revertido</p><b>{moneyPago(n(a.monto_aplicado) - disponible(a))}</b></div>
                    <div className="col-span-2 rounded-md bg-blue-50 p-2"><p className="text-xs text-gray-600">Aún aplicado</p><b className="text-blue-900">{moneyPago(disponible(a))}</b></div>
                  </div>
                </article>
              ))}
              <div className="flex items-center justify-between rounded-lg bg-gray-50 p-3 text-sm font-semibold">
                <span>Total aplicado en este pago</span><span className="tabular-nums">{moneyPago(distribuido)}</span>
              </div>
            </div>
          </>
        )}
      </Card>

      <div className="flex justify-end">
        <Button variant="outline" onClick={() => void cargar()} disabled={loading}>
          <RefreshCw className="mr-2 h-4 w-4" />Actualizar
        </Button>
      </div>
    </div>
  );
}
