from collections.abc import Iterator
from datetime import date
from typing import Annotated, Self

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from group4_trip_planner import db
from group4_trip_planner.trips.models import Trip

router = APIRouter(prefix="/api/trips", tags=["trips"])


def get_session() -> Iterator[Session]:
    """One database session per request."""
    with db.get_session() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


class NewTrip(BaseModel):
    """What the client sends to create a trip."""

    name: str = Field(min_length=1)
    destination: str = Field(min_length=1)
    start_date: date
    end_date: date

    @field_validator("name", "destination")
    @classmethod
    def reject_blank_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Must not be blank")
        return value

    @model_validator(mode="after")
    def check_dates(self) -> Self:
        if self.end_date < self.start_date:
            raise ValueError("End date must be on or after start date")
        return self


class TripOut(NewTrip):
    """What the API returns: a stored trip with its ID."""

    id: int


class AddTripTraveler(BaseModel):
    """What the client sends to add a traveler to a trip."""

    traveler_id: int = Field(gt=0)


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_trip(new_trip: NewTrip, session: SessionDep) -> TripOut:
    trip = Trip(
        name=new_trip.name,
        destination=new_trip.destination,
        start_date=new_trip.start_date,
        end_date=new_trip.end_date,
    )
    session.add(trip)
    session.commit()
    return TripOut(
        id=trip.id,
        name=trip.name,
        destination=trip.destination,
        start_date=trip.start_date,
        end_date=trip.end_date,
    )


@router.get("/")
def list_trips(session: SessionDep) -> list[TripOut]:
    trips = session.scalars(select(Trip).order_by(Trip.id)).all()
    return [
        TripOut(
            id=trip.id,
            name=trip.name,
            destination=trip.destination,
            start_date=trip.start_date,
            end_date=trip.end_date,
        )
        for trip in trips
    ]


class TripSummary(BaseModel):
    """Calculated information about a trip."""

    length_days: int
    days_until_departure: int


@router.get("/{trip_id}")
def get_trip(trip_id: int, session: SessionDep) -> TripOut:
    trip = session.get(Trip, trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")

    return TripOut(
        id=trip.id,
        name=trip.name,
        destination=trip.destination,
        start_date=trip.start_date,
        end_date=trip.end_date,
    )


@router.get("/{trip_id}/summary")
def get_trip_summary(trip_id: int, session: SessionDep) -> TripSummary:
    trip = session.get(Trip, trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")

    return TripSummary(
        length_days=(trip.end_date - trip.start_date).days + 1,
        days_until_departure=max((trip.start_date - date.today()).days, 0),
    )


@router.put("/{trip_id}")
def update_trip(trip_id: int, updated_trip: NewTrip, session: SessionDep) -> TripOut:
    trip = session.get(Trip, trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")

    trip.name = updated_trip.name
    trip.destination = updated_trip.destination
    trip.start_date = updated_trip.start_date
    trip.end_date = updated_trip.end_date
    session.commit()

    return TripOut(
        id=trip.id,
        name=trip.name,
        destination=trip.destination,
        start_date=trip.start_date,
        end_date=trip.end_date,
    )
