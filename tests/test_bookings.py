"""Tests of the Bookings module, through HTTP requests, on a database in memory."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from group4_trip_planner.bookings import router as bookings
from group4_trip_planner.main import app
from group4_trip_planner.trips.models import Trip

HOTEL = {"trip_id": 1, "type": "hotel", "description": "3 nights", "cost": "600.00"}


@pytest.fixture
def client(session):
    """A client of the API, on the test database, with one trip (id 1)."""
    day = date(2027, 1, 10)
    session.add(Trip(name="Lisbon", destination="Lisbon", start_date=day, end_date=day))
    session.commit()

    app.dependency_overrides[bookings.get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_create_booking(client):
    response = client.post("/api/bookings/", json=HOTEL)

    assert response.status_code == 201
    assert response.json() == {"id": 1, **HOTEL}


def test_create_booking_for_unknown_trip_is_404(client):
    response = client.post("/api/bookings/", json={**HOTEL, "trip_id": 99})

    assert response.status_code == 404
    assert response.json() == {"detail": "Trip not found"}


def test_list_bookings(client):
    client.post("/api/bookings/", json=HOTEL)

    response = client.get("/api/bookings/")

    assert response.status_code == 200
    assert response.json() == [{"id": 1, **HOTEL}]


def test_invalid_type_is_rejected(client):
    response = client.post("/api/bookings/", json={**HOTEL, "type": "boat"})

    assert response.status_code == 422


def test_zero_cost_is_rejected(client):
    response = client.post("/api/bookings/", json={**HOTEL, "cost": "0"})

    assert response.status_code == 422
