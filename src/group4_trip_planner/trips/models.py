from datetime import date

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from group4_trip_planner.db import Base


class Trip(Base):
    __tablename__ = "trips"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    destination: Mapped[str]
    start_date: Mapped[date]
    end_date: Mapped[date]


class TripTraveler(Base):
    __tablename__ = "trip_travelers"
    __table_args__ = (UniqueConstraint("trip_id", "traveler_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"))
    # becomes ForeignKey("travelers.id") once Travelers is merged
    traveler_id: Mapped[int]
