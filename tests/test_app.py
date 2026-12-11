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
