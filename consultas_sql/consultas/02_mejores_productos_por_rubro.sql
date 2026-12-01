-- Los 3 productos que más facturan en cada rubro (los empates comparten puesto).
WITH facturado AS (
    SELECT pr.rubro, pr.nombre AS producto, SUM(r.cantidad * r.precio_centavos) AS total
    FROM renglones r
    JOIN pedidos p ON p.id = r.pedido_id AND p.estado = 'entregado'
    JOIN productos pr ON pr.id = r.producto_id
    GROUP BY pr.id
),
puestos AS (
    SELECT rubro, producto, total, RANK() OVER (PARTITION BY rubro ORDER BY total DESC) AS puesto
    FROM facturado
)
SELECT rubro, puesto, producto, total
FROM puestos
WHERE puesto <= 3
ORDER BY rubro, puesto, producto;
