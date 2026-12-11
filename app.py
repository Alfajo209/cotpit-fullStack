# app.py - Aadukalam Sports Arena booking server (Flask + sqlite3)
import os
import re
import sqlite3
from contextlib import closing
from datetime import date
from functools import wraps

from flask import Flask, g, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

import pricing

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------- Settings ----------
DATABASE_PATH = os.environ.get("DATABASE_PATH", "arena.db")
APP_ENV = os.environ.get("APP_ENV", "development")
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-secret")

MAX_ID = 2**63 - 1  # the largest integer SQLite can store
DATE_MESSAGE = "Date must be a real date in YYYY-MM-DD format"

SEED_PASSWORDS = {
    "nandhini@aadukalam.in": "Staff@2026",  # staff
    "arun@example.com": "Arun@2026",
    "divya@example.com": "Divya@2026",
    "farhan@example.com": "Farhan@2026",
}

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

if APP_ENV == "production":
    app.config["SESSION_COOKIE_SECURE"] = True  # send the cookie over HTTPS only
    if not SECRET_KEY or SECRET_KEY == "dev-only-secret":
        raise RuntimeError("SECRET_KEY must be set in production")


# ---------- Database ----------
# AI-assisted (Claude)
def get_db():
    """Open the database with named columns and foreign keys switched on."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# AI-assisted (Claude)
def init_db():
    """Reset the database: tables, sample data, then real password hashes."""
    with closing(get_db()) as db:
        for filename in ("schema.sql", "seed.sql"):
            with open(os.path.join(BASE_DIR, filename), encoding="utf-8") as file:
                db.executescript(file.read())
        for email, password in SEED_PASSWORDS.items():
            db.execute(
                "UPDATE users SET password_hash = ? WHERE email = ?",
                (generate_password_hash(password), email),
            )
        db.commit()


# ---------- JSON errors (never an HTML error page) ----------
# AI-assisted (Claude)
@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({"error": "Method not allowed"}), 405


@app.errorhandler(500)
def server_error(error):
    return jsonify({"error": "Internal server error"}), 500


# ---------- Public endpoints ----------
@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "env": APP_ENV})


@app.get("/")
def home():
    return app.send_static_file("index.html")


# AI-assisted (Claude)
def find_active_court(db, court_id):
    """Return the active court, or None if it is missing or inactive."""
    if court_id > MAX_ID:
        return None
    return db.execute(
        "SELECT id, name, sport, price_per_hour FROM courts WHERE id = ? AND is_active = 1",
        (court_id,),
    ).fetchone()


# AI-assisted (Claude)
@app.get("/api/courts")
def list_courts():
    sql = "SELECT id, name, sport, price_per_hour FROM courts WHERE is_active = 1"
    params = []
    sport = request.args.get("sport")
    if sport:
        sql += " AND LOWER(sport) = LOWER(?)"
        params.append(sport)
    sql += " ORDER BY id"
    with closing(get_db()) as db:
        courts = [dict(row) for row in db.execute(sql, params)]
    return jsonify({"count": len(courts), "courts": courts})


@app.get("/api/courts/<int:court_id>")
def get_court(court_id):
    with closing(get_db()) as db:
        court = find_active_court(db, court_id)
    if court is None:
        return jsonify({"error": "Court not found"}), 404
    return jsonify(dict(court))


# AI-assisted (Claude)
def is_real_date(value):
    """Return True only for a real calendar date written as YYYY-MM-DD."""
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def validation_error(details):
    return jsonify({"error": "Validation failed", "details": details}), 400


# AI-assisted (Claude)
@app.get("/api/courts/<int:court_id>/slots")
def court_slots(court_id):
    play_date = request.args.get("date")
    with closing(get_db()) as db:
        if find_active_court(db, court_id) is None:
            return jsonify({"error": "Court not found"}), 404
        if not is_real_date(play_date):
            return validation_error({"date": DATE_MESSAGE})
        bookings = db.execute(
            "SELECT start_hour, hours FROM bookings"
            " WHERE court_id = ? AND play_date = ? AND status = 'booked'",
            (court_id, play_date),
        ).fetchall()
    # A 2-hour booking at 18 takes both 18 and 19
    taken = set()
    for booking in bookings:
        taken.update(range(booking["start_hour"], booking["start_hour"] + booking["hours"]))
    slots = [{"hour": hour, "available": hour not in taken} for hour in range(6, 22)]
    return jsonify({"court_id": court_id, "date": play_date, "slots": slots})


# ---------- Login helpers ----------
# AI-assisted (Claude)
def public_user(user):
    """The user fields that are safe to send (never password_hash)."""
    return {key: user[key] for key in ("id", "name", "email", "role")}


# AI-assisted (Claude)
def current_user():
    """Return the logged-in user's row, or None."""
    user_id = session.get("user_id")
    if user_id is None:
        return None
    with closing(get_db()) as db:
        return db.execute(
            "SELECT id, name, email, role FROM users WHERE id = ?", (user_id,)
        ).fetchone()


