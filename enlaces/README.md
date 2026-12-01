# 20 · Acortador de enlaces

| Método y ruta | Acceso |
|---|---|
| `POST /api/enlaces/` `{destino, codigo?, dias?}` | personal |
| `GET /api/enlaces/<codigo>/estadisticas/` | personal |
| `GET /e/<codigo>` | público, redirige |

- Solo acepta `http` y `https`, sin credenciales en la dirección ni enlaces al propio sitio.
- Los enlaces vencidos responden 410.
- Cuenta visitas por día con una suma atómica en la base. No registra direcciones IP.
