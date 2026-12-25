import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Button, Card, PageHeader } from '@/shared/ui/components';
import { useAuth } from '@/shared/ui/auth';
import { apiClient } from '@/shared/infrastructure/http/api';
import { clientesService, monedaService } from '@/services/api';
import { PagosProyectoPage } from '@/features/proyectos/ui/PagosProyectoPage';

type Aplicacion = { id_distribucion: number; tipo_origen: string; codigo_factura?: string; monto_aplicado: number | string };
type Devolucion = { id_devolucion: number; fecha: string; razon: string; estado: string; reversiones: { id_distribucion: number; monto_revertido: number | string }[] };
type Pago = { id_pago: number; id_moneda: number; fecha: string; referencia: string; estado: string; aplicaciones: Aplicacion[]; devoluciones?: Devolucion[] };
type Movimiento = { id_movimiento: number; tipo: string; estado: string; concepto: string; monto: number | string; id_moneda: number; fecha_efectiva: string; fecha_prevista?: string; justificante: string; referencia?: string; id_factura_servicio?: number; id_pago?: number; motivo_rechazo?: string; origen?: string; destino?: string };
const importe = (v: number | string) => Number(v).toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export function EstadoFinancieroClientesPage() {
  const [params, setParams] = useSearchParams();
  const raw = params.get('cliente') || '';
  const id = /^\d+$/.test(raw) && Number(raw) > 0 ? Number(raw) : 0;
  const [registro, setRegistro] = useState(false);
  const { hasFuncionalidad } = useAuth();
  const clientes = useQuery({ queryKey: ['estado-financiero-clientes'], queryFn: () => clientesService.getClientes(0, 1000, 'CLIENTE,AMBAS') });
  const monedas = useQuery({ queryKey: ['estado-financiero-monedas'], queryFn: () => monedaService.getMonedas(0, 100) });
  const pagos = useQuery({ queryKey: ['estado-financiero-pagos', id], queryFn: () => apiClient.get<Pago[]>('/pagos', { id_cliente: id }), enabled: !!id });
  const movimientos = useQuery({ queryKey: ['estado-financiero-movimientos', id], queryFn: () => apiClient.get<Movimiento[]>('/pagos/movimientos-cliente', { id_cliente: id }), enabled: !!id });
  const moneda = (m: number) => monedas.data?.find(x => x.id_moneda === m)?.denominacion || `Moneda #${m}`;
  const cerrar = () => { setRegistro(false); void pagos.refetch(); void movimientos.refetch(); };
  const servicios = (pagos.data || []).filter(p => p.aplicaciones.some(a => a.tipo_origen === 'FACTURA_SERVICIO'));
  return <div className="space-y-5 p-4 md:p-6">
    <PageHeader title="Estado financiero de clientes" subtitle="Pagos y movimientos del circuito de facturación de servicios."
      actions={id > 0 && hasFuncionalidad('pagos_registrar') ? <Button onClick={() => setRegistro(true)}>Nuevo pago</Button> : undefined} />
    <Card hover={false} className="space-y-2 p-4">
      <label className="block text-sm font-medium" htmlFor="cliente-finanzas">Cliente</label>
      <select id="cliente-finanzas" className="w-full rounded-lg border bg-white p-2" value={id || ''} disabled={registro}
        onChange={e => { const next = new URLSearchParams(params); if (e.target.value) next.set('cliente', e.target.value); else next.delete('cliente'); setParams(next); }}>
        <option value="">Seleccionar cliente</option>
        {clientes.data?.map(c => <option key={c.id_cliente} value={c.id_cliente}>{c.nombre}</option>)}
      </select>
      {clientes.isError && <p role="alert">No se pudieron cargar los clientes.</p>}
      {id > 0 && <Link to={`/clientes/${id}/estado-cuenta-servicios`} className="inline-flex items-center rounded-lg bg-brand-600 px-3 py-2 text-sm font-medium text-white">Consultar estado de cuenta completo</Link>}
    </Card>
    {!id ? <p className="text-gray-500">Selecciona un cliente para consultar su actividad financiera.</p> : <>
      <Card hover={false} className="space-y-3 p-4">
        <h2 className="text-lg font-semibold">Pagos aplicados a servicios</h2>
        {pagos.isLoading ? <p>Cargando pagos…</p> : pagos.isError ? <p role="alert">No se pudieron consultar los pagos.</p> :
          !servicios.length ? <p className="text-gray-500">No hay pagos aplicados a servicios.</p> : servicios.map(p => {
            const apps = p.aplicaciones.filter(a => a.tipo_origen === 'FACTURA_SERVICIO');
            const total = apps.reduce((s, a) => s + Math.round(Number(a.monto_aplicado) * 100), 0) / 100;
            const ids = new Set(apps.map(a => a.id_distribucion));
            return <details key={p.id_pago} className="rounded-lg border p-3">
              <summary className="cursor-pointer font-medium">Pago #{p.id_pago} · {p.fecha} · {importe(total)} {moneda(p.id_moneda)} · {p.estado}</summary>
              <p className="mt-2 text-sm">Referencia: {p.referencia}</p>
              {apps.map(a => <p key={a.id_distribucion} className="text-sm">Factura {a.codigo_factura || 'de servicio'} · Aplicado: {importe(a.monto_aplicado)}</p>)}
              {p.devoluciones?.map(d => {
                const rev = d.reversiones.filter(v => ids.has(v.id_distribucion));
                if (!rev.length) return null;
                const totalRev = rev.reduce((s, v) => s + Math.round(Number(v.monto_revertido) * 100), 0) / 100;
                return <p key={d.id_devolucion} className="mt-2 text-sm">Devolución #{d.id_devolucion} · {d.fecha} · Reversión de servicios: {importe(totalRev)} {moneda(p.id_moneda)} · {d.estado} · {d.razon}</p>;
              })}
            </details>;
          })}
      </Card>
      <Card hover={false} className="space-y-3 p-4">
        <h2 className="text-lg font-semibold">Movimientos monetarios</h2>
        {movimientos.isLoading ? <p>Cargando movimientos…</p> : movimientos.isError ? <p role="alert">No se pudieron consultar los movimientos.</p> :
          !movimientos.data?.length ? <p className="text-gray-500">No hay movimientos manuales registrados.</p> : movimientos.data.map(m =>
            <details key={m.id_movimiento} className="rounded-lg border p-3">
              <summary className="cursor-pointer font-medium">{m.fecha_efectiva} · {m.tipo} · {importe(m.monto)} {moneda(m.id_moneda)} · {m.estado}</summary>
              <p>{m.concepto}</p><p className="text-sm">Justificante: {m.justificante}</p>
              {m.fecha_prevista && <p className="text-sm">Fecha prevista: {m.fecha_prevista}</p>}
              {m.estado === 'PENDIENTE' && <p className="text-sm text-amber-700">Pendiente de confirmación</p>}
              {m.id_factura_servicio && <p className="text-sm">Factura de servicio #{m.id_factura_servicio}</p>}
              {m.id_pago && <p className="text-sm">Pago #{m.id_pago}</p>}
              {m.referencia && <p className="text-sm">Referencia: {m.referencia}</p>}
              {m.origen && <p className="text-sm">Origen: {m.origen}</p>}
              {m.destino && <p className="text-sm">Destino: {m.destino}</p>}
              {m.motivo_rechazo && <p className="text-sm">Motivo: {m.motivo_rechazo}</p>}
            </details>)}
      </Card>
    </>}
    {registro && id > 0 && <PagosProyectoPage clienteInicial={id} soloRegistro alCerrarRegistro={cerrar} />}
  </div>;
}
