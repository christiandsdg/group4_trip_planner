from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from group4_trip_planner import db
from group4_trip_planner.expenses.models import Expense

router = APIRouter(prefix="/api/expenses", tags=["expenses"])


def get_session() -> Iterator[Session]:
    """One database session per request, closed when the response is sent."""
    with db.get_session() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


class NewExpense(BaseModel):
    """What the client sends to create an expense."""

    trip_id: int
    paid_by_traveler_id: int
    description: str = Field(min_length=1, max_length=200)
    amount: Decimal = Field(gt=0, decimal_places=2)
    expense_date: date


class ExpenseOut(NewExpense):
    """What the API returns: a stored expense, with its id."""

    id: int


def to_out(expense: Expense) -> ExpenseOut:
    """Turn a database row into the API's response model."""
    return ExpenseOut(
        id=expense.id,
        trip_id=expense.trip_id,
        paid_by_traveler_id=expense.paid_by_traveler_id,
        description=expense.description,
        amount=expense.amount,
        expense_date=expense.expense_date,
    )


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_expense(new_expense: NewExpense, session: SessionDep) -> ExpenseOut:
    expense = Expense(**new_expense.model_dump())
    session.add(expense)
    session.commit()
    return to_out(expense)


@router.get("/")
def list_expenses(session: SessionDep) -> list[ExpenseOut]:
    expenses = session.scalars(select(Expense).order_by(Expense.id)).all()
    return [to_out(e) for e in expenses]
