-- Ventas de una distribuidora. Los importes se guardan en centavos enteros.
PRAGMA foreign_keys = ON;

CREATE TABLE clientes (
    id        INTEGER PRIMARY KEY,
    nombre    TEXT NOT NULL,
    zona      TEXT NOT NULL,
    alta      TEXT NOT NULL  -- AAAA-MM-DD
);

CREATE TABLE productos (
    id        INTEGER PRIMARY KEY,
    nombre    TEXT NOT NULL UNIQUE,
    rubro     TEXT NOT NULL
);

CREATE TABLE pedidos (
    id         INTEGER PRIMARY KEY,
    cliente_id INTEGER NOT NULL REFERENCES clientes (id),
    fecha      TEXT NOT NULL,
    estado     TEXT NOT NULL CHECK (estado IN ('entregado', 'anulado'))
);

CREATE TABLE renglones (
    pedido_id      INTEGER NOT NULL REFERENCES pedidos (id) ON DELETE CASCADE,
    producto_id    INTEGER NOT NULL REFERENCES productos (id),
    cantidad       INTEGER NOT NULL CHECK (cantidad > 0),
    precio_centavos INTEGER NOT NULL CHECK (precio_centavos > 0),  -- precio al momento de vender
    PRIMARY KEY (pedido_id, producto_id)
);

CREATE INDEX pedidos_por_cliente ON pedidos (cliente_id, fecha);
CREATE INDEX renglones_por_producto ON renglones (producto_id);

-- Una sola definición de "venta": pedido entregado con su total.
CREATE VIEW ventas AS
SELECT p.id AS pedido_id, p.cliente_id, p.fecha, SUM(r.cantidad * r.precio_centavos) AS total_centavos
FROM pedidos p
JOIN renglones r ON r.pedido_id = p.id
WHERE p.estado = 'entregado'
GROUP BY p.id, p.cliente_id, p.fecha;
