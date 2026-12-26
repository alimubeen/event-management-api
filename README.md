# Corporate Event Management API

REST API for Acme Corp to manage company events and employee registrations.
Built with FastAPI, PostgreSQL, async SQLAlchemy 2.0, Pydantic and JWT.

## Features
- Create, view, update and delete events
- Register for events and cancel registrations
- No duplicate registrations and no overbooking
- Pagination and search by title or date
- JWT login to create, update and delete events
- Automated tests with pytest

## Project Structure
| File | Purpose |
|---|---|
| `main.py` | API endpoints |
| `services.py` | Business logic |
| `schemas.py` | Request and response validation |
| `models.py` | Database tables |
| `db.py` | Database connection |
| `auth.py` | Password hashing and JWT |
| `conftest.py`, `test_api.py` | Tests |

## Installation
```
git clone https://github.com/alimubeen/event-management-api.git
cd event-management-api
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Database Configuration
Create two PostgreSQL databases: `event_db` and `event_test`.

Create a `.env` file:
```
DATABASE_URL=postgresql+asyncpg://postgres:PASSWORD@localhost:5432/event_db
TEST_DATABASE_URL=postgresql+asyncpg://postgres:PASSWORD@localhost:5432/event_test
SECRET_KEY=your_long_random_key
```
Generate a key:
```
python -c "import secrets; print(secrets.token_hex(32))"
```

## Run
```
uvicorn main:app --reload
```
Open http://127.0.0.1:8000/docs

## Authentication
1. Create an account with `POST /register`
2. Click **Authorize** in Swagger and log in

## Endpoints
| Method | Endpoint | Login |
|---|---|---|
| POST | `/register`, `/login` | No |
| GET | `/events`, `/events/{id}` | No |
| POST | `/events` | Yes |
| PUT, DELETE | `/events/{id}` | Yes |
| POST, GET | `/events/{id}/registrations` | No |
| DELETE | `/registrations/{id}` | No |

## Tests
```
pytest -v
```
Tests delete all tables in the test database, so never point them at real data.