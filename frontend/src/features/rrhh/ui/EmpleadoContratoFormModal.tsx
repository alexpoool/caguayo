import { useState } from 'react';
import { Modal, Button } from '@/shared/ui/components';
import type { RrhhEmpleadoCreate, RrhhContrato, RrhhContratoCreate } from '../domain/rrhh';

type EnvioAlta = { empleado: RrhhEmpleadoCreate | null; empleadoId: number | null; contrato: RrhhContratoCreate };
type Props = {
  open: boolean; onClose: () => void; onSubmit: (data: EnvioAlta) => void; saving: boolean;
  empleados: { id: number; codigo_empleado: string | null; nombre: string; apellido: string }[]; puestos: { id_puesto: number; nombre: string }[];
  departamentos: { id_departamento: number; nombre: string }[];
  tiposContrato: { id_tipo_contrato: number; nombre: string }[];
  titulo?: string; initial?: RrhhContrato; empleadoInicialId?: number;
};

const nuevoContrato = (): RrhhContratoCreate => ({
  tipo_contrato_id: null, puesto_id: null, puesto_descripcion: null, departamento_id: null,
  supervisor: null, fecha_inicio: new Date().toISOString().slice(0, 10), fecha_fin: null,
  salario: null, estado: 'activo', tipo_asistencia: 'NO_LIBRE', horas_a_trabajar: 8,
  dias_a_trabajar: 30, horario_inicio: null, horario_final: null, observaciones: null,
});

