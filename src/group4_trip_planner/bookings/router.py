from collections.abc import Iterator
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from group4_trip_planner import db
from group4_trip_planner.bookings.models import Booking
from group4_trip_planner.trips.models import Trip

router = APIRouter(prefix="/api/bookings", tags=["bookings"])

BookingType = Literal["flight", "hotel", "activity", "transport"]


def get_session() -> Iterator[Session]:
    """One database session per request, closed when the response is sent."""
    with db.get_session() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


class NewBooking(BaseModel):
    """What the client sends to create a booking."""

    trip_id: int
    type: BookingType
    description: str = Field(min_length=1, max_length=200)
    cost: Decimal = Field(gt=0, decimal_places=2)


class BookingOut(NewBooking):
    """What the API returns: a stored booking, with its id."""

    id: int


def to_out(booking: Booking) -> BookingOut:
    """Turn a database row into the API's response model."""
    return BookingOut(
        id=booking.id,
        trip_id=booking.trip_id,
        type=booking.type,
        description=booking.description,
        cost=booking.cost,
    )


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_booking(new_booking: NewBooking, session: SessionDep) -> BookingOut:
    if session.get(Trip, new_booking.trip_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trip not found")
    booking = Booking(
        trip_id=new_booking.trip_id,
        type=new_booking.type,
        description=new_booking.description,
        cost=new_booking.cost,
    )
    session.add(booking)
    session.commit()
    return to_out(booking)


@router.get("/")
def list_bookings(session: SessionDep) -> list[BookingOut]:
    bookings = session.scalars(select(Booking).order_by(Booking.id)).all()
    return [to_out(b) for b in bookings]
