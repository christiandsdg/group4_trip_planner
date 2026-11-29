from decimal import Decimal

from sqlalchemy.orm import Mapped, mapped_column

from group4_trip_planner.db import Base, Money


class Budget(Base):
    __tablename__ = "budgets"
    id: Mapped[int] = mapped_column(primary_key=True)
    # becomes ForeignKey("trips.id") once the Trips module is merged
    trip_id: Mapped[int]
    limit_amount: Mapped[Decimal] = mapped_column(Money)
