import os
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import Integer, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.types import TypeDecorator

DATABASE_URL = os.environ.get("DATABASE_URL")
if DATABASE_URL is None:
    raise RuntimeError(
        "DATABASE_URL is not set: copy .env.example to .env "
        "and start the app with --env-file .env"
    )

engine = create_engine(DATABASE_URL)


class Base(DeclarativeBase):
    pass


class Money(TypeDecorator):
    """Stores a Decimal as whole cents in an integer column."""

    impl = Integer
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        rounded = Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return int(rounded * 100)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return (Decimal(value) / 100).quantize(Decimal("0.01"))


get_session = sessionmaker(engine)
