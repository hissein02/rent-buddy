<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="apps/web/static/brand/logo-light.png">
    <img alt="Rent Buddy" src="apps/web/static/brand/logo-dark.png" width="300">
  </picture>
</p>

<p align="center">
  <img alt="Django 5.2" src="https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white">
  <img alt="SvelteKit 2" src="https://img.shields.io/badge/SvelteKit-2-FF3E00?logo=svelte&logoColor=white">
  <img alt="PostgreSQL 16" src="https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white">
  <img alt="Docker Compose" src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white">
</p>

Rent Buddy is a web application for tracking rental properties and rent payments. It is
intended for people who manage a small portfolio, their own or their family's, and need
to know what has been paid, what is overdue and what is due next.

![Payment schedule](docs/screenshots/schedule.png)

## Contents

- [Features](#features)
- [Screenshots](#screenshots)
- [Development](#development)
- [Production](#production)
- [Architecture](#architecture)
- [License](#license)

## Features

**Rent**

- Payment schedule with one row per unit and one item per lease, filtered by owner and property
- Exact start and end dates of each rent period
- Full and partial payments, with an optional note and undo
- Payment history, where entries can be corrected or deleted
- Monthly, quarterly, half-yearly or yearly rent, in USD, EUR or FCFA
- Amounts in whole units, rounded down
- Several leases per unit, one after another, to plan ahead or add past leases; dates cannot overlap, and the calendars grey out dates that are taken
- Leases not yet started are shown as Future
- Leases close automatically after their end date, and can be marked as expired from the lease panel once it is reached

**Overview**

- Amount collected this month, overdue rent and occupancy
- Rent by month for any year
- Leases ending within 60 days
- Filters by owner, property and unit, each with multiple selection

**Records**

- Owners, properties, units, tenants and leases
- Units can be set inactive once retired: they keep their history but take no new lease, and cannot be deactivated while a lease is current or upcoming
- Dated notes on properties and leases
- Files attached to leases, payments, tenants, properties and units, such as contracts and receipts, with a paperclip in the lists where there are some
  - Up to 10 MB each: PDF, images, Word, Excel, CSV and text; the content must match the extension
  - PDFs and images open in a preview; other files download
  - iPhone photos (HEIC) are converted to JPEG
  - Stored apart from the public media folder and only served to signed-in users

**Access**

- Admin and standard accounts
- Standard accounts are limited to the properties of the owners linked to them
- Notes are private unless shared

**Interface**

- Desktop and mobile layouts
- Light, dark and system themes
- English and French
- US or French number format
- Default currency for new leases
- Preferences are saved to the account

## Screenshots

| Overview | Overview, dark theme |
|---|---|
| ![Overview](docs/screenshots/overview.png) | ![Overview in the dark theme](docs/screenshots/overview-dark.png) |

![Payment history](docs/screenshots/payments.png)

| Schedule | Recording a payment | Overview |
|---|---|---|
| ![Schedule on a phone](docs/screenshots/phone-schedule.png) | ![Recording a payment on a phone](docs/screenshots/phone-payment.png) | ![Overview on a phone](docs/screenshots/phone-overview.png) |

The screenshots contain demonstration data.

## Development

### Requirements

- Docker with Compose (for example Docker Desktop)
- Git

### Setup

1. Clone the repository.

   ```bash
   git clone https://github.com/hissein02/rent-buddy.git
   cd rent-buddy
   ```

2. Create the environment file.

   ```bash
   cp .env.example .env
   ```

   The default values work for local development. To set your own secret key, generate
   one and assign it to `SECRET_KEY`:

   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(50))"
   ```

3. Build and start the services. The database is migrated automatically.

   ```bash
   docker compose up --build
   ```

   Add `-d` to run in the background.

4. Open the application at http://localhost:5173. On the first launch it asks you to
   create the administrator account. The page is not available afterwards.

   | Service | Address |
   |---|---|
   | Application | http://localhost:5173 |
   | API documentation | http://localhost:8000/api/docs/ |
   | Django admin and audit log | http://localhost:8000/admin/ |

5. Optional: load demonstration data (owners, properties, units, tenants, leases and
   rent). It creates no accounts.

   ```bash
   docker compose exec api python manage.py seed_data
   ```

### Stopping

```bash
docker compose down       # keeps the data
docker compose down -v    # deletes the database and uploaded files
```

### Applying changes

Python and Svelte code reloads automatically. Other changes need a command:

| Change | Command |
|---|---|
| Models | `docker compose exec api python manage.py makemigrations`, then `... migrate` |
| Python requirements | `docker compose up --build` |
| npm packages | `docker compose up --build -V web` |

### Checks

```bash
docker compose exec api pytest
docker compose exec api ruff check .
docker compose exec api ruff format --check .
docker compose exec web npm run check
docker compose exec web npm run lint
```

With [pre-commit](https://pre-commit.com/) installed, `pre-commit install` runs the
formatters on each commit.

## Production

Production is defined in `compose.prod.yml`: PostgreSQL, the API served by Gunicorn, the
web application, and [Caddy](https://caddyserver.com/) as the web server. Caddy obtains
and renews the HTTPS certificate.

### Requirements

- A Linux server with Docker and Compose
- A domain name with a DNS A record pointing to the server
- Ports 80 and 443 open

### Deployment

1. Clone the repository on the server.

   ```bash
   git clone https://github.com/hissein02/rent-buddy.git
   cd rent-buddy
   ```

2. Create the environment file and fill it in.

   ```bash
   cp .env.prod.example .env.prod
   nano .env.prod
   ```

   | Variable | Value |
   |---|---|
   | `DOMAIN` | The domain name, without `https://` |
   | `SECRET_KEY` | Output of `python3 -c "import secrets; print(secrets.token_urlsafe(50))"` |
   | `POSTGRES_PASSWORD` | Output of `python3 -c "import secrets; print(secrets.token_urlsafe(24))"` |
   | `SETUP_TOKEN` | Output of `python3 -c "import secrets; print(secrets.token_urlsafe(12))"` |

   Do not commit `.env.prod`. Set the database password before the first start, because
   the database keeps the password it was created with.

3. Build and start the services.

   ```bash
   docker compose --env-file .env.prod -f compose.prod.yml up -d --build
   ```

4. Open `https://<your-domain>` and create the administrator account. The page asks for
   the value of `SETUP_TOKEN`, so that nobody else can claim the new installation. It is
   not available once an account exists.

   Do not run `seed_data` in production, so that demonstration records do not mix with
   real ones.

To try the production setup on your own computer, set `DOMAIN=localhost`. The browser
will warn about the certificate, which Caddy signs itself in this case.

### Maintenance

The commands below use this alias:

```bash
alias rb="docker compose --env-file .env.prod -f compose.prod.yml"
```

| Task | Command |
|---|---|
| Status | `rb ps` |
| Logs | `rb logs -f` |
| Update | `git pull && rb up -d --build` |
| Reset a password | `rb exec api python manage.py changepassword USERNAME` |
| Add an admin from the server | `rb exec api python manage.py createsuperuser` |
| Record rent and close ended leases now | `rb exec api python manage.py sync_rent` |
| Stop | `rb down` (adding `-v` deletes all data) |

### Backup and restore

Back up regularly and keep copies away from the server.

```bash
# Database
rb exec -T db pg_dump -U rentbuddy -Fc rentbuddy > backup-$(date +%F).dump

# Uploaded files: the logo, and the files attached to records
rb cp api:/app/media ./media-$(date +%F)
rb cp api:/app/private ./private-$(date +%F)
```

Restoring the database replaces its current content:

```bash
rb exec -T db pg_restore -U rentbuddy -d rentbuddy --clean --if-exists < backup-YYYY-MM-DD.dump
```

## Architecture

| Layer | Technology |
|---|---|
| API | Django 5.2, Django REST Framework, JWT authentication |
| Database | PostgreSQL 16 |
| Web | SvelteKit 2, Svelte 5, Tailwind CSS |
| Components | Bits UI, TanStack Table, Chart.js, Lucide |
| Deployment | Docker Compose, Gunicorn, Caddy |

```
apps/api/
  core/            accounts, roles, access control
  portfolio/       owners, properties, units
  tenants/         tenants, leases
  billing/         rent due, payments, allocations
  reports/         schedule, overview, payment actions
  notes/           dated notes
  attachments/     files kept with records, with their preview and download
  audit/           record of changes and deletions
  settings_app/    application name and logo
apps/web/
  src/lib/ui/          shared interface components
  src/lib/components/  parts of screens
  src/routes/          one folder per screen
  brand-source/        original artwork
deploy/            web server configuration
```

### Permissions

| Action | Admin | Standard |
|---|---|---|
| Properties, units, tenants, leases | All | Those of linked owners |
| Record, correct and delete payments | Yes | For those properties |
| Add owners | Yes | Yes, linked to the account |
| Delete owners | Yes | No |
| Notes | All | Shared notes and their own |
| Files on leases, payments, tenants, properties and units | All | Those of linked owners; delete only their own |
| User accounts, application name and logo | Yes | No |

The API refuses standard accounts by default. An endpoint is opened to them only when its
data is filtered to their records.

### Rent records

A unit can hold several leases as long as their dates do not overlap. A lease owes the monthly rent multiplied by the payment frequency at the start of each
period. The record for a period is created once, after it falls due, by the hourly
`sync_rent` command (the `scheduler` service in the production setup) or when the
schedule or overview is opened. The same command closes leases whose end date has passed.
Unpaid rent on a closed lease stays recorded and keeps showing as overdue. Payments are
applied to a period, which sets it to paid or partly paid. No invoice documents are produced.

### Files

Files are kept in `apps/api/private`, which is the `private_files` volume in the Compose
files. It is not the `media` folder, which the web server hands out to anyone. Deleting a
file, or the payment or lease it belongs to, also deletes it from disk. Undoing a payment
deletes its files.

### Notes

- The time zone is `Africa/Ndjamena`, set by `TIME_ZONE` in `apps/api/config/settings/base.py`.
- The application sends no email. An admin resets forgotten passwords.
- Deleted payments and leases are recorded in the audit log.

## License

Released under the [MIT License](LICENSE).
