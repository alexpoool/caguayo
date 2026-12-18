import { useEffect, useState } from 'react';
import { ChevronDown, ChevronUp, RefreshCw, ReceiptText } from 'lucide-react';
import toast from 'react-hot-toast';
import { Link } from 'react-router-dom';
import { apiClient } from '@/shared/infrastructure/http/api';

type Pago = {
  id_pago_proyecto: number; id_cliente: number; cliente: string;
  id_moneda: number; moneda: string; fecha: string; monto: string | number;
  tipo_pago: string; referencia: string; estado: string;
  total_aplicado: string | number; pendiente_aplicar: string | number;
};
type FacturaAplicada = {
  id_distribucion: number; id_factura: number; codigo_factura: string;
  fecha_factura: string; importe_factura: string | number;
  monto_aplicado: string | number; fecha_aplicacion: string;
};
type Detalle = {
  id_pago_proyecto: number; total_pago: string | number;
  total_distribuido: string | number; pendiente_aplicar: string | number;
  facturas: FacturaAplicada[];
};
const numero = (v: string | number) => Number(v || 0);
const formato = (v: string | number) => numero(v).toLocaleString('es-ES', {
  minimumFractionDigits: 2, maximumFractionDigits: 2,
});

export function HistorialPagosProyectoPage() {
  const [pagos, setPagos] = useState<Pago[]>([]);
  const [detalles, setDetalles] = useState<Record<number, Detalle>>({});
  const [abierto, setAbierto] = useState<number | null>(null);
  const [cargando, setCargando] = useState(false);
  const [cargandoDetalle, setCargandoDetalle] = useState<number | null>(null);

  const cargar = async () => {
    setCargando(true);
    try {
      setPagos(await apiClient.get<Pago[]>('/proyecto/pagos'));
    } catch (error: any) {
      toast.error(error.message || 'No se pudo cargar el historial de pagos.');
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => { void cargar(); }, []);

  const alternarDetalle = async (id: number) => {
    if (abierto === id) { setAbierto(null); return; }
    setAbierto(id);
    if (detalles[id]) return;
    setCargandoDetalle(id);
    try {
      const detalle = await apiClient.get<Detalle>('/proyecto/pagos/' + id + '/distribuciones');
      setDetalles((actual) => ({ ...actual, [id]: detalle }));
    } catch (error: any) {
      setAbierto(null);
      toast.error(error.message || 'No se pudo cargar el detalle de distribución.');
    } finally {
      setCargandoDetalle(null);
    }
  };

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-brand-100 bg-gradient-to-r from-brand-50 to-brand-50 p-4">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-gradient-to-br from-brand-500 to-brand-600 p-3 shadow-lg"><ReceiptText className="h-8 w-8 text-white" /></div>
          <div><h1 className="text-2xl font-bold text-gray-900">Historial de pagos de proyectos</h1><p className="text-sm text-gray-600">Consulta los pagos recibidos y las facturas donde fueron aplicados.</p></div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/proyectos/proyectos?vista=pagos" className="rounded-lg border bg-white px-3 py-2 text-sm font-medium text-gray-700">Registro y distribución</Link>
          <Link to="/proyectos/proyectos" className="rounded-lg border bg-white px-3 py-2 text-sm font-medium text-gray-700">Volver a proyectos</Link>
          <button onClick={() => void cargar()} disabled={cargando} className="inline-flex items-center gap-2 rounded-lg border bg-white px-3 py-2 text-sm"><RefreshCw className="h-4 w-4" />Actualizar</button>
        </div>
      </header>

      <section className="overflow-hidden rounded-xl border bg-white shadow-sm">
        <div className="flex items-center justify-between border-b p-4"><h2 className="font-semibold">Pagos registrados</h2><span className="text-sm text-gray-500">{pagos.length} registros</span></div>
        {pagos.length === 0 && !cargando ? <p className="p-8 text-center text-sm text-gray-500">No hay pagos registrados.</p> : (
          <div className="divide-y">
            {pagos.map((p) => {
              const detalle = detalles[p.id_pago_proyecto];
              const expandido = abierto === p.id_pago_proyecto;
              return <article key={p.id_pago_proyecto} className="p-4">
                <div className="grid gap-3 md:grid-cols-[1.2fr_1.2fr_1fr_1fr_auto] md:items-center">
                  <div><p className="font-semibold">{p.fecha} · {p.referencia}</p><p className="text-xs text-gray-500">Pago #{p.id_pago_proyecto} · {p.tipo_pago}</p></div>
                  <div><p className="font-medium">{p.cliente}</p><p className="text-xs text-gray-500">{p.estado}</p></div>
                  <div><p className="text-xs text-gray-500">Importe recibido</p><p className="font-semibold">{p.moneda} {formato(p.monto)}</p></div>
                  <div><p className="text-xs text-gray-500">Distribuido / pendiente</p><p>{formato(p.total_aplicado)} / {formato(p.pendiente_aplicar)}</p></div>
                  <button type="button" onClick={() => void alternarDetalle(p.id_pago_proyecto)} className="inline-flex items-center justify-center gap-2 rounded-lg border px-3 py-2 text-sm font-medium">
                    Detalle de distribución {expandido ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                  </button>
                </div>
                {expandido && <div className="mt-4 rounded-lg bg-gray-50 p-3">
                  {cargandoDetalle === p.id_pago_proyecto ? <p className="p-4 text-sm text-gray-500">Cargando facturas…</p> : detalle && <>
                    <div className="mb-3 grid gap-2 text-sm sm:grid-cols-3">
                      <p>Total del pago: <b>{p.moneda} {formato(detalle.total_pago)}</b></p>
                      <p>Total distribuido: <b>{p.moneda} {formato(detalle.total_distribuido)}</b></p>
                      <p>Pendiente de aplicar: <b>{p.moneda} {formato(detalle.pendiente_aplicar)}</b></p>
                    </div>
                    {detalle.facturas.length ? <div className="overflow-x-auto"><table className="w-full min-w-[700px] text-left text-sm">
                      <thead className="text-xs uppercase text-gray-500"><tr><th className="px-3 py-2">Factura</th><th className="px-3 py-2">Fecha factura</th><th className="px-3 py-2">Importe total</th><th className="px-3 py-2">Aplicado por este pago</th><th className="px-3 py-2">Fecha aplicación</th></tr></thead>
                      <tbody className="divide-y">{detalle.facturas.map((f) => <tr key={f.id_distribucion}>
                        <td className="px-3 py-3 font-medium">{f.codigo_factura} <span className="text-xs text-gray-500">#{f.id_factura}</span></td>
                        <td className="px-3 py-3">{f.fecha_factura}</td>
                        <td className="px-3 py-3">{p.moneda} {formato(f.importe_factura)}</td>
                        <td className="px-3 py-3 font-semibold">{p.moneda} {formato(f.monto_aplicado)}</td>
                        <td className="px-3 py-3">{f.fecha_aplicacion}</td>
                      </tr>)}</tbody>
                    </table></div> : <p className="p-4 text-center text-sm text-gray-500">Este pago todavía no tiene distribuciones.</p>}
                  </>}
                </div>}
              </article>;
            })}
          </div>
        )}
      </section>
    </div>
  );
}
