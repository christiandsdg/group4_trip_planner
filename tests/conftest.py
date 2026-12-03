"""Fixtures shared by all the tests."""

import os

# db.py needs a DATABASE_URL to be imported; the tests use their own database.
os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from group4_trip_planner.db import Base


@pytest.fixture
def session():
    """An empty database in memory, new for each test."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
