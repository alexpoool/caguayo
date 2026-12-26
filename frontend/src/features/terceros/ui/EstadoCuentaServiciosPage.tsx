import { useMemo, useState } from 'react';
import { MovimientosClienteAcciones } from './MovimientosClienteAcciones';
import { Link, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, Download, Printer, AlertTriangle, FileText } from 'lucide-react';
import { Card, PageHeader } from '@/shared/ui/components';
import { clientesService, estadoCuentaServiciosService, monedaService } from '@/services/api';

type Documento = {
  id_factura_servicio: number;
  codigo_factura?: string | null;
  codigo_prefactura?: string | null;
  codigo_definitiva?: string | null;
  tipo_documento?: string;
  estado_documental?: string;
  fecha_emision?: string | null;
  fecha_vencimiento?: string | null;
  importe_original: number | string;
  importe_vigente: number | string;
  pagado: number | string;
  saldo_pendiente: number | string;
  estado_financiero: string;
  situacion_vencimiento: string;
  dias_vencida: number | null;
  tramo_antiguedad: string;
  moneda?: string | null;
  simbolo_moneda?: string | null;
};
type EstadoCuenta = {
  cliente: { id_cliente: number; nombre: string; nit?: string };
  filtros: Record<string, unknown>;
  resumen_por_moneda: Array<{
    id_moneda: number; moneda?: string; simbolo_moneda?: string;
    total_facturado: number | string; total_rectificado: number | string; total_pagado: number | string;
    saldo_pendiente: number | string; saldo_vencido: number | string;
    antiguedad: Record<string, number | string>;
  }>;
  documentos: Documento[];
  pagos: Array<Record<string, any>>;
  movimientos: Array<Record<string, any>>;
  nota?: string;
};
const n = (v: unknown) => Number(v ?? 0);
const money = (v: unknown, symbol = '') => `${symbol} ${n(v).toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`.trim();
const dateText = (v?: string | null) => v ? new Date(`${v.slice(0, 10)}T00:00:00`).toLocaleDateString('es-ES') : '—';
const csvCell = (v: unknown) => `"${String(v ?? '').replace(/"/g, '""')}"`;

