from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from group4_trip_planner.bookings.router import router as bookings_router
from group4_trip_planner.budgets.router import router as budgets_router
from group4_trip_planner.currency.router import router as currency_router
from group4_trip_planner.db import Base, engine
from group4_trip_planner.expenses.router import router as expenses_router
from group4_trip_planner.travelers.router import router as travelers_router
from group4_trip_planner.trips.router import router as trips_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Trip Planner", lifespan=lifespan)

app.include_router(budgets_router)
app.include_router(expenses_router)
app.include_router(currency_router)
app.include_router(bookings_router)
app.include_router(trips_router)
app.include_router(travelers_router)

app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
