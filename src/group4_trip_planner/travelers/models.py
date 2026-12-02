from sqlalchemy.orm import Mapped, mapped_column

from group4_trip_planner.db import Base


class Traveler(Base):
    __tablename__ = "travelers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