# AI-assisted (Claude)
def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        g.user = current_user()
        if g.user is None:
            return jsonify({"error": "Login required"}), 401
        return view(*args, **kwargs)
    return wrapper


# AI-assisted (Claude)
def staff_required(view):
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        if g.user["role"] != "staff":
            return jsonify({"error": "Staff only"}), 403
        return view(*args, **kwargs)
    return wrapper


# AI-assisted (Claude)
def json_body():
    """Return the request body as a dict, or None if it is not a JSON object."""
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else None


def not_json_error():
    return jsonify({"error": "Request body must be JSON"}), 400


# ---------- Auth endpoints ----------
# AI-assisted (Claude)
@app.post("/api/auth/register")
def register():
    body = json_body()
    if body is None:
        return not_json_error()
    name, email, password = body.get("name"), body.get("email"), body.get("password")
    name = name.strip() if isinstance(name, str) else ""
    email = email.strip().lower() if isinstance(email, str) else ""
    password = password if isinstance(password, str) else ""

    details = {}
    if not 2 <= len(name) <= 60:
        details["name"] = "Name must be 2 to 60 characters"
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        details["email"] = "Enter a valid email address"
    if (len(password) < 8 or not any(ch.isalpha() for ch in password)
            or not any(ch.isdigit() for ch in password)):
        details["password"] = "Password must be 8 or more characters with a letter and a digit"
    if details:
        return validation_error(details)

    with closing(get_db()) as db:
        try:
            # The role is always 'customer' - any role in the body is ignored
            cursor = db.execute(
                "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'customer')",
                (name, email, generate_password_hash(password)),
            )
            db.commit()
        except sqlite3.IntegrityError:
            return jsonify({"error": "Email already registered"}), 409
        user = db.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
    session.clear()
    session["user_id"] = user["id"]
    return jsonify({"user": public_user(user)}), 201


# AI-assisted (Claude)
@app.post("/api/auth/login")
def login():
    body = json_body()
    if body is None:
        return not_json_error()
    details = {}
    for field in ("email", "password"):
        value = body.get(field)
        if not isinstance(value, str) or not value.strip():
            details[field] = field.capitalize() + " is required"
    if details:
        return validation_error(details)

    with closing(get_db()) as db:
        user = db.execute(
            "SELECT * FROM users WHERE email = ?", (body["email"].strip().lower(),)
        ).fetchone()
    # Same message for both cases, so nobody can find out which emails exist
    if user is None or not check_password_hash(user["password_hash"], body["password"]):
        return jsonify({"error": "Invalid email or password"}), 401
    session.clear()
    session["user_id"] = user["id"]
    return jsonify({"user": public_user(user)})


@app.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify({"status": "logged out"})


@app.get("/api/auth/me")
@login_required
def me():
    return jsonify({"user": public_user(g.user)})


# ---------- Bookings ----------
BOOKING_SQL = (
    "SELECT b.id, b.user_id, b.court_id, c.name AS court_name, b.play_date,"
    " b.start_hour, b.hours, b.amount, b.status"
    " FROM bookings b JOIN courts c ON c.id = b.court_id"
)


# AI-assisted (Claude)
def check_booking_fields(court_id, play_date, start_hour, hours):
    """Return a dict with one message per wrong field (empty if all are fine)."""
    def is_int(value):
        # True and False count as int in Python, so rule them out
        return isinstance(value, int) and not isinstance(value, bool)

    details = {}
    if not is_int(court_id):
        details["court_id"] = "Court must be a whole number"
    if not is_real_date(play_date):
        details["date"] = DATE_MESSAGE
    if not is_int(start_hour) or not 6 <= start_hour <= 21:
        details["start_hour"] = "Start hour must be a whole number from 6 to 21"
    if not is_int(hours) or not 1 <= hours <= 3:
        details["hours"] = "Hours must be a whole number from 1 to 3"
    if "start_hour" not in details and "hours" not in details:
        message = pricing.check_slot(start_hour, hours)
        if message:
            details["slot"] = message
    return details


