# app.py - Aadukalam Sports Arena booking server (Flask + sqlite3)
import os
import sqlite3
from contextlib import closing

from flask import Flask, jsonify, request
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------- Settings ----------
DATABASE_PATH = os.environ.get("DATABASE_PATH", "arena.db")
APP_ENV = "development"

MAX_ID = 2**63 - 1  # the largest integer SQLite can store

SEED_PASSWORDS = {
    "nandhini@aadukalam.in": "Staff@2026",  # staff
    "arun@example.com": "Arun@2026",
    "divya@example.com": "Divya@2026",
    "farhan@example.com": "Farhan@2026",
}

app = Flask(__name__)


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


# The live host starts with no database, so build it when the file is missing
if not os.path.exists(DATABASE_PATH):
    init_db()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
