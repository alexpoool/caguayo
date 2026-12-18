import { Fragment, useEffect, useMemo, useState, type FormEvent } from 'react';
import { CreditCard, Search, RefreshCw, ArrowRight, CheckCircle2, Clock3, ChevronDown, ChevronUp, ReceiptText } from 'lucide-react';
import toast from 'react-hot-toast';
import { apiClient } from '@/shared/infrastructure/http/api';
import { Link } from 'react-router-dom';

type Cliente = { id_cliente: number; nombre: string; nit: string };
type Moneda = { id_moneda: number; nombre: string; denominacion: string; simbolo: string };
type Factura = { id_factura: number; codigo_factura: string; fecha: string; monto: string | number; pago_actual: string | number; saldo_pendiente: string | number };
type Pago = { id_pago_proyecto: number; id_cliente: number; cliente: string; id_moneda: number; moneda: string; fecha: string; monto: string | number; tipo_pago: string; referencia: string; estado: string; total_aplicado: string | number; pendiente_aplicar: string | number };
type FacturaAplicada = {
  id_distribucion: number; id_factura: number; codigo_factura: string;
  fecha_factura: string; importe_factura: string | number;
  monto_aplicado: string | number; fecha_aplicacion: string;
};
type DetallePago = {
  id_pago_proyecto: number; total_pago: string | number;
  total_distribuido: string | number; pendiente_aplicar: string | number;
  facturas: FacturaAplicada[];
};

