import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react';
import { ArrowLeft, RefreshCw, RotateCcw, Wallet } from 'lucide-react';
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
  monto_aplicado: number | string;
};
type Reversion = { id_distribucion: number; id_factura_cobro: number; monto_revertido: number | string };
type Entrega = { id_entrega: number; fecha: string; monto: number | string; tipo_pago: string; referencia?: string };
type Devolucion = {
  id_devolucion: number; tipo: string; fecha: string; monto: number | string; razon: string;
  monto_entregado: number | string; saldo_pendiente: number | string; estado: string;
  entregas: Entrega[]; reversiones: Reversion[];
};
type Pago = {
  id_pago: number; id_cliente: number; id_moneda: number; fecha: string; monto: number | string;
  tipo_pago: string; referencia: string; estado: string; aplicaciones: Aplicacion[];
  devoluciones: Devolucion[];
};

const n = (v: number | string | undefined) => Number(v || 0);
const money = (v: number | string) => n(v).toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const today = () => {
  const d = new Date();
  return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-');
};

export function DevolucionPagoPage({ idPago, onBack }: { idPago: number; onBack: () => void }) {
  const [pago, setPago] = useState<Pago | null>(null);
  const [clientes, setClientes] = useState<Cliente[]>([]);
  const [monedas, setMonedas] = useState<Moneda[]>([]);
  const [loading, setLoading] = useState(false);
  const [tipo, setTipo] = useState<'PARCIAL' | 'ANULACION'>('PARCIAL');
  const [fecha, setFecha] = useState(today());
  const [monto, setMonto] = useState('');
  const [razon, setRazon] = useState('');
  const [seleccion, setSeleccion] = useState<Record<number, string>>({});
  const [fechaEntrega, setFechaEntrega] = useState(today());
  const [montoEntrega, setMontoEntrega] = useState('');
  const [metodo, setMetodo] = useState('TRANSFERENCIA');
  const [referencia, setReferencia] = useState('');
  const [devolucionActiva, setDevolucionActiva] = useState<number | null>(null);
  const [saving, setSaving] = useState(false);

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
      toast.error(e.message || 'No se pudo cargar la información del pago.');
    } finally {
      setLoading(false);
    }
  }, [idPago]);

  useEffect(() => { void cargar(); }, [cargar]);

  const reversado = useMemo(() => {
    const map: Record<number, number> = {};
    for (const d of pago?.devoluciones || []) {
      for (const r of d.reversiones || []) map[r.id_distribucion] = (map[r.id_distribucion] || 0) + n(r.monto_revertido);
    }
    return map;
  }, [pago]);
  const disponible = (a: Aplicacion) => Math.max(0, n(a.monto_aplicado) - (reversado[a.id_distribucion] || 0));
  const totalSeleccion = Object.values(seleccion).reduce((s, v) => s + Math.round(n(v) * 100), 0) / 100;
  const totalDevuelto = (pago?.devoluciones || []).reduce((s, d) => s + n(d.monto), 0);
  const pendientePago = Math.max(0, n(pago?.monto) - totalDevuelto);
  const clienteNombre = clientes.find(c => c.id_cliente === pago?.id_cliente)?.nombre || `Cliente #${pago?.id_cliente ?? ''}`;
  const moneda = monedas.find(m => m.id_moneda === pago?.id_moneda);
  const monedaNombre = moneda?.simbolo || moneda?.denominacion || `Moneda #${pago?.id_moneda ?? ''}`;
  const moneyPago = (value: number | string) => `${monedaNombre} ${money(value)}`;

  const cambiarTipo = (value: 'PARCIAL' | 'ANULACION') => {
    setTipo(value);
    if (value === 'ANULACION' && pago) {
      const next: Record<number, string> = {};
      pago.aplicaciones.forEach(a => { if (disponible(a) > 0) next[a.id_distribucion] = disponible(a).toFixed(2); });
      setSeleccion(next);
      setMonto(pendientePago.toFixed(2));
    } else {
      setSeleccion({});
      setMonto('');
    }
  };

  const crear = async (event: FormEvent) => {
    event.preventDefault();
    const valor = Math.round(n(monto) * 100) / 100;
    if (!razon.trim() || valor <= 0 || Math.abs(totalSeleccion - valor) >= 0.005) {
      toast.error('La razón es obligatoria y la suma de las facturas debe coincidir con el importe a devolver.');
      return;
    }
    if (valor > pendientePago) {
      toast.error('El importe supera el saldo todavía no devuelto.');
      return;
    }
    setSaving(true);
    try {
      await pagoDetalleService.crearDevolucion(idPago, {
        tipo, fecha, monto: valor, razon: razon.trim(),
        reversiones: Object.entries(seleccion)
          .filter(([, v]) => n(v) > 0)
          .map(([id, v]) => ({ id_distribucion: Number(id), monto_revertido: Math.round(n(v) * 100) / 100 })),
      });
      toast.success('Devolución registrada. Puedes registrar las entregas cuando se realicen.');
      setRazon('');
      setSeleccion({});
      setMonto('');
      setTipo('PARCIAL');
      await cargar();
    } catch (e: any) {
      toast.error(e.message || 'No se pudo registrar la devolución.');
    } finally {
      setSaving(false);
    }
  };

  const entregar = async (event: FormEvent) => {
    event.preventDefault();
    if (!devolucionActiva || n(montoEntrega) <= 0) return;
    setSaving(true);
    try {
      await pagoDetalleService.registrarEntrega(devolucionActiva, {
        fecha: fechaEntrega,
        monto: Math.round(n(montoEntrega) * 100) / 100,
        tipo_pago: metodo,
        referencia: referencia.trim() || undefined,
      });
      toast.success('Entrega de devolución registrada como ejecutada.');
      setMontoEntrega('');
      setReferencia('');
      setDevolucionActiva(null);
      await cargar();
    } catch (e: any) {
      toast.error(e.message || 'No se pudo registrar la entrega.');
    } finally {
      setSaving(false);
    }
  };

  if (loading && !pago) return <div className="p-6 text-sm text-gray-500">Cargando información de la devolución…</div>;
  if (!pago) return <div className="p-6"><Button variant="outline" onClick={onBack}>Volver</Button><p className="mt-4">No se pudo cargar el pago.</p></div>;

  return (
    <div className="space-y-5 p-4 md:p-6">
      <PageHeader
        title={`Devoluciones · Pago #${pago.id_pago}`}
        subtitle="Registra una devolución parcial o la anulación del importe todavía no devuelto."
        actions={<Button variant="outline" onClick={onBack}><ArrowLeft className="mr-2 h-4 w-4" />Volver a pagos</Button>}
      />

      <Card hover={false} className="p-4 md:p-5">
        <h3 className="mb-4 font-semibold">Pago original</h3>
        <div className="grid gap-4 text-sm sm:grid-cols-2 xl:grid-cols-4">
          <div><p className="text-gray-500">Cliente</p><b>{clienteNombre}</b></div>
          <div><p className="text-gray-500">Fecha del pago</p><b>{pago.fecha}</b></div>
          <div><p className="text-gray-500">Referencia</p><b className="break-all">{pago.referencia}</b></div>
          <div><p className="text-gray-500">Método original</p><b>{pago.tipo_pago}</b></div>
        </div>
        <div className="mt-4 grid gap-3 border-t pt-4 sm:grid-cols-3">
          <div className="rounded-lg bg-gray-50 p-3"><p className="text-xs text-gray-500">Importe original</p><b className="text-lg">{moneyPago(pago.monto)}</b></div>
          <div className="rounded-lg bg-amber-50 p-3"><p className="text-xs text-gray-600">Total solicitado en devoluciones</p><b className="text-lg text-amber-900">{moneyPago(totalDevuelto)}</b></div>
          <div className="rounded-lg bg-gray-50 p-3"><p className="text-xs text-gray-500">Disponible para devolver</p><b className="text-lg">{moneyPago(pendientePago)}</b></div>
        </div>
      </Card>

      <Card hover={false} className="p-4 md:p-5">
        <h3 className="mb-1 font-semibold">Registrar devolución</h3>
        <p className="mb-4 text-sm text-gray-500">Selecciona las facturas afectadas. La suma de los importes revertidos debe coincidir exactamente con la devolución.</p>
        {pendientePago <= 0 ? (
          <p className="rounded-lg bg-gray-50 p-4 text-sm text-gray-600">Este pago ya tiene devuelto o anulado todo su importe.</p>
        ) : (
          <form onSubmit={crear} className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="text-sm font-medium">Operación
                <select value={tipo} onChange={e => cambiarTipo(e.target.value as 'PARCIAL' | 'ANULACION')} className="mt-1 w-full rounded-lg border bg-white px-3 py-2">
                  <option value="PARCIAL">Devolución parcial</option>
                  <option value="ANULACION">Anulación completa del saldo no devuelto</option>
                </select>
              </label>
              <label className="text-sm font-medium">Fecha *
                <input required type="date" max={today()} value={fecha} onChange={e => setFecha(e.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2" />
              </label>
              <label className="text-sm font-medium">Importe a devolver *
                <input required type="number" min="0.01" max={pendientePago} step="0.01" value={monto} onChange={e => setMonto(e.target.value)} disabled={tipo === 'ANULACION'} className="mt-1 w-full rounded-lg border px-3 py-2 disabled:bg-gray-100" />
              </label>
              <label className="text-sm font-medium sm:col-span-2">Razón obligatoria *
                <textarea required value={razon} onChange={e => setRazon(e.target.value)} rows={2} maxLength={1000} className="mt-1 w-full rounded-lg border px-3 py-2" placeholder="Explica el motivo de la devolución…" />
              </label>
            </div>

            <div className="space-y-3 border-t pt-4">
              <div className="flex flex-wrap items-center justify-between gap-2"><h4 className="font-semibold">Importe a revertir por factura</h4><span className="text-xs text-gray-500">No puede superar lo aún aplicado.</span></div>
              {pago.aplicaciones.map(a => (
                <div key={a.id_distribucion} className="grid gap-2 rounded-lg border p-3 sm:grid-cols-[1fr_10rem] sm:items-center">
                  <div>
                    <p className="font-medium">{a.codigo_factura || (a.tipo_origen === 'FACTURA_SERVICIO' ? `Factura de servicio #${a.id_factura_servicio ?? a.id_factura_cobro}` : `Factura #${a.id_factura ?? a.id_factura_cobro}`)}</p>
                    <p className="text-xs text-gray-500">{a.tipo_origen === 'FACTURA_SERVICIO' ? 'Factura de servicio' : 'Factura general'} · Distribución #{a.id_distribucion}</p>
                    <p className="text-xs text-gray-500">Aplicado originalmente: {moneyPago(a.monto_aplicado)} · Disponible para revertir: {moneyPago(disponible(a))}</p>
                  </div>
                  <input aria-label={`Importe a revertir de la distribución ${a.id_distribucion}`} type="number" min="0" max={disponible(a)} step="0.01" disabled={tipo === 'ANULACION' || disponible(a) <= 0} value={seleccion[a.id_distribucion] || ''} onChange={e => setSeleccion(s => ({ ...s, [a.id_distribucion]: e.target.value }))} placeholder="0.00" className="w-full rounded-lg border px-3 py-2 text-right disabled:bg-gray-100" />
                </div>
              ))}
              <div className={Math.abs(totalSeleccion - n(monto)) < 0.005 && n(monto) > 0 ? 'rounded-lg bg-green-50 p-3 text-sm text-green-800' : 'rounded-lg bg-amber-50 p-3 text-sm text-amber-800'}>
                <div className="flex justify-between gap-2"><span>Total seleccionado</span><b>{moneyPago(totalSeleccion)}</b></div>
                <div className="flex justify-between gap-2"><span>Importe de devolución</span><b>{moneyPago(monto || 0)}</b></div>
                <p className="mt-1 text-xs">Ambos importes deben coincidir exactamente.</p>
              </div>
            </div>
            <div className="flex justify-end">
              <Button type="submit" isLoading={saving} disabled={saving || pendientePago <= 0 || n(monto) <= 0 || Math.abs(totalSeleccion - n(monto)) >= 0.005 || !razon.trim()}>
                <RotateCcw className="mr-2 h-4 w-4" />Registrar devolución
              </Button>
            </div>
          </form>
        )}
      </Card>

      <Card hover={false} className="p-4 md:p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2"><div><h3 className="font-semibold">Historial de devoluciones</h3><p className="text-xs text-gray-500">Cada registro conserva su razón, reversiones y entregas.</p></div><Button size="sm" variant="outline" onClick={() => void cargar()} disabled={loading}><RefreshCw className="mr-2 h-4 w-4" />Actualizar</Button></div>
        {!pago.devoluciones?.length ? <p className="py-5 text-center text-sm text-gray-500">Este pago todavía no tiene devoluciones.</p> : (
          <div className="space-y-3">
            {pago.devoluciones.map(d => (
              <article key={d.id_devolucion} className="rounded-lg border p-3 md:p-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div><h4 className="font-semibold">Devolución #{d.id_devolucion} · {moneyPago(d.monto)}</h4><p className="mt-1 text-sm text-gray-600">{d.fecha} · {d.tipo}</p></div>
                  <span className="rounded-full bg-gray-100 px-3 py-1 text-xs font-semibold">{d.estado}</span>
                </div>
                <p className="mt-2 whitespace-pre-wrap text-sm">{d.razon}</p>
                <div className="mt-3 grid grid-cols-2 gap-3 rounded-lg bg-gray-50 p-3 text-sm sm:grid-cols-3">
                  <div><p className="text-xs text-gray-500">Importe</p><b>{moneyPago(d.monto)}</b></div>
                  <div><p className="text-xs text-gray-500">Entregado</p><b>{moneyPago(d.monto_entregado)}</b></div>
                  <div><p className="text-xs text-gray-500">Pendiente de entrega</p><b>{moneyPago(d.saldo_pendiente)}</b></div>
                </div>
                {d.reversiones.map((r, i) => <p key={i} className="mt-2 text-xs text-gray-500">Distribución #{r.id_distribucion} · factura cobrable #{r.id_factura_cobro}: revertido {moneyPago(r.monto_revertido)}</p>)}
                {d.entregas.length > 0 && <div className="mt-3 border-t pt-2"><p className="mb-1 text-xs font-semibold text-gray-600">Entregas registradas</p>{d.entregas.map(e => <p key={e.id_entrega} className="text-xs text-gray-600">{e.fecha}: {moneyPago(e.monto)} · {e.tipo_pago}{e.referencia ? ` · ${e.referencia}` : ''}</p>)}</div>}
                {n(d.saldo_pendiente) > 0 && (
                  <Button size="sm" variant="outline" className="mt-3" onClick={() => { setDevolucionActiva(d.id_devolucion); setMontoEntrega(n(d.saldo_pendiente).toFixed(2)); }}>
                    <Wallet className="mr-2 h-4 w-4" />Registrar entrega
                  </Button>
                )}
              </article>
            ))}
          </div>
        )}

        {devolucionActiva !== null && (
          <form onSubmit={entregar} className="mt-4 grid gap-3 rounded-lg border bg-gray-50 p-3 sm:grid-cols-2">
            <div className="sm:col-span-2"><h4 className="font-semibold">Registrar entrega ejecutada · Devolución #{devolucionActiva}</h4><p className="text-xs text-gray-500">Registra aquí únicamente dinero que ya fue entregado al cliente.</p></div>
            <label className="text-sm">Fecha de entrega *<input required type="date" max={today()} value={fechaEntrega} onChange={e => setFechaEntrega(e.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2" /></label>
            <label className="text-sm">Importe entregado *<input required type="number" min="0.01" max={n(pago.devoluciones.find(d => d.id_devolucion === devolucionActiva)?.saldo_pendiente)} step="0.01" value={montoEntrega} onChange={e => setMontoEntrega(e.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2" /></label>
            <label className="text-sm">Método de entrega *<select value={metodo} onChange={e => setMetodo(e.target.value)} className="mt-1 w-full rounded-lg border bg-white px-3 py-2"><option value="TRANSFERENCIA">Transferencia</option><option value="EFECTIVO">Efectivo</option><option value="CHEQUE">Cheque</option><option value="OTRO">Otro</option></select></label>
            <label className="text-sm">Referencia<input value={referencia} onChange={e => setReferencia(e.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2" /></label>
            <div className="flex gap-2 sm:col-span-2"><Button type="submit" isLoading={saving} disabled={saving || n(montoEntrega) <= 0}>Guardar entrega ejecutada</Button><Button type="button" variant="outline" onClick={() => setDevolucionActiva(null)}>Cancelar</Button></div>
          </form>
        )}
      </Card>
    </div>
  );
}
