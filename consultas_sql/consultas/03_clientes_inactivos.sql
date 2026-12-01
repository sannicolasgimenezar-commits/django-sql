-- Clientes que compraron alguna vez y llevan más de 60 días sin hacerlo.
-- La fecha de corte es el parámetro :corte, así el resultado es reproducible.
SELECT c.nombre,
       c.zona,
       MAX(v.fecha) AS ultima_compra,
       CAST(julianday(:corte) - julianday(MAX(v.fecha)) AS INTEGER) AS dias_sin_comprar,
       SUM(v.total_centavos) AS total_historico
FROM clientes c
JOIN ventas v ON v.cliente_id = c.id
WHERE v.fecha <= :corte
GROUP BY c.id
HAVING dias_sin_comprar > 60
ORDER BY total_historico DESC, c.nombre;