const hoy = () => {
  const d = new Date();
  return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-');
};
const n = (v: string | number | undefined) => Number(v || 0);
const fmt = (v: string | number) => n(v).toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export function PagosProyectoPage() {
  const [clientes, setClientes] = useState<Cliente[]>([]);
  const [monedas, setMonedas] = useState<Moneda[]>([]);
  const [pagos, setPagos] = useState<Pago[]>([]);
  const [detalles, setDetalles] = useState<Record<number, DetallePago>>({});
  const [pagoDetalleAbierto, setPagoDetalleAbierto] = useState<number | null>(null);
  const [cargandoDetalle, setCargandoDetalle] = useState<number | null>(null);
  const [busqueda, setBusqueda] = useState('');
  const [idCliente, setIdCliente] = useState('');
  const [idMoneda, setIdMoneda] = useState('');
  const [fecha, setFecha] = useState(hoy());
  const [monto, setMonto] = useState('');
  const [metodo, setMetodo] = useState('TRANSFERENCIA');
  const [referencia, setReferencia] = useState('');
  const [observaciones, setObservaciones] = useState('');
  const [facturas, setFacturas] = useState<Factura[]>([]);
  const [totalPendiente, setTotalPendiente] = useState(0);
  const [disponibleNuevoPago, setDisponibleNuevoPago] = useState(0);
  const [pagoActivo, setPagoActivo] = useState<Pago | null>(null);
  const [fechaAplicacion, setFechaAplicacion] = useState(hoy());
  const [aplicaciones, setAplicaciones] = useState<Record<number, string>>({});
  const [cargando, setCargando] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [clavePago, setClavePago] = useState(() => crypto.randomUUID());
  const [claveDistribucion, setClaveDistribucion] = useState(() => crypto.randomUUID());

  const totalSeleccionado = useMemo(
    () => Object.values(aplicaciones).reduce((s, v) => s + Math.round(n(v) * 100), 0) / 100,
    [aplicaciones],
  );

  const cargarPagos = async () => {
    const result = await apiClient.get<Pago[]>('/proyecto/pagos');
    setPagos(result);
  };

  const cargarBase = async () => {
    setCargando(true);
    try {
      const [cs, ms, ps] = await Promise.all([
        apiClient.get<Cliente[]>('/proyecto/pagos/clientes'),
        apiClient.get<Moneda[]>('/proyecto/pagos/monedas'),
        apiClient.get<Pago[]>('/proyecto/pagos'),
      ]);
      setClientes(cs);
      setMonedas(ms);
      setPagos(ps);
    } catch (error: any) {
      toast.error(error.message || 'No se pudieron cargar los datos.');
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => { void cargarBase(); }, []);

  const alternarDetalle = async (idPago: number) => {
    if (pagoDetalleAbierto === idPago) {
      setPagoDetalleAbierto(null);
      return;
    }
    setPagoDetalleAbierto(idPago);
    if (detalles[idPago]) return;
    setCargandoDetalle(idPago);
    try {
      const detalle = await apiClient.get<DetallePago>(
        '/proyecto/pagos/' + idPago + '/distribuciones',
      );
      setDetalles((actual) => ({ ...actual, [idPago]: detalle }));
    } catch (error: any) {
      setPagoDetalleAbierto(null);
      toast.error(error.message || 'No se pudo cargar el detalle del pago.');
    } finally {
      setCargandoDetalle(null);
    }
  };

  const buscarClientes = async () => {
    try {
      setClientes(await apiClient.get<Cliente[]>('/proyecto/pagos/clientes', { q: busqueda }));
    } catch (error: any) {
      toast.error(error.message || 'Error al buscar clientes.');
    }
  };

  const cargarFacturas = async (cliente: string, moneda: string) => {
    if (!cliente || !moneda) {
      setFacturas([]);
      setTotalPendiente(0);
      setDisponibleNuevoPago(0);
      return;
    }
    try {
      const result = await apiClient.get<{ facturas: Factura[]; total_pendiente: string | number; disponible_nuevo_pago: string | number }>(
        '/proyecto/pagos/pendientes', { id_cliente: cliente, id_moneda: moneda },
      );
      setFacturas(result.facturas);
      setTotalPendiente(n(result.total_pendiente));
      setDisponibleNuevoPago(n(result.disponible_nuevo_pago));
    } catch (error: any) {
      setFacturas([]);
      setTotalPendiente(0);
      setDisponibleNuevoPago(0);
      toast.error(error.message || 'Error al consultar saldos pendientes.');
    }
  };

  const registrar = async (event: FormEvent) => {
    event.preventDefault();
    if (!idCliente || !idMoneda || !referencia.trim()) {
      toast.error('Completa cliente, moneda y referencia.');
      return;
    }
    if (n(monto) <= 0 || n(monto) > disponibleNuevoPago) {
      toast.error('El importe debe ser positivo y no superar el total pendiente.');
      return;
    }
    setGuardando(true);
    try {
      await apiClient.post('/proyecto/pagos', {
        id_cliente: Number(idCliente),
        id_moneda: Number(idMoneda),
        fecha,
        monto,
        tipo_pago: metodo,
        referencia: referencia.trim(),
        clave_idempotencia: clavePago,
        observaciones: observaciones.trim() || undefined,
      });
      toast.success('Pago registrado. Debes distribuirlo entre facturas.');
      setMonto('');
      setReferencia('');
      setObservaciones('');
      setClavePago(crypto.randomUUID());
      await Promise.all([cargarPagos(), cargarFacturas(idCliente, idMoneda)]);
    } catch (error: any) {
      toast.error(error.message || 'No se pudo registrar el pago.');
    } finally {
      setGuardando(false);
    }
  };

  const abrirDistribucion = async (pago: Pago) => {
    setPagoActivo(pago);
    setAplicaciones({});
    setFechaAplicacion(hoy());
    setClaveDistribucion(crypto.randomUUID());
    try {
      const result = await apiClient.get<{ facturas: Factura[] }>(
        '/proyecto/pagos/pendientes',
        { id_cliente: pago.id_cliente, id_moneda: pago.id_moneda },
      );
      setFacturas(result.facturas);
    } catch (error: any) {
      setFacturas([]);
      toast.error(error.message || 'No se pudieron cargar las facturas del pago.');
    }
  };

  const distribuir = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!pagoActivo) return;
    const items = Object.entries(aplicaciones)
      .filter(([, value]) => n(value) > 0)
      .map(([id, value]) => ({ id_factura: Number(id), monto_aplicado: value }));
    if (!items.length || totalSeleccionado > n(pagoActivo.pendiente_aplicar)) {
      toast.error('Selecciona aplicaciones válidas dentro del importe pendiente.');
      return;
    }
    setGuardando(true);
    try {
      const result = await apiClient.post<{ pendiente_aplicar: string | number }>(
        '/proyecto/pagos/' + pagoActivo.id_pago_proyecto + '/distribuciones',
        { fecha_aplicacion: fechaAplicacion, clave_idempotencia: claveDistribucion, aplicaciones: items },
      );
      toast.success(n(result.pendiente_aplicar) === 0 ? 'Pago completamente distribuido.' : 'Distribución parcial guardada.');
      setPagoActivo(null);
      setAplicaciones({});
      setDetalles((actual) => { const siguiente = { ...actual }; delete siguiente[pagoActivo.id_pago_proyecto]; return siguiente; });
      setClaveDistribucion(crypto.randomUUID());
      await Promise.all([cargarPagos(), cargarFacturas(idCliente, idMoneda)]);
    } catch (error: any) {
      toast.error(error.message || 'No se pudo distribuir el pago.');
    } finally {
      setGuardando(false);
    }
  };

  const monedaSeleccionada = monedas.find((m) => String(m.id_moneda) === idMoneda);

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-brand-100 bg-gradient-to-r from-brand-50 to-brand-50 p-4">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-gradient-to-br from-brand-500 to-brand-600 p-3 shadow-lg"><CreditCard className="h-8 w-8 text-white" /></div>
          <div><h1 className="text-2xl font-bold text-gray-900">Pagos de proyectos</h1><p className="text-sm text-gray-600">Registro de pagos y distribución entre facturas del mismo cliente.</p></div>
        </div>
        <div className="flex items-center gap-2">
          <Link to="/proyectos/proyectos" className="rounded-lg border bg-white px-3 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50">Volver a proyectos</Link>
          <button onClick={() => void cargarBase()} disabled={cargando} className="inline-flex items-center gap-2 rounded-lg border bg-white px-3 py-2 text-sm"><RefreshCw className="h-4 w-4" />Actualizar</button>
        </div>
      </header>

      <section className="space-y-4 rounded-xl border bg-white p-5 shadow-sm">
        <h2 className="text-lg font-semibold">Registrar pago recibido</h2>
        <form onSubmit={registrar} className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <label className="text-sm font-medium">Buscar cliente</label>
              <div className="flex gap-2">
                <input value={busqueda} onChange={(e) => setBusqueda(e.target.value)} placeholder="Nombre o NIT" className="min-w-0 flex-1 rounded-lg border px-3 py-2 text-sm" />
                <button type="button" onClick={() => void buscarClientes()} className="rounded-lg border px-3"><Search className="h-4 w-4" /></button>
              </div>
              <select required value={idCliente} onChange={(e) => { setIdCliente(e.target.value); void cargarFacturas(e.target.value, idMoneda); }} className="w-full rounded-lg border bg-white px-3 py-2 text-sm">
                <option value="">Selecciona cliente</option>
                {clientes.map((c) => <option key={c.id_cliente} value={c.id_cliente}>{c.nombre} · {c.nit}</option>)}
              </select>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">Moneda</label>
              <select required value={idMoneda} onChange={(e) => { setIdMoneda(e.target.value); void cargarFacturas(idCliente, e.target.value); }} className="w-full rounded-lg border bg-white px-3 py-2 text-sm">
                <option value="">Selecciona moneda</option>
                {monedas.map((m) => <option key={m.id_moneda} value={m.id_moneda}>{m.denominacion} ({m.simbolo})</option>)}
              </select>
            </div>
          </div>
          <div className="grid gap-4 md:grid-cols-4">
            <div><label className="mb-1 block text-sm font-medium">Fecha de recepción</label><input type="date" required max={hoy()} value={fecha} onChange={(e) => setFecha(e.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm" /></div>
            <div><label className="mb-1 block text-sm font-medium">Importe recibido</label><input type="number" required min="0.01" step="0.01" max={disponibleNuevoPago} value={monto} onChange={(e) => setMonto(e.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm" /></div>
            <div><label className="mb-1 block text-sm font-medium">Método de pago</label><input required maxLength={50} value={metodo} onChange={(e) => setMetodo(e.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm" /></div>
            <div><label className="mb-1 block text-sm font-medium">Referencia obligatoria</label><input required maxLength={100} value={referencia} onChange={(e) => setReferencia(e.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm" /></div>
          </div>
          <div><label className="mb-1 block text-sm font-medium">Observaciones</label><textarea rows={2} value={observaciones} onChange={(e) => setObservaciones(e.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm" /></div>
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-gray-50 p-3">
            <div><p className="text-xs uppercase text-gray-500">Total pendiente elegible</p><p className="text-lg font-bold">{monedaSeleccionada?.simbolo || ''} {fmt(totalPendiente)}</p><p className="text-xs text-gray-500">Máximo disponible para registrar ahora: {monedaSeleccionada?.simbolo || ''} {fmt(disponibleNuevoPago)}.</p></div>
            <button type="submit" disabled={guardando || !idCliente || !idMoneda || disponibleNuevoPago <= 0} className="rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50">{guardando ? 'Guardando…' : 'Registrar pago'}</button>
          </div>
        </form>
      </section>

      <section className="space-y-4 rounded-xl border bg-white p-5 shadow-sm">
        <div className="flex items-center justify-between"><h2 className="text-lg font-semibold">Pagos registrados</h2><span className="text-sm text-gray-500">{pagos.length} registros</span></div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[800px] text-left text-sm">
            <thead className="bg-gray-50 text-xs uppercase text-gray-500"><tr><th className="px-3 py-3">Fecha / referencia</th><th className="px-3 py-3">Cliente</th><th className="px-3 py-3">Importe</th><th className="px-3 py-3">Aplicado</th><th className="px-3 py-3">Pendiente</th><th className="px-3 py-3">Estado</th><th className="px-3 py-3 text-right">Acción</th></tr></thead>
            <tbody className="divide-y">
              {pagos.map((p) => {
                const detalle = detalles[p.id_pago_proyecto];
                const detalleAbierto = pagoDetalleAbierto === p.id_pago_proyecto;
                return (
                  <Fragment key={p.id_pago_proyecto}>
                    <tr>
                      <td className="px-3 py-3"><b>{p.fecha}</b><p className="text-xs text-gray-500">{p.referencia}</p></td>
                      <td className="px-3 py-3">{p.cliente}<p className="text-xs text-gray-500">{p.tipo_pago}</p></td>
                      <td className="px-3 py-3">{p.moneda} {fmt(p.monto)}</td>
                      <td className="px-3 py-3">{fmt(p.total_aplicado)}</td>
                      <td className="px-3 py-3">{fmt(p.pendiente_aplicar)}</td>
                      <td className="px-3 py-3">{p.estado === 'APLICADO' ? <span className="inline-flex items-center gap-1 text-green-700"><CheckCircle2 className="h-4 w-4" />Aplicado</span> : <span className="inline-flex items-center gap-1 text-amber-700"><Clock3 className="h-4 w-4" />Pendiente</span>}</td>
                      <td className="px-3 py-3 text-right">
                        <div className="flex flex-wrap justify-end gap-2">
                          <button type="button" onClick={() => void alternarDetalle(p.id_pago_proyecto)} className="inline-flex items-center gap-1 rounded-lg border px-3 py-1.5 text-xs font-semibold">
                            Detalle {detalleAbierto ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                          </button>
                          {p.estado === 'PENDIENTE_DISTRIBUCION' && <button type="button" onClick={() => void abrirDistribucion(p)} className="inline-flex items-center gap-1 rounded-lg border border-brand-200 px-3 py-1.5 text-xs font-semibold text-brand-700">Distribuir <ArrowRight className="h-3.5 w-3.5" /></button>}
                        </div>
                      </td>
                    </tr>
                    {detalleAbierto && (
                      <tr key={`detalle-${p.id_pago_proyecto}`}>
                        <td colSpan={7} className="bg-gray-50 p-4">
                          {cargandoDetalle === p.id_pago_proyecto ? (
                            <p className="py-4 text-sm text-gray-500">Cargando detalle de distribución...</p>
                          ) : detalle ? (
                            <div className="space-y-3">
                              <div className="grid gap-2 text-sm sm:grid-cols-3">
                                <p>Total del pago: <b>{p.moneda} {fmt(detalle.total_pago)}</b></p>
                                <p>Total distribuido: <b>{p.moneda} {fmt(detalle.total_distribuido)}</b></p>
                                <p>Pendiente de aplicar: <b>{p.moneda} {fmt(detalle.pendiente_aplicar)}</b></p>
                              </div>
                              {detalle.facturas.length ? (
                                <div className="overflow-x-auto">
                                  <table className="w-full min-w-[650px] text-left text-sm">
                                    <thead className="text-xs uppercase text-gray-500"><tr><th className="px-3 py-2">Factura</th><th className="px-3 py-2">Fecha factura</th><th className="px-3 py-2">Importe total</th><th className="px-3 py-2">Aplicado por este pago</th><th className="px-3 py-2">Fecha aplicación</th></tr></thead>
                                    <tbody className="divide-y">
                                      {detalle.facturas.map((f) => (
                                        <tr key={f.id_distribucion}>
                                          <td className="px-3 py-3 font-medium">{f.codigo_factura} <span className="text-xs text-gray-500">#{f.id_factura}</span></td>
                                          <td className="px-3 py-3">{f.fecha_factura}</td>
                                          <td className="px-3 py-3">{p.moneda} {fmt(f.importe_factura)}</td>
                                          <td className="px-3 py-3 font-semibold">{p.moneda} {fmt(f.monto_aplicado)}</td>
                                          <td className="px-3 py-3">{f.fecha_aplicacion}</td>
                                        </tr>
                                      ))}
                                    </tbody>
                                  </table>
                                </div>
                              ) : <p className="py-4 text-center text-sm text-gray-500">Este pago todavía no tiene distribuciones.</p>}
                            </div>
                          ) : null}
                        </td>
                      </tr>
                    )}
                  </Fragment>
                );
              })}
              {pagos.length === 0 && <tr><td colSpan={7} className="p-8 text-center text-gray-500">Todavía no hay pagos registrados.</td></tr>}
            </tbody>
          </table>
        </div>
      </section>

      {pagoActivo && <section className="space-y-4 rounded-xl border border-brand-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2"><div><h2 className="text-lg font-semibold">Distribuir pago #{pagoActivo.id_pago_proyecto}</h2><p className="text-sm text-gray-500">{pagoActivo.cliente} · {pagoActivo.referencia}</p></div><button type="button" onClick={() => setPagoActivo(null)} className="rounded-lg border px-3 py-2 text-sm">Cerrar</button></div>
        <div className="grid gap-3 rounded-lg bg-gray-50 p-3 sm:grid-cols-3"><div><p className="text-xs text-gray-500">Importe</p><b>{fmt(pagoActivo.monto)}</b></div><div><p className="text-xs text-gray-500">Pendiente de aplicar</p><b>{fmt(pagoActivo.pendiente_aplicar)}</b></div><div><p className="text-xs text-gray-500">Seleccionado</p><b>{fmt(totalSeleccionado)}</b></div></div>
        <form onSubmit={distribuir} className="space-y-4">
          <div><label className="mb-1 block text-sm font-medium">Fecha de aplicación</label><input type="date" max={hoy()} required value={fechaAplicacion} onChange={(e) => setFechaAplicacion(e.target.value)} className="rounded-lg border px-3 py-2 text-sm" /></div>
          <div className="overflow-x-auto"><table className="w-full min-w-[650px] text-left text-sm">
            <thead className="bg-gray-50 text-xs uppercase text-gray-500"><tr><th className="px-3 py-2">Factura</th><th className="px-3 py-2">Importe</th><th className="px-3 py-2">Pagado</th><th className="px-3 py-2">Saldo</th><th className="px-3 py-2">Aplicar</th></tr></thead>
            <tbody className="divide-y">{facturas.map((f) => <tr key={f.id_factura}><td className="px-3 py-3">{f.codigo_factura}<p className="text-xs text-gray-500">{f.fecha}</p></td><td className="px-3 py-3">{fmt(f.monto)}</td><td className="px-3 py-3">{fmt(f.pago_actual)}</td><td className="px-3 py-3 font-semibold">{fmt(f.saldo_pendiente)}</td><td className="px-3 py-3"><input type="number" min="0" max={Math.min(n(f.saldo_pendiente), n(pagoActivo.pendiente_aplicar))} step="0.01" value={aplicaciones[f.id_factura] || ''} onChange={(e) => setAplicaciones((prev) => ({ ...prev, [f.id_factura]: e.target.value }))} className="w-32 rounded-lg border px-2 py-1.5" /></td></tr>)}
            {facturas.length === 0 && <tr><td colSpan={5} className="p-8 text-center text-gray-500">No hay facturas elegibles pendientes para este cliente y moneda.</td></tr>}</tbody>
          </table></div>
          <div className="flex flex-wrap items-center justify-between gap-3 border-t pt-3"><p className="text-xs text-gray-500">Puedes distribuir por partes. El pago quedará aplicado al llegar a cero el importe pendiente.</p><button type="submit" disabled={guardando || totalSeleccionado <= 0 || totalSeleccionado > n(pagoActivo.pendiente_aplicar)} className="rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50">{guardando ? 'Aplicando…' : 'Registrar distribución'}</button></div>
        </form>
      </section>}
    </div>
  );
}