# AI-assisted (Claude)
@app.post("/api/bookings")
@login_required
def create_booking():
    body = json_body()
    if body is None:
        return not_json_error()
    court_id, play_date = body.get("court_id"), body.get("date")
    start_hour, hours = body.get("start_hour"), body.get("hours")
    details = check_booking_fields(court_id, play_date, start_hour, hours)
    if details:
        return validation_error(details)

    with closing(get_db()) as db:
        # Lock first, so two people cannot pass the clash check at the same moment
        db.execute("BEGIN IMMEDIATE")
        court = find_active_court(db, court_id)
        if court is None:
            return jsonify({"error": "Court not found"}), 404
        clash = db.execute(
            "SELECT id FROM bookings WHERE court_id = ? AND play_date = ? AND status = 'booked'"
            " AND start_hour < ? AND start_hour + hours > ?",
            (court_id, play_date, start_hour + hours, start_hour),
        ).fetchone()
        if clash:
            return jsonify({"error": "Slot already booked"}), 409
        # The server works out the price - any amount in the body is ignored
        amount = pricing.quote(court["price_per_hour"], play_date, start_hour, hours)["total"]
        cursor = db.execute(
            "INSERT INTO bookings (user_id, court_id, play_date, start_hour, hours, amount)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (g.user["id"], court_id, play_date, start_hour, hours, amount),
        )
        db.commit()
        booking = db.execute(BOOKING_SQL + " WHERE b.id = ?", (cursor.lastrowid,)).fetchone()
    return jsonify(dict(booking)), 201


# AI-assisted (Claude)
@app.get("/api/bookings/mine")
@login_required
def my_bookings():
    with closing(get_db()) as db:
        rows = db.execute(
            BOOKING_SQL + " WHERE b.user_id = ? ORDER BY b.play_date, b.start_hour, b.id",
            (g.user["id"],),
        ).fetchall()
    return jsonify({"count": len(rows), "bookings": [dict(row) for row in rows]})


# AI-assisted (Claude)
@app.post("/api/bookings/<int:booking_id>/cancel")
@login_required
def cancel_booking(booking_id):
    with closing(get_db()) as db:
        booking = None
        if booking_id <= MAX_ID:
            booking = db.execute(BOOKING_SQL + " WHERE b.id = ?", (booking_id,)).fetchone()
        if booking is None:
            return jsonify({"error": "Booking not found"}), 404
        if booking["user_id"] != g.user["id"] and g.user["role"] != "staff":
            return jsonify({"error": "Not your booking"}), 403
        if booking["status"] == "cancelled":
            return jsonify({"error": "Booking already cancelled"}), 409
        db.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
        db.commit()
        booking = db.execute(BOOKING_SQL + " WHERE b.id = ?", (booking_id,)).fetchone()
    return jsonify(dict(booking))


# AI-assisted (Claude)
@app.get("/api/admin/bookings")
@staff_required
def admin_bookings():
    play_date = request.args.get("date")
    if not is_real_date(play_date):
        return validation_error({"date": DATE_MESSAGE})
    with closing(get_db()) as db:
        rows = db.execute(
            "SELECT b.id, b.user_id, u.name AS customer_name, b.court_id, c.name AS court_name,"
            " b.play_date, b.start_hour, b.hours, b.amount, b.status"
            " FROM bookings b"
            " JOIN courts c ON c.id = b.court_id"
            " JOIN users u ON u.id = b.user_id"
            " WHERE b.play_date = ?"
            " ORDER BY b.court_id, b.start_hour, b.id",
            (play_date,),
        ).fetchall()
    return jsonify({"count": len(rows), "date": play_date, "bookings": [dict(row) for row in rows]})


# ---------- Price quote ----------
# AI-assisted (Claude)
def query_int(name):
    """Read a whole number from the URL, or None if it is missing or not a number."""
    value = request.args.get(name, "")
    return int(value) if re.fullmatch(r"-?[0-9]{1,18}", value) else None


# AI-assisted (Claude)
@app.get("/api/quote")
def get_quote():
    court_id, play_date = query_int("court_id"), request.args.get("date")
    start_hour, hours = query_int("start_hour"), query_int("hours")
    details = check_booking_fields(court_id, play_date, start_hour, hours)
    if details:
        return validation_error(details)
    with closing(get_db()) as db:
        court = find_active_court(db, court_id)
    if court is None:
        return jsonify({"error": "Court not found"}), 404
    price = pricing.quote(court["price_per_hour"], play_date, start_hour, hours)
    return jsonify({
        "court_id": court_id,
        "date": play_date,
        "start_hour": start_hour,
        "hours": hours,
        **price,
    })


# The live host starts with no database, so build it when the file is missing
if not os.path.exists(DATABASE_PATH):
    init_db()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
