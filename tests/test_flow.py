import os

os.environ["DATABASE_PATH"] = "test_arena.db"   # set this before importing the app
import pytest

import app as arena


@pytest.fixture
def client():
    arena.init_db()
    return arena.app.test_client()


def slot_is_free(client, hour):
    response = client.get("/api/courts/3/slots?date=2026-12-16")
    return response.get_json()["slots"][hour - 6]["available"]


# AI-assisted (Claude)
def test_customer_journey(client):
    # Register, which also logs the customer in
    response = client.post("/api/auth/register", json={
        "name": "Kavya M", "email": "kavya@example.com", "password": "Kavya2026"})
    assert response.status_code == 201
    response = client.get("/api/auth/me")
    assert response.status_code == 200
    assert response.get_json()["user"]["email"] == "kavya@example.com"

    # Book 10 AM to 12 PM on Badminton Court 1
    assert slot_is_free(client, 10) and slot_is_free(client, 11)
    response = client.post("/api/bookings", json={
        "court_id": 3, "date": "2026-12-16", "start_hour": 10, "hours": 2})
    assert response.status_code == 201
    booking = response.get_json()
    assert booking["amount"] == 944
    assert not slot_is_free(client, 10) and not slot_is_free(client, 11)

    # The booking is in My bookings
    mine = client.get("/api/bookings/mine").get_json()
    assert [b["id"] for b in mine["bookings"]] == [booking["id"]]

    # Cancel it, and the slot is free again
    response = client.post(f"/api/bookings/{booking['id']}/cancel")
    assert response.status_code == 200
    assert response.get_json()["status"] == "cancelled"
    assert slot_is_free(client, 10) and slot_is_free(client, 11)

    # After logout, My bookings needs a login
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/bookings/mine").status_code == 401


# AI-assisted (Claude)
def test_customer_cannot_cancel_another_customers_booking(client):
    client.post("/api/auth/login", json={"email": "arun@example.com", "password": "Arun@2026"})
    response = client.post("/api/bookings/3/cancel")  # booking 3 belongs to Farhan
    assert response.status_code == 403
    assert response.get_json() == {"error": "Not your booking"}
    arun_view = client.get("/api/courts/1/slots?date=2026-12-12").get_json()
    assert arun_view["slots"][20 - 6]["available"] is False  # still booked
