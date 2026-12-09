from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from group4_trip_planner.expenses.models import Expense
from group4_trip_planner.main import app
from group4_trip_planner.travelers import router as travelers
from group4_trip_planner.travelers.router import NewTraveler
from group4_trip_planner.trips.models import Trip, TripTraveler


def test_valid_traveler_is_accepted():
    traveler = NewTraveler(name="Ana", email="ana@example.com")

    assert traveler.name == "Ana"
    assert traveler.email == "ana@example.com"


def test_name_and_email_are_cleaned_up():
    traveler = NewTraveler(name="  Ana  ", email="  Ana@Example.COM ")

    assert traveler.name == "Ana"
    assert traveler.email == "ana@example.com"


def test_blank_name_is_rejected():
    with pytest.raises(ValidationError, match="Must not be blank"):
        NewTraveler(name="   ", email="ana@example.com")


@pytest.mark.parametrize(
    "email",
    ["ana.example.com", "@example.com", "ana@example", "ana@@example.com"],
)
def test_invalid_email_is_rejected(email):
    with pytest.raises(ValidationError, match="valid email"):
        NewTraveler(name="Ana", email=email)


@pytest.fixture
def client(session):
    """A client of the API, on the test database."""
    app.dependency_overrides[travelers.get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def create_traveler(client, name="Ana", email="ana@example.com"):
    """Creates a traveler through the API and returns the JSON answer."""
    response = client.post("/api/travelers/", json={"name": name, "email": email})
    return response.json()


def test_get_one_traveler(client):
    ana = create_traveler(client)

    response = client.get(f"/api/travelers/{ana['id']}")

    assert response.status_code == 200
    assert response.json() == ana


def test_get_missing_traveler(client):
    response = client.get("/api/travelers/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Traveler not found"


def test_update_traveler(client):
    ana = create_traveler(client)

    response = client.put(
        f"/api/travelers/{ana['id']}",
        json={"name": "Ana Maria", "email": "ana.maria@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Ana Maria"
    assert client.get(f"/api/travelers/{ana['id']}").json()["name"] == "Ana Maria"


def test_update_missing_traveler(client):
    response = client.put(
        "/api/travelers/999", json={"name": "Ana", "email": "ana@example.com"}
    )

    assert response.status_code == 404


def test_update_to_an_email_that_is_taken(client):
    create_traveler(client, "Ana", "ana@example.com")
    ben = create_traveler(client, "Ben", "ben@example.com")

    response = client.put(
        f"/api/travelers/{ben['id']}",
        json={"name": "Ben", "email": "ana@example.com"},
    )

    assert response.status_code == 409


def test_update_keeping_the_same_email(client):
    ana = create_traveler(client)

    response = client.put(
        f"/api/travelers/{ana['id']}",
        json={"name": "Ana Maria", "email": "ana@example.com"},
    )

    assert response.status_code == 200


def test_delete_traveler(client):
    ana = create_traveler(client)

    assert client.delete(f"/api/travelers/{ana['id']}").status_code == 204
    assert client.get(f"/api/travelers/{ana['id']}").status_code == 404


def test_delete_missing_traveler(client):
    assert client.delete("/api/travelers/999").status_code == 404


def add_trip(session):
    """Adds one trip (id 1) to the database."""
    day = date(2027, 1, 10)
    session.add(Trip(name="Lisbon", destination="Lisbon", start_date=day, end_date=day))
    session.commit()


def test_delete_traveler_who_paid_an_expense(client, session):
    ana = create_traveler(client)
    add_trip(session)
    session.add(
        Expense(
            trip_id=1,
            paid_by_traveler_id=ana["id"],
            description="Dinner",
            amount=Decimal("50.00"),
            expense_date=date(2027, 1, 10),
        )
    )
    session.commit()

    response = client.delete(f"/api/travelers/{ana['id']}")

    assert response.status_code == 409
    assert client.get(f"/api/travelers/{ana['id']}").status_code == 200


def test_delete_traveler_who_is_on_a_trip(client, session):
    ana = create_traveler(client)
    add_trip(session)
    session.add(TripTraveler(trip_id=1, traveler_id=ana["id"]))
    session.commit()

    response = client.delete(f"/api/travelers/{ana['id']}")

    assert response.status_code == 409


def test_summary_with_expenses_and_trips(client, session):
    ana = create_traveler(client)
    add_trip(session)
    session.add(TripTraveler(trip_id=1, traveler_id=ana["id"]))
    day = date(2027, 1, 10)
    session.add_all(
        [
            Expense(
                trip_id=1,
                paid_by_traveler_id=ana["id"],
                description="Dinner",
                amount=Decimal("150.50"),
                expense_date=day,
            ),
            Expense(
                trip_id=1,
                paid_by_traveler_id=ana["id"],
                description="Taxi",
                amount=Decimal("80.00"),
                expense_date=day,
            ),
        ]
    )
    session.commit()

    response = client.get(f"/api/travelers/{ana['id']}/summary")

    assert response.status_code == 200
    assert response.json() == {
        "traveler_id": ana["id"],
        "name": "Ana",
        "trips_count": 1,
        "total_paid": "230.50",
    }


def test_summary_with_nothing(client):
    ana = create_traveler(client)

    response = client.get(f"/api/travelers/{ana['id']}/summary")

    assert response.json()["trips_count"] == 0
    assert response.json()["total_paid"] == "0.00"


def test_summary_of_missing_traveler(client):
    assert client.get("/api/travelers/999/summary").status_code == 404
