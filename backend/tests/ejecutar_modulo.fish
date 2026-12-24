#!/usr/bin/env fish
# Ejecutar desde cualquier directorio: fish backend/tests/ejecutar_modulo.fish MODULO
# Usar exclusivamente con una base de pruebas desechable.
set raiz (realpath (dirname (status filename))/..)
cd $raiz; or exit 1
if test (count $argv) -ne 1
    echo "Uso: fish tests/ejecutar_modulo.fish MODULO"
    echo "Grupos: rrhh facturacion pagos ventas_compras productos_inventario costos_dj08 clientes reportes autenticacion mensajeria migraciones llm infraestructura"
    exit 1
end
set modulo $argv[1]
set archivos
for archivo in tests/test_*.py
    set nombre (basename $archivo)
    set grupo infraestructura
    switch $nombre
        case '*rrhh*' '*liquidacion*' '*empleado*'
            set grupo rrhh
        case '*facturacion*' '*prefactura*'
            set grupo facturacion
        case '*pago*' '*saldos*' '*movimiento_confirm*' '*movimientos_monetarios*'
            set grupo pagos
        case '*venta*' '*compra*' '*ofertas*' '*solicitudes*'
            set grupo ventas_compras
        case '*stock*' '*productos*' '*existencias*'
            set grupo productos_inventario
        case '*ficha_costo*' '*dj08*'
            set grupo costos_dj08
        case '*clientes*' '*codigos_entidad*'
            set grupo clientes
        case '*reportes*' '*reporte_*'
            set grupo reportes
        case '*auth*' '*register*'
            set grupo autenticacion
        case '*mensajeria*' '*messaging*' '*websocket*'
            set grupo mensajeria
        case '*alembic*' '*migration*' '*migracion*'
            set grupo migraciones
        case '*llm*'
            set grupo llm
    end
    if test "$grupo" = "$modulo"
        set -a archivos $archivo
    end
end
if test (count $archivos) -eq 0
    echo "No se encontraron pruebas para: $modulo"
    exit 1
end
if not set -q CAGUAYO_BD_PRUEBAS_CONFIRMADA; or test "$CAGUAYO_BD_PRUEBAS_CONFIRMADA" != 1
    echo "Verifica que DATABASE_URL apunte a una BD desechable antes de ejecutar."
    echo "Después, ejecuta con CAGUAYO_BD_PRUEBAS_CONFIRMADA=1."
    exit 1
end
mkdir -p tests/resultados/modulos
set salida "tests/resultados/modulos/$modulo.txt"
echo "Modulo: $modulo"
echo "Archivos: "(count $archivos)
echo "Resultado: $salida"
python -m pytest -q --tb=short $archivos > $salida 2>&1
set resultado $status
echo "Codigo de salida: $resultado"
echo "Resumen:"
tail -n 12 $salida
echo "Fallos y errores:"
grep -E '^(FAILED|ERROR) ' $salida
exit $resultado
