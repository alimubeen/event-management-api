"""API endpoints and application entry point."""
from fastapi.staticfiles import StaticFiles
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

import services
from auth import create_access_token, get_current_user
from db import Base, engine, get_db
from models import Event, Registration, User
from schemas import (
    EventCreate,
    EventResponse,
    EventUpdate,
    RegistrationCreate,
    RegistrationResponse,
    Token,
    UserCreate,
    UserResponse,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create missing tables when the app starts."""
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(title="Corporate Event Management API", lifespan=lifespan)

DbSession = Annotated[AsyncSession, Depends(get_db)]
# Add this to any route that needs a logged-in user
LoginRequired = [Depends(get_current_user)]


async def find_event(event_id: int, db: DbSession) -> Event:
    """Return the event, or respond with 404 if it does not exist."""
    event = await services.get_event(db, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    return event


FoundEvent = Annotated[Event, Depends(find_event)]


@app.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(data: UserCreate, db: DbSession) -> User:
    """Create a new account."""
    try:
        return await services.create_user(db, data)
    except services.UsernameTakenError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error


@app.post("/login", response_model=Token)
async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession
) -> Token:
    """Check the username and password and return an access token."""
    user = await services.authenticate(db, form.username, form.password)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong username or password")
    return Token(access_token=create_access_token(user.username))


@app.post(
    "/events",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=LoginRequired,
)
async def create_event(data: EventCreate, db: DbSession) -> Event:
    """Create a new event (login required)."""
    return await services.create_event(db, data)


@app.get("/events", response_model=list[EventResponse])
async def list_events(
    db: DbSession,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    title: str | None = None,
    event_date: Annotated[date | None, Query(alias="date")] = None,
) -> Sequence[Event]:
    """Retrieve events, filtered by title or date, page by page."""
    return await services.get_events(db, skip, limit, title, event_date)


@app.get("/events/{event_id}", response_model=EventResponse)
async def read_event(event: FoundEvent) -> Event:
    """Retrieve a specific event."""
    return event


@app.put("/events/{event_id}", response_model=EventResponse, dependencies=LoginRequired)
async def update_event(data: EventUpdate, event: FoundEvent, db: DbSession) -> Event:
    """Update an existing event (login required)."""
    return await services.update_event(db, event, data)


@app.delete(
    "/events/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=LoginRequired,
)
async def delete_event(event: FoundEvent, db: DbSession) -> None:
    """Delete an event (login required)."""
    await services.delete_event(db, event)


@app.post(
    "/events/{event_id}/registrations",
    response_model=RegistrationResponse,
    status_code=status.HTTP_201_CREATED,
    responses={404: {"description": "Event not found"}, 409: {"description": "Duplicate or full"}},
)
async def register_for_event(
    event_id: int, data: RegistrationCreate, db: DbSession
) -> Registration:
    """Register an employee for an event."""
    try:
        return await services.register(db, event_id, data)
    except services.EventNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except services.RegistrationConflictError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error


@app.get("/events/{event_id}/registrations", response_model=list[RegistrationResponse])
async def list_registrations(event: FoundEvent, db: DbSession) -> Sequence[Registration]:
    """View all registrations for an event."""
    return await services.get_registrations(db, event.id)


@app.delete("/registrations/{registration_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_registration(registration_id: int, db: DbSession) -> None:
    """Cancel a registration."""
    if not await services.cancel_registration(db, registration_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Registration not found")

    

# Serve the frontend at http://127.0.0.1:8000/ui
app.mount("/ui", StaticFiles(directory="static", html=True), name="ui")