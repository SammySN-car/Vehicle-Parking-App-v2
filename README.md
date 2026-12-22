# Vehicle Parking App — v2

[![CI](https://github.com/SammySN-car/Vehicle-Parking-App-v2/actions/workflows/ci.yml/badge.svg)](https://github.com/SammySN-car/Vehicle-Parking-App-v2/actions/workflows/ci.yml)

Full-stack rewrite of the parking booking system: **Flask REST API** + **Vue 3 (Vite)** SPA, with JWT auth, SQLAlchemy models, Celery/Redis background CSV exports, and Flask-Mail reminder emails.

## Features

- **JWT auth** — register/login; tokens in `Authorization: Bearer` headers
- **Admin** — lot/spot CRUD, user management, search, summary analytics
- **User** — book/release spots, profile edit, personal summary
- **Async CSV export** — Celery task compiles history; download via API
- **Mail** — Celery beat sends a daily reminder to customers who have not booked that day (19:05) and a monthly report on the 1st (09:00, Asia/Kolkata)
- **CORS** — locked to `http://localhost:5173` (Vite dev server)

## Tech stack

| Layer | Tech |
|-------|------|
| API | Flask 3, Flask-RESTful, Flask-JWT-Extended, Flask-SQLAlchemy |
| Jobs | Celery + Redis |
| Mail | Flask-Mail (Gmail SMTP) |
| Frontend | Vue 3, Vue Router, Axios, Chart.js, Vite |
| DB | SQLite |

## Project layout

```
Vehicle-Parking-App-v2/
  Backend/
    app.py              # app factory, config, route registration
    routes/             # auth, lots, spots, search, summary, csv
    models/database.py  # SQLAlchemy models
    tasks/              # Celery tasks
    utils/              # db, jwt, redis helpers
    data/parking.db     # SQLite (gitignored)
  Frontend/
    src/                # Vue components, router, main.js
  .env                  # secrets (gitignored)
  requirements.txt
```

## Setup

### 1. Backend

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Environment

Create `.env` in the project root (copy from `.env.example` values below):

```
JWT_SECRET_KEY=your-long-random-string
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=465
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-gmail-app-password
MAIL_USE_TLS=False
MAIL_USE_SSL=True
```

Optional settings (defaults shown):

| Variable | Default | Purpose |
|----------|---------|---------|
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated allowed frontend origins |
| `JWT_EXPIRES_HOURS` | `24` | Access-token lifetime |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | `ADMIN@gmail.com` / `admin` | Admin account seeded on first run only |
| `LOGIN_MAX_FAILURES` / `LOGIN_WINDOW_SECONDS` | `5` / `300` | Failed sign-ins allowed per IP + email before `429` |
| `REDIS_CACHE_URL` | `redis://localhost:6379/2` | Summary cache |
| `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND` | `redis://localhost:6379/0` / `/1` | Celery |
| `PARKING_DB_PATH` | `Backend/data/parking.db` | SQLite file |

> Use a [Gmail App Password](https://myaccount.google.com/apppasswords), not your login password. `.env` is gitignored.

### 3. Redis (for Celery)

```bash
redis-server
```

### 4. Frontend

```bash
cd Frontend
npm install
npm run dev
```

## Run

Terminal 1 — API:

```bash
python -m Backend.app
# → http://127.0.0.1:5000
```

Terminal 2 — Celery worker (optional, for CSV export):

```bash
celery -A Backend.celery_work worker --loglevel=info
```

Terminal 3 — frontend:

```bash
cd Frontend
npm run dev
# → http://localhost:5173
```

Default admin (seeded on first run): `ADMIN@gmail.com` / `admin` — override with `ADMIN_EMAIL` / `ADMIN_PASSWORD` before the first run.

The frontend talks to `http://localhost:5000` by default; set `VITE_API_URL` in `Frontend/.env.local` to point it elsewhere. Redis is optional for the API: without it the summaries are simply not cached.

## Tests

```bash
pip install -r requirements-dev.txt
ruff check Backend
python -m pytest Backend/tests
```

The tests use a throwaway SQLite file (`PARKING_DB_PATH`), never `Backend/data/parking.db`, and need neither Redis nor a mail server (the cache is switched off and mail sending is stubbed). GitHub Actions runs the same lint and tests on Python 3.13 plus `npm run build` for the frontend on every push and pull request.

## Interface

The UI is drawn as a lot seen from above: each lot is a strip of painted bays, and a taken bay holds a car. Tarmac grey carries navigation, road-marking yellow the lines, parking-sign blue the actions, and green and red mean only free and taken. Type is Barlow Condensed (signage) for headings, Public Sans for text, and JetBrains Mono for plates, times and money; vehicle numbers are shown as licence plates.

## API overview

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/register`, `/` (login) | Auth |
| GET/POST | `/admin/home`, `/admin/add_lot`, … | Admin lots/spots |
| GET/POST | `/user/home`, `/user/book/<id>`, … | User bookings |
| GET | `/user/export_csv` | Kick off Celery CSV job |
| GET | `/admin/users?q=&page=&per_page=` | Users; optional name/email search and paging (full list when `per_page` is omitted) |
| GET | `/admin/reservations?status=active\|released&lot_id=&user_id=&vehicle=&page=&per_page=` | All reservations, newest first (50 per page by default, max 100) |
| GET | `/health` | `200` with database/cache status, `503` if the database is unreachable |

Booking behaviour: the server picks the spot and claims it atomically, so two simultaneous bookings never get the same bay; a vehicle that is already parked cannot be booked again until it is released. Removing spots (deleting a bay or shrinking a lot) keeps past reservations, so user history and revenue stay intact; deleting a whole lot still removes its reservations. Emails are matched case-insensitively at sign-up and sign-in.

Request bodies are validated: missing or non-JSON bodies, non-numeric prices/pincodes/spot counts and malformed emails get a `400` with a `message`. Repeated failed sign-ins return `429` with a `Retry-After` header.

Interactive docs: none by default (Flask-RESTful routes registered manually).

## License

For coursework / personal use.
