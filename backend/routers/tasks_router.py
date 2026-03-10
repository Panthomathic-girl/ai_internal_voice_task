"""
Tasks Router — CRUD API endpoints for task management.
=========================================================
Maps the product roadmap's task management requirements:
- POST   /tasks         → Create a new task
- GET    /tasks         → List tasks with filters, search, pagination
- GET    /tasks/summary → Dashboard summary counts
- GET    /tasks/{id}    → Get a single task
- PATCH  /tasks/{id}    → Update a task
- DELETE /tasks/{id}    → Delete a task (leadership/admin only)
- GET    /tasks/export  → Export tasks to CSV

All endpoints enforce role-based data isolation:
- Admin / Cross-team Leadership (Saran): See all tasks across all teams
- Team-specific Leadership (Dinakaran, Akash): See only tasks they assigned
- Assignees: See only tasks assigned to them

All leadership & admin users can edit/create/delete tasks regardless of visibility.
"""

import uuid
import math
import io
import csv
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from database.connection import get_db
from table_models.users import User
from schemas.tasks import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskListResponse,
    TaskFilterParams,
)
from services.task_service import TaskService
from auth.dependencies import get_current_active_user, require_role

router = APIRouter(prefix="/tasks", tags=["Tasks"])


# ────────────────────────────────────────────
#  POST /tasks  →  Create a new task
# ────────────────────────────────────────────
@router.post(
    "/",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new task",
    description="Create a task either manually or via the AI pipeline.",
)
async def create_task(
    task_data: TaskCreate,
    current_user: User = Depends(require_role("admin", "leadership", "project_manager")),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new task.
    
    Only leadership and admin users can create tasks.
    The AI pipeline will call this endpoint with `created_by_bot=true`.
    """
    # If assigned_by is not set, default to the current user
    if task_data.assigned_by is None:
        task_data.assigned_by = current_user.id

    # If team is not set, default to the current user's team (unless cross-team)
    if not task_data.team and current_user.team and current_user.team != "cross-team":
        task_data.team = current_user.team

    service = TaskService(db)
    task = await service.create_task(task_data)
    return task


# ────────────────────────────────────────────
#  GET /tasks  →  List tasks (with filters)
# ────────────────────────────────────────────
@router.get(
    "/",
    response_model=TaskListResponse,
    summary="List tasks with filters",
    description="Retrieve tasks with comprehensive filtering, search, and pagination.",
)
async def list_tasks(
    # Filter params as query parameters
    assigned_to: Optional[uuid.UUID] = Query(None),
    assigned_by: Optional[uuid.UUID] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    priority: Optional[str] = Query(None),
    team: Optional[str] = Query(None),
    account_name: Optional[str] = Query(None),
    task_type: Optional[str] = Query(None),
    deadline_from: Optional[date] = Query(None),
    deadline_to: Optional[date] = Query(None),
    search: Optional[str] = Query(None, description="Search in title and description"),
    review_required: Optional[bool] = Query(None),
    created_by_bot: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=10000),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    List tasks with filtering and pagination.
    
    **Data isolation:**
    - Leadership/Admin: See all tasks across all teams.
    - Assignees: See only tasks assigned to them.
    
    **Available filters:**
    - assigned_to, assigned_by, status, priority, team
    - account_name, task_type, deadline range
    - Full-text search across task_title and description
    """
    filters = TaskFilterParams(
        assigned_to=assigned_to,
        assigned_by=assigned_by,
        status=status_filter,
        priority=priority,
        team=team,
        account_name=account_name,
        task_type=task_type,
        deadline_from=deadline_from,
        deadline_to=deadline_to,
        search=search,
        review_required=review_required,
        created_by_bot=created_by_bot,
        page=page,
        page_size=page_size,
    )

    service = TaskService(db)
    tasks, total = await service.get_tasks(
        filters=filters,
        current_user=current_user,
    )

    total_pages = math.ceil(total / page_size) if total > 0 else 1

    return TaskListResponse(
        tasks=[TaskResponse.model_validate(t) for t in tasks],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


# ────────────────────────────────────────────
#  GET /tasks/summary  →  Dashboard counts
# ────────────────────────────────────────────
@router.get(
    "/summary",
    summary="Task summary for dashboard",
    description="Get task counts by status for dashboard summary cards.",
)
async def task_summary(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get task counts grouped by status.
    Used by the dashboard for summary cards.
    Assignees see only their own counts.
    """
    service = TaskService(db)
    summary = await service.get_task_summary(current_user=current_user)
    return {"summary": summary}


# ────────────────────────────────────────────
#  GET /tasks/export  →  CSV export
# ────────────────────────────────────────────
@router.get(
    "/export",
    summary="Export tasks to CSV",
    description="Download all accessible tasks as a CSV file.",
)
async def export_tasks(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Export tasks as CSV for reporting purposes.
    Respects the same data isolation rules.
    """
    service = TaskService(db)

    # Get all tasks (no pagination)
    filters = TaskFilterParams(page=1, page_size=10000)
    tasks, _ = await service.get_tasks(
        filters=filters,
        current_user=current_user,
    )

    # Build CSV
    output = io.StringIO()
    writer = csv.writer(output)

    # Header row (mirrors Excel tracker columns)
    writer.writerow([
        "Task ID", "Date Assigned", "Team", "Account Name", "Task Type",
        "Task Title", "Description", "Assigned To", "Assigned By",
        "Priority", "Deadline", "Status", "Task Health",
        "Comments", "Created By Bot", "Review Required",
    ])

    for task in tasks:
        writer.writerow([
            task.task_id_display,
            task.date_assigned.strftime("%Y-%m-%d %H:%M"),
            task.team or "",
            task.account_name or "",
            task.task_type or "",
            task.task_title,
            task.description or "",
            task.assignee.full_name if task.assignee else "",
            task.assigner.full_name if task.assigner else "",
            task.priority.value,
            str(task.deadline) if task.deadline else "",
            task.status.value,
            task.task_health or "",
            task.comments or "",
            task.created_by_bot,
            task.review_required,
        ])

    output.seek(0)

    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=tasks_export.csv"
        },
    )


# ────────────────────────────────────────────
#  GET /tasks/{task_id}  →  Get a single task
# ────────────────────────────────────────────
@router.get(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Get a task by ID",
)
async def get_task(
    task_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve a specific task by its UUID.
    Assignees can only retrieve tasks assigned to them.
    """
    service = TaskService(db)
    task = await service.get_task_by_id_for_user(task_id, current_user)

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID '{task_id}' not found or not accessible.",
        )
    return task


# ────────────────────────────────────────────
#  PATCH /tasks/{task_id}  →  Update a task
# ────────────────────────────────────────────
@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Update a task",
)
async def update_task(
    task_id: uuid.UUID,
    update_data: TaskUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update a task's fields.
    
    **Access control:**
    - Leadership/Admin: Can update all fields of any task.
    - Assignees: Can only update **status** and **comments** of tasks assigned to them.
    """
    service = TaskService(db)
    task = await service.update_task(
        task_id=task_id,
        update_data=update_data,
        current_user=current_user,
    )

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID '{task_id}' not found or not accessible.",
        )
    return task


# ────────────────────────────────────────────
#  DELETE /tasks/{task_id}  →  Delete a task
# ────────────────────────────────────────────
@router.delete(
    "/{task_id}",
    summary="Delete a task",
    description="Permanently delete a task. Leadership and Admin only.",
)
async def delete_task(
    task_id: uuid.UUID,
    current_user: User = Depends(require_role("admin", "leadership")),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a task permanently.
    Only leadership and admin users can delete tasks.
    """
    service = TaskService(db)
    deleted = await service.delete_task(
        task_id=task_id,
        current_user=current_user,
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID '{task_id}' not found.",
        )

    return {"message": "Task has been deleted successfully."}
