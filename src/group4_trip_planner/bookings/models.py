from decimal import Decimal

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from group4_trip_planner.db import Base, Money


class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"))
    type: Mapped[str]
    description: Mapped[str]
    cost: Mapped[Decimal] = mapped_column(Money)
