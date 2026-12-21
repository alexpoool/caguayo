-- Auditoría de solo lectura para preparar la conciliación de stock.
-- Ejecutar contra una copia de la base de datos y revisar todos los resultados.
-- Este informe NO modifica datos ni calcula un saldo final para cargar en stock.

-- 1. Existencias heredadas por producto y anexo.
-- La dependencia del anexo es una pista, no prueba de ubicación física actual.
SELECT
    ia.id_item_anexo,
    ia.id_producto,
    p.nombre AS producto,
    ia.id_anexo,
    a.nombre_anexo,
    a.id_dependencia AS dependencia_declarada_en_anexo,
    ia.entrada,
    ia.vendido,
    ia.entrada - COALESCE(ia.vendido, 0) AS saldo_legacy,
    ia.precio_compra,
    ia.precio_venta,
    ia.id_moneda
FROM item_anexo ia
JOIN productos p ON p.id_producto = ia.id_producto
JOIN anexo a ON a.id_anexo = ia.id_anexo
ORDER BY ia.id_producto, ia.id_anexo, ia.id_item_anexo;

-- 2. Movimientos confirmados/pedientes con origen explícito.
-- No sumar este resultado al saldo_legacy sin verificar si el servicio histórico
-- ya reflejó cada movimiento en item_anexo. El factor define entrada/salida.
SELECT
    m.id_producto,
    m.id_dependencia,
    m.id_anexo,
    m.id_item_anexo,
    m.estado,
    tm.tipo AS tipo_movimiento,
    tm.factor,
    COUNT(*) AS cantidad_movimientos,
    SUM(m.cantidad) AS unidades,
    SUM(m.cantidad * tm.factor) AS variacion_neta
FROM movimiento m
JOIN tipo_movimiento tm
  ON tm.id_tipo_movimiento = m.id_tipo_movimiento
GROUP BY
    m.id_producto, m.id_dependencia, m.id_anexo, m.id_item_anexo,
    m.estado, tm.tipo, tm.factor
ORDER BY m.id_producto, m.id_dependencia, m.id_anexo, m.id_item_anexo,
         m.estado, tm.tipo;

-- 3. Movimientos sin origen item_anexo: contar candidatos por producto + anexo.
-- Un candidato único permite proponer una asociación, pero no demuestra por sí
-- solo la dependencia física. Cero o varios candidatos requieren revisión.
SELECT
    m.id_movimiento,
    m.id_producto,
    m.id_dependencia,
    m.id_anexo,
    m.estado,
    m.id_tipo_movimiento,
    m.cantidad,
    COUNT(ia.id_item_anexo) AS origenes_candidatos,
    MIN(ia.id_item_anexo) AS unico_o_primer_candidato
FROM movimiento m
LEFT JOIN item_anexo ia
  ON ia.id_producto = m.id_producto
 AND ia.id_anexo = m.id_anexo
WHERE m.id_item_anexo IS NULL
GROUP BY
    m.id_movimiento, m.id_producto, m.id_dependencia, m.id_anexo,
    m.estado, m.id_tipo_movimiento, m.cantidad
ORDER BY m.id_movimiento;

-- 4. Movimientos que apuntan a un item_anexo inexistente o de otro producto/anexo.
-- id_item_anexo no tiene FK histórica; por eso se detectan referencias huérfanas.
SELECT
    m.id_movimiento,
    m.id_producto AS producto_movimiento,
    m.id_anexo AS anexo_movimiento,
    m.id_item_anexo,
    ia.id_producto AS producto_origen,
    ia.id_anexo AS anexo_origen,
    m.id_dependencia,
    m.estado,
    m.cantidad
FROM movimiento m
LEFT JOIN item_anexo ia ON ia.id_item_anexo = m.id_item_anexo
WHERE m.id_item_anexo IS NOT NULL
  AND (
      ia.id_item_anexo IS NULL
      OR ia.id_producto <> m.id_producto
      OR (m.id_anexo IS NOT NULL AND ia.id_anexo <> m.id_anexo)
  )
ORDER BY m.id_movimiento;

-- 5. Resumen de cobertura y alertas por producto.
SELECT
    p.id_producto,
    p.nombre AS producto,
    COUNT(DISTINCT ia.id_item_anexo) AS origenes_registrados,
    COUNT(DISTINCT m.id_movimiento) FILTER (WHERE m.estado = 'confirmado')
        AS movimientos_confirmados,
    COUNT(DISTINCT m.id_movimiento) FILTER (
        WHERE m.estado = 'confirmado' AND m.id_item_anexo IS NULL
    ) AS confirmados_sin_origen,
    COUNT(DISTINCT m.id_movimiento) FILTER (
        WHERE m.estado = 'pendiente'
    ) AS movimientos_pendientes
FROM productos p
LEFT JOIN item_anexo ia ON ia.id_producto = p.id_producto
LEFT JOIN movimiento m ON m.id_producto = p.id_producto
GROUP BY p.id_producto, p.nombre
ORDER BY p.id_producto;
