from decimal import Decimal

from sqlalchemy.orm import Mapped, mapped_column

from group4_trip_planner.db import Base, Money


class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[int] = mapped_column(primary_key=True)
    # becomes ForeignKey("trips.id") once the Trips module is merged
    trip_id: Mapped[int]
    type: Mapped[str]
    description: Mapped[str]
    cost: Mapped[Decimal] = mapped_column(Money)
