"""Database connection and session configuration."""

import asyncio
import os
from collections.abc import AsyncGenerator

from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

# Read secret settings from the .env file
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing. Add it to the .env file.")

# The engine manages the actual connections to PostgreSQL
engine = create_async_engine(DATABASE_URL)

# A session is one "conversation" with the database
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Parent class for all database models."""


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Give each request its own session and close it afterwards."""
    async with SessionLocal() as session:
        yield session


async def check_connection() -> None:
    """Run a tiny query to confirm the database is reachable."""
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
    await engine.dispose()
    print("Database connected successfully!")


if __name__ == "__main__":
    asyncio.run(check_connection())