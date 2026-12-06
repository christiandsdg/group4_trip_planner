from datetime import date, timedelta
from unittest.mock import Mock
from fastapi import HTTPException

import pytest
from pydantic import ValidationError

from decimal import Decimal

from group4_trip_planner.bookings.models import Booking
from group4_trip_planner.budgets.models import Budget
from group4_trip_planner.expenses.models import Expense

from group4_trip_planner.travelers.models import Traveler
from group4_trip_planner.trips.models import Trip, TripTraveler
from group4_trip_planner.trips.router import (
    AddTripTraveler,
    NewTrip,
    add_trip_traveler,
    delete_trip,
    get_trip_summary,
    list_trip_travelers,
)


def test_end_date_before_start_date_is_rejected():
    with pytest.raises(ValidationError, match="End date"):
        NewTrip(
            name="Madrid weekend",
            destination="Madrid",
            start_date=date(2027, 1, 10),
            end_date=date(2027, 1, 9),
        )


def test_same_day_trip_is_allowed():
    trip = NewTrip(
        name="Madrid day trip",
        destination="Madrid",
        start_date=date(2027, 1, 10),
        end_date=date(2027, 1, 10),
    )

    assert trip.start_date == trip.end_date


def test_blank_name_is_rejected():
    with pytest.raises(ValidationError, match="Must not be blank"):
        NewTrip(
            name="   ",
            destination="Madrid",
            start_date=date(2027, 1, 10),
            end_date=date(2027, 1, 12),
        )


def test_blank_destination_is_rejected():
    with pytest.raises(ValidationError, match="Must not be blank"):
        NewTrip(
            name="Madrid weekend",
            destination="   ",
            start_date=date(2027, 1, 10),
            end_date=date(2027, 1, 12),
        )


@pytest.mark.parametrize("traveler_id", [0, -1])
def test_non_positive_traveler_id_is_rejected(traveler_id):
    with pytest.raises(ValidationError):
        AddTripTraveler(traveler_id=traveler_id)


def test_summary_for_a_trip_that_has_started():
    today = date.today()
    trip = Trip(
        id=1,
        name="Madrid trip",
        destination="Madrid",
        start_date=today,
        end_date=today,
    )
    session = Mock()
    session.get.return_value = trip

    summary = get_trip_summary(trip_id=1, session=session)

    assert summary.length_days == 1
    assert summary.days_until_departure == 0
    session.get.assert_called_once_with(Trip, 1)


def test_summary_for_a_past_trip():
    today = date.today()
    trip = Trip(
        id=1,
        name="Madrid trip",
        destination="Madrid",
        start_date=today - timedelta(days=4),
        end_date=today - timedelta(days=2),
    )
    session = Mock()
    session.get.return_value = trip

    summary = get_trip_summary(trip_id=1, session=session)

    assert summary.length_days == 3
    assert summary.days_until_departure == 0


def test_summary_for_a_future_trip():
    today = date.today()
    trip = Trip(
        id=1,
        name="Madrid trip",
        destination="Madrid",
        start_date=today + timedelta(days=5),
        end_date=today + timedelta(days=7),
    )
    session = Mock()
    session.get.return_value = trip

    summary = get_trip_summary(trip_id=1, session=session)

    assert summary.length_days == 3
    assert summary.days_until_departure == 5


def test_list_trip_travelers(session):
    trip = Trip(
        name="Madrid weekend",
        destination="Madrid",
        start_date=date(2027, 1, 10),
        end_date=date(2027, 1, 12),
    )
    traveler = Traveler(name="Jesus", email="jesus@example.com")
    other_traveler = Traveler(name="Ana", email="ana@example.com")
    session.add_all([trip, traveler, other_traveler])
    session.commit()

    membership = TripTraveler(
        trip_id=trip.id,
        traveler_id=traveler.id,
    )
    session.add(membership)
    session.commit()

    result = list_trip_travelers(trip_id=trip.id, session=session)

    assert len(result) == 1
    assert result[0].id == traveler.id
    assert result[0].name == "Jesus"
    assert result[0].email == "jesus@example.com"


