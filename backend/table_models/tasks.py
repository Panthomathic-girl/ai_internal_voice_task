"""
Tasks Table Model — SQLAlchemy 2.0 Async
==========================================
Stores all tasks created by the AI pipeline (or manually).
Schema mirrors the product roadmap Section 8.1, mapping the existing
Excel tracker columns (Dina_TASK_MASTER, Akash_TASK_MASTER) into a
relational database structure.
"""

import uuid
from datetime import datetime, date, timezone

from sqlalchemy import (
    String,
    Integer,
    Text,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Enum as SAEnum,
    Computed,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


# ---------- Enums ----------
import enum


class TaskPriority(str, enum.Enum):
    """Priority levels for tasks."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class TaskStatus(str, enum.Enum):
    """Status lifecycle of a task."""
    COMPLETED = "COMPLETED"
    WIP = "WIP"
    MOVING_SLOW = "MOVING_SLOW"
    OVERDUE = "OVERDUE"
    PENDING = "PENDING"
    BLOCKED = "BLOCKED"
    CANCELLED = "CANCELLED"


class TaskHealth(str, enum.Enum):
    """Computed health indicator based on deadline and status."""
    ON_TRACK = "ON_TRACK"
    AT_RISK = "AT_RISK"
    OVERDUE = "OVERDUE"
    NO_DEADLINE = "NO_DEADLINE"


class Task(Base):
    """
    Tasks table — represents all tasks in the system.
    
    Tasks are created either by the AI pipeline (from voice notes) or
    manually by leadership users. Each task is assigned to a team member
    and tracked through its lifecycle.
    """

    __tablename__ = "tasks"

    # ---------- Primary Key ----------
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique task identifier",
    )

    # ---------- Display ID ----------
    task_id_display: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Human-readable sequential ID per team (e.g. 1, 2, 3...)",
    )

    # ---------- Dates ----------
    date_assigned: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        comment="Date and time the task was created",
    )

    # ---------- Organization ----------
    team: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Team name: Dina, Akash, or cross-team",
    )
    account_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Client or internal account name (e.g. Synnect, Comviva)",
    )
    task_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Category: Proposal, Follow-up, Prototype, Project Status, etc.",
    )

    # ---------- Task Details ----------
    task_title: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Short descriptive title for the task",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Full task description extracted by the LLM",
    )

    # ---------- Assignment (Foreign Keys to Users) ----------
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Reference to the team member assigned to this task",
    )
    assigned_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Reference to the leadership user who assigned the task",
    )

    # ---------- Priority & Status ----------
    priority: Mapped[TaskPriority] = mapped_column(
        SAEnum(TaskPriority, name="task_priority_enum", create_constraint=True),
        nullable=False,
        default=TaskPriority.MEDIUM,
        comment="High / Medium / Low",
    )
    deadline: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        comment="Task due date extracted from voice note",
    )
    status: Mapped[TaskStatus] = mapped_column(
        SAEnum(TaskStatus, name="task_status_enum", create_constraint=True),
        nullable=False,
        default=TaskStatus.PENDING,
        comment="Pending / WIP / Completed / Blocked / Cancelled",
    )
    task_health: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        default=TaskHealth.NO_DEADLINE.value,
        comment="On Track / At Risk / Overdue / No Deadline — computed in application layer",
    )

    # ---------- Communication ----------
    comments: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Comments added by assignee or leadership",
    )

    # ---------- AI Pipeline Audit ----------
    transcript: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Full transcript of the original voice note",
    )
    audio_file_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        comment="Stored URL of the original audio for audit",
    )
    created_by_bot: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="True if task was auto-created by the AI pipeline",
    )
    review_required: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="True if AI confidence was low and task needs human review",
    )

    # ---------- Timestamps ----------
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        comment="Task creation timestamp",
    )
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
        comment="Timestamp of the most recent modification",
    )

    # ---------- Relationships ----------
    assignee: Mapped["User"] = relationship(
        "User",
        back_populates="tasks_assigned_to",
        foreign_keys=[assigned_to],
        lazy="selectin",
    )
    assigner: Mapped["User"] = relationship(
        "User",
        back_populates="tasks_assigned_by",
        foreign_keys=[assigned_by],
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return (
            f"<Task(id={self.id}, title='{self.task_title[:30]}...', "
            f"status={self.status.value}, priority={self.priority.value})>"
        )

    def compute_health(self) -> str:
        """
        Compute task health based on deadline and current status.
        Called before saving/returning to keep task_health up to date.
        """
        if self.status in (TaskStatus.COMPLETED, TaskStatus.CANCELLED):
            return TaskHealth.ON_TRACK.value

        if self.deadline is None:
            return TaskHealth.NO_DEADLINE.value

        today = date.today()
        days_remaining = (self.deadline - today).days

        if days_remaining < 0:
            return TaskHealth.OVERDUE.value
        elif days_remaining <= 2:
            return TaskHealth.AT_RISK.value
        else:
            return TaskHealth.ON_TRACK.value
