"""Pydantic schemas for request validation and responses."""

from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class EventBase(BaseModel):
    """Fields shared by all event schemas."""

    # Remove extra spaces, so a title of only spaces counts as empty
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    event_date: date
    location: str = Field(min_length=1, max_length=200)
    max_capacity: int = Field(gt=0)


class EventCreate(EventBase):
    """Data needed to create an event."""


class EventUpdate(EventBase):
    """Data needed to replace an event (PUT)."""


class EventResponse(EventBase):
    """Event data returned to the user."""

    # Allow building this schema directly from a database object
    model_config = ConfigDict(from_attributes=True)

    id: int


class RegistrationCreate(BaseModel):
    """Data needed to register an employee."""

    model_config = ConfigDict(str_strip_whitespace=True)

    employee_name: str = Field(min_length=1, max_length=100)
    employee_email: EmailStr

    @field_validator("employee_email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        """Treat Ali@x.com and ali@x.com as the same person."""
        return value.lower()


class RegistrationResponse(BaseModel):
    """Registration data returned to the user."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    employee_name: str
    employee_email: str

    

class UserCreate(BaseModel):
    """Data needed to create an account."""

    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=100)


class UserResponse(BaseModel):
    """User data returned to the client (without the password)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str


class Token(BaseModel):
    """The access token returned after login."""

    access_token: str
    token_type: str = "bearer"