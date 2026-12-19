import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react';
import { ArrowLeft, RefreshCw, RotateCcw, Wallet } from 'lucide-react';
import toast from 'react-hot-toast';
import { pagoDetalleService } from '../application/pago-detalle-service';
import { Button, Card, PageHeader } from '@/shared/ui/components';
import { clientesService, monedaService } from '@/services/api';
import type { Cliente } from '@/types/ventas';
import type { Moneda } from '@/types/moneda';

type Aplicacion = { id_distribucion: number; id_factura_cobro: number; tipo_origen: string; id_factura?: number | null; id_factura_servicio?: number | null; codigo_factura?: string | null; fecha_aplicacion?: string; monto_aplicado: number | string; importe_factura?: number | string; pagado_actual_factura?: number | string; saldo_actual_factura?: number | string };
type Reversion = { id_distribucion: number; id_factura_cobro: number; tipo_origen: string; monto_revertido: number | string };
type Entrega = { id_entrega: number; fecha: string; monto: number | string; tipo_pago: string; referencia?: string };
type Devolucion = { id_devolucion: number; tipo: string; fecha: string; monto: number | string; razon: string; monto_entregado: number | string; saldo_pendiente: number | string; estado: string; entregas: Entrega[]; reversiones: Reversion[] };
type Pago = { id_pago: number; id_cliente: number; id_moneda: number; fecha: string; monto: number | string; tipo_pago: string; referencia: string; referencia_normalizada?: string; id_usuario?: number; observaciones?: string | null; creado_en?: string; estado: string; monto_distribuido?: number | string; monto_sin_distribuir?: number | string; aplicaciones: Aplicacion[]; devoluciones: Devolucion[] };
const n = (v: number | string | undefined) => Number(v || 0);
const money = (v: number | string) => n(v).toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const today = () => new Date().toISOString().slice(0, 10);

