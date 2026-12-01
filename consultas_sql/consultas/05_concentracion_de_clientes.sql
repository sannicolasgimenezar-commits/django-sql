-- Análisis ABC: qué clientes explican el 80 % (A), el 15 % siguiente (B) y el resto (C).
WITH por_cliente AS (
    SELECT c.nombre, SUM(v.total_centavos) AS total
    FROM ventas v
    JOIN clientes c ON c.id = v.cliente_id
    GROUP BY c.id
),
acumulado AS (
    SELECT nombre, total,
           SUM(total) OVER (ORDER BY total DESC, nombre ROWS UNBOUNDED PRECEDING) AS suma,
           SUM(total) OVER () AS general
    FROM por_cliente
)
SELECT nombre,
       total,
       ROUND(100.0 * suma / general, 1) AS acumulado_pct,
       -- Se clasifica por lo acumulado antes de sumar al cliente: el que cruza el límite queda adentro.
       CASE
           WHEN 100 * (suma - total) < 80 * general THEN 'A'
           WHEN 100 * (suma - total) < 95 * general THEN 'B'
           ELSE 'C'
       END AS clase
FROM acumulado
ORDER BY total DESC, nombre;
