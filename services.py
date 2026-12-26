"""Business logic and database operations."""

from collections.abc import Sequence
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from auth import hash_password, verify_password
from models import Event, Registration, User
from schemas import EventCreate, EventUpdate, RegistrationCreate, UserCreate


class EventNotFoundError(Exception):
    """The event does not exist."""


class RegistrationConflictError(Exception):
    """The registration breaks a business rule."""


class UsernameTakenError(Exception):
    """The username is already in use."""


async def create_event(db: AsyncSession, data: EventCreate) -> Event:
    """Save a new event and return it."""
    event = Event(**data.model_dump())
    db.add(event)
    await db.commit()
    await db.refresh(event)  # load the new ID from the database
    return event


async def get_events(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 10,
    title: str | None = None,
    event_date: date | None = None,
) -> Sequence[Event]:
    """Return events, with optional filters and pagination."""
    query = select(Event)
    if title:
        # Case-insensitive partial match
        query = query.where(Event.title.icontains(title, autoescape=True))
    if event_date:
        query = query.where(Event.event_date == event_date)
    result = await db.scalars(query.order_by(Event.id).offset(skip).limit(limit))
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


async def register(db: AsyncSession, event_id: int, data: RegistrationCreate) -> Registration:
    """Register an employee after checking all the rules."""
    # Lock the event row so two people cannot take the last seat together
    event = await db.get(Event, event_id, with_for_update=True)
    if event is None:
        raise EventNotFoundError("Event not found")

    duplicate = await db.scalar(
        select(Registration).where(
            Registration.event_id == event_id,
            Registration.employee_email == data.employee_email,
        )
    )
    if duplicate:
        raise RegistrationConflictError("This email is already registered")

    count = await db.scalar(
        select(func.count()).select_from(Registration).where(Registration.event_id == event_id)
    )
    if count >= event.max_capacity:
        raise RegistrationConflictError("Event is full")

    registration = Registration(event_id=event_id, **data.model_dump())
    db.add(registration)
    await db.commit()
    await db.refresh(registration)
    return registration


async def get_registrations(db: AsyncSession, event_id: int) -> Sequence[Registration]:
    """Return all registrations of one event."""
    query = select(Registration).where(Registration.event_id == event_id)
    result = await db.scalars(query.order_by(Registration.id))
    return result.all()


async def cancel_registration(db: AsyncSession, registration_id: int) -> bool:
    """Delete a registration. Return False if it does not exist."""
    registration = await db.get(Registration, registration_id)
    if registration is None:
        return False
    await db.delete(registration)
    await db.commit()
    return True


async def create_user(db: AsyncSession, data: UserCreate) -> User:
    """Create an account with a hashed password."""
    existing = await db.scalar(select(User).where(User.username == data.username))
    if existing:
        raise UsernameTakenError("Username already exists")
    user = User(username=data.username, hashed_password=hash_password(data.password))
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def authenticate(db: AsyncSession, username: str, password: str) -> User | None:
    """Return the user if the username and password are correct."""
    user = await db.scalar(select(User).where(User.username == username))
    if user is None or not verify_password(password, user.hashed_password):
        return None
    return user