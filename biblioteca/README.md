# 17 · Biblioteca

| Método y ruta | Acceso | Respuesta |
|---|---|---|
| `GET /api/biblioteca/libros/?q=&pagina=` | público | libros con ejemplares disponibles |
| `POST /api/biblioteca/libros/` | personal | `{titulo, autor, isbn}` |
| `POST /api/biblioteca/libros/<id>/prestar/` | personal | `{socio}` |
| `POST /api/biblioteca/prestamos/<id>/devolver/` | personal | préstamo con su multa |
| `GET /api/biblioteca/prestamos/vencidos/` | personal | lista de atrasos |

**Reglas:** 14 días de préstamo, hasta 3 abiertos por socio, sin préstamos nuevos con atrasos.

**Decisión:** que un ejemplar no se preste dos veces lo garantiza un índice único parcial en la base, no solo el código.

**Límite conocido:** el socio es un nombre. El tope de 3 préstamos puede superarse con pedidos simultáneos; resolverlo requiere un modelo `Socio` cuya fila se pueda bloquear.
