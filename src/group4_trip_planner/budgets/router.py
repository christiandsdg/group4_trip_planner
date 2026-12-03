from collections.abc import Iterator
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from group4_trip_planner import db
from group4_trip_planner.bookings.models import Booking
from group4_trip_planner.budgets.models import Budget
from group4_trip_planner.expenses.models import Expense
from group4_trip_planner.trips.models import Trip

router = APIRouter(prefix="/api/budgets", tags=["budgets"])


def get_session() -> Iterator[Session]:
    """One database session per request, closed when the response is sent."""
    with db.get_session() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


class NewBudget(BaseModel):
    """What the client sends to create a budget."""

    trip_id: int
    limit_amount: Decimal = Field(gt=0, decimal_places=2)


class BudgetOut(NewBudget):
    """What the API returns: a stored budget, with its id."""

    id: int


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_budget(new_budget: NewBudget, session: SessionDep) -> BudgetOut:
    if session.get(Trip, new_budget.trip_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trip not found")
    budget = Budget(trip_id=new_budget.trip_id, limit_amount=new_budget.limit_amount)
    session.add(budget)
    session.commit()
    return BudgetOut(
        id=budget.id, trip_id=budget.trip_id, limit_amount=budget.limit_amount
    )


@router.get("/")
def list_budgets(session: SessionDep) -> list[BudgetOut]:
    budgets = session.scalars(select(Budget).order_by(Budget.id)).all()
    return [
        BudgetOut(id=b.id, trip_id=b.trip_id, limit_amount=b.limit_amount)
        for b in budgets
    ]


class BudgetSummary(BaseModel):
    """The calculated result: how much of the budget is left."""

    budget_id: int
    trip_id: int
    limit_amount: Decimal
    bookings_total: Decimal
    expenses_total: Decimal
    left: Decimal
    over_budget: bool


def find_budget(session: Session, budget_id: int) -> Budget:
    """The budget with this id, or a 404 if there is none."""
    budget = session.get(Budget, budget_id)
    if budget is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Budget not found")
    return budget


@router.get("/{budget_id}")
def get_budget(budget_id: int, session: SessionDep) -> BudgetOut:
    b = find_budget(session, budget_id)
    return BudgetOut(id=b.id, trip_id=b.trip_id, limit_amount=b.limit_amount)


@router.put("/{budget_id}")
def update_budget(
    budget_id: int, changed_budget: NewBudget, session: SessionDep
) -> BudgetOut:
    b = find_budget(session, budget_id)
    if session.get(Trip, changed_budget.trip_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trip not found")
    b.trip_id = changed_budget.trip_id
    b.limit_amount = changed_budget.limit_amount
    session.commit()
    return BudgetOut(id=b.id, trip_id=b.trip_id, limit_amount=b.limit_amount)


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_budget(budget_id: int, session: SessionDep) -> None:
    b = find_budget(session, budget_id)
    session.delete(b)
    session.commit()


@router.get("/{budget_id}/summary")
def get_budget_summary(budget_id: int, session: SessionDep) -> BudgetSummary:
    b = find_budget(session, budget_id)

    bookings = session.scalars(select(Booking).where(Booking.trip_id == b.trip_id))
    bookings_total = sum((booking.cost for booking in bookings), Decimal("0.00"))

    expenses = session.scalars(select(Expense).where(Expense.trip_id == b.trip_id))
    expenses_total = sum((expense.amount for expense in expenses), Decimal("0.00"))

    left = b.limit_amount - bookings_total - expenses_total
    return BudgetSummary(
        budget_id=b.id,
        trip_id=b.trip_id,
        limit_amount=b.limit_amount,
        bookings_total=bookings_total,
        expenses_total=expenses_total,
        left=left,
        over_budget=left < 0,
    )
