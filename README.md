# Trekking Management App (MAD1)

A Flask + SQLite web application for managing trekking trips. It has three roles:

- **Trekker** – registers, browses open treks, books a trek (pending approval), cancels bookings.
- **Staff** – applies via `/auth/staff_application`; once an admin approves the application the user becomes staff, can view the treks they are assigned to, approve/cancel bookings for those treks and update the trek status / total slots.
- **Admin** – manages treks (create/edit/delete), users (blacklist/unblacklist), staff applications (approve/reject), trek staff assignments and bookings (approve/complete/cancel).

The app is server-rendered with Jinja2 templates and Bootstrap 5 loaded from a CDN (with SRI hashes). There is no JavaScript application code, no API and no file uploads.

## Features

- Session authentication with Flask-Login and bcrypt password hashes (Flask-Bcrypt).
- Role-based access control (`@login_required` + `roles_required`).
- CSRF protection on every POST form (Flask-WTF `CSRFProtect`).
- Admin seeding from environment variables only (strong password required; nothing committed).
- SQLite database stored at `instance/database.db` (gitignored).
- Health endpoint `GET /healthz` (checks the database with `SELECT 1`).
- Friendly 400 / 403 / 404 / 500 error pages.
- Production server via [waitress](https://docs.pylonsproject.org/projects/waitress/) (`wsgi.py`).

## Prerequisites

- Python 3.11 (pinned in `.python-version`).
- [uv](https://docs.astral.sh/uv/) (recommended; `pip install uv` if you do not have it). Pip works too using `requirements.txt`.

## Setup

```powershell
# 1. Install the exact dependency set from uv.lock
uv sync --frozen

# 2. Create your local .env from the template
Copy-Item .env.example .env
```

Now edit `.env` and replace every `"replace-me"` placeholder:

```powershell
# Generate a strong secret key (session signing key)
uv run python -c "import secrets; print(secrets.token_hex(32))"

# Generate a strong admin password (or use your own password manager)
uv run python -c "import secrets; print(secrets.token_urlsafe(24))"
```

Paste the values into `.env`. `.env` is gitignored and must never be committed.

### Environment variables

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `SECRET_KEY` | yes | – | Signs the session cookie and CSRF tokens. Must be a long random string; the app refuses to start without it. |
| `SQLALCHEMY_DATABASE_URI` | no | `sqlite:///database.db` | SQLAlchemy connection string. The default creates `instance/database.db`. |
| `ADMIN_USERNAME` | yes (first boot) | – | Username of the first admin created by `init-db`. |
| `ADMIN_PASSWORD` | yes (first boot) | – | Password for the first admin. Must be at least 12 characters and not a placeholder/default. |
| `ADMIN_NAME` | yes (first boot) | – | Display name for the first admin. |
| `FLASK_DEBUG` | no | `0` | Set to `1` only for local debugging. Leave `0` in production (disables the Werkzeug debugger). |
| `SESSION_COOKIE_SECURE` | no | `0` | Set to `1` in production (HTTPS) so the session cookie is only sent over TLS. Also controls the remember-me cookie. |
| `SESSION_LIFETIME_HOURS` | no | `8` | Lifetime of a permanent session. |
| `TRUST_PROXY` | no | `0` | Set to `1` when running behind a reverse proxy so `X-Forwarded-*` headers are honoured (ProxyFix). |
| `LOG_LEVEL` | no | `INFO` | Python logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |
| `FLASK_HOST` / `FLASK_PORT` | no | `127.0.0.1` / `5000` | Bind address/port for the local dev server (`main.py`). |
| `APP_HOST` / `APP_PORT` | no | `127.0.0.1` / `8000` | Bind address/port for the waitress production server (`wsgi.py`). |

## Create the database and first admin

Run this once after configuring `.env` (and again after pulling schema changes):

```powershell
uv run flask --app main init-db
```

It creates all tables and seeds the first admin from `ADMIN_USERNAME` / `ADMIN_PASSWORD` / `ADMIN_NAME`. If the values are missing or too weak it **skips** seeding and prints a clear message; it never falls back to a default password. Running it again is safe: an existing admin is left untouched.

## Run locally (development)

```powershell
uv run python main.py
```

This creates the tables/admin if needed and serves on `http://127.0.0.1:5000` with debug **off** (unless you set `FLASK_DEBUG=1`). Do not expose this server to a network.

## Run in production (Windows-friendly: waitress)

```powershell
# one-off: create tables and seed the admin
uv run flask --app main init-db

# start the WSGI server (127.0.0.1:8000 by default)
uv run python wsgi.py

# or choose host/port through env vars
$env:APP_HOST = "0.0.0.0"; $env:APP_PORT = "8000"; uv run python wsgi.py

# alternative waitress CLI
uv run waitress-serve --listen=0.0.0.0:8000 wsgi:app
```

For a Linux server, any WSGI server works, e.g. `gunicorn -w 2 -k gthread -b 0.0.0.0:8000 wsgi:app`.

Production checklist:

- Serve over HTTPS (put a TLS-terminating reverse proxy in front of waitress).
- Set `SESSION_COOKIE_SECURE=1` and `TRUST_PROXY=1` behind a proxy.
- Keep `FLASK_DEBUG=0`.
- Use a long random `SECRET_KEY`; rotate the admin password after first login.
- The old secret key / admin password from this project's git history are considered public – never reuse them.

## Roles walkthrough

1. Open `http://127.0.0.1:5000/` – you are redirected to the login page.
2. Register a new account (role `trekker`), then log in as the admin (from `.env`) and create a trek.
3. Log in as the trekker, click **Book** on a trek – the booking is `pending`.
4. Log in as the trekker and submit **Become Staff** (`/auth/staff_application`).
5. Log in as admin → **Staff** → **Review** → **Approve** – the user's role becomes `staff`.
6. As admin open the trek → **Staff** → **Assign** the approved staff member.
7. As staff open the trek in the staff dashboard → approve/cancel bookings and update status/slots.
8. As admin → **Bookings** → approve/complete/cancel bookings.

## Project layout

```
config.py            Environment-driven configuration (.env, cookie flags, debug)
main.py              App factory host + local dev server + `flask --app main init-db`
wsgi.py              Production WSGI entry point (waitress)
app/__init__.py      create_app(): extensions, blueprints, CSRF, error handlers, /healthz
app/seed.py          Table creation + env-validated admin seeding
app/booking_ops.py   Atomic booking approval (prevents overbooking)
app/decorators.py    roles_required decorator
app/models/          SQLAlchemy models: User, Address, Trek, Trek_Staff, Booking, Staff_Profile
app/admin/routes.py  Admin blueprint (/admin)
app/auth/routes.py   Authentication & profile blueprint (/auth)
app/staff/routes.py  Staff blueprint (/staff)
app/trekker/routes.py Trekker blueprint (/trekker)
app/templates/       Jinja2 templates
tests/               Small unittest suite
```

## Tests

```powershell
uv run python -m unittest discover -s tests -v
```

The suite currently contains a few targeted regression tests (anonymous access to the staff application, CSRF enforcement, health endpoint). It is not a full test suite.

## Screenshots

> _Screenshots placeholder – add images of the login page, admin dashboard, trek list and booking flow here._

| Page | Screenshot |
|---|---|
| Login | _add screenshot_ |
| Admin dashboard | _add screenshot_ |
| Trekker dashboard | _add screenshot_ |
| Staff trek details | _add screenshot_ |

## Known limitations / deferred work

- No database migrations (Flask-Migrate). Schema changes currently require deleting `instance/database.db` or writing manual SQL. Adding Flask-Migrate is the recommended next step.
- No rate limiting / account lockout on login.
- No password reset flow.
- No full automated test suite or CI workflow.
- Old commits still contain the previously committed `.env` secret. The key and password were rotated (new values only in the gitignored `.env`); git history was intentionally not rewritten.

## License

Educational project (MAD1). No license file is included.
