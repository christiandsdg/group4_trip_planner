from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Mapped, mapped_column

from group4_trip_planner.db import Base, Money


class Expense(Base):
    __tablename__ = "expenses"
    id: Mapped[int] = mapped_column(primary_key=True)
    # becomes ForeignKey("trips.id") once the Trips module is merged
    trip_id: Mapped[int]
    # becomes ForeignKey("travelers.id") once the Travelers module is merged
    paid_by_traveler_id: Mapped[int]
    description: Mapped[str]
    amount: Mapped[Decimal] = mapped_column(Money)
    expense_date: Mapped[date]
