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


def test_list_bookings_of_one_trip(client, session):
    day = date(2027, 2, 1)
    session.add(Trip(name="Rome", destination="Rome", start_date=day, end_date=day))
    session.commit()
    client.post("/api/bookings/", json=HOTEL)
    client.post("/api/bookings/", json={**HOTEL, "trip_id": 2})

    response = client.get("/api/bookings/", params={"trip_id": 2})

    assert response.status_code == 200
    assert [b["trip_id"] for b in response.json()] == [2]


def test_get_one_booking(client):
    client.post("/api/bookings/", json=HOTEL)

    response = client.get("/api/bookings/1")

    assert response.status_code == 200
    assert response.json() == {"id": 1, **HOTEL}


def test_get_unknown_booking_is_404(client):
    response = client.get("/api/bookings/99")

    assert response.status_code == 404
    assert response.json() == {"detail": "Booking not found"}


def test_update_booking(client):
    client.post("/api/bookings/", json=HOTEL)
    changed = {**HOTEL, "description": "4 nights", "cost": "800.00"}

    response = client.put("/api/bookings/1", json=changed)

    assert response.status_code == 200
    assert response.json() == {"id": 1, **changed}


def test_update_booking_with_unknown_trip_is_404(client):
    client.post("/api/bookings/", json=HOTEL)

    response = client.put("/api/bookings/1", json={**HOTEL, "trip_id": 99})

    assert response.status_code == 404
    assert response.json() == {"detail": "Trip not found"}


def test_update_unknown_booking_is_404(client):
    response = client.put("/api/bookings/99", json=HOTEL)

    assert response.status_code == 404


def test_delete_booking(client):
    client.post("/api/bookings/", json=HOTEL)

    response = client.delete("/api/bookings/1")

    assert response.status_code == 204
    assert client.get("/api/bookings/1").status_code == 404


def test_delete_unknown_booking_is_404(client):
    response = client.delete("/api/bookings/99")

    assert response.status_code == 404


def test_summary_with_two_types(client):
    client.post("/api/bookings/", json=HOTEL)
    flight = {**HOTEL, "type": "flight", "description": "Madrid-Lisbon"}
    client.post("/api/bookings/", json={**flight, "cost": "150.00"})
    client.post("/api/bookings/", json={**flight, "cost": "200.00"})

    response = client.get("/api/bookings/summary", params={"trip_id": 1})

    assert response.status_code == 200
    assert response.json() == {
        "trip_id": 1,
        "total_cost": "950.00",
        "by_type": {
            "flight": "350.00",
            "hotel": "600.00",
            "activity": "0.00",
            "transport": "0.00",
        },
        "count": 3,
    }


def test_summary_without_bookings(client):
    response = client.get("/api/bookings/summary", params={"trip_id": 1})

    assert response.status_code == 200
    assert response.json() == {
        "trip_id": 1,
        "total_cost": "0.00",
        "by_type": {
            "flight": "0.00",
            "hotel": "0.00",
            "activity": "0.00",
            "transport": "0.00",
        },
        "count": 0,
    }


def test_summary_for_unknown_trip_is_404(client):
    response = client.get("/api/bookings/summary", params={"trip_id": 99})

    assert response.status_code == 404
