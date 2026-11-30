from collections.abc import Iterator
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from group4_trip_planner import db
from group4_trip_planner.currency.models import ExchangeRate

router = APIRouter(prefix="/api/currency", tags=["currency"])


def get_session() -> Iterator[Session]:
    """One database session per request, closed when the response is sent."""
    with db.get_session() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


class NewExchangeRate(BaseModel):
    """What the client sends to create an exchange rate."""

    from_currency: str = Field(min_length=3, max_length=3)
    to_currency: str = Field(min_length=3, max_length=3)
    rate: Decimal = Field(gt=0, max_digits=12, decimal_places=6)

    @field_validator("from_currency", "to_currency")
    @classmethod
    def normalize_currency_code(cls, value: str) -> str:
        value = value.upper()
        if not value.isascii() or not value.isalpha():
            raise ValueError("Currency codes must contain three letters.")
        return value

    @model_validator(mode="after")
    def currencies_must_differ(self) -> "NewExchangeRate":
        if self.from_currency == self.to_currency:
            raise ValueError("The currencies must be different.")
        return self


class ExchangeRateOut(NewExchangeRate):
    """What the API returns: a stored exchange rate, with its id."""

    id: int


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_exchange_rate(
    new_rate: NewExchangeRate, session: SessionDep
) -> ExchangeRateOut:
    exchange_rate = ExchangeRate(
        from_currency=new_rate.from_currency,
        to_currency=new_rate.to_currency,
        rate=new_rate.rate,
    )
    session.add(exchange_rate)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An exchange rate for this currency pair already exists.",
        ) from exc

    return ExchangeRateOut(
        id=exchange_rate.id,
        from_currency=exchange_rate.from_currency,
        to_currency=exchange_rate.to_currency,
        rate=exchange_rate.rate,
    )


@router.get("/")
def list_exchange_rates(session: SessionDep) -> list[ExchangeRateOut]:
    rates = session.scalars(select(ExchangeRate).order_by(ExchangeRate.id)).all()
    return [
        ExchangeRateOut(
            id=rate.id,
            from_currency=rate.from_currency,
            to_currency=rate.to_currency,
            rate=rate.rate,
        )
        for rate in rates
    ]
