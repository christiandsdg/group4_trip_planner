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
    """What the client sends to create or update a booking."""

    trip_id: int
    type: BookingType
    description: str = Field(min_length=1, max_length=200)
    cost: Decimal = Field(gt=0, decimal_places=2)


class BookingOut(NewBooking):
    """What the API returns: a stored booking, with its id."""

    id: int


class BookingSummary(BaseModel):
    """The calculated result: what has been booked for a trip, in total and per type."""

    trip_id: int
    total_cost: Decimal
    by_type: dict[str, Decimal]
    count: int


def to_out(booking: Booking) -> BookingOut:
    """Turn a database row into the API's response model."""
    return BookingOut(
        id=booking.id,
        trip_id=booking.trip_id,
        type=booking.type,
        description=booking.description,
        cost=booking.cost,
    )


def check_trip(session: Session, trip_id: int) -> None:
    """A 404 if there is no trip with this id."""
    if session.get(Trip, trip_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trip not found")


def find_booking(session: Session, booking_id: int) -> Booking:
    """The booking with this id, or a 404 if there is none."""
    booking = session.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    return booking


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_booking(new_booking: NewBooking, session: SessionDep) -> BookingOut:
    check_trip(session, new_booking.trip_id)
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
def list_bookings(session: SessionDep, trip_id: int | None = None) -> list[BookingOut]:
    """All the bookings, or only one trip's with ?trip_id=."""
    query = select(Booking).order_by(Booking.id)
    if trip_id is not None:
        query = query.where(Booking.trip_id == trip_id)
    bookings = session.scalars(query).all()
    return [to_out(b) for b in bookings]


# Declared before "/{booking_id}", otherwise "summary" is read as an id.
@router.get("/summary")
def get_bookings_summary(trip_id: int, session: SessionDep) -> BookingSummary:
    check_trip(session, trip_id)
    by_type = {
        "flight": Decimal("0.00"),
        "hotel": Decimal("0.00"),
        "activity": Decimal("0.00"),
        "transport": Decimal("0.00"),
    }
    bookings = session.scalars(select(Booking).where(Booking.trip_id == trip_id)).all()
    for booking in bookings:
        by_type[booking.type] += booking.cost
    return BookingSummary(
        trip_id=trip_id,
        total_cost=sum(by_type.values(), Decimal("0.00")),
        by_type=by_type,
        count=len(bookings),
    )


@router.get("/{booking_id}")
def get_booking(booking_id: int, session: SessionDep) -> BookingOut:
    return to_out(find_booking(session, booking_id))


@router.put("/{booking_id}")
def update_booking(
    booking_id: int, changed_booking: NewBooking, session: SessionDep
) -> BookingOut:
    booking = find_booking(session, booking_id)
    check_trip(session, changed_booking.trip_id)
    booking.trip_id = changed_booking.trip_id
    booking.type = changed_booking.type
    booking.description = changed_booking.description
    booking.cost = changed_booking.cost
    session.commit()
    return to_out(booking)


@router.delete("/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_booking(booking_id: int, session: SessionDep) -> None:
    booking = find_booking(session, booking_id)
    session.delete(booking)
    session.commit()
