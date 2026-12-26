"""API endpoints and application entry point."""

from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

import services
from db import Base, engine, get_db
from models import Event
from schemas import EventCreate, EventResponse, EventUpdate


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create missing tables when the app starts."""
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(title="Corporate Event Management API", lifespan=lifespan)

DbSession = Annotated[AsyncSession, Depends(get_db)]


async def find_event(event_id: int, db: DbSession) -> Event:
    """Return the event, or respond with 404 if it does not exist."""
    event = await services.get_event(db, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    return event


FoundEvent = Annotated[Event, Depends(find_event)]


@app.post("/events", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(data: EventCreate, db: DbSession) -> Event:
    """Create a new event."""
    return await services.create_event(db, data)


@app.get("/events", response_model=list[EventResponse])
async def list_events(db: DbSession) -> Sequence[Event]:
    """Retrieve all events."""
    return await services.get_events(db)


@app.get("/events/{event_id}", response_model=EventResponse)
async def read_event(event: FoundEvent) -> Event:
    """Retrieve a specific event."""
    return event


@app.put("/events/{event_id}", response_model=EventResponse)
async def update_event(data: EventUpdate, event: FoundEvent, db: DbSession) -> Event:
    """Update an existing event."""
    return await services.update_event(db, event, data)


@app.delete("/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(event: FoundEvent, db: DbSession) -> None:
    """Delete an event."""
    await services.delete_event(db, event)