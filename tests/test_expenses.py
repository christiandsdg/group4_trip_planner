"""Tests of the Expenses module, through HTTP requests, on a database in memory."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from group4_trip_planner.expenses import router as expenses
from group4_trip_planner.main import app
from group4_trip_planner.travelers.models import Traveler
from group4_trip_planner.trips.models import Trip

DINNER = {
    "trip_id": 1,
    "paid_by_traveler_id": 1,
    "description": "Dinner",
    "amount": "45.50",
    "expense_date": "2027-01-10",
}


@pytest.fixture
def client(session):
    """A client of the API, on the test database, with one trip (id 1)
    and one traveler (id 1)."""
    day = date(2027, 1, 10)
    session.add(Trip(name="Lisbon", destination="Lisbon", start_date=day, end_date=day))
    session.add(Traveler(name="Ana", email="ana@example.com"))
    session.commit()

    app.dependency_overrides[expenses.get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_create_expense(client):
    response = client.post("/api/expenses/", json=DINNER)

    assert response.status_code == 201
    assert response.json() == {"id": 1, **DINNER}


def test_create_expense_for_unknown_trip_is_404(client):
    response = client.post("/api/expenses/", json={**DINNER, "trip_id": 99})

    assert response.status_code == 404
    assert response.json()["detail"] == "Trip not found"


def test_create_expense_for_unknown_traveler_is_404(client):
    response = client.post("/api/expenses/", json={**DINNER, "paid_by_traveler_id": 99})

    assert response.status_code == 404
    assert response.json()["detail"] == "Traveler not found"


@pytest.mark.parametrize("amount", ["0", "-5.00", "10.123"])
def test_invalid_amount_is_rejected(client, amount):
    response = client.post("/api/expenses/", json={**DINNER, "amount": amount})

    assert response.status_code == 422


def test_empty_description_is_rejected(client):
    response = client.post("/api/expenses/", json={**DINNER, "description": ""})

    assert response.status_code == 422


def test_list_expenses(client):
    client.post("/api/expenses/", json=DINNER)
    client.post("/api/expenses/", json={**DINNER, "description": "Taxi"})

    response = client.get("/api/expenses/")

    assert response.status_code == 200
    assert [e["description"] for e in response.json()] == ["Dinner", "Taxi"]


def test_get_one_expense(client):
    client.post("/api/expenses/", json=DINNER)

    response = client.get("/api/expenses/1")

    assert response.status_code == 200
    assert response.json()["amount"] == "45.50"


def test_get_unknown_expense_is_404(client):
    response = client.get("/api/expenses/99")

    assert response.status_code == 404


def test_update_expense(client):
    client.post("/api/expenses/", json=DINNER)

    response = client.put("/api/expenses/1", json={**DINNER, "amount": "50.00"})

    assert response.status_code == 200
    assert client.get("/api/expenses/1").json()["amount"] == "50.00"


def test_update_with_unknown_trip_is_404(client):
    client.post("/api/expenses/", json=DINNER)

    response = client.put("/api/expenses/1", json={**DINNER, "trip_id": 99})

    assert response.status_code == 404


def test_delete_expense(client):
    client.post("/api/expenses/", json=DINNER)

    response = client.delete("/api/expenses/1")

    assert response.status_code == 204
    assert client.get("/api/expenses/1").status_code == 404
    