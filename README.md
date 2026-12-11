# Aadukalam Sports Arena - Court Booking

**Live link:** _add the live app link here after deployment_

A booking app for a sports arena in Salem. Customers register, see which hours are free, get a price quote, book a court and cancel their own bookings. Staff can see every booking for a day and cancel any of them through the API.

Built with Flask, SQLite (`sqlite3`) and plain HTML, CSS and JavaScript.

## Run it on your computer

You need Python 3.10 or newer. Node.js 20 or newer is needed only for the JavaScript tests.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

On Mac or Linux, activate with `source .venv/bin/activate`.

Open http://127.0.0.1:5000. The first run creates `arena.db` with sample data. To start again from the sample data, stop the app, delete `arena.db` and run `python app.py`.

Test accounts are listed in `SEED_PASSWORDS` in `app.py`.

## Run the tests

```powershell
python -m pytest
node --test tests/quote.test.js
```

## Environment variables

| Name | Default | What it does |
|---|---|---|
| `APP_ENV` | `development` | Set to `production` on the live host. This sends the session cookie over HTTPS only. |
| `SECRET_KEY` | `dev-only-secret` | Signs the session cookie. In production the app will not start without a real value. |
| `DATABASE_PATH` | `arena.db` | Path of the SQLite database file. |

`.env.example` shows example values. The app does not read `.env` files; set the variables in your terminal or on the host. In PowerShell: `$env:APP_ENV="production"`.

## API endpoints

| Method and path | Who | What it does |
|---|---|---|
| `GET /api/health` | Public | App status and environment |
| `GET /api/courts` | Public | Active courts; optional `?sport=` filter |
| `GET /api/courts/<id>` | Public | One active court |
| `GET /api/courts/<id>/slots?date=YYYY-MM-DD` | Public | The 16 hourly slots and whether each is free |
| `GET /api/quote?court_id=&date=&start_hour=&hours=` | Public | Price quote with GST |
| `POST /api/auth/register` | Public | Create a customer account and log in |
| `POST /api/auth/login` | Public | Log in |
| `POST /api/auth/logout` | Public | Log out |
| `GET /api/auth/me` | Logged in | The current user |
| `POST /api/bookings` | Logged in | Book a court; the server sets the amount |
| `GET /api/bookings/mine` | Logged in | The current user's bookings |
| `POST /api/bookings/<id>/cancel` | Owner or staff | Cancel a booking |
| `GET /api/admin/bookings?date=YYYY-MM-DD` | Staff | All bookings on a date, with customer names |

Errors are JSON: `{"error": "..."}`, plus `details` for each wrong field when validation fails.

## Deploy on Render

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Environment variables: `APP_ENV=production` and a long random `SECRET_KEY`

The free plan's disk is not permanent, so the database returns to the sample data after a restart or redeploy.
