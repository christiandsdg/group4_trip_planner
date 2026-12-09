from collections.abc import Iterator
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from group4_trip_planner import db
from group4_trip_planner.expenses.models import Expense
from group4_trip_planner.travelers.models import Traveler
from group4_trip_planner.trips.models import TripTraveler

router = APIRouter(prefix="/api/travelers", tags=["travelers"])


def get_session() -> Iterator[Session]:
    """One database session per request."""
    with db.get_session() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


class NewTraveler(BaseModel):
    """What the client sends to create a traveler."""

    name: str = Field(min_length=1)
    email: str = Field(min_length=3)

    @field_validator("name")
    @classmethod
    def reject_blank_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Must not be blank")
        return value

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str) -> str:
        value = value.strip().lower()
        local_part, at, domain = value.partition("@")
        if not at or not local_part or "." not in domain or "@" in domain:
            raise ValueError("Must be a valid email address")
        return value


class TravelerOut(NewTraveler):
    """What the API returns: a stored traveler with its ID."""

    id: int


class TravelerSummary(BaseModel):
    """Calculated information about a traveler."""

    traveler_id: int
    name: str
    trips_count: int
    total_paid: Decimal


def find_traveler(session: Session, traveler_id: int) -> Traveler:
    """The traveler with this ID, or a 404 if there is none."""
    traveler = session.get(Traveler, traveler_id)
    if traveler is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Traveler not found",
        )
    return traveler


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_traveler(new_traveler: NewTraveler, session: SessionDep) -> TravelerOut:
    traveler = Traveler(name=new_traveler.name, email=new_traveler.email)
    session.add(traveler)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A traveler with this email already exists.",
        ) from exc

    return TravelerOut(id=traveler.id, name=traveler.name, email=traveler.email)


@router.get("/")
def list_travelers(session: SessionDep) -> list[TravelerOut]:
    travelers = session.scalars(select(Traveler).order_by(Traveler.id)).all()
    return [
        TravelerOut(id=traveler.id, name=traveler.name, email=traveler.email)
        for traveler in travelers
    ]


@router.get("/{traveler_id}")
def get_traveler(traveler_id: int, session: SessionDep) -> TravelerOut:
    traveler = find_traveler(session, traveler_id)
    return TravelerOut(id=traveler.id, name=traveler.name, email=traveler.email)


@router.get("/{traveler_id}/summary")
def get_traveler_summary(traveler_id: int, session: SessionDep) -> TravelerSummary:
    traveler = find_traveler(session, traveler_id)

    trips = session.scalars(
        select(TripTraveler).where(TripTraveler.traveler_id == traveler_id)
    ).all()
    expenses = session.scalars(
        select(Expense).where(Expense.paid_by_traveler_id == traveler_id)
    ).all()

    return TravelerSummary(
        traveler_id=traveler.id,
        name=traveler.name,
        trips_count=len(trips),
        total_paid=sum((expense.amount for expense in expenses), Decimal("0.00")),
    )


@router.put("/{traveler_id}")
def update_traveler(
    traveler_id: int, updated_traveler: NewTraveler, session: SessionDep
) -> TravelerOut:
    traveler = find_traveler(session, traveler_id)
    traveler.name = updated_traveler.name
    traveler.email = updated_traveler.email
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A traveler with this email already exists.",
        ) from exc

    return TravelerOut(id=traveler.id, name=traveler.name, email=traveler.email)


@router.delete("/{traveler_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_traveler(traveler_id: int, session: SessionDep) -> Response:
    traveler = find_traveler(session, traveler_id)

    paid_expense_id = session.scalar(
        select(Expense.id).where(Expense.paid_by_traveler_id == traveler_id).limit(1)
    )
    trip_id = session.scalar(
        select(TripTraveler.id).where(TripTraveler.traveler_id == traveler_id).limit(1)
    )
    if paid_expense_id is not None or trip_id is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Remove this traveler's expenses and trips first",
        )

    session.delete(traveler)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
