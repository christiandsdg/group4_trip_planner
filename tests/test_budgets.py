"""Tests of the Budget module, through HTTP requests, on a database in memory."""

from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from group4_trip_planner.bookings.models import Booking
from group4_trip_planner.budgets import router as budgets
from group4_trip_planner.expenses.models import Expense
from group4_trip_planner.main import app
from group4_trip_planner.trips.models import Trip


@pytest.fixture
def client(session):
    """A client of the API, on the test database, with one trip (id 1),
    a budget of 1000.00 for it, one booking of 600.00 and one expense of 150.50."""
    day = date(2027, 1, 10)
    session.add(Trip(name="Lisbon", destination="Lisbon", start_date=day, end_date=day))
    session.commit()
    session.add_all(
        [
            budgets.Budget(trip_id=1, limit_amount=Decimal("1000.00")),
            Booking(
                trip_id=1, type="hotel", description="3 nights", cost=Decimal("600.00")
            ),
            Expense(
                trip_id=1,
                paid_by_traveler_id=1,
                description="Dinner",
                amount=Decimal("150.50"),
                expense_date=day,
            ),
        ]
    )
    session.commit()

    app.dependency_overrides[budgets.get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_create_budget(client):
    response = client.post(
        "/api/budgets/", json={"trip_id": 1, "limit_amount": "500.00"}
    )

    assert response.status_code == 201
    assert response.json() == {"id": 2, "trip_id": 1, "limit_amount": "500.00"}


def test_create_budget_for_unknown_trip_is_404(client):
    response = client.post(
        "/api/budgets/", json={"trip_id": 99, "limit_amount": "500.00"}
    )

    assert response.status_code == 404


def test_negative_limit_is_rejected(client):
    response = client.post(
        "/api/budgets/", json={"trip_id": 1, "limit_amount": "-5.00"}
    )

    assert response.status_code == 422


def test_list_budgets(client):
    response = client.get("/api/budgets/")

    assert response.status_code == 200
    assert response.json() == [{"id": 1, "trip_id": 1, "limit_amount": "1000.00"}]


def test_get_one_budget(client):
    response = client.get("/api/budgets/1")

    assert response.status_code == 200
    assert response.json()["limit_amount"] == "1000.00"


def test_get_unknown_budget_is_404(client):
    response = client.get("/api/budgets/99")

    assert response.status_code == 404


def test_update_budget(client):
    response = client.put(
        "/api/budgets/1", json={"trip_id": 1, "limit_amount": "1200.00"}
    )

    assert response.status_code == 200
    assert client.get("/api/budgets/1").json()["limit_amount"] == "1200.00"


def test_delete_budget(client):
    response = client.delete("/api/budgets/1")

    assert response.status_code == 204
    assert client.get("/api/budgets/1").status_code == 404


def test_budget_left(client):
    response = client.get("/api/budgets/1/summary")

    # 1000.00 - 600.00 (booking) - 150.50 (expense) = 249.50
    assert response.status_code == 200
    assert response.json()["left"] == "249.50"
    assert response.json()["over_budget"] is False


def test_over_budget(client):
    client.put("/api/budgets/1", json={"trip_id": 1, "limit_amount": "700.00"})

    response = client.get("/api/budgets/1/summary")

    # 700.00 - 600.00 - 150.50 = -50.50
    assert response.json()["left"] == "-50.50"
    assert response.json()["over_budget"] is True
