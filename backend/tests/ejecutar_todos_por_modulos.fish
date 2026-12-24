#!/usr/bin/env fish
# Ejecuta toda la suite backend/tests/test_*.py por grupos, secuencialmente.
set backend (realpath (dirname (status filename))/..)
cd $backend; or exit 1
if not set -q CAGUAYO_BD_PRUEBAS_CONFIRMADA; or test "$CAGUAYO_BD_PRUEBAS_CONFIRMADA" != 1
    echo "Verifica que DATABASE_URL sea una BD de pruebas desechable."
    echo "Luego ejecuta con CAGUAYO_BD_PRUEBAS_CONFIRMADA=1."
    exit 1
end
set grupos rrhh facturacion pagos ventas_compras productos_inventario costos_dj08 clientes reportes autenticacion mensajeria infraestructura llm migraciones
set destino tests/resultados/modulos
mkdir -p $destino
set resumen $destino/resumen_modulos.txt
printf 'Grupo | Codigo | Resultado pytest\n' > $resumen
set hubo_fallos 0
for grupo in $grupos
    echo "=== $grupo ==="
    fish tests/ejecutar_modulo.fish $grupo > $destino/$grupo.consola.txt 2>&1
    set codigo $status
    if test $codigo -ne 0
        set hubo_fallos 1
    end
    set linea (grep -E '([0-9]+ (passed|failed|error|errors|skipped|xfailed|xpassed)|no tests ran|ERROR:)' $destino/$grupo.consola.txt | tail -n 1)
    if test (count $linea) -eq 0
        set linea "Sin resumen; revisar consola"
    end
    printf '%s | %s | %s\n' $grupo $codigo "$linea" | tee -a $resumen
end
echo "Resumen: $resumen"
exit $hubo_fallos
