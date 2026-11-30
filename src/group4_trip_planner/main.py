from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from group4_trip_planner.budgets.router import router as budgets_router
from group4_trip_planner.db import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Trip Planner", lifespan=lifespan)
app.include_router(budgets_router)
