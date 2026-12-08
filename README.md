# Django y SQL

[![Pruebas](https://github.com/sannicolasgimenezar-commits/django-sql/actions/workflows/pruebas.yml/badge.svg)](https://github.com/sannicolasgimenezar-commits/django-sql/actions/workflows/pruebas.yml)

Cinco proyectos de backend con Django 6, sin librerías de API: validación, permisos y reglas de negocio a la vista.

| Proyecto | Qué resuelve | Qué muestra |
|---|---|---|
| [17 Biblioteca](biblioteca/) | Préstamos, devoluciones y multas | Restricciones en la base, API paginada sin consultas N+1, admin |
| [18 Inscripciones](inscripciones/) | Cupos y lista de espera | Transacciones y bloqueo de filas, prueba de concurrencia en PostgreSQL |
| [19 Inventario](inventario/) | Stock por movimientos, con interfaz React | Full stack, CSRF y sesiones, prueba en navegador real |
| [20 Enlaces](enlaces/) | Acortador con estadísticas | Validación de destinos, contadores con `F()`, sin guardar datos de visitantes |
| [21 Consultas SQL](consultas_sql/) | Análisis de ventas | CTE recursivas, funciones de ventana, cohortes y análisis ABC |
| [22 Monitor](monitoreo/) | Disponibilidad y página de estado | Defensa contra SSRF, incidentes con restricción en la base, consultas constantes |
| [23 API Conduit](conduit/) | Blog con cuentas, favoritos y feed | JWT HS256 hecho a mano, permisos por recurso, consultas constantes |

## Ponerlo en marcha

Requiere Python 3.12 o superior.

```bash
python -m venv .venv && source .venv/bin/activate   # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
export DJANGO_DEBUG=1                                # en PowerShell: $env:DJANGO_DEBUG="1"
python manage.py migrate
python manage.py datos_demo
python manage.py createsuperuser
python manage.py runserver
```

Administración en `http://127.0.0.1:8000/admin/`.

Las API leen sin sesión (salvo datos personales y estadísticas) y escriben solo con un usuario del personal, con protección CSRF.

## Pruebas

```bash
pytest          # con SQLite
ruff check .
```

La prueba de concurrencia se omite en SQLite, que no bloquea filas. Para correrla, definir `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` y `POSTGRES_HOST`. La integración continua la ejecuta sobre PostgreSQL 16.

## Alcance

Es un proyecto de demostración: no está desplegado. Para producción faltaría servir archivos estáticos, HTTPS, límite de intentos de acceso y copias de seguridad.
