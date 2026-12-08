from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from group4_trip_planner import ai, db
from group4_trip_planner.expenses.models import Expense
from group4_trip_planner.travelers.models import Traveler
from group4_trip_planner.trips.models import Trip, TripTraveler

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


# ---------- Settle-up: who owes whom ----------


def split_equally(
    traveler_ids: list[int], expenses: list[tuple[int, int]]
) -> tuple[dict[int, int], dict[int, int]]:
    """What each traveler paid and their equal share, in cents.

    expenses are (payer id, amount in cents) pairs. A payer who isn't in
    traveler_ids still counts. Leftover cents go to the first travelers by id,
    one each, so the shares always add up to exactly what was spent.
    """
    people = sorted(set(traveler_ids) | {payer for payer, _ in expenses})
    paid = dict.fromkeys(people, 0)
    share = dict.fromkeys(people, 0)
    for payer, cents in expenses:
        paid[payer] += cents
        each, leftover = divmod(cents, len(people))
        for position, person in enumerate(people):
            share[person] += each + (1 if position < leftover else 0)
    return paid, share


def settle(net: dict[int, int]) -> list[tuple[int, int, int]]:
    """The payments that bring every balance to zero: (from id, to id, cents).

    net is paid minus share per traveler, in cents: positive means they are
    owed money, negative means they owe. The biggest debt is matched with the
    biggest credit first, until nobody owes anything.
    """
    owing = sorted(([p, -c] for p, c in net.items() if c < 0), key=lambda x: -x[1])
    owed = sorted(([p, c] for p, c in net.items() if c > 0), key=lambda x: -x[1])
    payments = []
    i = j = 0
    while i < len(owing) and j < len(owed):
        cents = min(owing[i][1], owed[j][1])
        payments.append((owing[i][0], owed[j][0], cents))
        owing[i][1] -= cents
        owed[j][1] -= cents
        if owing[i][1] == 0:
            i += 1
        if owed[j][1] == 0:
            j += 1
    return payments


def to_money(cents: int) -> Decimal:
    """Whole cents as a Decimal with 2 decimals, e.g. 1250 -> 12.50."""
    return (Decimal(cents) / 100).quantize(Decimal("0.01"))


class TravelerBalance(BaseModel):
    """One traveler's position: positive net means they are owed money."""

    traveler_id: int
    name: str
    paid: Decimal
    share: Decimal
    net: Decimal


class Payment(BaseModel):
    """One payment that helps settle the trip."""

    from_traveler_id: int
    to_traveler_id: int
    amount: Decimal


class SettleUp(BaseModel):
    """The calculated result: balances and the payments that settle them."""

    trip_id: int
    total_spent: Decimal
    balances: list[TravelerBalance]
    payments: list[Payment]


# Declared before "/{expense_id}", otherwise "balances" is read as an id.
@router.get("/balances")
def get_balances(trip_id: int, session: SessionDep) -> SettleUp:
    if session.get(Trip, trip_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trip not found")

    traveler_ids = session.scalars(
        select(TripTraveler.traveler_id).where(TripTraveler.trip_id == trip_id)
    ).all()
    expenses = session.scalars(select(Expense).where(Expense.trip_id == trip_id)).all()
    paid, share = split_equally(
        list(traveler_ids),
        [(e.paid_by_traveler_id, int(e.amount * 100)) for e in expenses],
    )
    net = {person: paid[person] - share[person] for person in paid}

    balances = []
    for person in paid:
        traveler = session.get(Traveler, person)
        balances.append(
            TravelerBalance(
                traveler_id=person,
                name=traveler.name if traveler else "Unknown traveler",
                paid=to_money(paid[person]),
                share=to_money(share[person]),
                net=to_money(net[person]),
            )
        )

    return SettleUp(
        trip_id=trip_id,
        total_spent=to_money(sum(paid.values())),
        balances=balances,
        payments=[
            Payment(from_traveler_id=d, to_traveler_id=c, amount=to_money(cents))
            for d, c, cents in settle(net)
        ],
    )


# ---------- AI summary of the settle-up ----------


class AiSummary(BaseModel):
    """A plain-language summary of a trip's expenses, written by the AI."""

    trip_id: int
    summary: str


def describe_settle_up(trip: Trip, result: SettleUp) -> str:
    """The settle-up result as short text for the AI: our numbers, not its own."""
    names = {b.traveler_id: b.name for b in result.balances}
    lines = [
        f"Trip: {trip.name} to {trip.destination}",
        f"Total spent: {result.total_spent} EUR",
        "Per traveler (paid, equal share, net; positive net means they are owed):",
    ]
    lines += [f"- {b.name}: {b.paid}, {b.share}, {b.net}" for b in result.balances]
    lines.append("Payments that settle the trip:")
    if result.payments:
        lines += [
            f"- {names[p.from_traveler_id]} pays {names[p.to_traveler_id]} {p.amount}"
            for p in result.payments
        ]
    else:
        lines.append("- none, everyone is even")
    return "\n".join(lines)


# Declared before "/{expense_id}", otherwise "summary" is read as an id.
@router.get("/summary")
def get_ai_summary(trip_id: int, session: SessionDep) -> AiSummary:
    result = get_balances(trip_id, session)  # also returns 404 for an unknown trip
    trip = session.get(Trip, trip_id)
    return AiSummary(
        trip_id=trip_id, summary=ai.summarize(describe_settle_up(trip, result))
    )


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
