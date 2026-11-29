from collections.abc import Iterator
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from group4_trip_planner import db
from group4_trip_planner.budgets.models import Budget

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
