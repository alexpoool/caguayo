import { Fragment, useEffect, useMemo, useRef, useState, type FormEvent } from 'react';
import {
  ArrowRight, CheckCircle2, Clock3, CreditCard, Eye, Search,
} from 'lucide-react';
import toast from 'react-hot-toast';
import { apiClient } from '@/shared/infrastructure/http/api';
import {
  Button, Card, CreateButton, FormModal, MobileRecordCard, PageHeader,
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/shared/ui/components';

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
  const [busquedaCliente, setBusquedaCliente] = useState('');
  const [selectorClienteAbierto, setSelectorClienteAbierto] = useState(false);
  const selectorClienteRef = useRef<HTMLDivElement>(null);
  const [filtro, setFiltro] = useState('');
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
  const [registroAbierto, setRegistroAbierto] = useState(false);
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
  const pagosFiltrados = useMemo(() => {
    const q = filtro.trim().toLocaleLowerCase();
    if (!q) return pagos;
    return pagos.filter((p) =>
      [p.cliente, p.referencia, p.tipo_pago, p.moneda, p.estado, p.fecha]
        .some((v) => String(v || '').toLocaleLowerCase().includes(q)),
    );
  }, [pagos, filtro]);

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

  useEffect(() => {
    if (!registroAbierto || !selectorClienteAbierto) return;
    const termino = busquedaCliente.trim();
    const temporizador = window.setTimeout(async () => {
      try {
        const resultados = await apiClient.get<Cliente[]>('/proyecto/pagos/clientes', termino ? { q: termino } : undefined);
        setClientes(resultados);
      } catch (error: any) {
        toast.error(error.message || 'Error al buscar clientes.');
      }
    }, 250);
    return () => window.clearTimeout(temporizador);
  }, [busquedaCliente, selectorClienteAbierto, registroAbierto]);

  useEffect(() => {
    const cerrarAlHacerClicFuera = (event: MouseEvent) => {
      if (selectorClienteRef.current && !selectorClienteRef.current.contains(event.target as Node)) {
        setSelectorClienteAbierto(false);
      }
    };
    document.addEventListener('mousedown', cerrarAlHacerClicFuera);
    return () => document.removeEventListener('mousedown', cerrarAlHacerClicFuera);
  }, []);

  const alternarDetalle = async (idPago: number) => {
    if (pagoDetalleAbierto === idPago) {
      setPagoDetalleAbierto(null);
      return;
    }
    setPagoDetalleAbierto(idPago);
    if (detalles[idPago]) return;
    setCargandoDetalle(idPago);
    try {
      const detalle = await apiClient.get<DetallePago>('/proyecto/pagos/' + idPago + '/distribuciones');
      setDetalles((actual) => ({ ...actual, [idPago]: detalle }));
    } catch (error: any) {
      setPagoDetalleAbierto(null);
      toast.error(error.message || 'No se pudo cargar el detalle del pago.');
    } finally {
      setCargandoDetalle(null);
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
        id_cliente: Number(idCliente), id_moneda: Number(idMoneda), fecha, monto,
        tipo_pago: metodo, referencia: referencia.trim(), clave_idempotencia: clavePago,
        observaciones: observaciones.trim() || undefined,
      });
      toast.success('Pago registrado. Debes distribuirlo entre facturas.');
      setMonto('');
      setReferencia('');
      setObservaciones('');
      setClavePago(crypto.randomUUID());
      setRegistroAbierto(false);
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
        '/proyecto/pagos/pendientes', { id_cliente: pago.id_cliente, id_moneda: pago.id_moneda },
      );
      setFacturas(result.facturas);
    } catch (error: any) {
      setFacturas([]);
      toast.error(error.message || 'No se pudieron cargar las facturas del pago.');
    }
  };

  const distribuir = async (event: FormEvent) => {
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
      const idPago = pagoActivo.id_pago_proyecto;
      setPagoActivo(null);
      setAplicaciones({});
      setDetalles((actual) => { const siguiente = { ...actual }; delete siguiente[idPago]; return siguiente; });
      setClaveDistribucion(crypto.randomUUID());
      await cargarPagos();
    } catch (error: any) {
      toast.error(error.message || 'No se pudo distribuir el pago.');
    } finally {
      setGuardando(false);
    }
  };

  const monedaSeleccionada = monedas.find((m) => String(m.id_moneda) === idMoneda);
  const clienteSeleccionado = clientes.find((c) => String(c.id_cliente) === idCliente);
  const estadoPago = (p: Pago) => p.estado === 'APLICADO'
    ? <span className="inline-flex items-center gap-1 rounded-full bg-green-100 px-2.5 py-1 text-xs font-medium text-green-800"><CheckCircle2 className="h-3.5 w-3.5" />Aplicado</span>
    : <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-1 text-xs font-medium text-amber-800"><Clock3 className="h-3.5 w-3.5" />Pendiente</span>;

  const renderDetalle = (p: Pago) => {
    const detalle = detalles[p.id_pago_proyecto];
    if (cargandoDetalle === p.id_pago_proyecto) return <p className="py-4 text-sm text-gray-500">Cargando detalle de distribución…</p>;
    if (!detalle) return null;
    return (
      <div className="space-y-3 rounded-lg bg-gray-50 p-3 sm:p-4">
        <div className="grid gap-2 text-sm sm:grid-cols-3">
          <p>Total del pago: <b>{p.moneda} {fmt(detalle.total_pago)}</b></p>
          <p>Total distribuido: <b>{p.moneda} {fmt(detalle.total_distribuido)}</b></p>
          <p>Pendiente de aplicar: <b>{p.moneda} {fmt(detalle.pendiente_aplicar)}</b></p>
        </div>
        {detalle.facturas.length ? (
          <Table>
            <TableHeader className="bg-white text-xs uppercase text-gray-500">
              <TableRow><TableHead>Factura</TableHead><TableHead>Fecha</TableHead><TableHead>Importe factura</TableHead><TableHead>Aplicado por este pago</TableHead><TableHead>Fecha aplicación</TableHead></TableRow>
            </TableHeader>
            <TableBody>
              {detalle.facturas.map((f) => (
                <TableRow key={f.id_distribucion}>
                  <TableCell className="font-medium">{f.codigo_factura}<span className="ml-1 text-xs text-gray-500">#{f.id_factura}</span></TableCell>
                  <TableCell>{f.fecha_factura}</TableCell>
                  <TableCell>{p.moneda} {fmt(f.importe_factura)}</TableCell>
                  <TableCell className="font-semibold">{p.moneda} {fmt(f.monto_aplicado)}</TableCell>
                  <TableCell>{f.fecha_aplicacion}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        ) : <p className="py-3 text-center text-sm text-gray-500">Este pago todavía no tiene distribuciones.</p>}
      </div>
    );
  };

  return (
    <div className="space-y-5 p-4 md:p-6">
      <PageHeader
        title="Pagos de proyectos"
        subtitle="Consulta los pagos recibidos y administra su distribución entre facturas."
        actions={<CreateButton label="Registrar pago" onClick={() => { setBusquedaCliente(''); setSelectorClienteAbierto(false); setRegistroAbierto(true); }} />}
      />

      <Card hover={false} className="overflow-hidden">
        <div className="flex flex-col gap-3 border-b border-gray-100 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="font-semibold text-gray-900">Pagos registrados</h2>
            <p className="text-sm text-gray-500">{pagosFiltrados.length} de {pagos.length} pagos</p>
          </div>
          <div className="relative w-full sm:max-w-xs">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
            <input value={filtro} onChange={(e) => setFiltro(e.target.value)} placeholder="Buscar cliente, referencia…" className="w-full rounded-lg border border-gray-300 py-2 pl-9 pr-3 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100" />
          </div>
        </div>

        <div className="space-y-3 p-3 md:hidden">
          {pagosFiltrados.map((p) => {
            const abierto = pagoDetalleAbierto === p.id_pago_proyecto;
            return (
              <Fragment key={p.id_pago_proyecto}>
                <MobileRecordCard
                  title={p.cliente}
                  subtitle={`Pago #${p.id_pago_proyecto} · ${p.fecha}`}
                  icon={<CreditCard className="h-5 w-5" />}
                  badges={estadoPago(p)}
                  fields={[
                    { label: 'Importe', value: <b>{p.moneda} {fmt(p.monto)}</b> },
                    { label: 'Aplicado', value: `${p.moneda} ${fmt(p.total_aplicado)}` },
                    { label: 'Pendiente', value: `${p.moneda} ${fmt(p.pendiente_aplicar)}` },
                    { label: 'Referencia', value: p.referencia },
                    { label: 'Método', value: p.tipo_pago },
                  ]}
                  actions={
                    <>
                      <Button size="sm" variant="outline" onClick={() => void alternarDetalle(p.id_pago_proyecto)} leftIcon={<Eye className="h-4 w-4" />}>
                        {abierto ? 'Ocultar detalle' : 'Ver detalle'}
                      </Button>
                      {p.estado === 'PENDIENTE_DISTRIBUCION' && <Button size="sm" onClick={() => void abrirDistribucion(p)} leftIcon={<ArrowRight className="h-4 w-4" />}>Distribuir</Button>}
                    </>
                  }
                />
                {abierto && <div className="px-1">{renderDetalle(p)}</div>}
              </Fragment>
            );
          })}
          {pagosFiltrados.length === 0 && <p className="py-10 text-center text-sm text-gray-500">{filtro ? 'No hay pagos que coincidan con la búsqueda.' : 'Todavía no hay pagos registrados.'}</p>}
        </div>

        <div className="hidden overflow-x-auto md:block">
          <Table>
            <TableHeader className="bg-gradient-to-r from-brand-50 to-brand-50">
              <TableRow>
                <TableHead>Fecha</TableHead>
                <TableHead>Cliente / referencia</TableHead>
                <TableHead>Importe</TableHead>
                <TableHead>Aplicado</TableHead>
                <TableHead>Pendiente</TableHead>
                <TableHead>Estado</TableHead>
                <TableHead className="text-right">Acciones</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {pagosFiltrados.map((p) => {
                const abierto = pagoDetalleAbierto === p.id_pago_proyecto;
                return (
                  <Fragment key={p.id_pago_proyecto}>
                    <TableRow>
                      <TableCell className="whitespace-nowrap font-medium">{p.fecha}</TableCell>
                      <TableCell>
                        <p className="font-medium text-gray-900">{p.cliente}</p>
                        <p className="text-xs text-gray-500">{p.referencia} · {p.tipo_pago}</p>
                      </TableCell>
                      <TableCell className="whitespace-nowrap font-semibold">{p.moneda} {fmt(p.monto)}</TableCell>
                      <TableCell className="whitespace-nowrap">{fmt(p.total_aplicado)}</TableCell>
                      <TableCell className="whitespace-nowrap">{fmt(p.pendiente_aplicar)}</TableCell>
                      <TableCell>{estadoPago(p)}</TableCell>
                      <TableCell>
                        <div className="flex justify-end gap-2">
                          <Button size="sm" variant="outline" onClick={() => void alternarDetalle(p.id_pago_proyecto)} leftIcon={<Eye className="h-4 w-4" />}>
                            {abierto ? 'Ocultar' : 'Detalle'}
                          </Button>
                          {p.estado === 'PENDIENTE_DISTRIBUCION' && <Button size="sm" onClick={() => void abrirDistribucion(p)} leftIcon={<ArrowRight className="h-4 w-4" />}>Distribuir</Button>}
                        </div>
                      </TableCell>
                    </TableRow>
                    {abierto && <TableRow><TableCell colSpan={7} className="bg-gray-50">{renderDetalle(p)}</TableCell></TableRow>}
                  </Fragment>
                );
              })}
              {pagosFiltrados.length === 0 && <TableRow><TableCell colSpan={7} className="py-12 text-center text-gray-500">{filtro ? 'No hay pagos que coincidan con la búsqueda.' : 'Todavía no hay pagos registrados.'}</TableCell></TableRow>}
            </TableBody>
          </Table>
        </div>
      </Card>

      <FormModal
        isOpen={registroAbierto}
        onClose={() => setRegistroAbierto(false)}
        title="Registrar pago recibido"
        subtitle="Registra el ingreso antes de distribuirlo entre las facturas."
        icon={<CreditCard className="h-6 w-6" />}
        size="lg"
        footer={
          <>
            <Button variant="outline" onClick={() => setRegistroAbierto(false)} disabled={guardando}>Cancelar</Button>
            <Button type="submit" form="pago-proyecto-form" isLoading={guardando} disabled={!idCliente || !idMoneda || disponibleNuevoPago <= 0}>Guardar pago</Button>
          </>
        }
      >
        <form id="pago-proyecto-form" onSubmit={registrar} className="space-y-4 p-4 md:p-6">
          <div ref={selectorClienteRef} className="relative">
            <label className="mb-1 block text-sm font-medium">Cliente *</label>
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
              <input
                required
                autoComplete="off"
                value={idCliente ? (clienteSeleccionado?.nombre || busquedaCliente) : busquedaCliente}
                onFocus={() => setSelectorClienteAbierto(true)}
                onChange={(e) => {
                  setBusquedaCliente(e.target.value);
                  setSelectorClienteAbierto(true);
                  if (idCliente) {
                    setIdCliente('');
                    setFacturas([]);
                    setTotalPendiente(0);
                    setDisponibleNuevoPago(0);
                  }
                }}
                placeholder="Buscar cliente por nombre o NIT..."
                className="w-full rounded-lg border py-2 pl-9 pr-3 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
              />
            </div>
            {selectorClienteAbierto && (
              <div className="absolute z-20 mt-1 max-h-56 w-full overflow-y-auto rounded-lg border border-gray-200 bg-white shadow-lg">
                {clientes.filter((c) => !busquedaCliente.trim() || (c.nombre + ' ' + c.nit).toLocaleLowerCase().includes(busquedaCliente.trim().toLocaleLowerCase())).length ? (
                  clientes.filter((c) => !busquedaCliente.trim() || (c.nombre + ' ' + c.nit).toLocaleLowerCase().includes(busquedaCliente.trim().toLocaleLowerCase())).map((c) => (
                    <button
                      key={c.id_cliente}
                      type="button"
                      onClick={() => {
                        setIdCliente(String(c.id_cliente));
                        setBusquedaCliente(c.nombre);
                        setSelectorClienteAbierto(false);
                        void cargarFacturas(String(c.id_cliente), idMoneda);
                      }}
                      className="w-full border-b border-gray-100 px-3 py-2 text-left text-sm last:border-0 hover:bg-brand-50"
                    >
                      <span className="block font-medium text-gray-900">{c.nombre}</span>
                      <span className="block text-xs text-gray-500">NIT: {c.nit}</span>
                    </button>
                  ))
                ) : (
                  <p className="px-3 py-3 text-sm text-gray-500">No se encontraron clientes.</p>
                )}
              </div>
            )}
            {idCliente && <p className="mt-1 text-xs text-green-700">Cliente seleccionado: {clienteSeleccionado?.nombre || ('#' + idCliente)}</p>}
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium">Moneda</label>
            <select required value={idMoneda} onChange={(e) => { setIdMoneda(e.target.value); void cargarFacturas(idCliente, e.target.value); }} className="w-full rounded-lg border bg-white px-3 py-2 text-sm">
              <option value="">Selecciona moneda</option>
              {monedas.map((m) => <option key={m.id_moneda} value={m.id_moneda}>{m.denominacion} ({m.simbolo})</option>)}
            </select>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div><label className="mb-1 block text-sm font-medium">Fecha de recepción</label><input type="date" required max={hoy()} value={fecha} onChange={(e) => setFecha(e.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm" /></div>
            <div><label className="mb-1 block text-sm font-medium">Importe recibido</label><input type="number" required min="0.01" step="0.01" max={disponibleNuevoPago} value={monto} onChange={(e) => setMonto(e.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm" /></div>
            <div><label className="mb-1 block text-sm font-medium">Método de pago</label><input required maxLength={50} value={metodo} onChange={(e) => setMetodo(e.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm" /></div>
            <div><label className="mb-1 block text-sm font-medium">Referencia obligatoria</label><input required maxLength={100} value={referencia} onChange={(e) => setReferencia(e.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm" /></div>
          </div>
          <div><label className="mb-1 block text-sm font-medium">Observaciones</label><textarea rows={2} value={observaciones} onChange={(e) => setObservaciones(e.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm" /></div>
          <div className="rounded-xl border border-brand-100 bg-brand-50/60 p-4">
            <div className="grid gap-2 sm:grid-cols-2">
              <div><p className="text-xs uppercase tracking-wide text-gray-500">Total pendiente elegible</p><p className="text-lg font-bold text-gray-900">{monedaSeleccionada?.simbolo || ''} {fmt(totalPendiente)}</p></div>
              <div><p className="text-xs uppercase tracking-wide text-gray-500">Máximo registrable</p><p className="text-lg font-bold text-gray-900">{monedaSeleccionada?.simbolo || ''} {fmt(disponibleNuevoPago)}</p></div>
            </div>
          </div>
        </form>
      </FormModal>

      <FormModal
        isOpen={!!pagoActivo}
        onClose={() => setPagoActivo(null)}
        title={pagoActivo ? `Distribuir pago #${pagoActivo.id_pago_proyecto}` : 'Distribuir pago'}
        subtitle={pagoActivo ? `${pagoActivo.cliente} · ${pagoActivo.referencia}` : undefined}
        icon={<ArrowRight className="h-6 w-6" />}
        size="xl"
        footer={
          <>
            <Button variant="outline" onClick={() => setPagoActivo(null)} disabled={guardando}>Cancelar</Button>
            <Button type="submit" form="distribuir-pago-form" isLoading={guardando} disabled={!pagoActivo || totalSeleccionado <= 0 || totalSeleccionado > n(pagoActivo.pendiente_aplicar)}>Registrar distribución</Button>
          </>
        }
      >
        {pagoActivo && (
          <form id="distribuir-pago-form" onSubmit={distribuir} className="space-y-4 p-4 md:p-6">
            <div className="grid gap-3 rounded-xl bg-gray-50 p-3 sm:grid-cols-3">
              <div><p className="text-xs text-gray-500">Importe del pago</p><b>{pagoActivo.moneda} {fmt(pagoActivo.monto)}</b></div>
              <div><p className="text-xs text-gray-500">Pendiente de aplicar</p><b>{pagoActivo.moneda} {fmt(pagoActivo.pendiente_aplicar)}</b></div>
              <div><p className="text-xs text-gray-500">Seleccionado</p><b>{pagoActivo.moneda} {fmt(totalSeleccionado)}</b></div>
            </div>
            <div><label className="mb-1 block text-sm font-medium">Fecha de aplicación</label><input type="date" max={hoy()} required value={fechaAplicacion} onChange={(e) => setFechaAplicacion(e.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm sm:max-w-xs" /></div>
            <Table>
              <TableHeader className="bg-gradient-to-r from-brand-50 to-brand-50">
                <TableRow><TableHead>Factura</TableHead><TableHead>Importe</TableHead><TableHead>Pagado</TableHead><TableHead>Saldo</TableHead><TableHead>Aplicar</TableHead></TableRow>
              </TableHeader>
              <TableBody>
                {facturas.map((f) => <TableRow key={f.id_factura}>
                  <TableCell><span className="font-medium">{f.codigo_factura}</span><p className="text-xs text-gray-500">{f.fecha}</p></TableCell>
                  <TableCell>{fmt(f.monto)}</TableCell>
                  <TableCell>{fmt(f.pago_actual)}</TableCell>
                  <TableCell className="font-semibold">{fmt(f.saldo_pendiente)}</TableCell>
                  <TableCell><input type="number" min="0" max={Math.min(n(f.saldo_pendiente), n(pagoActivo.pendiente_aplicar))} step="0.01" value={aplicaciones[f.id_factura] || ''} onChange={(e) => setAplicaciones((prev) => ({ ...prev, [f.id_factura]: e.target.value }))} className="w-28 rounded-lg border px-2 py-2 text-sm" /></TableCell>
                </TableRow>)}
                {facturas.length === 0 && <TableRow><TableCell colSpan={5} className="py-10 text-center text-gray-500">No hay facturas elegibles pendientes para este cliente y moneda.</TableCell></TableRow>}
              </TableBody>
            </Table>
            <p className="text-xs text-gray-500">Puedes distribuir por partes. El pago quedará completamente aplicado cuando el importe pendiente llegue a cero.</p>
          </form>
        )}
      </FormModal>
    </div>
  );
}
