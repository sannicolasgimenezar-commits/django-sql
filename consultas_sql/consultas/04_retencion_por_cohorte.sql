-- Retención: de quienes compraron por primera vez en un mes, cuántos volvieron N meses después.
WITH compras AS (
    SELECT DISTINCT cliente_id, CAST(substr(fecha, 1, 4) AS INTEGER) * 12 + CAST(substr(fecha, 6, 2) AS INTEGER) AS mes
    FROM ventas
),
primeras AS (
    SELECT cliente_id, MIN(mes) AS cohorte FROM compras GROUP BY cliente_id
),
actividad AS (
    SELECT p.cohorte, c.mes - p.cohorte AS meses_despues, COUNT(*) AS activos
    FROM compras c
    JOIN primeras p USING (cliente_id)
    GROUP BY p.cohorte, meses_despues
)
SELECT printf('%04d-%02d', (cohorte - 1) / 12, (cohorte - 1) % 12 + 1) AS cohorte,
       meses_despues,
       activos,
       ROUND(100.0 * activos / FIRST_VALUE(activos) OVER (PARTITION BY cohorte ORDER BY meses_despues), 1)
           AS retencion_pct
FROM actividad
ORDER BY cohorte, meses_despues;
