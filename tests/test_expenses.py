"""Tests of the Expenses module, through HTTP requests, on a database in memory."""

from datetime import date

import pytest
from fastapi.testclient import TestClient
from openai import OpenAIError

from group4_trip_planner import ai
from group4_trip_planner.expenses import router as expenses
from group4_trip_planner.expenses.router import settle, split_equally
from group4_trip_planner.main import app
from group4_trip_planner.travelers.models import Traveler
from group4_trip_planner.trips.models import Trip, TripTraveler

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


# ---------- Settle-up: the calculation on its own ----------


def test_one_person_pays_for_two():
    paid, share = split_equally([1, 2], [(1, 6000)])

    assert paid == {1: 6000, 2: 0}
    assert share == {1: 3000, 2: 3000}


def test_leftover_cents_go_to_the_first_travelers():
    _, share = split_equally([1, 2, 3], [(1, 1000)])

    # 10.00 between three: 3.34 + 3.33 + 3.33
    assert share == {1: 334, 2: 333, 3: 333}
    assert sum(share.values()) == 1000


def test_payer_not_on_the_trip_list_still_counts():
    paid, share = split_equally([1, 2], [(3, 3000)])

    assert paid[3] == 3000
    assert share == {1: 1000, 2: 1000, 3: 1000}


def test_settle_matches_biggest_debt_with_biggest_credit():
    payments = settle({1: 6000, 2: 2000, 3: -4000, 4: -4000})

    assert payments == [(3, 1, 4000), (4, 1, 2000), (4, 2, 2000)]


def test_nothing_to_settle_when_everyone_paid_the_same():
    assert settle({1: 0, 2: 0}) == []


# ---------- Settle-up: through the API ----------


@pytest.fixture
def three_travelers(client, session):
    """Trip 1 with travelers Ana (1), Ben (2) and Carla (3) on it."""
    session.add_all(
        [
            Traveler(name="Ben", email="ben@example.com"),
            Traveler(name="Carla", email="carla@example.com"),
        ]
    )
    session.commit()
    session.add_all([TripTraveler(trip_id=1, traveler_id=i) for i in (1, 2, 3)])
    session.commit()
    return client


def test_balances_for_unknown_trip_is_404(three_travelers):
    response = three_travelers.get("/api/expenses/balances", params={"trip_id": 99})

    assert response.status_code == 404


def test_balances_without_expenses(three_travelers):
    response = three_travelers.get("/api/expenses/balances", params={"trip_id": 1})

    assert response.status_code == 200
    assert response.json()["total_spent"] == "0.00"
    assert response.json()["payments"] == []


def test_balances_and_payments(three_travelers):
    # Ana pays 90.00 and Ben 30.00: 120.00 in total, 40.00 each
    three_travelers.post("/api/expenses/", json={**DINNER, "amount": "90.00"})
    three_travelers.post(
        "/api/expenses/",
        json={**DINNER, "paid_by_traveler_id": 2, "amount": "30.00"},
    )

    response = three_travelers.get("/api/expenses/balances", params={"trip_id": 1})
    result = response.json()

    assert response.status_code == 200
    assert result["total_spent"] == "120.00"
    assert {b["name"]: b["net"] for b in result["balances"]} == {
        "Ana": "50.00",
        "Ben": "-10.00",
        "Carla": "-40.00",
    }
    assert result["payments"] == [
        {"from_traveler_id": 3, "to_traveler_id": 1, "amount": "40.00"},
        {"from_traveler_id": 2, "to_traveler_id": 1, "amount": "10.00"},
    ]


# ---------- AI summary (the AI is replaced by a fake: tests never call OpenAI) ----------


def test_ai_summary(three_travelers, monkeypatch):
    sent = {}

    def fake_summarize(data):
        sent["data"] = data
        return "Ana paid the most; Carla owes her 40.00 EUR."

    monkeypatch.setattr(expenses.ai, "summarize", fake_summarize)
    three_travelers.post("/api/expenses/", json={**DINNER, "amount": "90.00"})

    response = three_travelers.get("/api/expenses/summary", params={"trip_id": 1})

    assert response.status_code == 200
    assert response.json() == {
        "trip_id": 1,
        "summary": "Ana paid the most; Carla owes her 40.00 EUR.",
    }
    # the AI gets our computed numbers, not raw data to calculate with
    assert "Total spent: 90.00 EUR" in sent["data"]
    assert "Carla pays Ana 30.00" in sent["data"]


def test_ai_summary_for_unknown_trip_is_404(three_travelers, monkeypatch):
    monkeypatch.setattr(expenses.ai, "summarize", lambda data: "unused")

    response = three_travelers.get("/api/expenses/summary", params={"trip_id": 99})

    assert response.status_code == 404


def test_ai_summary_without_api_key_is_503(three_travelers, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    response = three_travelers.get("/api/expenses/summary", params={"trip_id": 1})

    assert response.status_code == 503


def test_ai_summary_when_openai_fails_is_502(three_travelers, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    class FailingOpenAI:
        """Stands in for the OpenAI client: every request fails."""

        def __init__(self, api_key):
            self.responses = self

        def create(self, **kwargs):
            raise OpenAIError("OpenAI is down")

    monkeypatch.setattr(ai, "OpenAI", FailingOpenAI)

    response = three_travelers.get("/api/expenses/summary", params={"trip_id": 1})

    assert response.status_code == 502
    assert response.json()["detail"] == "The AI service failed, try again later"
