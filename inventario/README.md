# 19 · Inventory (Django + React)

Stock is not stored as an editable number: it is the sum of all movements, so there is a record of who changed what and when. An outgoing movement that would make stock negative is rejected inside a transaction.

```bash
cd inventario/web
npm ci
npm run build        # outputs inventario/dist
cd ../..
python manage.py runserver   # open http://127.0.0.1:8000/inventario/
```

With `DJANGO_DEBUG=1`, Django serves the built interface. For development with hot reload, run `npm run dev` in one terminal and `runserver` in another.

End-to-end test (creates a temporary database and a user with a random password), from `inventario/web`:

```bash
npx playwright install chromium
npm run e2e
```
