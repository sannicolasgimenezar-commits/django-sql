# Django & SQL

[![Tests](https://github.com/sannicolasgimenezar-commits/django-sql/actions/workflows/pruebas.yml/badge.svg)](https://github.com/sannicolasgimenezar-commits/django-sql/actions/workflows/pruebas.yml)

Five backend projects built with Django 6 and no API libraries, so validation, permissions and business rules are all visible. Code, API messages and the user interface are in Spanish.

| Project | What it does | What it shows |
|---|---|---|
| [17 Library](biblioteca/) | Loans, returns and late fees | Database constraints, row locking, paginated API without N+1 queries, admin |
| [18 Enrollment](inscripciones/) | Course capacity and waiting list | Transactions and row locking, PostgreSQL concurrency test |
| [19 Inventory](inventario/) | Stock tracked as movements, with a React UI | Full stack, CSRF and sessions, real browser test |
| [20 Links](enlaces/) | URL shortener with statistics | Destination validation, counters with `F()`, no visitor data stored |
| [21 SQL queries](consultas_sql/) | Sales analysis | Recursive CTEs, window functions, cohorts and ABC analysis |

## Getting started

Requires Python 3.12 or later.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export DJANGO_DEBUG=1                                # PowerShell: $env:DJANGO_DEBUG="1"
python manage.py migrate
python manage.py datos_demo                          # sample data
python manage.py createsuperuser
python manage.py runserver
```

Admin site: `http://127.0.0.1:8000/admin/`.

Reading the APIs needs no session (except personal data and statistics). Writing requires a staff user and is CSRF protected.

## Tests

```bash
pytest          # SQLite
ruff check .
```

Concurrency tests are skipped on SQLite, which does not lock rows. To run them, set `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_HOST`. Continuous integration runs them on PostgreSQL 16.

## Scope

This is a demo project and is not deployed. Production use would still need static file serving, HTTPS, login rate limiting and backups.
