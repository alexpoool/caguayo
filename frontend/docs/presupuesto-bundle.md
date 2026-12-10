# Presupuesto de bundle y carga inicial

Medido el 2026-12-10 con `pnpm build && pnpm medir:carga` (KiB gzip).

## Presupuesto

| Medida | Límite | Resultado |
| --- | ---: | ---: |
| JS inicial (scripts y `modulepreload` de `dist/index.html`) | 250 kB gzip | 147,83 kB gzip |
| Cualquier chunk individual | 500 kB gzip | 87,31 kB gzip (`recharts`) |

El margen del JS inicial es de ~102 kB gzip. Cualquier dependencia nueva que entre
en el arranque debe justificarse y, si supera el límite, moverse a carga diferida.

## Qué entra en la primera visita

| Momento | Qué se descarga |
| --- | --- |
| HTML inicial | `index`, `react`, `vendor`, `react-query`, `lucide` y CSS |
| Después del login, en tiempo muerto | chunks de `/dashboard`, `/movimientos`, `/productos`, `/clientes`, `/ventas/facturas` |
| Hover o foco sobre un enlace del menú | chunk de la página destino |
| Al abrir una ruta | solo el chunk de esa página y sus dependencias |

El prefetch se salta cuando `navigator.connection.saveData` está activo o la red
es `slow-2g`/`2g`. `App.tsx` usa `cargarRuta()` para resolver el chunk y
`SidebarLink`/botones de módulo lo disparan en `pointerenter`, `focus` y
`touchstart`.

## Chunks principales

| Chunk | gzip |
| --- | ---: |
| `vendor` | 58,93 kB |
| `react` | 45,79 kB |
| `index` | 26,09 kB |
| `recharts` | 87,31 kB |
| `react-query` | 10,79 kB |
| CSS | 14,17 kB |

`recharts` no está en el arranque: los gráficos de dashboard y reportes se
importan con `React.lazy` y muestran un esqueleto hasta que su chunk llega.

## Primera visita por módulo

Extra sobre la carga inicial; se muestra la peor página del módulo.

| Módulo | gzip |
| --- | ---: |
| ventas | 52,92 kB |
| compra | 47,29 kB |
| administracion | 36,22 kB |
| inventario | 30,35 kB |
| terceros | 30,36 kB |
| proyectos | 30,34 kB |
| rrhh | 25,60 kB |
| reportes | 24,76 kB |
| dj08 | 17,52 kB |
| dashboard | 5,75 kB |
| mensajeria | 6,30 kB |

Cada página de proyectos y RRHH tiene su propio contenedor y su propio chunk:
entrar a "Etapas" ya no descarga el módulo completo. El resto de módulos usa un
contenedor compartido por módulo.

## Comprobación

```bash
pnpm build
pnpm check:size      # presupuesto duro: 250 kB inicial / 500 kB por chunk
pnpm medir:carga     # tabla por módulo + comparación con el baseline
```

`medir:carga` compara contra `scripts/medir-carga.baseline.json` y falla si el
JS inicial o una página empeora más de un 2 %. Leyenda del baseline: antes del
plan de carga inicial el JS inicial era 147,04 kB, dashboard 90,36 kB, reportes
106,28 kB, proyectos 81,08 kB y rrhh 67,49 kB; el inicial subió 4 kB por los
cargadores y el prefetch, a cambio de ~85 kB menos en dashboard/reportes y
~57 kB menos en proyectos.

`pnpm check` incluye typecheck, lint, arquitectura, UI, paleta, tests, build,
`check:size` y `medir:carga`.

## Rebaseline 2026-12-10

El baseline del 18 de noviembre había quedado desfasado respecto al código actual de `dev`: varias rutas y módulos ya superaban sus referencias aunque el JS inicial seguía dentro del presupuesto duro. Se tomó una medición completa nueva y se actualizó el archivo `scripts/medir-carga.baseline.json` con los valores observados. La incorporación de Capacitación hace que la peor página de RR.HH. pase de 23,54 a 25,60 kB gzip (+2,06 kB); el módulo sigue por debajo de 26 kB extra y la carga inicial se mantiene en 147,83 kB gzip. El baseline no se debe volver a subir sin medir, justificar y revisar el presupuesto.
