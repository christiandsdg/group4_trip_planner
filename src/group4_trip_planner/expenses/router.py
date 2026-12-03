from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from group4_trip_planner import db
from group4_trip_planner.expenses.models import Expense
from group4_trip_planner.travelers.models import Traveler
from group4_trip_planner.trips.models import Trip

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


def find_expense(session: Session, expense_id: int) -> Expense:
    """The expense with this id, or a 404 if there is none."""
    expense = session.get(Expense, expense_id)
    if expense is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Expense not found")
    return expense


def check_trip_and_traveler(session: Session, data: NewExpense) -> None:
    """A 404 if the trip or the traveler who paid doesn't exist."""
    if session.get(Trip, data.trip_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trip not found")
    if session.get(Traveler, data.paid_by_traveler_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Traveler not found")


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_expense(new_expense: NewExpense, session: SessionDep) -> ExpenseOut:
    check_trip_and_traveler(session, new_expense)
    expense = Expense(**new_expense.model_dump())
    session.add(expense)
    session.commit()
    return to_out(expense)


@router.get("/")
def list_expenses(session: SessionDep) -> list[ExpenseOut]:
    expenses = session.scalars(select(Expense).order_by(Expense.id)).all()
    return [to_out(e) for e in expenses]


@router.get("/{expense_id}")
def get_expense(expense_id: int, session: SessionDep) -> ExpenseOut:
    return to_out(find_expense(session, expense_id))


@router.put("/{expense_id}")
def update_expense(
    expense_id: int, changed_expense: NewExpense, session: SessionDep
) -> ExpenseOut:
    expense = find_expense(session, expense_id)
    check_trip_and_traveler(session, changed_expense)
    expense.trip_id = changed_expense.trip_id
    expense.paid_by_traveler_id = changed_expense.paid_by_traveler_id
    expense.description = changed_expense.description
    expense.amount = changed_expense.amount
    expense.expense_date = changed_expense.expense_date
    session.commit()
    return to_out(expense)


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(expense_id: int, session: SessionDep) -> None:
    expense = find_expense(session, expense_id)
    session.delete(expense)
    session.commit()
    