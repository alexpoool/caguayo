import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { CreditCard, Plus, RefreshCw } from 'lucide-react';
import toast from 'react-hot-toast';
import { apiClient } from '@/shared/infrastructure/http/api';
import { Button, FormModal } from '@/shared/ui/components';

type TipoOrigen = 'FACTURA' | 'FACTURA_SERVICIO';
type DevolucionFactura = { id_devolucion: number; id_pago: number; fecha: string; tipo: string; razon: string; estado: string; monto_revertido_factura: number | string; monto: number | string; monto_entregado: number | string; saldo_pendiente: number | string; entregas: { id_entrega: number; fecha: string; monto: number | string; tipo_pago: string; referencia?: string }[] };
type Pago = {
  id_pago: number;
  fecha: string;
  monto: number | string;
  tipo_pago: string;
  referencia: string;
  estado: string;
  aplicaciones: { id_distribucion: number; monto_aplicado: number | string }[];
  monto_aplicado_factura: number | string;
};

const fechaHoy = () => {
  const d = new Date();
  return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-');
};
const numero = (v: number | string) => Number(v || 0);
const formato = (v: number | string) => numero(v).toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export function FacturaPagosModal({
  isOpen, onClose, tipoOrigen, facturaId, codigo, moneda, importe, pagado, onPagoCreado,
}: {
  isOpen: boolean;
  onClose: () => void;
  tipoOrigen: TipoOrigen;
  facturaId: number | null;
  codigo: string;
  moneda: string;
  importe: number | string;
  pagado: number | string;
  onPagoCreado?: () => void;
}) {
  const navigate = useNavigate();
  const [pagadoActual, setPagadoActual] = useState(() => numero(pagado));
  const [pagos, setPagos] = useState<Pago[]>([]);
  const [devoluciones, setDevoluciones] = useState<DevolucionFactura[]>([]);
  const [cargando, setCargando] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [nuevo, setNuevo] = useState(false);
  const [fecha, setFecha] = useState(fechaHoy());
  const [monto, setMonto] = useState('');
  const [tipoPago, setTipoPago] = useState('TRANSFERENCIA');
  const [referencia, setReferencia] = useState('');
  const [observaciones, setObservaciones] = useState('');
  const [clave, setClave] = useState(() => crypto.randomUUID());

  useEffect(() => { setPagadoActual(numero(pagado)); }, [facturaId, pagado]);

  const cargar = useCallback(async () => {
    if (!facturaId) return;
    setCargando(true);
    try {
      const [data, devolucionesData] = await Promise.all([
        apiClient.get<Pago[]>(`/pagos/factura/${tipoOrigen}/${facturaId}/pagos`),
        apiClient.get<DevolucionFactura[]>(`/pagos/factura/${tipoOrigen}/${facturaId}/devoluciones`),
      ]);
      setPagos(data);
      setDevoluciones(devolucionesData);
    } catch (error: any) {
      toast.error(error.message || 'No se pudo cargar el historial de pagos.');
    } finally {
      setCargando(false);
    }
  }, [facturaId, tipoOrigen]);

  useEffect(() => { if (isOpen) void cargar(); }, [isOpen, cargar]);

  const cerrarNuevo = () => {
    setNuevo(false);
    setFecha(fechaHoy());
    setMonto('');
    setTipoPago('TRANSFERENCIA');
    setReferencia('');
    setObservaciones('');
    setClave(crypto.randomUUID());
  };

  const registrar = async (event: FormEvent) => {
    event.preventDefault();
    const valor = Math.round(numero(monto) * 100) / 100;
    const saldo = Math.round((numero(importe) - pagadoActual) * 100) / 100;
    if (valor <= 0 || valor > saldo) {
      toast.error('El importe debe ser mayor que cero y no puede superar el saldo pendiente.');
      return;
    }
    if (!referencia.trim()) {
      toast.error('La referencia del pago es obligatoria.');
      return;
    }
    setGuardando(true);
    try {
      await apiClient.post(`/pagos/factura/${tipoOrigen}/${facturaId}/pagos`, {
        fecha, monto: valor, tipo_pago: tipoPago, referencia: referencia.trim(),
        clave_idempotencia: clave, observaciones: observaciones.trim() || undefined,
      });
      toast.success('Pago registrado y aplicado a la factura.');
      setPagadoActual(actual => Math.round((actual + valor) * 100) / 100);
      cerrarNuevo();
      await cargar();
      onPagoCreado?.();
    } catch (error: any) {
      toast.error(error.message || 'No se pudo registrar el pago.');
    } finally {
      setGuardando(false);
    }
  };

  const totalPagado = pagos.reduce((sum, pago) => sum + numero(pago.monto_aplicado_factura), 0);
  const saldo = Math.max(0, numero(importe) - numero(pagado));

  return (
    <FormModal
      isOpen={isOpen}
      onClose={() => { cerrarNuevo(); onClose(); }}
      title={nuevo ? `Nuevo pago · ${codigo}` : `Pagos · ${codigo}`}
      subtitle={nuevo ? 'El pago se registrará y distribuirá automáticamente a esta factura.' : 'Historial de pagos aplicados a esta factura.'}
      icon={<CreditCard className="h-6 w-6" />}
      size="lg"
      footer={nuevo ? <>
        <Button type="button" variant="outline" onClick={cerrarNuevo} disabled={guardando}>Cancelar</Button>
        <Button type="submit" form="pago-directo-factura" isLoading={guardando} disabled={guardando || numero(monto) <= 0 || numero(monto) > saldo || !referencia.trim()}>Guardar pago</Button>
      </> : <>
        <Button type="button" variant="outline" onClick={() => void cargar()} disabled={cargando}><RefreshCw className="mr-2 h-4 w-4" />Actualizar</Button>
        <Button type="button" onClick={() => setNuevo(true)} disabled={saldo <= 0}><Plus className="mr-2 h-4 w-4" />Nuevo pago</Button>
      </>}
    >
      {nuevo ? (
        <form id="pago-directo-factura" onSubmit={registrar} className="space-y-4 p-4">
          <div className="rounded-lg bg-gray-50 p-3 text-sm">
            <div className="flex justify-between"><span>Importe de factura</span><b>{moneda} {formato(importe)}</b></div>
            <div className="flex justify-between"><span>Pagado anteriormente</span><b>{moneda} {formato(pagadoActual)}</b></div>
            <div className="flex justify-between text-red-700"><span>Saldo pendiente</span><b>{moneda} {formato(saldo)}</b></div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="text-sm">Fecha *<input required type="date" max={fechaHoy()} value={fecha} onChange={e => setFecha(e.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2" /></label>
            <label className="text-sm">Importe recibido *<input required type="number" min="0.01" max={saldo} step="0.01" value={monto} onChange={e => setMonto(e.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2" /></label>
            <label className="text-sm">Método de pago *<select value={tipoPago} onChange={e => setTipoPago(e.target.value)} className="mt-1 w-full rounded-lg border bg-white px-3 py-2"><option value="TRANSFERENCIA">Transferencia</option><option value="EFECTIVO">Efectivo</option><option value="CHEQUE">Cheque</option><option value="OTRO">Otro</option></select></label>
            <label className="text-sm">Referencia obligatoria *<input required maxLength={100} value={referencia} onChange={e => setReferencia(e.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2" /></label>
          </div>
          <label className="block text-sm">Observaciones<textarea rows={2} value={observaciones} onChange={e => setObservaciones(e.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2" /></label>
        </form>
      ) : (
        <div className="space-y-3 p-4">
          <div className="grid grid-cols-2 gap-3 rounded-lg bg-gray-50 p-3 text-sm">
            <div><p className="text-gray-500">Pagado en factura</p><b>{moneda} {formato(pagado)}</b></div>
            <div><p className="text-gray-500">Saldo pendiente</p><b>{moneda} {formato(saldo)}</b></div>
          </div>
          {cargando ? <p className="py-6 text-center text-sm text-gray-500">Cargando pagos…</p> : pagos.length ? pagos.map(pago => (
            <article key={pago.id_pago} className="rounded-lg border p-3">
              <div className="flex flex-wrap justify-between gap-2"><b>{moneda} {formato(pago.monto_aplicado_factura)}</b><span className="text-sm text-gray-500">{pago.fecha}</span></div>
              <p className="text-sm">{pago.referencia} · {pago.tipo_pago}</p>
              <p className="text-xs text-gray-500">Pago #{pago.id_pago} · {pago.estado}</p>
              <button type="button" onClick={() => navigate(`/proyectos/proyectos?vista=devolucion&id=${pago.id_pago}`)} className="mt-2 text-xs font-medium text-brand-700 underline">Gestionar devoluciones</button>
            </article>
          )) : <p className="py-6 text-center text-sm text-gray-500">Esta factura todavía no tiene pagos registrados.</p>}
          <p className="text-xs text-gray-500">Total aplicado en el historial: {moneda} {formato(totalPagado)}</p>
          <div className="border-t pt-3">
            <h3 className="mb-2 font-semibold">Devoluciones que afectan esta factura</h3>
            {devoluciones.length ? devoluciones.map(d => <article key={d.id_devolucion} className="mb-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm">
              <div className="flex justify-between gap-2"><b>Devolución #{d.id_devolucion} · {moneda} {formato(d.monto_revertido_factura)}</b><span>{d.fecha}</span></div>
              <p>{d.razon}</p><p className="text-xs text-gray-600">Pago original #{d.id_pago} · {d.tipo} · {d.estado}</p>
              <p className="text-xs text-gray-600">Entregado total: {moneda} {formato(d.monto_entregado)} · Pendiente: {moneda} {formato(d.saldo_pendiente)}</p>
              {d.entregas.map(e => <p key={e.id_entrega} className="text-xs text-gray-600">Entrega {e.fecha}: {moneda} {formato(e.monto)} · {e.tipo_pago} {e.referencia || ''}</p>)}
              <button type="button" onClick={() => navigate(`/proyectos/proyectos?vista=pago&id=${d.id_pago}`)} className="mt-2 text-xs font-medium text-brand-700 underline">Ver pago original y detalle</button>
            </article>) : <p className="text-sm text-gray-500">No hay devoluciones aplicadas a esta factura.</p>}
          </div>
        </div>
      )}
    </FormModal>
  );
}