export function EstadoCuentaServiciosPage() {
  const { id } = useParams<{ id: string }>();
  const clienteId = Number(id);
  const [fechaDesde, setFechaDesde] = useState('');
  const [fechaHasta, setFechaHasta] = useState('');
  const [fechaCorte, setFechaCorte] = useState(() => {
    const hoy = new Date();
    return `${hoy.getFullYear()}-${String(hoy.getMonth() + 1).padStart(2, '0')}-${String(hoy.getDate()).padStart(2, '0')}`;
  });
  const [monedaId, setMonedaId] = useState('');
  const [situacion, setSituacion] = useState('');
  const [tramo, setTramo] = useState('');
  const [tipoMovimiento, setTipoMovimiento] = useState('');
  const [limite1, setLimite1] = useState(30);
  const [limite2, setLimite2] = useState(60);
  const [limite3, setLimite3] = useState(90);
  const cliente = useQuery({ queryKey: ['estado-cuenta-cliente', clienteId], queryFn: () => clientesService.getCliente(clienteId), enabled: clienteId > 0 });
  const monedas = useQuery({ queryKey: ['estado-cuenta-monedas'], queryFn: () => monedaService.getMonedas(0, 100) });
  const filtros = useMemo(() => ({
    fecha_desde: fechaDesde || undefined,
    fecha_hasta: fechaHasta || undefined,
    fecha_corte: fechaCorte || undefined,
    id_moneda: monedaId ? Number(monedaId) : undefined,
    situacion: situacion || undefined,
    tramo_antiguedad: tramo || undefined,
    tipo_movimiento: tipoMovimiento || undefined,
    dias_tramo_1: limite1,
    dias_tramo_2: limite2,
    dias_tramo_3: limite3,
  }), [fechaDesde, fechaHasta, fechaCorte, monedaId, situacion, tramo, tipoMovimiento, limite1, limite2, limite3]);
  const estado = useQuery<EstadoCuenta>({
    queryKey: ['estado-cuenta-servicios', clienteId, filtros],
    queryFn: () => estadoCuentaServiciosService.consultar(clienteId, filtros),
    enabled: clienteId > 0 && limite1 > 0 && limite1 < limite2 && limite2 < limite3,
  });
  const data = estado.data;

  const exportarCSV = () => {
    if (!data) return;
    const rows: unknown[][] = [
      ['Estado de cuenta de servicios', data.cliente.nombre],
      ['NIT', data.cliente.nit || ''],
      ['Fecha de corte', fechaCorte],
      [],
      ['Resumen por moneda'],
      ['Moneda', 'Facturado', 'Rectificado neto', 'Cobrado', 'Pendiente', 'Vencido', '1-' + limite1, (limite1 + 1) + '-' + limite2, (limite2 + 1) + '-' + limite3, 'Más de ' + limite3],
      ...data.resumen_por_moneda.map(x => [x.moneda, x.total_facturado, x.total_rectificado, x.total_pagado, x.saldo_pendiente, x.saldo_vencido, x.antiguedad?.TRAMO_1, x.antiguedad?.TRAMO_2, x.antiguedad?.TRAMO_3, x.antiguedad?.MAS_3]),
      [],
      ['Documentos', 'Tipo', 'Emisión', 'Vencimiento', 'Importe vigente', 'Cobrado', 'Pendiente', 'Estado', 'Antigüedad'],
      ...data.documentos.map(x => [x.codigo_factura || x.codigo_prefactura || x.id_factura_servicio, x.tipo_documento, x.fecha_emision, x.fecha_vencimiento, x.importe_vigente, x.pagado, x.saldo_pendiente, x.estado_financiero, x.tramo_antiguedad]),
      [],
      ['Pagos', 'Fecha', 'Referencia', 'Estado', 'Importe', 'Moneda'],
      ...data.pagos.map(p => [p.id_pago, p.fecha, p.referencia, p.estado, p.monto ?? p.importe, p.id_moneda]),
      [],
      ['Movimientos', 'Fecha efectiva', 'Tipo', 'Concepto', 'Importe', 'Moneda', 'Estado', 'Fecha prevista', 'Creado', 'Medio de pago', 'Referencia', 'Justificante', 'Origen', 'Destino', 'Factura servicio', 'Pago', 'Usuario creador', 'Usuario confirmador', 'Confirmado en', 'Usuario rechazo', 'Rechazado en', 'Motivo rechazo', 'Días pendiente'],
      ...data.movimientos.map(m => [m.id_movimiento, m.fecha_efectiva, m.tipo, m.concepto, m.monto, m.id_moneda, m.estado, m.fecha_prevista, m.creado_en, m.medio_pago, m.referencia, m.justificante, m.origen, m.destino, m.id_factura_servicio, m.id_pago, m.id_usuario_creador, m.id_usuario_confirmador, m.confirmado_en, m.id_usuario_rechazo, m.rechazado_en, m.motivo_rechazo, m.dias_pendiente]),
    ];
    const csv = '\uFEFF' + rows.map(row => row.map(csvCell).join(';')).join('\r\n');
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = `estado-cuenta-servicios-cliente-${clienteId}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const monedaNombre = (idMoneda: number) => monedas.data?.find(m => m.id_moneda === idMoneda)?.denominacion || `Moneda #${idMoneda}`;
  const limitesValidos = limite1 > 0 && limite1 < limite2 && limite2 < limite3;

  return <div className="space-y-5 p-4 md:p-6">
    <div className="flex flex-wrap items-center justify-between gap-3 print:hidden">
      <Link to={`/clientes/${clienteId}`} className="inline-flex items-center gap-2 text-sm text-brand-700 hover:underline"><ArrowLeft className="h-4 w-4" /> Volver al cliente</Link>
      <div className="flex gap-2">
        <button onClick={exportarCSV} disabled={!data} className="inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm disabled:opacity-50"><Download className="h-4 w-4" /> Exportar CSV</button>
        <button onClick={() => window.print()} disabled={!data} className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-3 py-2 text-sm text-white disabled:opacity-50"><Printer className="h-4 w-4" /> Imprimir / PDF</button>
      </div>
    </div>
    <PageHeader title="Estado de cuenta de servicios" subtitle={cliente.data ? `${cliente.data.nombre} · NIT: ${cliente.data.nit || 'No registrado'}` : 'Obligaciones, cobros y antigüedad de saldos.'} />
    <Card hover={false} className="space-y-4 p-4 print:hidden">
      <h2 className="font-semibold">Filtros de consulta</h2>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <label className="text-sm">Desde<input type="date" value={fechaDesde} onChange={e => setFechaDesde(e.target.value)} className="mt-1 w-full rounded border p-2" /></label>
        <label className="text-sm">Hasta<input type="date" value={fechaHasta} onChange={e => setFechaHasta(e.target.value)} className="mt-1 w-full rounded border p-2" /></label>
        <label className="text-sm">Fecha de corte<input type="date" value={fechaCorte} onChange={e => setFechaCorte(e.target.value)} className="mt-1 w-full rounded border p-2" /></label>
        <label className="text-sm">Moneda<select value={monedaId} onChange={e => setMonedaId(e.target.value)} className="mt-1 w-full rounded border bg-white p-2"><option value="">Todas</option>{monedas.data?.map(m => <option key={m.id_moneda} value={m.id_moneda}>{m.denominacion}</option>)}</select></label>
        <label className="text-sm">Situación financiera<select value={situacion} onChange={e => setSituacion(e.target.value)} className="mt-1 w-full rounded border bg-white p-2"><option value="">Todas</option><option value="PENDIENTE">Pendiente</option><option value="PARCIAL">Parcial</option><option value="PAGADA">Pagada</option></select></label>
        <label className="text-sm">Antigüedad<select value={tramo} onChange={e => setTramo(e.target.value)} className="mt-1 w-full rounded border bg-white p-2"><option value="">Todos</option><option value="SIN_VENCIMIENTO">Sin vencimiento</option><option value="NO_VENCIDO">No vencido</option><option value="TRAMO_1">Primer tramo</option><option value="TRAMO_2">Segundo tramo</option><option value="TRAMO_3">Tercer tramo</option><option value="MAS_3">Más antiguo</option><option value="SALDADA">Saldada</option></select></label>
        <label className="text-sm">Tipo de movimiento<select value={tipoMovimiento} onChange={e => setTipoMovimiento(e.target.value)} className="mt-1 w-full rounded border bg-white p-2"><option value="">Todos</option><option value="ENTRADA">Entrada</option><option value="SALIDA">Salida</option></select></label>
      </div>
      <div className="rounded-lg border p-3">
        <h3 className="mb-2 text-sm font-semibold">Configurar tramos de antigüedad (días)</h3>
        <div className="grid grid-cols-3 gap-3">
          <label className="text-sm">Primer límite<input type="number" min="1" value={limite1} onChange={e => setLimite1(Number(e.target.value))} className="mt-1 w-full rounded border p-2" /></label>
          <label className="text-sm">Segundo límite<input type="number" min="2" value={limite2} onChange={e => setLimite2(Number(e.target.value))} className="mt-1 w-full rounded border p-2" /></label>
          <label className="text-sm">Tercer límite<input type="number" min="3" value={limite3} onChange={e => setLimite3(Number(e.target.value))} className="mt-1 w-full rounded border p-2" /></label>
        </div>
        {!limitesValidos && <p role="alert" className="mt-2 text-sm text-red-700">Los límites deben ser positivos y crecientes.</p>}
      </div>
    </Card>
    {estado.isLoading && <p role="status">Cargando estado de cuenta…</p>}
    {estado.isError && <p role="alert" className="rounded border border-red-200 bg-red-50 p-3 text-red-700">No se pudo cargar el estado de cuenta. Verifica tus permisos y los filtros.</p>}
    {data && <>
      {data.resumen_por_moneda.some(x => n(x.saldo_vencido) > 0) && (
        <div role="alert" className="flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 p-4 text-red-800">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" />
          <div><p className="font-semibold">El cliente tiene saldos vencidos.</p><p className="text-sm">Revisa los documentos vencidos y su antigüedad antes de realizar el seguimiento de cobro.</p></div>
        </div>
      )}
      <section className="space-y-3">
        <h2 className="text-lg font-semibold">Resumen financiero por moneda</h2>
        <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
          {data.resumen_por_moneda.map(x => <Card key={x.id_moneda} hover={false} className="p-4">
            <h3 className="font-semibold">{x.moneda || monedaNombre(x.id_moneda)}</h3>
            <div className="mt-3 grid grid-cols-2 gap-3 text-sm">
              <div><p className="text-gray-500">Facturado</p><p className="font-semibold">{money(x.total_facturado, x.simbolo_moneda || '')}</p></div>
              <div><p className="text-gray-500">Rectificado neto</p><p className="font-semibold">{money(x.total_rectificado, x.simbolo_moneda || '')}</p></div>
              <div><p className="text-gray-500">Cobrado</p><p className="font-semibold">{money(x.total_pagado, x.simbolo_moneda || '')}</p></div>
              <div><p className="text-gray-500">Pendiente</p><p className="font-semibold">{money(x.saldo_pendiente, x.simbolo_moneda || '')}</p></div>
              <div><p className="text-gray-500">Vencido</p><p className={`font-semibold ${n(x.saldo_vencido) > 0 ? 'text-red-700' : ''}`}>{money(x.saldo_vencido, x.simbolo_moneda || '')}</p></div>
            </div>
            <div className="mt-3 border-t pt-3 text-xs text-gray-600">
              {[`1–${limite1}: ${money(x.antiguedad?.TRAMO_1)}`, `${limite1 + 1}–${limite2}: ${money(x.antiguedad?.TRAMO_2)}`, `${limite2 + 1}–${limite3}: ${money(x.antiguedad?.TRAMO_3)}`, `>${limite3}: ${money(x.antiguedad?.MAS_3)}`].join(' · ')}
            </div>
          </Card>)}
          {!data.resumen_por_moneda.length && <p className="text-sm text-gray-500">No hay documentos para los filtros seleccionados.</p>}
        </div>
      </section>
      <section className="space-y-3">
        <h2 className="flex items-center gap-2 text-lg font-semibold"><FileText className="h-5 w-5" /> Documentos y vencimientos</h2>
        <div className="overflow-x-auto rounded-lg border bg-white">
          <table className="min-w-full text-sm"><thead className="bg-gray-50 text-left"><tr>{['Documento','Emisión','Vencimiento','Importe','Cobrado','Pendiente','Situación','Antigüedad'].map(h => <th key={h} className="whitespace-nowrap px-3 py-2">{h}</th>)}</tr></thead>
            <tbody>{data.documentos.map(d => <tr key={d.id_factura_servicio} className="border-t">
              <td className="px-3 py-2"><div className="font-medium">{d.codigo_factura || d.codigo_definitiva || d.codigo_prefactura || `Factura #${d.id_factura_servicio}`}</div><div className="text-xs text-gray-500">{d.tipo_documento} · {d.estado_documental}</div></td>
              <td className="whitespace-nowrap px-3 py-2">{dateText(d.fecha_emision)}</td><td className="whitespace-nowrap px-3 py-2">{dateText(d.fecha_vencimiento)}</td>
              <td className="whitespace-nowrap px-3 py-2">{money(d.importe_vigente,d.simbolo_moneda || '')}</td><td className="whitespace-nowrap px-3 py-2">{money(d.pagado,d.simbolo_moneda || '')}</td><td className="whitespace-nowrap px-3 py-2">{money(d.saldo_pendiente,d.simbolo_moneda || '')}</td>
              <td className="px-3 py-2">{d.estado_financiero}</td><td className="px-3 py-2">{d.situacion_vencimiento === 'VENCIDA' ? <span className="inline-flex items-center gap-1 font-semibold text-red-700"><AlertTriangle className="h-4 w-4" /> {d.dias_vencida} días</span> : d.tramo_antiguedad}</td>
            </tr>)}</tbody>
          </table>
        </div>
      </section>
      <section className="space-y-3">
        <h2 className="text-lg font-semibold">Pagos registrados</h2>
        {data.pagos.length ? <div className="space-y-2">{data.pagos.map((p, i) => <details key={p.id_pago ?? i} className="rounded-lg border bg-white p-3"><summary className="cursor-pointer font-medium">Pago #{p.id_pago} · {p.fecha || '—'} · {p.referencia || 'Sin referencia'} · {p.estado || ''}</summary><pre className="mt-2 whitespace-pre-wrap text-xs text-gray-600">{JSON.stringify(p, null, 2)}</pre></details>)}</div> : <p className="text-sm text-gray-500">No hay pagos asociados a los documentos filtrados.</p>}
      </section>
      <section className="space-y-3">
        <h2 className="text-lg font-semibold">Movimientos monetarios</h2>
        <MovimientosClienteAcciones clienteId={clienteId} documentos={data.documentos} pagos={data.pagos as Array<{ id_pago: number; referencia?: string | null }>} monedas={monedas.data || []} movimientos={data.movimientos as Array<{ id_movimiento: number; estado: string }>} />
        {data.movimientos.length ? <div className="space-y-2">{data.movimientos.map((m, i) => <details open key={m.id_movimiento ?? i} className="rounded-lg border bg-white p-3"><summary className="cursor-pointer text-sm"><span className="font-semibold">{m.tipo} · {m.concepto}</span> · {money(m.monto)} · {m.estado}{m.estado === 'PENDIENTE' && Number.isFinite(Number(m.dias_pendiente)) ? <span className="ml-2 text-amber-700">Pendiente desde hace {m.dias_pendiente} días</span> : null}</summary><dl className="mt-3 grid grid-cols-1 gap-2 text-xs sm:grid-cols-2 lg:grid-cols-3">{[['ID',m.id_movimiento],['Fecha efectiva',m.fecha_efectiva],['Fecha prevista',m.fecha_prevista],['Creado',m.creado_en],['Moneda',m.id_moneda],['Medio de pago',m.medio_pago],['Referencia',m.referencia],['Justificante',m.justificante],['Origen',m.origen],['Destino',m.destino],['Factura de servicio',m.id_factura_servicio],['Pago relacionado',m.id_pago],['Usuario creador',m.id_usuario_creador],['Usuario confirmador',m.id_usuario_confirmador],['Confirmado en',m.confirmado_en],['Usuario de rechazo',m.id_usuario_rechazo],['Rechazado en',m.rechazado_en],['Motivo de rechazo',m.motivo_rechazo],['Clave de idempotencia',m.clave_idempotencia]].map(([label,value]) => <div key={String(label)}><dt className="text-gray-500">{label}</dt><dd className="break-words">{value ?? '—'}</dd></div>)}</dl></details>)}</div> : <p className="text-sm text-gray-500">No hay movimientos monetarios registrados.</p>}
      </section>
      {data.nota && <p className="text-xs text-gray-500">{data.nota}</p>}
    </>}
  </div>;
}
