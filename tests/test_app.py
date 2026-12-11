import os

os.environ["DATABASE_PATH"] = "test_arena.db"   # tests use their own database
import pytest

import app as arena
import pricing


@pytest.fixture
def client():
    arena.init_db()                              # fresh tables + seed data for every test
    return arena.app.test_client()


def login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_quote_weekday_morning():
    assert pricing.quote(400, "2026-12-14", 7, 1)["total"] == 472



# AI-assisted (Claude)
def test_t3_peak_price_starts_at_6_pm():
    # Monday: 5 PM is normal price, 6 PM is 25% more
    assert pricing.hourly_rate(400, "2026-12-14", 17) == 400
    assert pricing.hourly_rate(400, "2026-12-14", 18) == 500


# AI-assisted (Claude)
def test_t4_last_slot_of_the_day_can_be_booked():
    assert pricing.check_slot(21, 1) is None
    assert pricing.check_slot(19, 3) is None
    assert pricing.check_slot(20, 3) == "Arena closes at 22:00"


# AI-assisted (Claude)
def test_t5_gst_rounds_half_up():
    # 18% of 375 is 67.5, which must become 68
    price = pricing.quote(300, "2026-12-14", 19, 1)
    assert (price["subtotal"], price["gst"], price["total"]) == (375, 68, 443)


# AI-assisted (Claude) - all tests below
def test_courts_list_and_sport_filter(client):
    courts = client.get("/api/courts").get_json()
    assert [court["id"] for court in courts["courts"]] == [1, 2, 3, 4, 5]
    assert client.get("/api/courts?sport=badminton").get_json()["count"] == 2


def test_inactive_court_is_not_found(client):
    response = client.get("/api/courts/6")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Court not found"}


def test_unknown_url_and_wrong_method_are_json(client):
    response = client.get("/api/nothing")
    assert (response.status_code, response.get_json()) == (404, {"error": "Not found"})
    response = client.delete("/api/courts")
    assert (response.status_code, response.get_json()) == (405, {"error": "Method not allowed"})


def test_slots_show_every_booked_hour(client):
    slots = client.get("/api/courts/1/slots?date=2026-12-12").get_json()["slots"]
    assert len(slots) == 16
    assert [slot["hour"] for slot in slots if not slot["available"]] == [18, 19, 20]


def test_cancelled_booking_frees_its_hours(client):
    slots = client.get("/api/courts/2/slots?date=2026-12-13").get_json()["slots"]
    assert all(slot["available"] for slot in slots)


@pytest.mark.parametrize("query", ["", "?date=2026-02-30", "?date=12-12-2026", "?date=20261212"])
def test_slots_reject_a_bad_date(client, query):
    response = client.get("/api/courts/1/slots" + query)
    assert response.status_code == 400
    assert "date" in response.get_json()["details"]


def test_register_reports_every_wrong_field(client):
    response = client.post("/api/auth/register", json={
        "name": "K", "email": "bad", "password": "short"})
    assert response.status_code == 400
    assert set(response.get_json()["details"]) == {"name", "email", "password"}


def test_register_ignores_role_and_hides_password_hash(client):
    body = {"name": "Kavya M", "email": "Kavya@Example.com", "password": "Kavya2026", "role": "staff"}
    response = client.post("/api/auth/register", json=body)
    assert response.status_code == 201
    user = response.get_json()["user"]
    assert set(user) == {"id", "name", "email", "role"}
    assert (user["email"], user["role"]) == ("kavya@example.com", "customer")
    assert client.post("/api/auth/register", json=body).status_code == 409


def test_wrong_email_and_wrong_password_look_the_same(client):
    wrong_password = login(client, "arun@example.com", "wrong")
    wrong_email = login(client, "nobody@example.com", "wrong")
    assert wrong_password.status_code == wrong_email.status_code == 401
    assert wrong_password.get_json() == wrong_email.get_json()


def test_session_cookie_is_httponly_and_samesite(client):
    cookie = login(client, "arun@example.com", "Arun@2026").headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie


def test_body_must_be_json(client):
    response = client.post("/api/auth/login", data="hello")
    assert response.status_code == 400
    assert response.get_json() == {"error": "Request body must be JSON"}


def test_server_sets_the_amount_and_refuses_overlaps(client):
    body = {"court_id": 1, "date": "2026-12-12", "start_hour": 16, "hours": 2, "amount": 1}
    assert client.post("/api/bookings", json=body).status_code == 401
    login(client, "arun@example.com", "Arun@2026")
    response = client.post("/api/bookings", json=body)
    assert response.status_code == 201
    assert (response.get_json()["id"], response.get_json()["amount"]) == (9, 3068)
    for start_hour, hours in [(19, 1), (16, 3), (15, 2)]:
        response = client.post("/api/bookings", json={**body, "start_hour": start_hour, "hours": hours})
        assert response.status_code == 409


def test_booking_reports_every_wrong_field(client):
    login(client, "arun@example.com", "Arun@2026")
    response = client.post("/api/bookings", json={
        "court_id": "1", "date": "12-12-2026", "start_hour": 5, "hours": 4})
    assert response.status_code == 400
    assert set(response.get_json()["details"]) == {"court_id", "date", "start_hour", "hours"}


def test_my_bookings_shows_only_my_own(client):
    login(client, "arun@example.com", "Arun@2026")
    mine = client.get("/api/bookings/mine").get_json()
    assert [booking["id"] for booking in mine["bookings"]] == [1, 4, 8]


def test_admin_list_is_staff_only(client):
    url = "/api/admin/bookings?date=2026-12-12"
    assert client.get(url).status_code == 401
    login(client, "arun@example.com", "Arun@2026")
    assert client.get(url).status_code == 403
    login(client, "nandhini@aadukalam.in", "Staff@2026")
    bookings = client.get(url).get_json()["bookings"]
    assert [booking["id"] for booking in bookings] == [1, 3, 7, 2]
    assert bookings[0]["customer_name"] == "Arun Kumar"
    assert client.post("/api/bookings/3/cancel").get_json()["status"] == "cancelled"


def test_quote_matches_the_contract(client):
    response = client.get("/api/quote?court_id=1&date=2026-12-12&start_hour=18&hours=2")
    assert response.status_code == 200
    assert response.get_json() == {
        "court_id": 1, "date": "2026-12-12", "start_hour": 18, "hours": 2,
        "lines": [{"hour": 18, "rate": 1600}, {"hour": 19, "rate": 1600}],
        "subtotal": 3200, "gst": 576, "total": 3776,
    }


def test_quote_errors(client):
    response = client.get("/api/quote?court_id=3&date=2026-12-14&start_hour=20&hours=3")
    assert response.status_code == 400
    assert response.get_json()["details"] == {"slot": "Arena closes at 22:00"}
    response = client.get("/api/quote?court_id=6&date=2026-12-14&start_hour=10&hours=1")
    assert response.status_code == 404


def test_production_refuses_the_default_secret():
    import subprocess
    import sys

    env = {**os.environ, "APP_ENV": "production", "SECRET_KEY": "dev-only-secret"}
    result = subprocess.run([sys.executable, "-c", "import app"], env=env,
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert "SECRET_KEY must be set in production" in result.stderr
