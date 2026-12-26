import { useRef, useState, type FormEvent } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/shared/infrastructure/http/api';
import { useAuth } from '@/shared/ui/auth';

type Documento = { id_factura_servicio: number; codigo_factura?: string | null; codigo_prefactura?: string | null; codigo_definitiva?: string | null };
type Pago = { id_pago: number; referencia?: string | null };
type Moneda = { id_moneda: number; denominacion: string };
type Movimiento = { id_movimiento: number; estado: string };
type Evento = { id_evento: number; evento: string; estado_anterior?: string; estado_nuevo?: string; id_usuario: number; creado_en?: string; motivo?: string | null };
type Props = { clienteId: number; documentos: Documento[]; pagos: Pago[]; monedas: Moneda[]; movimientos: Movimiento[] };
const hoy = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};
// getRandomValues también funciona en instalaciones HTTP de la red local.
const nuevaClave = () => {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  return Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('');
};
const errorTexto = (e: unknown) => e instanceof Error ? e.message : 'No se pudo completar la operación.';

export function MovimientosClienteAcciones({ clienteId, documentos, pagos, monedas, movimientos }: Props) {
  const { hasFuncionalidad } = useAuth();
  const qc = useQueryClient();
  const [abierto, setAbierto] = useState(false);
  const [tipo, setTipo] = useState<'ENTRADA' | 'SALIDA'>('ENTRADA');
  const [moneda, setMoneda] = useState('');
  const [origenId, setOrigenId] = useState('');
  const [monto, setMonto] = useState('');
  const [fecha, setFecha] = useState(hoy);
  const [prevista, setPrevista] = useState('');
  const [medio, setMedio] = useState('TRANSFERENCIA');
  const [concepto, setConcepto] = useState('');
  const [justificante, setJustificante] = useState('');
  const [referencia, setReferencia] = useState('');
  const [origen, setOrigen] = useState('');
  const [destino, setDestino] = useState('');
  const clave = useRef('');
  const [historialId, setHistorialId] = useState<number | null>(null);
  const [accion, setAccion] = useState<{ id: number; tipo: 'confirmar' | 'rechazar' | 'anular' } | null>(null);
  const [motivo, setMotivo] = useState('');
  const [ocupado, setOcupado] = useState(false);
  const [error, setError] = useState('');
  const [mensaje, setMensaje] = useState('');
  const historial = useQuery({
    queryKey: ['movimiento-cliente-historial', historialId],
    queryFn: () => apiClient.get<Evento[]>(`/pagos/movimientos-cliente/${historialId}/historial`),
    enabled: historialId !== null && hasFuncionalidad('clientes.movimientos.ver'),
  });
  const refrescar = async () => {
    await Promise.all([
      qc.invalidateQueries({ queryKey: ['estado-cuenta-servicios', clienteId] }),
      qc.invalidateQueries({ queryKey: ['movimiento-cliente-historial'] }),
    ]);
  };
  const ejecutar = async (fn: () => Promise<void>) => {
    if (ocupado) return;
    setOcupado(true); setError(''); setMensaje('');
    try { await fn(); await refrescar(); setMensaje('Operación registrada.'); }
    catch (e) { setError(errorTexto(e)); }
    finally { setOcupado(false); }
  };
  const crear = (e: FormEvent) => {
    e.preventDefault();
    if (!hasFuncionalidad('clientes.movimientos.crear')) return;
    void ejecutar(async () => {
      if (!clave.current) clave.current = nuevaClave();
      await apiClient.post('/pagos/movimientos-cliente', {
        id_cliente: clienteId, id_moneda: Number(moneda), tipo,
        ...(tipo === 'ENTRADA' ? { id_factura_servicio: Number(origenId) } : { id_pago: Number(origenId) }),
        monto, fecha_efectiva: fecha, fecha_prevista: prevista || null, medio_pago: medio,
        concepto: concepto.trim(), justificante: justificante.trim(), referencia: referencia.trim() || null,
        origen: origen.trim() || null, destino: destino.trim() || null, clave_idempotencia: clave.current,
      });
      clave.current = ''; setAbierto(false); setOrigenId(''); setMonto(''); setConcepto('');
      setJustificante(''); setReferencia(''); setOrigen(''); setDestino(''); setPrevista('');
    });
  };
  const aplicar = (e: FormEvent) => {
    e.preventDefault();
    if (!accion || !hasFuncionalidad(`clientes.movimientos.${accion.tipo}`)) return;
    if (accion.tipo !== 'confirmar' && !motivo.trim()) return;
    void ejecutar(async () => {
      await apiClient.post(`/pagos/movimientos-cliente/${accion.id}/${accion.tipo}`,
        accion.tipo === 'confirmar' ? {} : { motivo: motivo.trim() });
      setAccion(null); setMotivo('');
    });
  };
  const abrirAccion = (id: number, tipoAccion: 'confirmar' | 'rechazar' | 'anular') => {
    setAccion({ id, tipo: tipoAccion }); setMotivo(''); setError(''); setMensaje('');
  };
  const campo = 'mt-1 w-full rounded border p-2';
  return <section className="space-y-3 print:hidden">
    {hasFuncionalidad('clientes.movimientos.crear') && <button type="button" className="rounded border px-3 py-2" disabled={ocupado} onClick={() => {
      if (!abierto && !clave.current) clave.current = nuevaClave();
      setAbierto(!abierto); setError(''); setMensaje('');
    }}>{abierto ? 'Cerrar registro' : 'Registrar movimiento'}</button>}
    {abierto && hasFuncionalidad('clientes.movimientos.crear') && <form onSubmit={crear} className="grid gap-3 rounded border p-4 sm:grid-cols-2">
      <h3 className="font-semibold sm:col-span-2">Nuevo movimiento pendiente</h3>
      <label>Tipo<select className={campo} value={tipo} onChange={e => { setTipo(e.target.value as 'ENTRADA' | 'SALIDA'); setOrigenId(''); }}><option>ENTRADA</option><option>SALIDA</option></select></label>
      <label>Moneda<select required className={campo} value={moneda} onChange={e => { setMoneda(e.target.value); setOrigenId(''); }}><option value="">Seleccionar</option>{monedas.map(m => <option key={m.id_moneda} value={m.id_moneda}>{m.denominacion}</option>)}</select></label>
      <label>{tipo === 'ENTRADA' ? 'Factura de servicio' : 'Pago original'}<select required className={campo} value={origenId} onChange={e => setOrigenId(e.target.value)}><option value="">Seleccionar</option>
        {tipo === 'ENTRADA' ? documentos.map(d => <option key={d.id_factura_servicio} value={d.id_factura_servicio}>{d.codigo_factura || d.codigo_definitiva || d.codigo_prefactura || d.id_factura_servicio}</option>) : pagos.map(p => <option key={p.id_pago} value={p.id_pago}>{p.referencia || `Pago #${p.id_pago}`}</option>)}
      </select></label>
      <label>Importe<input required type="number" min="0.01" step="0.01" className={campo} value={monto} onChange={e => setMonto(e.target.value)} /></label>
      <label>Fecha efectiva<input required type="date" className={campo} value={fecha} onChange={e => setFecha(e.target.value)} /></label>
      <label>Fecha prevista<input type="date" className={campo} value={prevista} onChange={e => setPrevista(e.target.value)} /></label>
      <label>Medio de pago<select className={campo} value={medio} onChange={e => setMedio(e.target.value)}>{['TRANSFERENCIA','EFECTIVO','CHEQUE','OTRO'].map(v => <option key={v}>{v}</option>)}</select></label>
      <label>Referencia<input maxLength={100} className={campo} value={referencia} onChange={e => setReferencia(e.target.value)} /></label>
      <label>Concepto<input required maxLength={2000} className={campo} value={concepto} onChange={e => setConcepto(e.target.value)} /></label>
      <label>Justificante<input required maxLength={5000} className={campo} value={justificante} onChange={e => setJustificante(e.target.value)} /></label>
      <label>Origen<input className={campo} value={origen} onChange={e => setOrigen(e.target.value)} /></label>
      <label>Destino<input className={campo} value={destino} onChange={e => setDestino(e.target.value)} /></label>
      <button disabled={ocupado} className="rounded bg-brand-600 px-3 py-2 text-white">Guardar pendiente</button>
    </form>}
    {movimientos.map(m => <div key={m.id_movimiento} className="flex flex-wrap gap-2">
      <span className="text-sm">Movimiento #{m.id_movimiento}</span>
      {m.estado === 'PENDIENTE' && hasFuncionalidad('clientes.movimientos.confirmar') && <button type="button" disabled={ocupado} onClick={() => abrirAccion(m.id_movimiento, 'confirmar')}>Confirmar</button>}
      {m.estado === 'PENDIENTE' && hasFuncionalidad('clientes.movimientos.rechazar') && <button type="button" disabled={ocupado} onClick={() => abrirAccion(m.id_movimiento, 'rechazar')}>Rechazar</button>}
      {m.estado === 'CONFIRMADO' && hasFuncionalidad('clientes.movimientos.anular') && <button type="button" disabled={ocupado} onClick={() => abrirAccion(m.id_movimiento, 'anular')}>Anular</button>}
      {hasFuncionalidad('clientes.movimientos.ver') && <button type="button" onClick={() => setHistorialId(historialId === m.id_movimiento ? null : m.id_movimiento)}>Historial #{m.id_movimiento}</button>}
    </div>)}
    {accion && <form onSubmit={aplicar} className="space-y-2 rounded border p-3">
      <p>¿Deseas {accion.tipo} el movimiento #{accion.id}?</p>
      {accion.tipo !== 'confirmar' && <label>Motivo obligatorio<input required maxLength={2000} className={campo} value={motivo} onChange={e => setMotivo(e.target.value)} /></label>}
      <button disabled={ocupado} className="rounded border px-3 py-2">Aceptar</button>
      <button type="button" disabled={ocupado} onClick={() => setAccion(null)}>Cancelar</button>
    </form>}
    {historialId !== null && <div className="rounded border p-3">
      <h3>Historial del movimiento #{historialId}</h3>
      {historial.isLoading && <p>Cargando historial…</p>}
      {historial.isError && <p role="alert">No se pudo consultar el historial.</p>}
      {historial.data?.map(ev => <p key={ev.id_evento}>{ev.evento} · {ev.estado_anterior} → {ev.estado_nuevo} · Usuario #{ev.id_usuario} · {ev.creado_en || ''} {ev.motivo || ''}</p>)}
    </div>}
    {error && <p role="alert">{error}</p>}
    {mensaje && <p role="status">{mensaje}</p>}
  </section>;
}
