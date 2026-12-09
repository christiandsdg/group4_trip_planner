from collections.abc import Iterator
from datetime import date
from typing import Annotated, Self

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from group4_trip_planner import db
from group4_trip_planner.bookings.models import Booking
from group4_trip_planner.budgets.models import Budget
from group4_trip_planner.expenses.models import Expense
from group4_trip_planner.travelers.models import Traveler
from group4_trip_planner.trips.models import Trip, TripTraveler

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


class TripTravelerOut(BaseModel):
    """Details of a traveler on a trip."""

    id: int
    name: str
    email: str


@router.get("/{trip_id}/travelers")
def list_trip_travelers(trip_id: int, session: SessionDep) -> list[TripTravelerOut]:
    trip = session.get(Trip, trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")

    travelers = session.scalars(
        select(Traveler)
        .join(TripTraveler, TripTraveler.traveler_id == Traveler.id)
        .where(TripTraveler.trip_id == trip_id)
        .order_by(Traveler.id)
    ).all()

    return [
        TripTravelerOut(
            id=traveler.id,
            name=traveler.name,
            email=traveler.email,
        )
        for traveler in travelers
    ]


@router.post("/{trip_id}/travelers", status_code=status.HTTP_201_CREATED)
def add_trip_traveler(
    trip_id: int, new_member: AddTripTraveler, session: SessionDep
) -> TripTravelerOut:
    trip = session.get(Trip, trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")

    traveler = session.get(Traveler, new_member.traveler_id)
    if traveler is None:
        raise HTTPException(status_code=404, detail="Traveler not found")

    membership_query = select(TripTraveler).where(
        TripTraveler.trip_id == trip_id,
        TripTraveler.traveler_id == new_member.traveler_id,
    )
    if session.scalar(membership_query) is not None:
        raise HTTPException(status_code=409, detail="Traveler is already on this trip")

    membership = TripTraveler(
        trip_id=trip_id,
        traveler_id=new_member.traveler_id,
    )
    session.add(membership)

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        if session.scalar(membership_query) is not None:
            raise HTTPException(
                status_code=409,
                detail="Traveler is already on this trip",
            ) from None
        raise

    return TripTravelerOut(
        id=traveler.id,
        name=traveler.name,
        email=traveler.email,
    )


@router.delete("/{trip_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_trip(trip_id: int, session: SessionDep) -> Response:
    trip = session.get(Trip, trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")

    for model in (Booking, Budget, Expense):
        related_id = session.scalar(
            select(model.id).where(model.trip_id == trip_id).limit(1)
        )
        if related_id is not None:
            raise HTTPException(
                status_code=409,
                detail="Remove this trip's bookings, budgets and expenses first",
            )

    try:
        session.execute(delete(TripTraveler).where(TripTraveler.trip_id == trip_id))
        session.delete(trip)
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Trip could not be deleted because related records exist",
        ) from None

    return Response(status_code=status.HTTP_204_NO_CONTENT)
