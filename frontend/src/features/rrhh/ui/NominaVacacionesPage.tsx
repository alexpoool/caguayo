import { useEffect, useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { ArrowLeft, CheckCircle2, Plus, Trash2, Users, Wallet } from 'lucide-react';
import { useCasosUsoRrhh } from './casos-uso-context';
import type { CasosUsoRrhh } from '../application/casos-uso';
import type { RrhhNominaVacacionesCandidato } from '../domain/rrhh';
import { PageHeader, Button, Card, CardContent, ConfirmModal } from '@/shared/ui/components';

const money = (v: number | string | null | undefined) =>
  new Intl.NumberFormat('es-CU', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(Number(v ?? 0));
const number = (v: number | string | null | undefined) =>
  new Intl.NumberFormat('es-CU', { maximumFractionDigits: 4 }).format(Number(v ?? 0));

export function NominaVacacionesPage({ casosUso }: { casosUso: CasosUsoRrhh }) {
  const { id } = useParams<{ id?: string }>();
  return id ? <DetalleVacaciones id={Number(id)} /> : <ListadoVacaciones casosUso={casosUso} />;
}

function ListadoVacaciones({ casosUso }: { casosUso: CasosUsoRrhh }) {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [nuevo, setNuevo] = useState(false);
  const [aEliminar, setAEliminar] = useState<{id:number;descripcion:string;estado:string}|null>(null);
  const [descripcion, setDescripcion] = useState('');
  const [fecha, setFecha] = useState(new Date().toISOString().slice(0, 10));
  const [monedaId, setMonedaId] = useState('');
  const [impuesto, setImpuesto] = useState('5');
  const [tasa, setTasa] = useState('1');
  const [metodoId, setMetodoId] = useState('');
  const tiposPago = useQuery({ queryKey: ['rrhh','tipos-pago'], queryFn: () => casosUso.listarTiposPago() });
  const monedas = useQuery({ queryKey: ['rrhh','monedas'], queryFn: () => casosUso.getMonedas(0, 100) });
  const nominas = useQuery({ queryKey: ['rrhh','nomina-vacaciones'], queryFn: () => casosUso.listarNominasVacaciones() });
  useEffect(() => {
    if (!monedaId && monedas.data?.length) setMonedaId(String(monedas.data[0].id_moneda));
  }, [monedas.data, monedaId]);
  const crear = useMutation({
    mutationFn: () => casosUso.crearNominaVacaciones({
      descripcion: descripcion.trim(), fecha, moneda_id: Number(monedaId),
      metodo_pago_id: metodoId ? Number(metodoId) : null, tasa: Number(tasa), porcentaje_impuesto: Number(impuesto),
    }),
    onSuccess: (fila) => {
      queryClient.invalidateQueries({ queryKey: ['rrhh','nomina-vacaciones'] });
      navigate(`/rrhh/nomina-vacaciones/${fila.id}`);
    },
    onError: (e) => toast.error(e instanceof Error ? e.message : 'No se pudo crear la nómina'),
  });
  const eliminar = useMutation({
    mutationFn: (id: number) => casosUso.eliminarNominaVacaciones(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['rrhh','nomina-vacaciones'] }),
    onError: (e) => toast.error(e instanceof Error ? e.message : 'No se pudo anular la nómina'),
  });
  return <div className="space-y-4">
    <PageHeader title={<span className="inline-flex items-center gap-2"><Wallet className="h-5 w-5 text-brand-600"/>Nómina de vacaciones</span>}
      subtitle="Liquidación de días y salario acumulados por empleado"
      actions={<Button onClick={() => setNuevo(v => !v)}><Plus className="mr-2 h-4 w-4"/>Nuevo</Button>} />
    {nuevo && <Card><CardContent className="grid gap-3 p-4 md:grid-cols-4">
      <label className="text-sm">Descripción<input value={descripcion} onChange={e=>setDescripcion(e.target.value)} className="mt-1 w-full rounded-md border px-3 py-2" placeholder="Nómina de vacaciones"/></label>
      <label className="text-sm">Fecha<input type="date" value={fecha} onChange={e=>setFecha(e.target.value)} className="mt-1 w-full rounded-md border px-3 py-2"/></label>
      <label className="text-sm">Moneda<select value={monedaId} onChange={e=>setMonedaId(e.target.value)} className="mt-1 w-full rounded-md border px-3 py-2">{(monedas.data ?? []).map(m=><option key={m.id_moneda} value={m.id_moneda}>{m.nombre} ({m.simbolo})</option>)}</select></label>
      <label className="text-sm">Método de pago<select value={metodoId} onChange={e=>setMetodoId(e.target.value)} className="mt-1 w-full rounded-md border px-3 py-2"><option value="">Sin definir</option>{(tiposPago.data ?? []).map(m=><option key={m.id_tipo_pago} value={m.id_tipo_pago}>{m.nombre}</option>)}</select></label>
      <label className="text-sm">Tasa de cambio<input type="number" min="0" step="0.01" value={tasa} onChange={e=>setTasa(e.target.value)} className="mt-1 w-full rounded-md border px-3 py-2"/></label>
      <label className="text-sm">Impuesto (%)<input type="number" min="0" max="100" step="0.01" value={impuesto} onChange={e=>setImpuesto(e.target.value)} className="mt-1 w-full rounded-md border px-3 py-2"/></label>
      <div className="flex justify-end gap-2 md:col-span-4"><Button variant="outline" onClick={()=>setNuevo(false)}>Cancelar</Button><Button disabled={!descripcion.trim() || !fecha || !monedaId || Number(tasa)<0 || Number(impuesto)<0 || Number(impuesto)>100 || crear.isPending} onClick={()=>crear.mutate()}>Crear nómina</Button></div>
    </CardContent></Card>}
    <Card><CardContent className="p-0">
      {nominas.isLoading ? <p className="p-6 text-sm text-gray-500">Cargando nóminas…</p> : !nominas.data?.length ? <p className="p-6 text-sm text-gray-500">Todavía no hay nóminas de vacaciones.</p> :
      <div className="overflow-x-auto"><table className="w-full text-sm"><thead className="bg-gray-50 text-left text-xs uppercase text-gray-500"><tr><th className="px-4 py-3">Descripción</th><th className="px-4 py-3">Fecha</th><th className="px-4 py-3 text-right">Empleados</th><th className="px-4 py-3 text-right">Devengado</th><th className="px-4 py-3 text-right">Neto</th><th className="px-4 py-3">Estado</th><th/></tr></thead><tbody>{nominas.data.map(n=><tr key={n.id} className="border-t hover:bg-gray-50"><td className="px-4 py-3"><button className="font-medium text-brand-700 hover:underline" onClick={()=>navigate(`/rrhh/nomina-vacaciones/${n.id}`)}>{n.descripcion}</button></td><td className="px-4 py-3">{n.fecha}</td><td className="px-4 py-3 text-right">{n.cantidad_empleados}</td><td className="px-4 py-3 text-right tabular-nums">{money(n.total_devengado)}</td><td className="px-4 py-3 text-right font-semibold tabular-nums">{money(n.total_neto)}</td><td className="px-4 py-3"><span className={n.estado==='nomina'?'rounded-full bg-green-100 px-2 py-1 text-xs text-green-700':'rounded-full bg-amber-100 px-2 py-1 text-xs text-amber-700'}>{n.estado==='nomina'?'Confirmada':'Pre-nómina'}</span></td><td className="px-4 py-3 text-right"><button title="Eliminar o anular" onClick={()=>setAEliminar({id:n.id,descripcion:n.descripcion,estado:n.estado})} className="rounded p-1 text-gray-500 hover:bg-red-50 hover:text-red-600"><Trash2 className="h-4 w-4"/></button></td></tr>)}</tbody></table></div>}
    </CardContent></Card>
    <ConfirmModal isOpen={!!aEliminar} title={aEliminar?.estado==='nomina'?'Anular nómina de vacaciones':'Eliminar pre-nómina'} message={aEliminar?.estado==='nomina'?'La nómina confirmada se anulará. Si tiene pagos registrados, la operación será rechazada para proteger los saldos.':'Se eliminará la pre-nómina y su selección de empleados.'} confirmText={aEliminar?.estado==='nomina'?'Anular':'Eliminar'} type="warning" onConfirm={()=>{if(aEliminar) eliminar.mutate(aEliminar.id);setAEliminar(null);}} onClose={()=>setAEliminar(null)}/>
  </div>;
}

function DetalleVacaciones({ id }: { id: number }) {
  const casosUso = useCasosUsoRrhh();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [seleccion, setSeleccion] = useState<Set<number>>(new Set());
  const [editar, setEditar] = useState<RrhhNominaVacacionesCandidato | null>(null);
  const [confirmar, setConfirmar] = useState(false);
  const [pagos, setPagos] = useState<Record<number, { fecha: string; monto: string; metodo: string; referencia: string }>>({});
  const detalle = useQuery({ queryKey: ['rrhh','nomina-vacaciones',id], queryFn: () => casosUso.obtenerNominaVacaciones(id) });
  const candidatos = useQuery({ queryKey: ['rrhh','nomina-vacaciones',id,'candidatos'], queryFn: () => casosUso.candidatosNominaVacaciones(id) });
  const tiposPago = useQuery({ queryKey: ['rrhh','tipos-pago'], queryFn: () => casosUso.listarTiposPago() });
  useEffect(() => {
    if (!detalle.data?.empleados) return;
    setPagos(Object.fromEntries(detalle.data.empleados.map(e => [e.empleado_id, {
      fecha: e.fecha_pago ?? '', monto: e.monto == null ? '' : String(e.monto),
      metodo: e.metodo_id == null ? '' : String(e.metodo_id), referencia: e.referencia ?? '',
    }])));
  }, [detalle.data?.empleados]);
  useEffect(() => { if (candidatos.data) setSeleccion(new Set(candidatos.data.filter(x=>x.seleccionado).map(x=>x.empleado_id))); }, [candidatos.data]);
  const editable = detalle.data?.estado === 'pre_nomina';
  const refrescar = () => {
    queryClient.invalidateQueries({ queryKey: ['rrhh','nomina-vacaciones',id] });
    queryClient.invalidateQueries({ queryKey: ['rrhh','nomina-vacaciones',id,'candidatos'] });
    queryClient.invalidateQueries({ queryKey: ['rrhh','nomina-vacaciones'] });
  };
  const guardar = useMutation({
    mutationFn: () => casosUso.guardarEmpleadosNominaVacaciones(id,[...seleccion]),
    onSuccess: () => { refrescar(); toast.success('Selección actualizada'); },
    onError: (e) => toast.error(e instanceof Error ? e.message : 'No se pudo guardar la selección'),
  });
  const confirmarMutation = useMutation({
    mutationFn: () => casosUso.confirmarNominaVacaciones(id),
    onSuccess: () => { refrescar(); setConfirmar(false); toast.success('Nómina de vacaciones confirmada'); },
    onError: (e) => toast.error(e instanceof Error ? e.message : 'No se pudo confirmar'),
  });
  const guardarPagos = useMutation({
    mutationFn: () => casosUso.guardarPagosNominaVacaciones(id, detalle.data!.empleados.map(e => ({
      empleado_id: e.empleado_id, fecha_pago: pagos[e.empleado_id]?.fecha || null,
      monto: pagos[e.empleado_id]?.monto ? Number(pagos[e.empleado_id].monto) : null,
      metodo_id: pagos[e.empleado_id]?.metodo ? Number(pagos[e.empleado_id].metodo) : null,
      referencia: pagos[e.empleado_id]?.referencia || null,
    }))),
    onSuccess: () => { refrescar(); toast.success('Pagos actualizados'); },
    onError: (e) => toast.error(e instanceof Error ? e.message : 'No se pudieron guardar los pagos'),
  });
  const conceptos = useMutation({
    mutationFn: (v: { empleadoId: number; dias: number; bon: number; ded: number; pat: number }) =>
      casosUso.actualizarConceptosNominaVacaciones(id,v.empleadoId,{dias_consumidos:v.dias,bonificaciones:v.bon,deducciones:v.ded,pat:v.pat}),
    onSuccess: () => { refrescar(); setEditar(null); toast.success('Conceptos actualizados'); },
    onError: (e) => toast.error(e instanceof Error ? e.message : 'No se pudieron actualizar los conceptos'),
  });
  const filasTotales = editable ? (candidatos.data ?? []).filter(e => seleccion.has(e.empleado_id)) : (detalle.data?.empleados ?? []);
  const totales = useMemo(() => filasTotales.reduce((a,e)=>({
    dev:a.dev+Number(e.devengado), net:a.net+Number(e.neto_a_cobrar),
  }),{dev:0,net:0}),[filasTotales]);
  if (detalle.isLoading || !detalle.data) return <p className="p-6 text-sm text-gray-500">Cargando nómina…</p>;
  const filas = editable ? (candidatos.data ?? []) : detalle.data.empleados;
  return <div className="space-y-4">
    <PageHeader title="Nómina de vacaciones" subtitle={detalle.data.descripcion}
      actions={<Button variant="outline" onClick={()=>navigate('/rrhh/nomina-vacaciones')}><ArrowLeft className="mr-2 h-4 w-4"/>Volver</Button>}/>
    <div className="grid gap-3 sm:grid-cols-3"><Card><CardContent className="p-4"><p className="text-xs text-gray-500">Empleados</p><p className="text-xl font-semibold">{detalle.data.empleados.length}</p></CardContent></Card><Card><CardContent className="p-4"><p className="text-xs text-gray-500">Devengado</p><p className="text-xl font-semibold">{money(editable?totales.dev:detalle.data.total_devengado)}</p></CardContent></Card><Card><CardContent className="p-4"><p className="text-xs text-gray-500">Neto a cobrar</p><p className="text-xl font-semibold">{money(editable?totales.net:detalle.data.total_neto)}</p></CardContent></Card></div>
    <Card><CardContent className="space-y-3 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2"><div><h2 className="font-semibold">Empleados y saldos de vacaciones</h2><p className="text-xs text-gray-500">Días trab. y A cobrar se alimentan de los acumulados disponibles.</p></div>{editable && <Button variant="outline" disabled={guardar.isPending} onClick={()=>guardar.mutate()}>Guardar selección ({seleccion.size})</Button>}</div>
      <div className="overflow-x-auto"><table className="w-full min-w-[950px] text-sm"><thead className="bg-gray-50 text-xs uppercase text-gray-500"><tr>{editable&&<th className="px-2 py-2"/>}<th className="px-3 py-2 text-left">Empleado</th><th className="px-3 py-2 text-right">Días disponibles</th><th className="px-3 py-2 text-right">Días trab.</th><th className="px-3 py-2 text-right">Salario disponible</th><th className="px-3 py-2 text-right">A cobrar</th><th className="px-3 py-2 text-right">Bon</th><th className="px-3 py-2 text-right">P.A.T.</th><th className="px-3 py-2 text-right">Impu</th><th className="px-3 py-2 text-right">Deduc</th><th className="px-3 py-2 text-right">Neto</th><th/></tr></thead><tbody>{filas.map((f:any)=><tr key={f.empleado_id} className="border-t"><td className="px-2 py-2">{editable&&<input type="checkbox" checked={seleccion.has(f.empleado_id)} onChange={e=>setSeleccion(prev=>{const n=new Set(prev);e.target.checked?n.add(f.empleado_id):n.delete(f.empleado_id);return n;})}/>}</td><td className="px-3 py-2"><div className="font-medium">{f.empleado_nombre}</div><div className="text-xs text-gray-500">{f.departamento_nombre ?? 'Sin departamento'}</div></td><td className="px-3 py-2 text-right">{number(f.dias_disponibles)}</td><td className="px-3 py-2 text-right">{number(f.dias_consumidos)}</td><td className="px-3 py-2 text-right">{money(f.salario_disponible)}</td><td className="px-3 py-2 text-right font-medium">{money(f.salario_consumido)}</td><td className="px-3 py-2 text-right">{money(f.bonificaciones)}</td><td className="px-3 py-2 text-right">{money(f.pat)}</td><td className="px-3 py-2 text-right">{money(f.impuesto)}</td><td className="px-3 py-2 text-right">{money(f.deducciones)}</td><td className="px-3 py-2 text-right font-semibold">{money(f.neto_a_cobrar)}</td><td className="px-3 py-2 text-right">{editable&&f.seleccionado&&<Button size="sm" variant="outline" onClick={()=>setEditar(f)}>Opciones</Button>}</td></tr>)}</tbody></table></div>
      {editable && <div className="flex justify-end"><Button disabled={confirmarMutation.isPending || detalle.data.empleados.length===0} onClick={()=>setConfirmar(true)}><CheckCircle2 className="mr-2 h-4 w-4"/>Confirmar nómina</Button></div>}
    </CardContent></Card>
    {!editable && <Card><CardContent className="space-y-3 p-4"><div className="flex items-center justify-between gap-2"><h2 className="font-semibold">Pagos por empleado</h2><Button onClick={()=>guardarPagos.mutate()} disabled={guardarPagos.isPending}>Guardar pagos</Button></div><div className="overflow-x-auto"><table className="w-full min-w-[800px] text-sm"><thead className="bg-gray-50 text-xs uppercase text-gray-500"><tr><th className="px-3 py-2 text-left">Empleado</th><th className="px-3 py-2">Fecha</th><th className="px-3 py-2">Monto</th><th className="px-3 py-2">Método</th><th className="px-3 py-2">Referencia</th></tr></thead><tbody>{detalle.data.empleados.map(e=>{const p=pagos[e.empleado_id] ?? {fecha:'',monto:'',metodo:'',referencia:''};return <tr key={e.empleado_id} className="border-t"><td className="px-3 py-2">{e.empleado_nombre}</td><td className="px-3 py-2"><input type="date" value={p.fecha} onChange={ev=>setPagos(prev=>({...prev,[e.empleado_id]:{...p,fecha:ev.target.value}}))} className="rounded border px-2 py-1"/></td><td className="px-3 py-2"><input type="number" min="0.01" step="0.01" value={p.monto} onChange={ev=>setPagos(prev=>({...prev,[e.empleado_id]:{...p,monto:ev.target.value}}))} className="w-28 rounded border px-2 py-1"/></td><td className="px-3 py-2"><select value={p.metodo} onChange={ev=>setPagos(prev=>({...prev,[e.empleado_id]:{...p,metodo:ev.target.value}}))} className="rounded border px-2 py-1"><option value="">Pendiente</option>{(tiposPago.data ?? []).map(m=><option key={m.id_tipo_pago} value={m.id_tipo_pago}>{m.nombre}</option>)}</select></td><td className="px-3 py-2"><input value={p.referencia} onChange={ev=>setPagos(prev=>({...prev,[e.empleado_id]:{...p,referencia:ev.target.value}}))} className="w-32 rounded border px-2 py-1"/></td></tr>})}</tbody></table></div></CardContent></Card>}
    {editar && <EditarVacaciones fila={editar} pending={conceptos.isPending} onClose={()=>setEditar(null)} onSave={(v)=>conceptos.mutate({empleadoId:editar.empleado_id,...v})}/>}
    <ConfirmModal isOpen={confirmar} title="Confirmar nómina de vacaciones" message="Se reservarán los días y salarios seleccionados. Los saldos se volverán a validar para evitar consumirlos dos veces." confirmText="Confirmar" type="warning" onConfirm={()=>confirmarMutation.mutate()} onClose={()=>setConfirmar(false)}/>
  </div>;
}

function EditarVacaciones({fila,pending,onClose,onSave}:{fila:RrhhNominaVacacionesCandidato;pending:boolean;onClose:()=>void;onSave:(v:{dias:number;bon:number;ded:number;pat:number})=>void}) {
  const [dias,setDias]=useState(String(fila.dias_consumidos));
  const [bon,setBon]=useState(String(fila.bonificaciones));
  const [ded,setDed]=useState(String(fila.deducciones));
  const [pat,setPat]=useState(String(fila.pat));
  return <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"><div className="w-full max-w-md space-y-3 rounded-xl bg-white p-5 shadow-xl"><h2 className="font-semibold">Opciones de {fila.empleado_nombre}</h2><p className="text-xs text-gray-500">El salario se calcula proporcionalmente a los días consumidos.</p>{[['Días a consumir',dias,setDias],['Bonificaciones',bon,setBon],['Deducciones',ded,setDed],['P.A.T.',pat,setPat]].map(([label,value,setter]:any)=><label key={label} className="block text-sm">{label}<input type="number" min="0" step={label==='Días a consumir'?'0.0001':'0.01'} max={label==='Días a consumir'?Number(fila.dias_disponibles):undefined} value={value} onChange={e=>setter(e.target.value)} className="mt-1 w-full rounded-md border px-3 py-2"/></label>)}<p className="text-xs text-gray-500">Saldo: {number(fila.dias_disponibles)} días · {money(fila.salario_disponible)}</p><div className="flex justify-end gap-2"><Button variant="outline" onClick={onClose}>Cancelar</Button><Button disabled={pending || [dias,bon,ded,pat].some(x=>!Number.isFinite(Number(x))||Number(x)<0)} onClick={()=>onSave({dias:Number(dias),bon:Number(bon),ded:Number(ded),pat:Number(pat)})}>Guardar</Button></div></div></div>;
}
