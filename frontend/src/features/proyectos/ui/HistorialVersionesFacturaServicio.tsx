import { useEffect, useMemo, useState } from 'react';
import type { CasosUsoProyectos } from '../application/casos-uso';

type VersionFactura = {
  id_factura_version: number;
  numero_version: number;
  snapshot: Record<string, unknown>;
  motivo?: string | null;
  tipo_evento: string;
  creado_en: string;
  id_usuario?: number | null;
};

type ComparacionFactura = {
  desde: number;
  hasta: number;
  diferencias: Record<string, { anterior: unknown; nuevo: unknown }>;
};

function mostrarValor(valor: unknown): string {
  if (valor === null || valor === undefined || valor === '') return '—';
  if (typeof valor === 'object') return JSON.stringify(valor, null, 2);
  return String(valor);
}

export function HistorialVersionesFacturaServicio({
  facturaId,
  casosUso,
}: {
  facturaId: number;
  casosUso: CasosUsoProyectos;
}) {
  const [versiones, setVersiones] = useState<VersionFactura[]>([]);
  const [desde, setDesde] = useState('');
  const [hasta, setHasta] = useState('');
  const [comparacion, setComparacion] = useState<ComparacionFactura | null>(null);
  const [cargando, setCargando] = useState(true);
  const [comparando, setComparando] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let activo = true;
    setCargando(true);
    setError('');
    setComparacion(null);
    casosUso.versionesFacturaServicio(facturaId)
      .then((resultado) => {
        if (!activo) return;
        const ordenadas = [...resultado].sort(
          (a, b) => a.numero_version - b.numero_version,
        ) as VersionFactura[];
        setVersiones(ordenadas);
        setDesde(ordenadas.length > 1 ? String(ordenadas[0].numero_version) : '');
        setHasta(ordenadas.length > 1 ? String(ordenadas[ordenadas.length - 1].numero_version) : '');
      })
      .catch((e: unknown) => {
        if (activo) setError(e instanceof Error ? e.message : 'No se pudo cargar el historial.');
      })
      .finally(() => {
        if (activo) setCargando(false);
      });
    return () => { activo = false; };
    // El identificador define el documento; el objeto de casos de uso puede recrearse en cada render.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [facturaId]);

  const puedeComparar = useMemo(
    () => desde !== '' && hasta !== '' && desde !== hasta,
    [desde, hasta],
  );

  const comparar = async () => {
    if (!puedeComparar) return;
    setComparando(true);
    setError('');
    try {
      const resultado = await casosUso.compararVersionesFacturaServicio(
        facturaId, Number(desde), Number(hasta),
      );
      setComparacion(resultado as ComparacionFactura);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudieron comparar las versiones.');
      setComparacion(null);
    } finally {
      setComparando(false);
    }
  };

  return (
    <section className="border-t border-gray-200 pt-4 space-y-3">
      <div>
        <h4 className="font-semibold text-gray-900">Historial de versiones</h4>
        <p className="text-xs text-gray-500">Registro documental inmutable de esta factura.</p>
      </div>

      {cargando && <p className="text-sm text-gray-500">Cargando versiones…</p>}
      {error && <p role="alert" className="text-sm text-red-600">{error}</p>}
      {!cargando && !error && versiones.length === 0 && (
        <p className="text-sm text-gray-500">Esta factura todavía no tiene versiones registradas.</p>
      )}

      {versiones.length > 0 && (
        <ol className="space-y-2">
          {versiones.map((version) => (
            <li key={version.id_factura_version} className="rounded-lg border border-gray-200 bg-white p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <strong className="text-sm">Versión {version.numero_version} · {version.tipo_evento}</strong>
                <time className="text-xs text-gray-500">
                  {version.creado_en ? new Date(version.creado_en).toLocaleString() : ''}
                </time>
              </div>
              {version.motivo && <p className="mt-1 text-sm text-gray-600">{version.motivo}</p>}
              <details className="mt-2">
                <summary className="cursor-pointer text-xs font-medium text-brand-700">Ver contenido guardado</summary>
                <pre className="mt-2 max-h-64 overflow-auto rounded bg-gray-50 p-2 text-xs whitespace-pre-wrap">
                  {JSON.stringify(version.snapshot, null, 2)}
                </pre>
              </details>
            </li>
          ))}
        </ol>
      )}

      {versiones.length > 1 && (
        <div className="rounded-lg bg-gray-50 p-3 space-y-3">
          <h5 className="text-sm font-semibold">Comparar versiones</h5>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <label className="text-xs text-gray-600">
              Versión anterior
              <select className="mt-1 w-full rounded border border-gray-300 bg-white p-2 text-sm"
                value={desde} onChange={(e) => setDesde(e.target.value)}>
                {versiones.map((v) => <option key={v.numero_version} value={v.numero_version}>Versión {v.numero_version}</option>)}
              </select>
            </label>
            <label className="text-xs text-gray-600">
              Versión nueva
              <select className="mt-1 w-full rounded border border-gray-300 bg-white p-2 text-sm"
                value={hasta} onChange={(e) => setHasta(e.target.value)}>
                {versiones.map((v) => <option key={v.numero_version} value={v.numero_version}>Versión {v.numero_version}</option>)}
              </select>
            </label>
          </div>
          <button type="button" disabled={!puedeComparar || comparando}
            onClick={comparar}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50">
            {comparando ? 'Comparando…' : 'Comparar'}
          </button>
          {comparacion && (
            <div className="space-y-2">
              <p className="text-sm font-medium">Diferencias entre versión {comparacion.desde} y {comparacion.hasta}</p>
              {Object.keys(comparacion.diferencias || {}).length === 0 ? (
                <p className="text-sm text-gray-500">No se encontraron diferencias.</p>
              ) : (
                <div className="space-y-2">
                  {Object.entries(comparacion.diferencias).map(([campo, valores]) => (
                    <div key={campo} className="grid grid-cols-1 sm:grid-cols-2 gap-2 rounded border border-gray-200 bg-white p-2">
                      <div className="min-w-0">
                        <p className="text-xs font-semibold text-gray-500">{campo} · Anterior</p>
                        <pre className="overflow-auto whitespace-pre-wrap text-xs">{mostrarValor(valores.anterior)}</pre>
                      </div>
                      <div className="min-w-0">
                        <p className="text-xs font-semibold text-gray-500">{campo} · Nuevo</p>
                        <pre className="overflow-auto whitespace-pre-wrap text-xs">{mostrarValor(valores.nuevo)}</pre>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
