"""Shared setup for all tests."""

import asyncio
import os

import pytest
from dotenv import load_dotenv

load_dotenv()

TEST_URL = os.getenv("TEST_DATABASE_URL")
# Safety check: tests delete tables, so only allow a test database
if not TEST_URL or not TEST_URL.endswith("_test"):
    raise RuntimeError("TEST_DATABASE_URL must point to a database ending in _test")
os.environ["DATABASE_URL"] = TEST_URL

# These imports must come after the test database is selected
from fastapi.testclient import TestClient

from db import Base, engine
from main import app


async def reset_database() -> None:
    """Delete all tables so each test starts clean."""
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
def client():
    """A test client with an empty database."""
    asyncio.run(reset_database())
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth(client):
    """Login headers for a test user."""
    user = {"username": "tester", "password": "test12345"}
    client.post("/register", json=user)
    token = client.post("/login", data=user).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def event_data():
    """Valid data for one event."""
    return {
        "title": "Python Workshop",
        "description": "FastAPI basics",
        "event_date": "2027-01-15",
        "location": "Lahore",
        "max_capacity": 1,
    }


@pytest.fixture
def event(client, auth, event_data):
    """An event already saved in the database."""
    return client.post("/events", json=event_data, headers=auth).json()