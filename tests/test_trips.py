from datetime import date, timedelta
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from group4_trip_planner.trips.models import Trip
from group4_trip_planner.trips.router import (
    AddTripTraveler,
    NewTrip,
    get_trip_summary,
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
