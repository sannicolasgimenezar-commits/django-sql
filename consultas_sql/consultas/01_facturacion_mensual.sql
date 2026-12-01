-- Facturación por mes, variación contra el mes anterior y acumulado.
-- La serie recursiva incluye los meses sin ventas: sin ella, LAG compararía meses salteados.
WITH RECURSIVE meses(mes) AS (
    SELECT date(MIN(fecha), 'start of month') FROM ventas
    UNION ALL
    SELECT date(mes, '+1 month') FROM meses
    WHERE mes < (SELECT date(MAX(fecha), 'start of month') FROM ventas)
),
por_mes AS (
    SELECT m.mes, COALESCE(SUM(v.total_centavos), 0) AS total
    FROM meses m
    LEFT JOIN ventas v ON date(v.fecha, 'start of month') = m.mes
    GROUP BY m.mes
)
SELECT substr(mes, 1, 7) AS mes,
       total,
       ROUND(100.0 * (total - LAG(total) OVER orden) / NULLIF(LAG(total) OVER orden, 0), 1) AS variacion_pct,
       SUM(total) OVER (orden ROWS UNBOUNDED PRECEDING) AS acumulado
FROM por_mes
WINDOW orden AS (ORDER BY mes)
ORDER BY mes;
