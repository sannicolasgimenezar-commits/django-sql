# 22 Monitor de disponibilidad

Comprueba cada tanto si unos sitios responden, abre un incidente cuando fallan y publica una página de estado pública con la disponibilidad de las últimas 24 horas y 30 días.

## Qué resuelve

- **Incidentes sin falsas alarmas**: se abre uno recién con 2 fallos seguidos y se cierra con el primer éxito. La base garantiza un solo incidente abierto por sitio (`UniqueConstraint` condicional).
- **Protección contra SSRF**: un monitor pide direcciones que escribe alguien, así que se rechazan redes privadas, loopback, metadatos de la nube (169.254.169.254) e IPv6 mapeada a IPv4. Además no sigue redirecciones, que podrían llevar a una de esas direcciones.
- **Página de estado**: HTML sin JavaScript, con el texto escapado, que no muestra las URLs. También hay una API JSON pública.
- **Consultas constantes**: el estado de todos los sitios sale en una sola consulta, sin importar cuántos haya.

## Uso

```bash
python manage.py migrate
python manage.py monitorear            # rondas continuas; --una-vez para una sola
```

Los sitios se cargan desde el admin o con `POST /api/monitoreo/sitios/` (solo personal). La página pública está en `/estado/` y la API en `/api/monitoreo/estado/`.

Para monitorear servicios dentro de tu propia red: `MONITOREO_PERMITIR_PRIVADAS=1`.

## Límite conocido

El nombre se resuelve una vez para validar y otra vez al conectar, así que un atacante con control del DNS podría cambiar la respuesta entre ambas (DNS rebinding). Para exponerlo a usuarios no confiables habría que conectar directamente a la IP ya validada.