def test_add_trip_traveler(session):
    trip = Trip(
        name="Madrid weekend",
        destination="Madrid",
        start_date=date(2027, 1, 10),
        end_date=date(2027, 1, 12),
    )
    traveler = Traveler(name="Jesus", email="jesus@example.com")
    session.add_all([trip, traveler])
    session.commit()

    result = add_trip_traveler(
        trip_id=trip.id,
        new_member=AddTripTraveler(traveler_id=traveler.id),
        session=session,
    )

    assert result.id == traveler.id
    assert result.name == "Jesus"

    members = list_trip_travelers(trip_id=trip.id, session=session)
    assert [member.id for member in members] == [traveler.id]


def test_add_trip_traveler_missing_trip(session):
    with pytest.raises(HTTPException) as exc:
        add_trip_traveler(
            trip_id=999,
            new_member=AddTripTraveler(traveler_id=1),
            session=session,
        )

    assert exc.value.status_code == 404
    assert exc.value.detail == "Trip not found"


def test_add_trip_traveler_duplicate(session):
    trip = Trip(
        name="Madrid weekend",
        destination="Madrid",
        start_date=date(2027, 1, 10),
        end_date=date(2027, 1, 12),
    )
    traveler = Traveler(name="Jesus", email="jesus@example.com")
    session.add_all([trip, traveler])
    session.commit()

    member = AddTripTraveler(traveler_id=traveler.id)
    add_trip_traveler(trip_id=trip.id, new_member=member, session=session)

    with pytest.raises(HTTPException) as exc:
        add_trip_traveler(trip_id=trip.id, new_member=member, session=session)

    assert exc.value.status_code == 409
    assert len(list_trip_travelers(trip_id=trip.id, session=session)) == 1


def test_delete_trip_removes_links_but_keeps_traveler(session):
    trip = Trip(
        name="Madrid weekend",
        destination="Madrid",
        start_date=date(2027, 1, 10),
        end_date=date(2027, 1, 12),
    )
    traveler = Traveler(name="Jesus", email="jesus@example.com")
    session.add_all([trip, traveler])
    session.commit()

    membership = TripTraveler(
        trip_id=trip.id,
        traveler_id=traveler.id,
    )
    session.add(membership)
    session.commit()

    trip_id = trip.id
    traveler_id = traveler.id
    membership_id = membership.id

    response = delete_trip(trip_id=trip_id, session=session)

    assert response.status_code == 204
    assert response.body == b""

    session.expunge_all()
    assert session.get(Trip, trip_id) is None
    assert session.get(TripTraveler, membership_id) is None
    assert session.get(Traveler, traveler_id) is not None


def test_delete_trip_missing_trip(session):
    with pytest.raises(HTTPException) as exc:
        delete_trip(trip_id=999, session=session)

    assert exc.value.status_code == 404
    assert exc.value.detail == "Trip not found"


@pytest.mark.parametrize("record_type", ["booking", "budget", "expense"])
def test_delete_trip_with_related_records_is_rejected(session, record_type):
    trip = Trip(
        name="Madrid weekend",
        destination="Madrid",
        start_date=date(2027, 1, 10),
        end_date=date(2027, 1, 12),
    )
    traveler = Traveler(name="Jesus", email="jesus@example.com")
    session.add_all([trip, traveler])
    session.commit()

    if record_type == "booking":
        record = Booking(
            trip_id=trip.id,
            type="hotel",
            description="Madrid hotel",
            cost=Decimal("100.00"),
        )
    elif record_type == "budget":
        record = Budget(
            trip_id=trip.id,
            limit_amount=Decimal("500.00"),
        )
    else:
        record = Expense(
            trip_id=trip.id,
            paid_by_traveler_id=traveler.id,
            description="Dinner",
            amount=Decimal("25.00"),
            expense_date=date(2027, 1, 10),
        )

    membership = TripTraveler(
        trip_id=trip.id,
        traveler_id=traveler.id,
    )
    session.add_all([record, membership])
    session.commit()

    trip_id = trip.id
    record_id = record.id
    membership_id = membership.id
    record_model = type(record)

    with pytest.raises(HTTPException) as exc:
        delete_trip(trip_id=trip_id, session=session)

    assert exc.value.status_code == 409

    session.expunge_all()
    assert session.get(Trip, trip_id) is not None
    assert session.get(record_model, record_id) is not None
    assert session.get(TripTraveler, membership_id) is not None
