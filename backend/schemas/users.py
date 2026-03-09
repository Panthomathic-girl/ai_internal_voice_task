"""
Pydantic schemas for the Users table.
Handles request validation and response serialization.
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


# ────────────────────────────────────────────
#  REQUEST SCHEMAS
# ────────────────────────────────────────────

class UserCreate(BaseModel):
    """Schema for creating a new user (/register)."""
    full_name: str = Field(
        ..., min_length=2, max_length=100,
        examples=["Vikesh"],
        description="Full name of the user",
    )
    username: str = Field(
        ..., min_length=3, max_length=100,
        examples=["vikesh"],
        description="Unique username for login",
    )
    password: str = Field(
        ..., min_length=6, max_length=128,
        examples=["securePassword123"],
        description="Plain-text password (will be hashed)",
    )
    telegram_user_id: Optional[int] = Field(
        None,
        examples=[123456789],
        description="Telegram user ID for notifications",
    )
    role: str = Field(
        "assignee",
        examples=["assignee"],
        description="User role: leadership / assignee / admin",
    )
    team: Optional[str] = Field(
        None,
        examples=["Dina"],
        description="Team membership: Dina, Akash, or cross-team",
    )


class UserLogin(BaseModel):
    """Schema for user login."""
    username: str = Field(..., examples=["vikesh"])
    password: str = Field(..., examples=["securePassword123"])


class UserUpdate(BaseModel):
    """Schema for updating a user's profile."""
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    telegram_user_id: Optional[int] = None
    role: Optional[str] = None
    team: Optional[str] = None
    is_active: Optional[bool] = None


class RefreshTokenRequest(BaseModel):
    """Schema for refreshing an access token."""
    refresh_token: str = Field(
        ...,
        description="The refresh token issued during login",
    )


# ────────────────────────────────────────────
#  RESPONSE SCHEMAS
# ────────────────────────────────────────────

class UserResponse(BaseModel):
    """Schema for returning user data in API responses."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    username: str
    telegram_user_id: Optional[int] = None
    role: str
    team: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class TokenResponse(BaseModel):
    """Schema for login/refresh responses containing JWT tokens."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(
        description="Access token expiry in seconds",
    )
    user: UserResponse