export function PagoDetallePage({ idPago, onBack }: { idPago: number; onBack: () => void }) {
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
    } catch (e: any) { toast.error(e.message || 'No se pudo cargar el pago.'); }
    finally { setLoading(false); }
  }, [idPago]);
  useEffect(() => { void cargar(); }, [cargar]);

  const reversado = useMemo(() => {
    const map: Record<number, number> = {};
    for (const d of pago?.devoluciones || []) for (const r of d.reversiones || []) map[r.id_distribucion] = (map[r.id_distribucion] || 0) + n(r.monto_revertido);
    return map;
  }, [pago]);
  const disponible = (a: Aplicacion) => Math.max(0, n(a.monto_aplicado) - (reversado[a.id_distribucion] || 0));
  const totalSeleccion = Object.values(seleccion).reduce((s, v) => s + Math.round(n(v) * 100), 0) / 100;
  const totalDevuelto = (pago?.devoluciones || []).reduce((s, d) => s + n(d.monto), 0);
  const pendientePago = Math.max(0, n(pago?.monto) - totalDevuelto);
  const clienteNombre = clientes.find((cliente) => cliente.id_cliente === pago?.id_cliente)?.nombre || `Cliente #${pago?.id_cliente ?? ''}`;
  const moneda = monedas.find((item) => item.id_moneda === pago?.id_moneda);
  const monedaNombre = moneda?.simbolo || moneda?.denominacion || `Moneda #${pago?.id_moneda ?? ''}`;
  const moneyPago = (value: number | string) => `${monedaNombre} ${money(value)}`;

  const cambiarTipo = (value: 'PARCIAL' | 'ANULACION') => {
    setTipo(value);
    if (value === 'ANULACION' && pago) {
      const next: Record<number, string> = {};
      pago.aplicaciones.forEach(a => { if (disponible(a) > 0) next[a.id_distribucion] = disponible(a).toFixed(2); });
      setSeleccion(next);
      setMonto(pendientePago.toFixed(2));
    } else { setSeleccion({}); setMonto(''); }
  };

  const crear = async (event: FormEvent) => {
    event.preventDefault();
    const valor = Math.round(n(monto) * 100) / 100;
    if (!razon.trim() || valor <= 0 || Math.abs(totalSeleccion - valor) >= 0.005) {
      toast.error('La razón es obligatoria y la suma de las facturas debe coincidir con el importe a devolver.');
      return;
    }
    if (valor > pendientePago) { toast.error('El importe supera el saldo todavía no devuelto.'); return; }
    setSaving(true);
    try {
      await pagoDetalleService.crearDevolucion(idPago, {
        tipo, fecha, monto: valor, razon: razon.trim(),
        reversiones: Object.entries(seleccion).filter(([, v]) => n(v) > 0).map(([id, v]) => ({ id_distribucion: Number(id), monto_revertido: Math.round(n(v) * 100) / 100 })),
      });
      toast.success('Devolución registrada. Ahora puedes registrar sus entregas.');
      setRazon(''); setSeleccion({}); setMonto(''); setTipo('PARCIAL'); await cargar();
    } catch (e: any) { toast.error(e.message || 'No se pudo registrar la devolución.'); }
    finally { setSaving(false); }
  };

  const entregar = async (event: FormEvent) => {
    event.preventDefault();
    if (!devolucionActiva || n(montoEntrega) <= 0) return;
    setSaving(true);
    try {
      await pagoDetalleService.registrarEntrega(devolucionActiva, {
        fecha: fechaEntrega, monto: Math.round(n(montoEntrega) * 100) / 100, tipo_pago: metodo,
        referencia: referencia.trim() || undefined,
      });
      toast.success('Entrega de devolución registrada como ejecutada.');
      setMontoEntrega(''); setReferencia(''); setDevolucionActiva(null); await cargar();
    } catch (e: any) { toast.error(e.message || 'No se pudo registrar la entrega.'); }
    finally { setSaving(false); }
  };

  if (loading && !pago) return <div className="p-6 text-sm text-gray-500">Cargando detalle del pago…</div>;
  if (!pago) return <div className="p-6"><Button variant="outline" onClick={onBack}>Volver</Button><p className="mt-4">No se pudo cargar el pago.</p></div>;

  return <div className="space-y-5 p-4 md:p-6">
    <PageHeader title={`Pago #${pago.id_pago}`} subtitle={`Detalle, aplicaciones y devoluciones · ${pago.referencia}`} actions={<Button variant="outline" onClick={onBack}><ArrowLeft className="mr-2 h-4 w-4" />Volver a pagos</Button>} />
    <Card hover={false} className="p-4">
      <h3 className="mb-3 font-semibold">Información del pago</h3>
      <div className="grid gap-4 text-sm sm:grid-cols-2 lg:grid-cols-3">
        <div><p className="text-gray-500">Cliente</p><b>{clienteNombre}</b><p className="text-xs text-gray-400">ID {pago.id_cliente}</p></div>
        <div><p className="text-gray-500">Moneda</p><b>{monedaNombre}</b></div>
        <div><p className="text-gray-500">Fecha del pago</p><b>{pago.fecha}</b></div>
        <div><p className="text-gray-500">Importe recibido</p><b>{moneyPago(pago.monto)}</b></div>
        <div><p className="text-gray-500">Método de pago</p><b>{pago.tipo_pago}</b></div>
        <div><p className="text-gray-500">Estado</p><b>{pago.estado}</b></div>
        {pago.id_usuario && <div><p className="text-gray-500">Registrado por usuario</p><b>Usuario #{pago.id_usuario}</b></div>}
        <div><p className="text-gray-500">Referencia</p><b className="break-all">{pago.referencia}</b></div>
        {pago.referencia_normalizada && <div><p className="text-gray-500">Referencia normalizada</p><b className="break-all">{pago.referencia_normalizada}</b></div>}
        <div><p className="text-gray-500">Total distribuido</p><b>{moneyPago(pago.monto_distribuido ?? 0)}</b></div>
        <div><p className="text-gray-500">Sin distribuir</p><b>{moneyPago(pago.monto_sin_distribuir ?? 0)}</b></div>
        {pago.creado_en && <div><p className="text-gray-500">Registrado el</p><b>{new Date(pago.creado_en).toLocaleString('es-ES')}</b></div>}
        {pago.observaciones && <div className="sm:col-span-2 lg:col-span-3"><p className="text-gray-500">Observaciones</p><p className="whitespace-pre-wrap">{pago.observaciones}</p></div>}
      </div>
      <h3 className="mt-5 border-b pb-2 font-semibold">Distribuciones de este pago</h3>
      {!pago.aplicaciones.length ? <p className="py-4 text-sm text-gray-500">Este pago no tiene distribuciones registradas.</p> : (
        <div className="mt-2 space-y-3">
          {pago.aplicaciones.map(a => <div key={a.id_distribucion} className="rounded-lg border p-3">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div><p className="font-semibold">{a.codigo_factura || (a.tipo_origen === 'FACTURA_SERVICIO' ? `Factura de servicio #${a.id_factura_servicio ?? a.id_factura_cobro}` : `Factura #${a.id_factura ?? a.id_factura_cobro}`)}</p><p className="text-xs text-gray-500">{a.tipo_origen === 'FACTURA_SERVICIO' ? 'Factura de servicio' : 'Factura general'} · Distribución #{a.id_distribucion} · {a.fecha_aplicacion || 'Fecha no disponible'}</p></div>
              <b className="text-base">{moneyPago(a.monto_aplicado)}</b>
            </div>
            <div className="mt-3 grid grid-cols-2 gap-3 border-t pt-2 text-sm sm:grid-cols-3">
              <div><p className="text-xs text-gray-500">Importe de factura</p><b>{moneyPago(a.importe_factura ?? 0)}</b></div>
              <div><p className="text-xs text-gray-500">Pagado actualmente</p><b>{moneyPago(a.pagado_actual_factura ?? 0)}</b></div>
              <div><p className="text-xs text-gray-500">Saldo actual</p><b>{moneyPago(a.saldo_actual_factura ?? 0)}</b></div>
              <div><p className="text-xs text-gray-500">Aplicado por este pago</p><b>{moneyPago(a.monto_aplicado)}</b></div>
              <div><p className="text-xs text-gray-500">Revertido de esta aplicación</p><b>{moneyPago(n(a.monto_aplicado) - disponible(a))}</b></div>
              <div><p className="text-xs text-gray-500">Aún aplicado</p><b>{moneyPago(disponible(a))}</b></div>
            </div>
          </div>)}
        </div>
      )}
    </Card>
    <Card hover={false} className="p-4">
      <h3 className="font-semibold">Registrar devolución</h3>
      <p className="mb-3 text-sm text-gray-500">Saldo del pago todavía no devuelto: {money(pendientePago)}</p>
      <form onSubmit={crear} className="space-y-3">
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="text-sm">Tipo<select value={tipo} onChange={e => cambiarTipo(e.target.value as 'PARCIAL'|'ANULACION')} className="mt-1 w-full rounded-lg border bg-white px-3 py-2"><option value="PARCIAL">Devolución parcial</option><option value="ANULACION">Anulación completa</option></select></label>
          <label className="text-sm">Fecha<input required type="date" value={fecha} onChange={e => setFecha(e.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2" /></label>
          <label className="text-sm">Importe a devolver<input required type="number" min="0.01" max={pendientePago} step="0.01" value={monto} onChange={e => setMonto(e.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2" /></label>
          <label className="text-sm sm:col-span-2">Razón obligatoria<textarea required value={razon} onChange={e => setRazon(e.target.value)} rows={2} className="mt-1 w-full rounded-lg border px-3 py-2" /></label>
        </div>
        <div className="space-y-2"><p className="text-sm font-medium">Importe a revertir por factura</p>
          {pago.aplicaciones.map(a => <label key={a.id_distribucion} className="grid grid-cols-[1fr_8rem] items-center gap-3 text-sm"><span>{a.tipo_origen === 'FACTURA_SERVICIO' ? 'Servicio' : 'Factura'} · #{a.id_factura_cobro}<small className="block text-gray-500">Disponible {money(disponible(a))}</small></span><input type="number" min="0" max={disponible(a)} step="0.01" disabled={tipo === 'ANULACION' || disponible(a) <= 0} value={seleccion[a.id_distribucion] || ''} onChange={e => setSeleccion(s => ({...s, [a.id_distribucion]: e.target.value}))} className="w-full rounded-lg border px-2 py-2" /></label>)}
          <p className={Math.abs(totalSeleccion - n(monto)) < 0.005 && n(monto) > 0 ? 'text-sm text-green-700' : 'text-sm text-amber-700'}>Distribuido: {money(totalSeleccion)} / {money(monto || 0)}</p>
        </div>
        <Button type="submit" disabled={saving || pendientePago <= 0 || n(monto) <= 0 || Math.abs(totalSeleccion - n(monto)) >= 0.005}><RotateCcw className="mr-2 h-4 w-4" />Registrar devolución</Button>
      </form>
    </Card>
    <Card hover={false} className="p-4">
      <h3 className="mb-3 font-semibold">Historial de devoluciones</h3>
      {!pago.devoluciones?.length ? <p className="text-sm text-gray-500">Este pago todavía no tiene devoluciones.</p> : pago.devoluciones.map(d => <div key={d.id_devolucion} className="mb-3 rounded-lg border p-3">
        <div className="flex flex-wrap justify-between gap-2"><b>Devolución #{d.id_devolucion} · {money(d.monto)}</b><span className="text-sm">{d.estado}</span></div>
        <p className="text-sm text-gray-600">{d.fecha} · {d.tipo} · {d.razon}</p>
        <p className="mt-1 text-sm">Entregado: {money(d.monto_entregado)} · Pendiente: {money(d.saldo_pendiente)}</p>
        {d.reversiones.map((r,i) => <p key={i} className="text-xs text-gray-500">Factura cobrable #{r.id_factura_cobro}: revertido {money(r.monto_revertido)}</p>)}
        {d.entregas.map(e => <p key={e.id_entrega} className="text-xs text-gray-500">Entrega {e.fecha}: {money(e.monto)} · {e.tipo_pago} {e.referencia || ''}</p>)}
        {n(d.saldo_pendiente) > 0 && <Button size="sm" variant="outline" className="mt-2" onClick={() => { setDevolucionActiva(d.id_devolucion); setMontoEntrega(n(d.saldo_pendiente).toFixed(2)); }}><Wallet className="mr-2 h-4 w-4" />Registrar entrega</Button>}
      </div>)}
      {devolucionActiva !== null && <form onSubmit={entregar} className="mt-4 grid gap-3 rounded-lg bg-gray-50 p-3 sm:grid-cols-2">
        <label className="text-sm">Fecha de entrega<input required type="date" value={fechaEntrega} onChange={e => setFechaEntrega(e.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2" /></label>
        <label className="text-sm">Importe entregado<input required type="number" min="0.01" max={n(pago.devoluciones.find(d => d.id_devolucion === devolucionActiva)?.saldo_pendiente)} step="0.01" value={montoEntrega} onChange={e => setMontoEntrega(e.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2" /></label>
        <label className="text-sm">Método<select value={metodo} onChange={e => setMetodo(e.target.value)} className="mt-1 w-full rounded-lg border bg-white px-3 py-2"><option value="TRANSFERENCIA">Transferencia</option><option value="EFECTIVO">Efectivo</option><option value="CHEQUE">Cheque</option><option value="OTRO">Otro</option></select></label>
        <label className="text-sm">Referencia<input value={referencia} onChange={e => setReferencia(e.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2" /></label>
        <div className="sm:col-span-2 flex gap-2"><Button type="submit" disabled={saving}>Guardar entrega ejecutada</Button><Button type="button" variant="outline" onClick={() => setDevolucionActiva(null)}>Cancelar</Button></div>
      </form>}
    </Card>
    <div className="flex justify-end"><Button variant="outline" onClick={() => void cargar()} disabled={loading}><RefreshCw className="mr-2 h-4 w-4" />Actualizar</Button></div>
  </div>;
}
