import { Fragment, useCallback, useEffect, useMemo, useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, ChevronDown, ChevronUp, CreditCard, Search } from 'lucide-react';
import toast from 'react-hot-toast';
import { apiClient } from '@/shared/infrastructure/http/api';
import { clientesService, monedaService } from '@/services/api';
import type { Cliente } from '@/types/ventas';
import type { Moneda } from '@/types/moneda';
import {
  Button, Card, CreateButton, FormModal, MobileRecordCard, PageHeader,
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/shared/ui/components';

type FacturaCobrable = {
  id_factura_cobro: number;
  tipo_origen: 'FACTURA' | 'FACTURA_SERVICIO';
  codigo_factura?: string | null;
  importe: number | string;
  pagado: number | string;
  saldo: number | string;
};

type AplicacionPago = {
  id_distribucion: number;
  id_factura_cobro: number;
  tipo_origen: 'FACTURA' | 'FACTURA_SERVICIO';
  monto_aplicado: number | string;
};

type Pago = {
  id_pago: number;
  id_cliente: number;
  id_moneda: number;
  fecha: string;
  monto: number | string;
  tipo_pago: string;
  referencia: string;
  referencia_normalizada: string;
  estado: string;
  monto_distribuido: number | string;
  monto_sin_distribuir: number | string;
  aplicaciones: AplicacionPago[];
  devoluciones?: { id_devolucion: number; fecha: string; monto: number | string; razon: string; estado: string; tipo: string; monto_entregado: number | string; saldo_pendiente: number | string }[];
};

const hoy = () => {
  const d = new Date();
  return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-');
};
const n = (value: number | string | undefined) => Number(value || 0);
const fmt = (value: number | string) => n(value).toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export function PagosProyectoPage() {
  const navigate = useNavigate();
  const [clientes, setClientes] = useState<Cliente[]>([]);
  const [monedas, setMonedas] = useState<Moneda[]>([]);
  const [pagos, setPagos] = useState<Pago[]>([]);
  const [facturas, setFacturas] = useState<FacturaCobrable[]>([]);
  const [filtro, setFiltro] = useState('');
  const [detalleAbierto, setDetalleAbierto] = useState<number | null>(null);
  const [registroAbierto, setRegistroAbierto] = useState(false);
  const [cargando, setCargando] = useState(false);
  const [guardando, setGuardando] = useState(false);

  const [idCliente, setIdCliente] = useState('');
  const [idMoneda, setIdMoneda] = useState('');
  const [fecha, setFecha] = useState(hoy());
  const [monto, setMonto] = useState('');
  const [tipoPago, setTipoPago] = useState('TRANSFERENCIA');
  const [referencia, setReferencia] = useState('');
  const [observaciones, setObservaciones] = useState('');
  const [aplicaciones, setAplicaciones] = useState<Record<number, string>>({});
  const [claveIdempotencia, setClaveIdempotencia] = useState(() => crypto.randomUUID());

  const totalAplicado = useMemo(
    () => Object.values(aplicaciones).reduce((total, value) => total + Math.round(n(value) * 100), 0) / 100,
    [aplicaciones],
  );
  const pagosFiltrados = useMemo(() => {
    const query = filtro.trim().toLocaleLowerCase();
    if (!query) return pagos;
    return pagos.filter((pago) => {
      const cliente = clientes.find((item) => item.id_cliente === pago.id_cliente);
      const moneda = monedas.find((item) => item.id_moneda === pago.id_moneda);
      return [cliente?.nombre, pago.referencia, pago.tipo_pago, moneda?.denominacion, pago.estado, pago.fecha]
        .some((value) => String(value || '').toLocaleLowerCase().includes(query));
    });
  }, [pagos, clientes, monedas, filtro]);

  const cargarDatos = useCallback(async () => {
    setCargando(true);
    try {
      const [listaClientes, listaMonedas, listaPagos] = await Promise.all([
        clientesService.getClientes(0, 1000, 'CLIENTE,AMBAS'),
        monedaService.getMonedas(0, 100),
        apiClient.get<Pago[]>('/pagos'),
      ]);
      setClientes(listaClientes);
      setMonedas(listaMonedas);
      setPagos(listaPagos);
    } catch (error: any) {
      toast.error(error.message || 'No se pudieron cargar los pagos.');
    } finally {
      setCargando(false);
    }
  }, []);

  useEffect(() => { void cargarDatos(); }, [cargarDatos]);

  const cargarFacturasPendientes = async (clienteId: string, monedaId: string) => {
    setAplicaciones({});
    if (!clienteId || !monedaId) {
      setFacturas([]);
      return;
    }
    try {
      const resultado = await apiClient.get<FacturaCobrable[]>(
        '/pagos/facturas-pendientes',
        { id_cliente: Number(clienteId), id_moneda: Number(monedaId) },
      );
      setFacturas(resultado);
    } catch (error: any) {
      setFacturas([]);
      toast.error(error.message || 'No se pudieron consultar las facturas pendientes.');
    }
  };

  const limpiarFormulario = () => {
    setIdCliente('');
    setIdMoneda('');
    setFecha(hoy());
    setMonto('');
    setTipoPago('TRANSFERENCIA');
    setReferencia('');
    setObservaciones('');
    setFacturas([]);
    setAplicaciones({});
    setClaveIdempotencia(crypto.randomUUID());
  };

  const registrarPago = async (event: FormEvent) => {
    event.preventDefault();
    const importe = Math.round(n(monto) * 100) / 100;
    const items = Object.entries(aplicaciones)
      .filter(([, value]) => n(value) > 0)
      .map(([id, value]) => ({
        id_factura_cobro: Number(id),
        monto_aplicado: Math.round(n(value) * 100) / 100,
      }));

    if (!idCliente || !idMoneda || !referencia.trim()) {
      toast.error('Selecciona cliente y moneda, e introduce la referencia obligatoria.');
      return;
    }
    if (importe <= 0) {
      toast.error('El importe recibido debe ser mayor que cero.');
      return;
    }
    if (!items.length || Math.abs(totalAplicado - importe) >= 0.005) {
      toast.error('La suma aplicada debe coincidir exactamente con el importe recibido. No se admiten anticipos ni saldos sin distribuir.');
      return;
    }
    if (items.some((item) => item.monto_aplicado <= 0 || item.monto_aplicado > n(facturas.find((f) => f.id_factura_cobro === item.id_factura_cobro)?.saldo))) {
      toast.error('Hay una aplicación que supera el saldo pendiente de su factura.');
      return;
    }

    setGuardando(true);
    try {
      await apiClient.post<Pago>('/pagos', {
        id_cliente: Number(idCliente),
        id_moneda: Number(idMoneda),
        fecha,
        monto: importe,
        tipo_pago: tipoPago,
        referencia: referencia.trim(),
        clave_idempotencia: claveIdempotencia,
        observaciones: observaciones.trim() || undefined,
        aplicaciones: items,
      });
      toast.success('Pago registrado y distribuido correctamente.');
      setRegistroAbierto(false);
      limpiarFormulario();
      await cargarDatos();
    } catch (error: any) {
      toast.error(error.message || 'No se pudo registrar el pago.');
    } finally {
      setGuardando(false);
    }
  };

  const nombreCliente = (id: number) => clientes.find((item) => item.id_cliente === id)?.nombre || `Cliente #${id}`;
  const nombreMoneda = (id: number) => {
    const moneda = monedas.find((item) => item.id_moneda === id);
    return moneda?.simbolo || moneda?.denominacion || `Moneda #${id}`;
  };
  const estadoPago = (pago: Pago) => pago.estado === 'APLICADO'
    ? <span className="inline-flex items-center gap-1 rounded-full bg-green-100 px-2.5 py-1 text-xs font-medium text-green-800"><CheckCircle2 className="h-3.5 w-3.5" />Aplicado</span>
    : <span className="inline-flex items-center rounded-full bg-amber-100 px-2.5 py-1 text-xs font-medium text-amber-800">{pago.estado}</span>;

  return (
    <div className="space-y-5 p-4 md:p-6">
      <PageHeader
        title="Pagos de clientes"
        subtitle="Registra el dinero recibido y distribúyelo entre facturas generales y de servicios."
        actions={<CreateButton label="Registrar pago" onClick={() => { limpiarFormulario(); setRegistroAbierto(true); }} />}
      />

      <Card hover={false} className="overflow-hidden">
        <div className="flex flex-col gap-3 border-b border-gray-100 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="font-semibold text-gray-900">Pagos registrados</h2>
            <p className="text-sm text-gray-500">{pagosFiltrados.length} de {pagos.length} pagos</p>
          </div>
          <div className="relative w-full sm:max-w-xs">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
            <input value={filtro} onChange={(event) => setFiltro(event.target.value)} placeholder="Buscar cliente, referencia…" className="w-full rounded-lg border border-gray-300 py-2 pl-9 pr-3 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100" />
          </div>
        </div>

        <div className="space-y-3 p-3 md:hidden">
          {pagosFiltrados.map((pago) => {
            const abierto = detalleAbierto === pago.id_pago;
            return (
              <Fragment key={pago.id_pago}>
                <MobileRecordCard
                  title={nombreCliente(pago.id_cliente)}
                  subtitle={`Pago #${pago.id_pago} · ${pago.fecha}`}
                  icon={<CreditCard className="h-5 w-5" />}
                  badges={estadoPago(pago)}
                  fields={[
                    { label: 'Importe recibido', value: <b>{nombreMoneda(pago.id_moneda)} {fmt(pago.monto)}</b> },
                    { label: 'Aplicado', value: `${nombreMoneda(pago.id_moneda)} ${fmt(pago.monto_distribuido)}` },
                    { label: 'Referencia', value: pago.referencia },
                    { label: 'Método', value: pago.tipo_pago },
                    { label: 'Devoluciones', value: `${pago.devoluciones?.length || 0} movimiento(s)` },
                  ]}
                  actions={<Button size="sm" variant="outline" onClick={() => navigate(`/proyectos/proyectos?vista=pago&id=${pago.id_pago}`)}>Ver detalle</Button>}
                />
                {pago.devoluciones?.map(d => <div key={d.id_devolucion} className="ml-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm"><div className="flex justify-between gap-2"><b>Devolución #{d.id_devolucion} · {nombreMoneda(pago.id_moneda)} {fmt(d.monto)}</b><span>{d.fecha}</span></div><p>{d.razon}</p><p className="text-xs text-gray-600">{d.tipo} · {d.estado} · Entregado {fmt(d.monto_entregado)} · Pendiente {fmt(d.saldo_pendiente)}</p></div>)}
                {abierto && <div className="rounded-lg bg-gray-50 p-3 text-sm">
                  {pago.aplicaciones.map((aplicacion) => (
                    <div key={aplicacion.id_distribucion} className="flex justify-between gap-3 border-b py-2 last:border-0">
                      <span>{aplicacion.tipo_origen === 'FACTURA_SERVICIO' ? 'Factura de servicio' : 'Factura general'} · obligación #{aplicacion.id_factura_cobro}</span>
                      <b>{nombreMoneda(pago.id_moneda)} {fmt(aplicacion.monto_aplicado)}</b>
                    </div>
                  ))}
                </div>}
              </Fragment>
            );
          })}
          {!pagosFiltrados.length && !cargando && <p className="py-10 text-center text-sm text-gray-500">No hay pagos registrados.</p>}
        </div>

        <div className="hidden overflow-x-auto md:block">
          <Table>
            <TableHeader className="bg-gradient-to-r from-brand-50 to-brand-50">
              <TableRow>
                <TableHead>Fecha</TableHead><TableHead>Cliente / referencia</TableHead><TableHead>Importe</TableHead><TableHead>Distribuido</TableHead><TableHead>Estado</TableHead><TableHead className="text-right">Detalle</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {pagosFiltrados.map((pago) => {
                const abierto = detalleAbierto === pago.id_pago;
                return (
                  <Fragment key={pago.id_pago}>
                    <TableRow>
                      <TableCell className="whitespace-nowrap">{pago.fecha}</TableCell>
                      <TableCell><p className="font-medium">{nombreCliente(pago.id_cliente)}</p><p className="text-xs text-gray-500">{pago.referencia} · {pago.tipo_pago}</p></TableCell>
                      <TableCell className="font-semibold">{nombreMoneda(pago.id_moneda)} {fmt(pago.monto)}</TableCell>
                      <TableCell>{fmt(pago.monto_distribuido)}</TableCell>
                      <TableCell>{estadoPago(pago)}</TableCell>
                      <TableCell className="text-right"><Button size="sm" variant="outline" onClick={() => navigate(`/proyectos/proyectos?vista=pago&id=${pago.id_pago}`)}>Ver detalle</Button></TableCell>
                    </TableRow>
                    {pago.devoluciones?.map(d => <TableRow key={`devolucion-${d.id_devolucion}`}><TableCell className="text-amber-800">{d.fecha}</TableCell><TableCell><p className="font-medium">Devolución #{d.id_devolucion} · Pago #{pago.id_pago}</p><p className="text-xs text-gray-500">{d.razon}</p></TableCell><TableCell className="font-semibold text-amber-800">-{nombreMoneda(pago.id_moneda)} {fmt(d.monto)}</TableCell><TableCell>{fmt(d.monto_entregado)} entregado</TableCell><TableCell>{d.estado}</TableCell><TableCell className="text-right"><Button size="sm" variant="outline" onClick={() => navigate(`/proyectos/proyectos?vista=pago&id=${pago.id_pago}`)}>Ver detalle</Button></TableCell></TableRow>)}
                    {abierto && <TableRow><TableCell colSpan={6} className="bg-gray-50">
                      <div className="space-y-2">
                        {pago.aplicaciones.map((aplicacion) => (
                          <div key={aplicacion.id_distribucion} className="flex justify-between gap-3 border-b py-2 last:border-0">
                            <span>{aplicacion.tipo_origen === 'FACTURA_SERVICIO' ? 'Factura de servicio' : 'Factura general'} · obligación #{aplicacion.id_factura_cobro}</span>
                            <b>{nombreMoneda(pago.id_moneda)} {fmt(aplicacion.monto_aplicado)}</b>
                          </div>
                        ))}
                      </div>
                    </TableCell></TableRow>}
                  </Fragment>
                );
              })}
              {!pagosFiltrados.length && <TableRow><TableCell colSpan={6} className="py-10 text-center text-gray-500">{cargando ? 'Cargando…' : 'No hay pagos registrados.'}</TableCell></TableRow>}
            </TableBody>
          </Table>
        </div>
      </Card>

      <FormModal
        isOpen={registroAbierto}
        onClose={() => { setRegistroAbierto(false); limpiarFormulario(); }}
        title="Registrar pago recibido"
        subtitle="El pago y sus aplicaciones se guardan juntos en una sola operación."
        icon={<CreditCard className="h-6 w-6" />}
        size="xl"
        footer={
          <>
            <Button variant="outline" onClick={() => { setRegistroAbierto(false); limpiarFormulario(); }} disabled={guardando}>Cancelar</Button>
            <Button type="submit" form="pago-unificado-form" isLoading={guardando} disabled={guardando || !idCliente || !idMoneda || n(monto) <= 0 || !referencia.trim() || Math.abs(totalAplicado - n(monto)) >= 0.005}>Registrar pago</Button>
          </>
        }
      >
        <form id="pago-unificado-form" onSubmit={registrarPago} className="space-y-4 p-4 md:p-6">
          <div className="grid gap-3 sm:grid-cols-2">
            <div><label className="mb-1 block text-sm font-medium">Cliente *</label><select required value={idCliente} onChange={(event) => { setIdCliente(event.target.value); void cargarFacturasPendientes(event.target.value, idMoneda); }} className="w-full rounded-lg border bg-white px-3 py-2 text-sm"><option value="">Seleccionar cliente</option>{clientes.map((cliente) => <option key={cliente.id_cliente} value={cliente.id_cliente}>{cliente.nombre}</option>)}</select></div>
            <div><label className="mb-1 block text-sm font-medium">Moneda *</label><select required value={idMoneda} onChange={(event) => { setIdMoneda(event.target.value); void cargarFacturasPendientes(idCliente, event.target.value); }} className="w-full rounded-lg border bg-white px-3 py-2 text-sm"><option value="">Seleccionar moneda</option>{monedas.map((moneda) => <option key={moneda.id_moneda} value={moneda.id_moneda}>{moneda.denominacion} ({moneda.simbolo})</option>)}</select></div>
            <div><label className="mb-1 block text-sm font-medium">Fecha *</label><input type="date" required value={fecha} max={hoy()} onChange={(event) => setFecha(event.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm" /></div>
            <div><label className="mb-1 block text-sm font-medium">Importe recibido *</label><input type="number" required min="0.01" step="0.01" value={monto} onChange={(event) => setMonto(event.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm" /></div>
            <div><label className="mb-1 block text-sm font-medium">Método de pago *</label><select required value={tipoPago} onChange={(event) => setTipoPago(event.target.value)} className="w-full rounded-lg border bg-white px-3 py-2 text-sm"><option value="TRANSFERENCIA">Transferencia</option><option value="EFECTIVO">Efectivo</option><option value="CHEQUE">Cheque</option><option value="OTRO">Otro</option></select></div>
            <div><label className="mb-1 block text-sm font-medium">Referencia obligatoria *</label><input required maxLength={100} value={referencia} onChange={(event) => setReferencia(event.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm" /></div>
          </div>
          <div><label className="mb-1 block text-sm font-medium">Observaciones</label><textarea rows={2} value={observaciones} onChange={(event) => setObservaciones(event.target.value)} className="w-full rounded-lg border px-3 py-2 text-sm" /></div>

          <section className="space-y-3 rounded-xl border p-3">
            <div className="flex flex-wrap items-center justify-between gap-2"><div><h3 className="font-semibold">Distribución entre facturas</h3><p className="text-xs text-gray-500">Puedes combinar facturas generales y facturas de servicios del mismo cliente y moneda.</p></div><div className="text-right text-sm"><p>Aplicado: <b>{fmt(totalAplicado)}</b></p><p>Del pago: <b>{fmt(monto || 0)}</b></p></div></div>
            {!idCliente || !idMoneda ? <p className="py-5 text-center text-sm text-gray-500">Selecciona primero el cliente y la moneda.</p> : !facturas.length ? <p className="py-5 text-center text-sm text-gray-500">No hay facturas cobrables pendientes para esta combinación.</p> : (
              <div className="max-h-64 space-y-2 overflow-y-auto">
                {facturas.map((factura) => (
                  <div key={factura.id_factura_cobro} className="grid gap-2 rounded-lg bg-gray-50 p-3 sm:grid-cols-[1fr_8rem] sm:items-center">
                    <div><p className="font-medium">{factura.codigo_factura || `Obligación #${factura.id_factura_cobro}`}</p><p className="text-xs text-gray-500">{factura.tipo_origen === 'FACTURA_SERVICIO' ? 'Factura de servicio' : 'Factura general'} · Saldo: {fmt(factura.saldo)}</p></div>
                    <input type="number" min="0" max={n(factura.saldo)} step="0.01" placeholder="0.00" value={aplicaciones[factura.id_factura_cobro] || ''} onChange={(event) => setAplicaciones((actual) => ({ ...actual, [factura.id_factura_cobro]: event.target.value }))} className="w-full rounded-lg border px-2 py-2 text-sm" />
                  </div>
                ))}
              </div>
            )}
            <p className={Math.abs(totalAplicado - n(monto)) < 0.005 && n(monto) > 0 ? 'text-sm font-medium text-green-700' : 'text-sm text-amber-700'}>La suma aplicada debe coincidir con el importe recibido. No se permiten anticipos ni importes sin distribuir.</p>
          </section>
        </form>
      </FormModal>
    </div>
  );
}