/** Formulario único usado desde Empleados y Contratos para altas, edición y renovaciones. */
export function EmpleadoContratoFormModal(p: Props) {
  const [empleadoId, setEmpleadoId] = useState(p.initial ? String(p.initial.empleado_id) : p.empleadoInicialId ? String(p.empleadoInicialId) : '');
  const [errorFormulario, setErrorFormulario] = useState<string | null>(null);
  const cerrar = () => { if (!p.saving) p.onClose(); };
  const [persona, setPersona] = useState<RrhhEmpleadoCreate>({
    codigo_empleado: '', nombre: '', apellido: '', carnet_identidad: '',
    correo: '', telefono: '', direccion: '', fecha_nacimiento: '',
  });
  const [contrato, setContrato] = useState<RrhhContratoCreate>(() => p.initial ? ({
    tipo_contrato_id: p.initial.tipo_contrato_id, puesto_id: p.initial.puesto_id,
    puesto_descripcion: p.initial.puesto_descripcion, departamento_id: p.initial.departamento_id,
    supervisor: p.initial.supervisor, fecha_inicio: p.initial.fecha_inicio, fecha_fin: p.initial.fecha_fin,
    salario: p.initial.salario == null ? null : Number(p.initial.salario), estado: p.initial.estado,
    tipo_asistencia: p.initial.tipo_asistencia, horas_a_trabajar: p.initial.horas_a_trabajar,
    dias_a_trabajar: p.initial.dias_a_trabajar, horario_inicio: p.initial.horario_inicio,
    horario_final: p.initial.horario_final, observaciones: p.initial.observaciones,
  }) : nuevoContrato());
  const personaNueva = !empleadoId && !p.initial;
  const setP = (key: 'codigo_empleado' | 'nombre' | 'apellido' | 'carnet_identidad' | 'correo' | 'telefono' | 'direccion' | 'fecha_nacimiento', value: string) => setPersona(v => ({ ...v, [key]: value }));
  const setC = (key: keyof RrhhContratoCreate, value: string | number | null) =>
    setContrato(v => ({ ...v, [key]: value } as RrhhContratoCreate));
  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    if (p.saving) return;
    const errores: string[] = [];
    if (personaNueva && !persona.codigo_empleado.trim()) errores.push('El código del empleado es obligatorio.');
    if (personaNueva && !persona.nombre.trim()) errores.push('El nombre del empleado es obligatorio.');
    if (personaNueva && !persona.apellido.trim()) errores.push('Los apellidos del empleado son obligatorios.');
    if (!contrato.fecha_inicio) errores.push('La fecha de inicio del contrato es obligatoria.');
    if (contrato.fecha_fin && contrato.fecha_fin < contrato.fecha_inicio) errores.push('La fecha de fin no puede ser anterior al inicio.');
    if (personaNueva && persona.correo?.trim() && !/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(persona.correo.trim())) errores.push('El correo no tiene un formato válido.');
    setErrorFormulario(errores[0] ?? null);
    if (errores.length) return;
    const empleado = personaNueva ? {
      ...persona, codigo_empleado: persona.codigo_empleado.trim(),
      nombre: persona.nombre.trim(), apellido: persona.apellido.trim(),
      carnet_identidad: persona.carnet_identidad?.trim() || null,
      correo: persona.correo?.trim() || null, telefono: persona.telefono?.trim() || null,
      direccion: persona.direccion?.trim() || null, fecha_nacimiento: persona.fecha_nacimiento || null,
    } : null;
    p.onSubmit({ empleado, empleadoId: empleadoId ? Number(empleadoId) : null, contrato });
  };
  return <Modal isOpen={p.open} onClose={cerrar} className="!max-w-4xl overflow-hidden">
    <form onSubmit={enviar} className="max-h-[min(80vh,56rem)] space-y-5 overflow-y-auto p-4 sm:p-6">
      <header><h2 className="text-xl font-bold">{p.titulo ?? 'Alta de empleado y contrato'}</h2>
        <p className="text-sm text-gray-500">Datos personales y condiciones laborales se guardan por separado.</p></header>
      <section className="space-y-3">
        <h3 className="font-semibold">Empleado</h3>
        {!p.initial && !p.empleadoInicialId && <label className="block text-sm">Empleado existente (para renovación)
          <select className="mt-1 w-full rounded-md border p-2" value={empleadoId} onChange={e => setEmpleadoId(e.target.value)}>
            <option value="">Crear un empleado nuevo</option>
            {p.empleados.map(e => <option key={e.id} value={e.id}>{e.codigo_empleado} · {e.apellido}, {e.nombre}</option>)}
          </select>
        </label>}
        {(p.initial || p.empleadoInicialId) && <p className="text-sm text-gray-600">{p.empleados.find(e => e.id === (p.initial?.empleado_id ?? p.empleadoInicialId))?.apellido}, {p.empleados.find(e => e.id === (p.initial?.empleado_id ?? p.empleadoInicialId))?.nombre}</p>}
        {personaNueva && <div className="grid gap-3 sm:grid-cols-2">
          <Campo label="Código *" value={persona.codigo_empleado} onChange={v => setP('codigo_empleado', v)} required />
          <Campo label="Nombre *" value={persona.nombre} onChange={v => setP('nombre', v)} required />
          <Campo label="Apellidos *" value={persona.apellido} onChange={v => setP('apellido', v)} required />
          <Campo label="Carnet de identidad" value={persona.carnet_identidad ?? ''} onChange={v => setP('carnet_identidad', v)} />
          <Campo label="Correo" value={persona.correo ?? ''} onChange={v => setP('correo', v)} type="email" />
          <Campo label="Teléfono" value={persona.telefono ?? ''} onChange={v => setP('telefono', v)} />
          <Campo label="Fecha de nacimiento" value={persona.fecha_nacimiento ?? ''} onChange={v => setP('fecha_nacimiento', v)} type="date" />
          <Campo label="Dirección" value={persona.direccion ?? ''} onChange={v => setP('direccion', v)} />
        </div>}
      </section>
      <section className="space-y-3">
        <h3 className="font-semibold">Condiciones del contrato</h3>
        <div className="grid gap-3 sm:grid-cols-2">
          <Campo label="Fecha de inicio *" value={contrato.fecha_inicio} onChange={v => setC('fecha_inicio', v)} type="date" required />
          <Campo label="Fecha de fin" value={contrato.fecha_fin ?? ''} onChange={v => setC('fecha_fin', v || null)} type="date" />
          <Select label="Puesto" value={contrato.puesto_id} options={p.puestos.map(x => [x.id_puesto, x.nombre] as [number, string])} onChange={v => setC('puesto_id', v)} />
          <Campo label="Descripción del puesto" value={contrato.puesto_descripcion ?? ''} onChange={v => setC('puesto_descripcion', v || null)} />
          <Select label="Departamento" value={contrato.departamento_id} options={p.departamentos.map(x => [x.id_departamento, x.nombre] as [number, string])} onChange={v => setC('departamento_id', v)} />
          <Select label="Tipo de contrato" value={contrato.tipo_contrato_id} options={p.tiposContrato.map(x => [x.id_tipo_contrato, x.nombre] as [number, string])} onChange={v => setC('tipo_contrato_id', v)} />
          <Select label="Supervisor" value={contrato.supervisor} options={p.empleados.filter(x => x.id !== Number(empleadoId)).map(x => [x.id, `${x.apellido}, ${x.nombre}`] as [number, string])} onChange={v => setC('supervisor', v)} />
          <Campo label="Salario" value={contrato.salario == null ? '' : String(contrato.salario)} onChange={v => setC('salario', v === '' ? null : Number(v))} type="number" />
          <Campo label="Horas por día" value={String(contrato.horas_a_trabajar ?? '')} onChange={v => setC('horas_a_trabajar', v === '' ? null : Number(v))} type="number" />
          <Campo label="Días por mes" value={String(contrato.dias_a_trabajar ?? '')} onChange={v => setC('dias_a_trabajar', v === '' ? null : Number(v))} type="number" />
          <Campo label="Horario inicio" value={contrato.horario_inicio ?? ''} onChange={v => setC('horario_inicio', v || null)} type="time" />
          <Campo label="Horario fin" value={contrato.horario_final ?? ''} onChange={v => setC('horario_final', v || null)} type="time" />
          <label className="text-sm">Estado<select className="mt-1 w-full rounded-md border p-2" value={contrato.estado} onChange={e => setC('estado', e.target.value)}>
            <option value="activo">Activo</option><option value="suspendido">Suspendido</option>
            <option value="finalizado">Finalizado</option><option value="cancelado">Cancelado</option>
          </select></label>
          <label className="text-sm">Tipo de asistencia<select className="mt-1 w-full rounded-md border p-2" value={contrato.tipo_asistencia} onChange={e => { const tipo = e.target.value; setC('tipo_asistencia', tipo); if (tipo === 'LIBRE') { setC('horario_inicio', null); setC('horario_final', null); } }}>
            <option value="NO_LIBRE">Horario fijo</option><option value="LIBRE">Horario libre</option>
          </select></label>
        </div>
        <label className="block text-sm">Observaciones<textarea className="mt-1 w-full rounded-md border p-2" rows={2} value={contrato.observaciones ?? ''} onChange={e => setC('observaciones', e.target.value || null)} /></label>
      </section>
      {errorFormulario && <p role="alert" className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{errorFormulario}</p>}
      <footer className="sticky bottom-0 flex justify-end gap-2 border-t bg-white pt-4">
        <Button type="button" variant="outline" onClick={cerrar} disabled={p.saving}>Cancelar</Button>
        <Button type="submit" disabled={p.saving}>{p.saving ? 'Guardando…' : p.initial ? 'Guardar cambios' : empleadoId ? 'Guardar contrato' : 'Guardar empleado y contrato'}</Button>
      </footer>
    </form>
  </Modal>;
}

function Campo({ label, value, onChange, type = 'text', required = false }: {
  label: string; value: string; onChange: (v: string) => void; type?: string; required?: boolean;
}) {
  return <label className="block text-sm">{label}<input className="mt-1 w-full rounded-md border p-2" value={value} type={type} required={required} onChange={e => onChange(e.target.value)} /></label>;
}
function Select({ label, value, options, onChange }: {
  label: string; value: number | null; options: [number, string][]; onChange: (v: number | null) => void;
}) {
  return <label className="block text-sm">{label}<select className="mt-1 w-full rounded-md border p-2" value={value ?? ''} onChange={e => onChange(e.target.value ? Number(e.target.value) : null)}>
    <option value="">Sin asignar</option>{options.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
  </select></label>;
}
