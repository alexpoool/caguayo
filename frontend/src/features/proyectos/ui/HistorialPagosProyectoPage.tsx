import { useCallback, useEffect, useState } from 'react';
import { ChevronDown, ChevronUp, RefreshCw, ReceiptText } from 'lucide-react';
import toast from 'react-hot-toast';
import { Link } from 'react-router-dom';
import { apiClient } from '@/shared/infrastructure/http/api';
import { clientesService, monedaService } from '@/services/api';
import type { Cliente } from '@/types/ventas';
import type { Moneda } from '@/types/moneda';

type Aplicacion = {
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
  estado: string;
  monto_distribuido: number | string;
  monto_sin_distribuir: number | string;
  aplicaciones: Aplicacion[];
};
const numero = (value: number | string) => Number(value || 0);
const formato = (value: number | string) => numero(value).toLocaleString('es-ES', {
  minimumFractionDigits: 2, maximumFractionDigits: 2,
});

export function HistorialPagosProyectoPage() {
  const [pagos, setPagos] = useState<Pago[]>([]);
  const [clientes, setClientes] = useState<Cliente[]>([]);
  const [monedas, setMonedas] = useState<Moneda[]>([]);
  const [abierto, setAbierto] = useState<number | null>(null);
  const [cargando, setCargando] = useState(false);

  const cargar = useCallback(async () => {
    setCargando(true);
    try {
      const [listaPagos, listaClientes, listaMonedas] = await Promise.all([
        apiClient.get<Pago[]>('/pagos'),
        clientesService.getClientes(0, 10000, 'CLIENTE,AMBAS'),
        monedaService.getMonedas(0, 100),
      ]);
      setPagos(listaPagos);
      setClientes(listaClientes);
      setMonedas(listaMonedas);
    } catch (error: any) {
      toast.error(error.message || 'No se pudo cargar el historial de pagos.');
    } finally {
      setCargando(false);
    }
  }, []);

  useEffect(() => { void cargar(); }, [cargar]);

  const clienteNombre = (id: number) => clientes.find((cliente) => cliente.id_cliente === id)?.nombre || `Cliente #${id}`;
  const monedaNombre = (id: number) => {
    const moneda = monedas.find((item) => item.id_moneda === id);
    return moneda?.simbolo || moneda?.denominacion || `Moneda #${id}`;
  };

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-brand-100 bg-gradient-to-r from-brand-50 to-brand-50 p-4">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-gradient-to-br from-brand-500 to-brand-600 p-3 shadow-lg"><ReceiptText className="h-8 w-8 text-white" /></div>
          <div><h1 className="text-2xl font-bold text-gray-900">Historial de pagos de clientes</h1><p className="text-sm text-gray-600">Consulta los pagos recibidos y sus aplicaciones a facturas generales y de servicios.</p></div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/proyectos/proyectos?vista=pagos" className="rounded-lg border bg-white px-3 py-2 text-sm font-medium text-gray-700">Ir a pagos</Link>
          <Link to="/proyectos/proyectos" className="rounded-lg border bg-white px-3 py-2 text-sm font-medium text-gray-700">Volver a proyectos</Link>
          <button onClick={() => void cargar()} disabled={cargando} className="inline-flex items-center gap-2 rounded-lg border bg-white px-3 py-2 text-sm"><RefreshCw className="h-4 w-4" />Actualizar</button>
        </div>
      </header>

      <section className="overflow-hidden rounded-xl border bg-white shadow-sm">
        <div className="flex items-center justify-between border-b p-4"><h2 className="font-semibold">Pagos registrados</h2><span className="text-sm text-gray-500">{pagos.length} registros</span></div>
        {!pagos.length && !cargando ? <p className="p-8 text-center text-sm text-gray-500">No hay pagos registrados.</p> : (
          <div className="divide-y">
            {pagos.map((pago) => {
              const expandido = abierto === pago.id_pago;
              return <article key={pago.id_pago} className="p-4">
                <div className="grid gap-3 md:grid-cols-[1.2fr_1.2fr_1fr_1fr_auto] md:items-center">
                  <div><p className="font-semibold">{pago.fecha} · {pago.referencia}</p><p className="text-xs text-gray-500">Pago #{pago.id_pago} · {pago.tipo_pago}</p></div>
                  <div><p className="font-medium">{clienteNombre(pago.id_cliente)}</p><p className="text-xs text-gray-500">{pago.estado}</p></div>
                  <div><p className="text-xs text-gray-500">Importe recibido</p><p className="font-semibold">{monedaNombre(pago.id_moneda)} {formato(pago.monto)}</p></div>
                  <div><p className="text-xs text-gray-500">Importe distribuido</p><p>{formato(pago.monto_distribuido)}</p></div>
                  <button type="button" onClick={() => setAbierto(expandido ? null : pago.id_pago)} className="inline-flex items-center justify-center gap-2 rounded-lg border px-3 py-2 text-sm font-medium">
                    Aplicaciones {expandido ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                  </button>
                </div>
                {expandido && <div className="mt-4 rounded-lg bg-gray-50 p-3">
                  <div className="mb-3 grid gap-2 text-sm sm:grid-cols-3">
                    <p>Total recibido: <b>{monedaNombre(pago.id_moneda)} {formato(pago.monto)}</b></p>
                    <p>Total distribuido: <b>{monedaNombre(pago.id_moneda)} {formato(pago.monto_distribuido)}</b></p>
                    <p>Sin distribuir: <b>{monedaNombre(pago.id_moneda)} {formato(pago.monto_sin_distribuir)}</b></p>
                  </div>
                  {pago.aplicaciones.length ? pago.aplicaciones.map((aplicacion) => (
                    <div key={aplicacion.id_distribucion} className="flex flex-wrap justify-between gap-2 border-t py-2 text-sm">
                      <span>{aplicacion.tipo_origen === 'FACTURA_SERVICIO' ? 'Factura de servicio' : 'Factura general'} · obligación cobrable #{aplicacion.id_factura_cobro}</span>
                      <b>{monedaNombre(pago.id_moneda)} {formato(aplicacion.monto_aplicado)}</b>
                    </div>
                  )) : <p className="p-4 text-center text-sm text-gray-500">Este pago no tiene aplicaciones registradas.</p>}
                </div>}
              </article>;
            })}
          </div>
        )}
      </section>
    </div>
  );
}
