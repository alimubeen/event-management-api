"""Business logic and database operations."""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Event
from schemas import EventCreate, EventUpdate


async def create_event(db: AsyncSession, data: EventCreate) -> Event:
    """Save a new event and return it."""
    event = Event(**data.model_dump())
    db.add(event)
    await db.commit()
    await db.refresh(event)  # load the new ID from the database
    return event


async def get_events(db: AsyncSession) -> Sequence[Event]:
    """Return all events, ordered by ID."""
    result = await db.scalars(select(Event).order_by(Event.id))
    return result.all()


async def get_event(db: AsyncSession, event_id: int) -> Event | None:
    """Return one event, or None if it does not exist."""
    return await db.get(Event, event_id)


async def update_event(db: AsyncSession, event: Event, data: EventUpdate) -> Event:
    """Replace the fields of an existing event."""
    for field, value in data.model_dump().items():
        setattr(event, field, value)
    await db.commit()
    await db.refresh(event)
    return event


async def delete_event(db: AsyncSession, event: Event) -> None:
    """Remove an event from the database."""
    await db.delete(event)
    await db.commit()