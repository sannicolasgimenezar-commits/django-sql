# 18 · Inscripciones con lista de espera

| Método y ruta | Acceso |
|---|---|
| `GET /api/cursos/` | público |
| `POST /api/cursos/<id>/inscribir/` `{email}` | personal |
| `POST /api/cursos/<id>/baja/` `{email}` | personal |

**El problema:** dos pedidos simultáneos por el último lugar pueden leer "hay cupo" a la vez.

**La solución:** cada operación abre una transacción y bloquea la fila del curso (`select_for_update`). La prueba lanza 12 inscripciones en 8 hilos sobre un cupo de 3; al quitar el bloqueo, falla.

La baja de una inscripción confirmada promueve a la primera persona en espera.
