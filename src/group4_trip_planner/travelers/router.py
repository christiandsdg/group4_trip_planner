from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from group4_trip_planner import db
from group4_trip_planner.travelers.models import Traveler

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
