import pytest
from pydantic import ValidationError

from group4_trip_planner.travelers.router import NewTraveler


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
