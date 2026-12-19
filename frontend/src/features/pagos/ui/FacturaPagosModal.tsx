import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { CreditCard, Plus, RefreshCw } from 'lucide-react';
import toast from 'react-hot-toast';
import { apiClient } from '@/shared/infrastructure/http/api';
import { Button, FormModal } from '@/shared/ui/components';

type TipoOrigen = 'FACTURA' | 'FACTURA_SERVICIO';
type Pago = {
  id_pago: number;
  fecha: string;
  monto: number | string;
  tipo_pago: string;
  referencia: string;
  estado: string;
  aplicaciones: { id_distribucion: number; monto_aplicado: number | string }[];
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
  const [pagos, setPagos] = useState<Pago[]>([]);
  const [cargando, setCargando] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [nuevo, setNuevo] = useState(false);
  const [fecha, setFecha] = useState(fechaHoy());
  const [monto, setMonto] = useState('');
  const [tipoPago, setTipoPago] = useState('TRANSFERENCIA');
  const [referencia, setReferencia] = useState('');
  const [observaciones, setObservaciones] = useState('');
  const [clave, setClave] = useState(() => crypto.randomUUID());

  const cargar = useCallback(async () => {
    if (!facturaId) return;
    setCargando(true);
    try {
      const data = await apiClient.get<Pago[]>(`/pagos/factura/${tipoOrigen}/${facturaId}/pagos`);
      setPagos(data);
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
    const saldo = Math.round((numero(importe) - numero(pagado)) * 100) / 100;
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
      cerrarNuevo();
      await cargar();
      onPagoCreado?.();
    } catch (error: any) {
      toast.error(error.message || 'No se pudo registrar el pago.');
    } finally {
      setGuardando(false);
    }
  };

  const totalPagado = pagos.reduce((sum, pago) => sum + pago.aplicaciones.reduce((s, a) => s + numero(a.monto_aplicado), 0), 0);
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
            <div className="flex justify-between"><span>Pagado anteriormente</span><b>{moneda} {formato(pagado)}</b></div>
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
              <div className="flex flex-wrap justify-between gap-2"><b>{moneda} {formato(pago.aplicaciones.reduce((s, a) => s + numero(a.monto_aplicado), 0))}</b><span className="text-sm text-gray-500">{pago.fecha}</span></div>
              <p className="text-sm">{pago.referencia} · {pago.tipo_pago}</p>
              <p className="text-xs text-gray-500">Pago #{pago.id_pago} · {pago.estado}</p>
            </article>
          )) : <p className="py-6 text-center text-sm text-gray-500">Esta factura todavía no tiene pagos registrados.</p>}
          <p className="text-xs text-gray-500">Total aplicado en el historial: {moneda} {formato(totalPagado)}</p>
        </div>
      )}
    </FormModal>
  );
}
