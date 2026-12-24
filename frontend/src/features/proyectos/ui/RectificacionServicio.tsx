import { useEffect, useRef, useState } from 'react';
import { apiClient } from '@/shared/infrastructure/http/api';
import { Button } from '@/shared/ui/components';

type Registro = {
  id_auditoria: number; evento: string; motivo: string; creado_en: string;
  id_usuario: number; valores_anteriores?: Record<string, unknown>;
  valores_nuevos?: Record<string, unknown>;
};

export function RectificacionServicio({ id, importe, onGuardado }: {
  id: number; importe: number; onGuardado: () => void;
}) {
  const [historial, setHistorial] = useState<Registro[]>([]);
  const [abierto, setAbierto] = useState(false);
  const [valor, setValor] = useState('');
  const [motivo, setMotivo] = useState('');
  const [error, setError] = useState('');
  const [ocupado, setOcupado] = useState(false);
  const clave = useRef('');
  const ruta = '/facturas-servicio/' + id;
  useEffect(() => {
    let activo = true;
    apiClient.get<Registro[]>(ruta + '/historial').then(r => {
      if (activo) setHistorial(r);
    }).catch(() => { if (activo) setError('No se pudo cargar el historial.'); });
    return () => { activo = false; };
  }, [ruta]);
  async function guardar() {
    if (ocupado) return;
    if (!/^\d+(\.\d{1,2})?$/.test(valor) || !motivo.trim()) {
      setError('Indique un importe válido y el motivo.'); return;
    }
    setOcupado(true); setError('');
    try {
      await apiClient.post(ruta + '/rectificaciones', {
        importe: valor, motivo: motivo.trim(), clave_idempotencia: clave.current,
      });
      setAbierto(false);
      onGuardado();
    } catch (e: any) {
      setError(e?.message || 'No se pudo rectificar.');
    } finally { setOcupado(false); }
  }
  return <section className="border rounded-xl p-4 space-y-3">
    <h4 className="font-semibold">Rectificaciones documentales</h4>
    {historial.filter(r => r.evento === 'RECTIFICACION').map(r =>
      <div key={r.id_auditoria} className="text-sm bg-gray-50 p-3 rounded">
        <p>{r.creado_en} · Usuario #{r.id_usuario}</p>
        <p>Anterior: {String(r.valores_anteriores?.importe ?? '')} · Rectificado: {String(r.valores_nuevos?.importe_rectificado ?? '')}</p>
        <p>Motivo: {r.motivo}</p>
        {Number(r.valores_nuevos?.pago_indebido || 0) > 0 && <p>Pago indebido: {String(r.valores_nuevos?.pago_indebido)}</p>}
      </div>)}
    {!abierto ? <Button variant="outline" onClick={() => {
      clave.current = crypto.randomUUID(); setValor(String(importe)); setMotivo(''); setError(''); setAbierto(true);
    }}>Rectificar factura</Button> : <div className="space-y-2">
      <label className="block">Nuevo importe<input className="block border rounded p-2 w-full" inputMode="decimal" value={valor} onChange={e => setValor(e.target.value)} disabled={ocupado}/></label>
      <label className="block">Motivo obligatorio<textarea className="block border rounded p-2 w-full" value={motivo} onChange={e => setMotivo(e.target.value)} disabled={ocupado}/></label>
      <p className="text-sm">Se conserva el original. Si el importe es inferior a lo cobrado, se genera un pago indebido pendiente de devolución.</p>
      <Button disabled={ocupado} onClick={guardar}>Confirmar rectificación</Button>
      <Button variant="outline" disabled={ocupado} onClick={() => setAbierto(false)}>Cancelar</Button>
    </div>}
    {error && <p role="alert" className="text-red-700">{error}</p>}
  </section>;
}
