# 19 · Inventario (Django + React)

El stock no se guarda como un número editable: es la suma de los movimientos, así queda quién cambió qué y cuándo. Una salida que dejaría stock negativo se rechaza dentro de una transacción.

```bash
cd inventario/web
npm ci
npm run build        # genera inventario/dist
cd ../..
python manage.py runserver   # abrir http://127.0.0.1:8000/inventario/
```

Con `DJANGO_DEBUG=1`, Django sirve la interfaz compilada. Para desarrollar con recarga automática: `npm run dev` en una terminal y `runserver` en otra.

Prueba de punta a punta (crea una base temporal y un usuario con clave aleatoria):

```bash
npx playwright install chromium
npm run e2e
```
