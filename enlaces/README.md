# 20 · URL shortener

| Method and path | Access |
|---|---|
| `POST /api/enlaces/` `{destino, codigo?, dias?}` | staff |
| `GET /api/enlaces/<codigo>/estadisticas/` | staff |
| `GET /e/<codigo>` | public, redirects |

- Accepts only `http` and `https`, with no credentials in the URL and no links back to the site itself.
- Expired links return 410.
- Counts visits per day with an atomic database increment. IP addresses are not stored.
