"""
Users Table Model — SQLAlchemy 2.0 Async
==========================================
Stores all system users: Leadership (task assigners), Assignees (team members),
and System Administrators.

Columns match the product roadmap schema (Section 8.2) with additional fields
for JWT authentication and token revocation.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    String,
    BigInteger,
    Boolean,
    Text,
    DateTime,
    Enum as SAEnum,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


# ---------- Enums ----------
import enum


class UserRole(str, enum.Enum):
    """Roles available in the system."""
    LEADERSHIP = "leadership"
    ASSIGNEE = "assignee"
    ADMIN = "admin"
    PROJECT_MANAGER = "project_manager"


class User(Base):
    """
    Users table — represents all people who interact with the system.

    Leadership users: Saran, Dinakaran, Akash KS — can assign tasks via voice.
    Assignee users: Team members who receive and execute tasks.
    Admin users: System administrators.
    """

    __tablename__ = "users"

    # ---------- Primary Key ----------
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique user identifier",
    )

    # ---------- Identity ----------
    full_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Full name as used in the system (e.g. Abinash, Vikesh)",
    )
    username: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
        comment="Unique username for login",
    )

    # ---------- Authentication ----------
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="bcrypt hashed password",
    )

    # ---------- Telegram Integration ----------
    telegram_user_id: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
        unique=True,
        comment="Telegram user ID for bot notification delivery",
    )

    # ---------- Role & Team ----------
    role: Mapped[UserRole] = mapped_column(
        SAEnum(UserRole, name="user_role_enum", create_constraint=True),
        nullable=False,
        default=UserRole.ASSIGNEE,
        comment="User role: leadership / assignee / admin",
    )
    team: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Team membership: Dina, Akash, or cross-team",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="Whether the user account is active",
    )

    # ---------- JWT Token Storage (for SQL-based revocation) ----------
    access_token: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Current valid access token (NULL = logged out)",
    )
    refresh_token: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Current valid refresh token (NULL = logged out)",
    )
    token_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Expiry timestamp of the current access token",
    )

    # ---------- Timestamps ----------
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        comment="Account creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
        comment="Last modification timestamp",
    )

    # ---------- Relationships ----------
    tasks_assigned_to: Mapped[list["Task"]] = relationship(
        "Task",
        back_populates="assignee",
        foreign_keys="Task.assigned_to",
        lazy="selectin",
    )
    tasks_assigned_by: Mapped[list["Task"]] = relationship(
        "Task",
        back_populates="assigner",
        foreign_keys="Task.assigned_by",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username='{self.username}', role={self.role.value})>"
