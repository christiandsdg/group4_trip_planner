"""Tests of the Currency module through HTTP requests."""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from group4_trip_planner.currency import router as currency
from group4_trip_planner.main import app


@pytest.fixture
def client(session):
    app.dependency_overrides[currency.get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def create_rate(client):
    return client.post(
        "/api/currency/",
        json={
            "from_currency": "EUR",
            "to_currency": "USD",
            "rate": "1.10",
        },
    )


def test_create_exchange_rate(client):
    response = create_rate(client)

    assert response.status_code == 201
    assert response.json()["from_currency"] == "EUR"
    assert response.json()["to_currency"] == "USD"
    assert Decimal(response.json()["rate"]) == Decimal("1.10")


def test_list_exchange_rates(client):
    create_rate(client)

    response = client.get("/api/currency/")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_exchange_rate(client):
    rate_id = create_rate(client).json()["id"]

    response = client.get(f"/api/currency/{rate_id}")

    assert response.status_code == 200
    assert response.json()["id"] == rate_id


def test_update_exchange_rate(client):
    rate_id = create_rate(client).json()["id"]

    response = client.put(
        f"/api/currency/{rate_id}",
        json={
            "from_currency": "EUR",
            "to_currency": "USD",
            "rate": "1.20",
        },
    )

    assert response.status_code == 200
    assert Decimal(response.json()["rate"]) == Decimal("1.20")


def test_delete_exchange_rate(client):
    rate_id = create_rate(client).json()["id"]

    response = client.delete(f"/api/currency/{rate_id}")

    assert response.status_code == 204
    assert client.get(f"/api/currency/{rate_id}").status_code == 404


def test_unknown_exchange_rate(client):
    response = client.get("/api/currency/999")

    assert response.status_code == 404


def test_duplicate_exchange_rate(client):
    create_rate(client)

    response = create_rate(client)

    assert response.status_code == 409


def test_negative_exchange_rate(client):
    response = client.post(
        "/api/currency/",
        json={
            "from_currency": "EUR",
            "to_currency": "USD",
            "rate": "-1.10",
        },
    )

    assert response.status_code == 422


def test_same_currency_exchange_rate(client):
    response = client.post(
        "/api/currency/",
        json={
            "from_currency": "EUR",
            "to_currency": "EUR",
            "rate": "1.00",
        },
    )

    assert response.status_code == 422


def test_convert_currency(client):
    create_rate(client)

    response = client.post(
        "/api/currency/convert",
        json={
            "from_currency": "EUR",
            "to_currency": "USD",
            "amount": "100.00",
        },
    )

    assert response.status_code == 200
    assert Decimal(response.json()["converted_amount"]) == Decimal("110.00")


def test_convert_same_currency(client):
    response = client.post(
        "/api/currency/convert",
        json={
            "from_currency": "EUR",
            "to_currency": "EUR",
            "amount": "100.00",
        },
    )

    assert response.status_code == 200
    assert Decimal(response.json()["converted_amount"]) == Decimal("100.00")


def test_convert_missing_exchange_rate(client):
    response = client.post(
        "/api/currency/convert",
        json={
            "from_currency": "EUR",
            "to_currency": "GBP",
            "amount": "100.00",
        },
    )

    assert response.status_code == 404


def test_convert_reverse_currency(client):
    create_rate(client)

    response = client.post(
        "/api/currency/convert",
        json={
            "from_currency": "USD",
            "to_currency": "EUR",
            "amount": "110.00",
        },
    )

    assert response.status_code == 200
    assert response.json()["converted_amount"] == "100.00"
