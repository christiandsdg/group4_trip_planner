from datetime import date
from decimal import Decimal

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from group4_trip_planner.db import Base, Money


class Expense(Base):
    __tablename__ = "expenses"
    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"))
    paid_by_traveler_id: Mapped[int] = mapped_column(ForeignKey("travelers.id"))
    description: Mapped[str]
    amount: Mapped[Decimal] = mapped_column(Money)
    expense_date: Mapped[date]
    