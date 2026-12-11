from collections.abc import Iterator
from decimal import Decimal
from typing import Annotated, Self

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
    def currencies_must_differ(self) -> Self:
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


@router.get("/{rate_id}")
def get_exchange_rate(rate_id: int, session: SessionDep) -> ExchangeRateOut:
    rate = session.get(ExchangeRate, rate_id)

    if rate is None:
        raise HTTPException(
            status_code=404,
            detail="Exchange rate not found.",
        )

    return ExchangeRateOut(
        id=rate.id,
        from_currency=rate.from_currency,
        to_currency=rate.to_currency,
        rate=rate.rate,
    )


@router.put("/{rate_id}")
def update_exchange_rate(
    rate_id: int,
    new_rate: NewExchangeRate,
    session: SessionDep,
) -> ExchangeRateOut:
    rate = session.get(ExchangeRate, rate_id)

    if rate is None:
        raise HTTPException(
            status_code=404,
            detail="Exchange rate not found.",
        )

    rate.from_currency = new_rate.from_currency
    rate.to_currency = new_rate.to_currency
    rate.rate = new_rate.rate

    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="An exchange rate for this currency pair already exists.",
        ) from exc

    return ExchangeRateOut(
        id=rate.id,
        from_currency=rate.from_currency,
        to_currency=rate.to_currency,
        rate=rate.rate,
    )


@router.delete("/{rate_id}", status_code=204)
def delete_exchange_rate(rate_id: int, session: SessionDep) -> None:
    rate = session.get(ExchangeRate, rate_id)

    if rate is None:
        raise HTTPException(
            status_code=404,
            detail="Exchange rate not found.",
        )

    session.delete(rate)
    session.commit()


class CurrencyConversion(BaseModel):
    amount: Decimal = Field(gt=0)
    from_currency: str = Field(min_length=3, max_length=3)
    to_currency: str = Field(min_length=3, max_length=3)


class ConversionResult(BaseModel):
    """What the API returns after converting a currency."""

    amount: Decimal
    from_currency: str
    to_currency: str
    rate: Decimal
    converted_amount: Decimal


@router.post("/convert")
def convert_currency(
    conversion: CurrencyConversion,
    session: SessionDep,
) -> ConversionResult:
    from_currency = conversion.from_currency.upper()
    to_currency = conversion.to_currency.upper()

    if from_currency == to_currency:
        rate = Decimal(1)
    else:
        exchange_rate = session.scalar(
            select(ExchangeRate).where(
                ExchangeRate.from_currency == from_currency,
                ExchangeRate.to_currency == to_currency,
            )
        )

        if exchange_rate is not None:
            rate = exchange_rate.rate
        else:
            reverse_rate = session.scalar(
                select(ExchangeRate).where(
                    ExchangeRate.from_currency == to_currency,
                    ExchangeRate.to_currency == from_currency,
                )
            )

            if reverse_rate is None:
                raise HTTPException(
                    status_code=404,
                    detail="Exchange rate not found.",
                )

            rate = Decimal(1) / reverse_rate.rate

    converted_amount = (conversion.amount * rate).quantize(Decimal("0.01"))

    return ConversionResult(
        amount=conversion.amount,
        from_currency=from_currency,
        to_currency=to_currency,
        rate=rate,
        converted_amount=converted_amount,
    )
