# 23 API estilo Conduit

API REST de un blog con cuentas, artículos, etiquetas, comentarios, favoritos y seguimientos, siguiendo el contrato público de [RealWorld](https://realworld-docs.netlify.app/) (rutas y forma de las respuestas), con autenticación por JWT escrito a mano.

## Qué muestra

- **JWT HS256 sin bibliotecas** (`jwt.py`): firma con `hmac`, comparación en tiempo constante, algoritmo fijado a HS256 (rechaza `none` y cualquier otro), vencimiento obligatorio y `sub` validado. Probado contra tokens forjados.
- **Identidad solo por token**: no se usan cookies, por eso el endpoint está exento de CSRF a propósito (un navegador no manda `Authorization` por su cuenta).
- **Sin enumeración de cuentas**: el ingreso responde igual y tarda parecido exista o no el email.
- **Restricciones en la base**: email único sin importar mayúsculas, un favorito y un seguimiento por par, y `CheckConstraint` que impide seguirse a uno mismo.
- **Consultas constantes**: listar artículos con autor, etiquetas, conteo de favoritos y si el lector ya marcó favorito o sigue al autor cuesta 5 consultas o menos, sin importar cuántos haya.
- **Permisos por recurso**: solo el autor edita o borra su artículo; un comentario lo borra su autor o el dueño del artículo.

## Rutas (`/api/conduit/`)

| Método y ruta | Auth | Qué hace |
|---|---|---|
| `POST users`, `POST users/login` | no | Registro e ingreso; devuelven el token |
| `GET/PUT user` | sí | Usuario actual |
| `GET profiles/<nombre>` | opcional | Perfil |
| `POST/DELETE profiles/<nombre>/follow` | sí | Seguir y dejar de seguir |
| `GET articles` | opcional | Filtros `tag`, `author`, `favorited`; `limit` (máx. 100) y `offset` |
| `POST articles` | sí | Crear (`{"article": {"title", "description", "body", "tags"}}`) |
| `GET articles/feed` | sí | Artículos de quienes seguís |
| `GET/PUT/DELETE articles/<slug>` | opcional / autor | Leer, editar, borrar |
| `POST/DELETE articles/<slug>/favorite` | sí | Marcar y desmarcar |
| `GET/POST articles/<slug>/comments`, `DELETE .../comments/<id>` | opcional / sí | Comentarios |
| `GET tags` | no | Etiquetas en uso |

Se envía `Authorization: Token <jwt>`.

## Límites conocidos

- Los tokens no se pueden revocar antes de vencer (24 h). Para eso haría falta una lista de revocación o tokens de refresco.
- No hay límite de intentos de ingreso; en producción va detrás de un limitador.
- El token usa `SECRET_KEY`: rotarla invalida todas las sesiones.
