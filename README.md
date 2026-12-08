# Rent Buddy

Keep an eye on your properties and who has paid their rent. Django REST Framework + SvelteKit.

## What it does

- Owners, properties, units, tenants and leases
- A payment schedule: record, correct and undo rent payments
- An overview of what has been collected, what is late, and each year month by month
- Dated notes on properties and leases
- Two roles: **admin** sees everything; **standard** only the records of the property owners linked to the account

## Run it

```bash
cp .env.example .env
docker compose up --build
docker compose exec api python manage.py createsuperuser   # first time
docker compose exec api python manage.py seed_data         # optional demo data
```

- App: http://localhost:5173
- API docs: http://localhost:8000/api/docs/
- Django admin (includes the audit log): http://localhost:8000/admin/

Demo accounts after `seed_data`: `admin` / `Admin1234!` and `standard` / `Standard1234!`.

## Stack

| Layer | Technology |
|---|---|
| API | Django 5.2, Django REST Framework, JWT |
| Database | PostgreSQL 16 |
| Frontend | SvelteKit 2, Svelte 5, Tailwind CSS, Bits UI |

## Layout

```
apps/api/
  core/          users, roles, access control
  portfolio/     owners, properties, units
  tenants/       tenants, leases
  billing/       rent due (Invoice), payments, allocations
  reports/       schedule, overview, payment actions
  notes/         dated notes
  audit/         record of changes and deletions
  settings_app/  app name and logo
apps/web/src/
  lib/ui/        building blocks: dialogs, tables, dropdowns, date and number fields
  lib/components/  screens' larger parts
  routes/        one folder per screen
```

## How rent is recorded

A lease owes `monthly rent × payment frequency` at the start of each period. These
records are created when the schedule or overview is opened, and only once each.
No invoice document is produced. A lease closes by itself after its end date.

## Check your changes

```bash
docker compose exec api pytest
docker compose exec api ruff check .
docker compose exec api ruff format --check .
docker compose exec web npm run check
docker compose exec web npm run lint
```

Optional: `pre-commit install` runs the formatters on each commit.

## Before putting it online

The compose file is for development only. A production setup needs, at least:
HTTPS, `DJANGO_SETTINGS_MODULE=config.settings.production` with its own
`SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS`, both
images built with `--target prod` (the web one also with `--build-arg VITE_API_URL=…`),
something to serve static and uploaded files, and database backups. Do not load the demo data.
