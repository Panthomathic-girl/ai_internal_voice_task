"""
Pydantic schemas for the Tasks table.
Handles request validation, response serialization, and filter parameters.
"""

import uuid
from datetime import datetime, date
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict

from schemas.users import UserResponse


# ────────────────────────────────────────────
#  REQUEST SCHEMAS
# ────────────────────────────────────────────

class TaskCreate(BaseModel):
    """Schema for creating a new task."""
    task_title: str = Field(
        ..., min_length=3, max_length=500,
        examples=["Prepare Revised Proposal - Pro-metric"],
        description="Short descriptive title for the task",
    )
    description: Optional[str] = Field(
        None,
        examples=["Prepare the revised proposal for Pro-metric client."],
        description="Full task description",
    )
    assigned_to: Optional[uuid.UUID] = Field(
        None,
        description="UUID of the team member assigned to this task",
    )
    assigned_by: Optional[uuid.UUID] = Field(
        None,
        description="UUID of the leadership user who assigned the task",
    )
    team: Optional[str] = Field(None, examples=["Dina"])
    account_name: Optional[str] = Field(None, examples=["Pro-metric"])
    task_type: Optional[str] = Field(None, examples=["Proposal"])
    priority: str = Field("Medium", examples=["High"])
    deadline: Optional[date] = Field(None, examples=["2026-03-10"])
    status: str = Field("Pending", examples=["Pending"])
    task_health: Optional[str] = Field("On Track", examples=["On Track"])
    comments: Optional[str] = None
    transcript: Optional[str] = None
    audio_file_url: Optional[str] = None
    created_by_bot: bool = Field(False, description="True if created via AI pipeline")
    review_required: bool = Field(False, description="True if AI confidence was low")


class TaskUpdate(BaseModel):
    """Schema for updating an existing task."""
    task_title: Optional[str] = Field(None, min_length=3, max_length=500)
    description: Optional[str] = None
    assigned_to: Optional[uuid.UUID] = None
    assigned_by: Optional[uuid.UUID] = None
    team: Optional[str] = None
    account_name: Optional[str] = None
    task_type: Optional[str] = None
    priority: Optional[str] = None
    deadline: Optional[date] = None
    status: Optional[str] = None
    task_health: Optional[str] = None
    comments: Optional[str] = None
    review_required: Optional[bool] = None


# ────────────────────────────────────────────
#  FILTER PARAMETERS
# ────────────────────────────────────────────

class TaskFilterParams(BaseModel):
    """Query parameters for filtering and searching tasks."""
    assigned_to: Optional[uuid.UUID] = None
    assigned_by: Optional[uuid.UUID] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    team: Optional[str] = None
    account_name: Optional[str] = None
    task_type: Optional[str] = None
    deadline_from: Optional[date] = None
    deadline_to: Optional[date] = None
    search: Optional[str] = Field(
        None,
        description="Full-text search across task_title and description",
    )
    review_required: Optional[bool] = None
    created_by_bot: Optional[bool] = None

    # Pagination
    page: int = Field(1, ge=1, description="Page number (1-indexed)")
    page_size: int = Field(20, ge=1, le=10000, description="Items per page")


# ────────────────────────────────────────────
#  RESPONSE SCHEMAS
# ────────────────────────────────────────────

class TaskResponse(BaseModel):
    """Schema for returning task data in API responses."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    task_id_display: Optional[int] = None
    date_assigned: datetime
    team: Optional[str] = None
    account_name: Optional[str] = None
    task_type: Optional[str] = None
    task_title: str
    description: Optional[str] = None
    assigned_to: Optional[uuid.UUID] = None
    assigned_by: Optional[uuid.UUID] = None
    priority: str
    deadline: Optional[date] = None
    status: str
    task_health: Optional[str] = None
    comments: Optional[str] = None
    transcript: Optional[str] = None
    audio_file_url: Optional[str] = None
    created_by_bot: bool
    review_required: bool
    created_at: datetime
    last_updated: datetime

    # Nested user info (populated via relationship)
    assignee: Optional[UserResponse] = None
    assigner: Optional[UserResponse] = None


class TaskListResponse(BaseModel):
    """Paginated list response for tasks."""
    tasks: list[TaskResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
