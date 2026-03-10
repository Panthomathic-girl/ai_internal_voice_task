"""
Task Service — Repository layer for the Tasks table.
All database operations for tasks are encapsulated here.

Every query that returns tasks scoped to a specific user enforces
data isolation via user_id filtering where applicable.
"""

import uuid
import math
from typing import Optional
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_

from table_models.tasks import Task, TaskPriority, TaskStatus
from table_models.users import User
from schemas.tasks import TaskCreate, TaskUpdate, TaskFilterParams


class TaskService:
    """
    Service class for Task CRUD operations.
    All methods are async and require an AsyncSession.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    # ──────────────── CREATE ────────────────

    async def create_task(self, task_data: TaskCreate) -> Task:
        """
        Create a new task.
        Automatically computes task_health and generates task_id_display.
        """
        # Map priority string to enum
        try:
            val = task_data.priority.upper() if task_data.priority else "MEDIUM"
            priority_enum = TaskPriority(val)
        except (ValueError, AttributeError):
            priority_enum = TaskPriority.MEDIUM

        # Map status string to enum
        try:
            val = task_data.status.upper() if task_data.status else "PENDING"
            status_enum = TaskStatus(val)
        except (ValueError, AttributeError):
            status_enum = TaskStatus.PENDING

        # Generate sequential display ID for the team
        display_id = await self._get_next_display_id(task_data.team)

        task = Task(
            task_id_display=display_id,
            team=task_data.team,
            account_name=task_data.account_name,
            task_type=task_data.task_type,
            task_title=task_data.task_title,
            description=task_data.description,
            assigned_to=task_data.assigned_to,
            assigned_by=task_data.assigned_by,
            priority=priority_enum,
            deadline=task_data.deadline,
            status=status_enum,
            comments=task_data.comments,
            transcript=task_data.transcript,
            audio_file_url=task_data.audio_file_url,
            created_by_bot=task_data.created_by_bot,
            review_required=task_data.review_required,
        )

        # Compute health before saving
        task.task_health = task.compute_health()

        self.db.add(task)
        await self.db.commit()
        await self.db.refresh(task)
        return task

    # ──────────────── READ ────────────────

    async def get_task_by_id(self, task_id: uuid.UUID) -> Optional[Task]:
        """Fetch a single task by its UUID."""
        result = await self.db.execute(
            select(Task).where(Task.id == task_id)
        )
        return result.scalar_one_or_none()

    async def get_task_by_id_for_user(
        self,
        task_id: uuid.UUID,
        user: User,
    ) -> Optional[Task]:
        """
        Fetch a task by ID with user-level access control.
        - Admin and cross-team leadership (Saran): can see all tasks.
        - Team-specific leadership (Dinakaran, Akash): can see tasks they assigned.
        - Assignees: can only see tasks assigned to them.
        """
        query = select(Task).where(Task.id == task_id)

        if user.role.value in ["assignee", "project_manager"]:
            query = query.where(or_(Task.assigned_to == user.id, Task.assigned_by == user.id))
        elif user.team != "cross-team" and user.role.value != "admin":
            query = query.where(Task.team == user.team)

        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_tasks(
        self,
        filters: TaskFilterParams,
        current_user: Optional[User] = None,
    ) -> tuple[list[Task], int]:
        """
        Fetch tasks with comprehensive filtering, search, and pagination.
        
        If current_user is an assignee, only their tasks are returned.
        Leadership/Admin can see all.
        
        Returns:
            (list_of_tasks, total_count)
        """
        query = select(Task)
        count_query = select(func.count()).select_from(Task)

        # ── Data isolation ──
        # Assignees: only see tasks assigned to them
        # Project Managers & Team Leadership: see all tasks in their specific team
        # Admin and cross-team leadership (Saran): see everything
        if current_user:
            if current_user.role.value in ["assignee", "project_manager"]:
                isolation_filter = or_(
                    Task.assigned_to == current_user.id,
                    Task.assigned_by == current_user.id
                )
                query = query.where(isolation_filter)
                count_query = count_query.where(isolation_filter)
            elif current_user.team != "cross-team" and current_user.role.value != "admin":
                # Filter by user's team if they are team-specific leadership
                query = query.where(Task.team == current_user.team)
                count_query = count_query.where(Task.team == current_user.team)

        # ── Apply filters ──
        if filters.assigned_to:
            query = query.where(Task.assigned_to == filters.assigned_to)
            count_query = count_query.where(Task.assigned_to == filters.assigned_to)

        if filters.assigned_by:
            query = query.where(Task.assigned_by == filters.assigned_by)
            count_query = count_query.where(Task.assigned_by == filters.assigned_by)

        if filters.status:
            try:
                status_enum = TaskStatus(filters.status)
                query = query.where(Task.status == status_enum)
                count_query = count_query.where(Task.status == status_enum)
            except ValueError:
                pass

        if filters.priority:
            try:
                priority_enum = TaskPriority(filters.priority)
                query = query.where(Task.priority == priority_enum)
                count_query = count_query.where(Task.priority == priority_enum)
            except ValueError:
                pass

        if filters.team:
            query = query.where(Task.team == filters.team)
            count_query = count_query.where(Task.team == filters.team)

        if filters.account_name:
            query = query.where(Task.account_name.ilike(f"%{filters.account_name}%"))
            count_query = count_query.where(
                Task.account_name.ilike(f"%{filters.account_name}%")
            )

        if filters.task_type:
            query = query.where(Task.task_type == filters.task_type)
            count_query = count_query.where(Task.task_type == filters.task_type)

        if filters.deadline_from:
            query = query.where(Task.deadline >= filters.deadline_from)
            count_query = count_query.where(Task.deadline >= filters.deadline_from)

        if filters.deadline_to:
            query = query.where(Task.deadline <= filters.deadline_to)
            count_query = count_query.where(Task.deadline <= filters.deadline_to)

        if filters.review_required is not None:
            query = query.where(Task.review_required == filters.review_required)
            count_query = count_query.where(
                Task.review_required == filters.review_required
            )

        if filters.created_by_bot is not None:
            query = query.where(Task.created_by_bot == filters.created_by_bot)
            count_query = count_query.where(
                Task.created_by_bot == filters.created_by_bot
            )

        # ── Full-text search ──
        if filters.search:
            search_term = f"%{filters.search}%"
            search_filter = or_(
                Task.task_title.ilike(search_term),
                Task.description.ilike(search_term),
            )
            query = query.where(search_filter)
            count_query = count_query.where(search_filter)

        # ── Get total count ──
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # ── Pagination ──
        offset = (filters.page - 1) * filters.page_size
        query = (
            query
            .order_by(Task.date_assigned.desc())
            .offset(offset)
            .limit(filters.page_size)
        )

        result = await self.db.execute(query)
        tasks = list(result.scalars().all())

        # Refresh health for returned tasks
        for task in tasks:
            new_health = task.compute_health()
            if task.task_health != new_health:
                task.task_health = new_health

        # Commit any health updates
        await self.db.commit()

        return tasks, total

    # ──────────────── UPDATE ────────────────

    async def update_task(
        self,
        task_id: uuid.UUID,
        update_data: TaskUpdate,
        current_user: Optional[User] = None,
    ) -> Optional[Task]:
        """
        Update a task's fields.
        
        Access control:
        - Leadership/Admin: can update all fields of any task.
        - Assignees: can only update status and comments of their own tasks.
        """
        task = await self.get_task_by_id(task_id)
        if not task:
            return None

        # Enforce data isolation for assignees
        if current_user and current_user.role.value == "assignee":
            if task.assigned_to != current_user.id:
                return None  # Not authorized

        update_dict = update_data.model_dump(exclude_unset=True)

        # ── Role-based Permission Overrides ──
        
        # 1. Assignees can only update status and comments
        if current_user and current_user.role.value == "assignee":
            allowed_fields = {"status", "comments"}
            update_dict = {
                k: v for k, v in update_dict.items() if k in allowed_fields
            }
            
        # 2. Project Managers:
        # - Full access to tasks created by PMs (themselves or others)
        # - Restricted access (Status, Health, Comments) to tasks created by Leadership/Admin or Bot
        elif current_user and current_user.role.value == "project_manager":
            is_pm_created = task.assigner and task.assigner.role.value == "project_manager"
            is_bot_created = task.created_by_bot
            
            if not is_pm_created or is_bot_created:
                allowed_pm_fields = {"status", "comments", "task_health"}
                update_dict = {
                    k: v for k, v in update_dict.items() if k in allowed_pm_fields
                }

        # Handle enum conversions
        if "priority" in update_dict and update_dict["priority"] is not None:
            try:
                val = str(update_dict["priority"]).upper()
                update_dict["priority"] = TaskPriority(val)
            except ValueError:
                update_dict["priority"] = TaskPriority.MEDIUM

        if "status" in update_dict and update_dict["status"] is not None:
            try:
                val = str(update_dict["status"]).upper()
                update_dict["status"] = TaskStatus(val)
            except ValueError:
                del update_dict["status"]

        for field, value in update_dict.items():
            setattr(task, field, value)

        # Recompute health ONLY if not manually updated
        if "task_health" not in update_dict:
            task.task_health = task.compute_health()
            
        task.last_updated = datetime.now(timezone.utc)

        await self.db.commit()
        await self.db.refresh(task)
        return task

    # ──────────────── DELETE ────────────────

    async def delete_task(
        self,
        task_id: uuid.UUID,
        current_user: Optional[User] = None,
    ) -> bool:
        """
        Delete a task by UUID.
        Only leadership and admin users can delete tasks.
        """
        task = await self.get_task_by_id(task_id)
        if not task:
            return False

        # Only leadership/admin can delete
        if current_user and current_user.role.value == "assignee":
            return False

        await self.db.delete(task)
        await self.db.commit()
        return True

    # ──────────────── HELPERS ────────────────

    async def _get_next_display_id(self, team: Optional[str]) -> int:
        """
        Get the next sequential display ID for a team.
        Each team has its own counter: Dina tasks → 1,2,3..., Akash tasks → 1,2,3...
        """
        query = select(func.max(Task.task_id_display))
        if team:
            query = query.where(Task.team == team)

        result = await self.db.execute(query)
        max_id = result.scalar()

        return (max_id or 0) + 1

    async def get_task_summary(
        self,
        current_user: Optional[User] = None,
    ) -> dict:
        """
        Get task counts by status for dashboard summary cards.
        Respects data isolation:
        - Assignees: see only their own counts.
        - Team-specific leadership (Dinakaran, Akash): see only tasks they assigned.
        - Cross-team leadership (Saran) and Admin: see all.
        """
        summary = {}
        for status in TaskStatus:
            query = select(func.count()).select_from(Task).where(
                Task.status == status
            )
            if current_user:
                if current_user.role.value in ["assignee", "project_manager"]:
                    query = query.where(or_(Task.assigned_to == current_user.id, Task.assigned_by == current_user.id))
                elif current_user.team != "cross-team" and current_user.role.value != "admin":
                    query = query.where(Task.team == current_user.team)

            result = await self.db.execute(query)
            summary[status.value] = result.scalar()

        # Total count
        total_query = select(func.count()).select_from(Task)
        if current_user:
            if current_user.role.value in ["assignee", "project_manager"]:
                total_query = total_query.where(or_(Task.assigned_to == current_user.id, Task.assigned_by == current_user.id))
            elif current_user.team != "cross-team" and current_user.role.value != "admin":
                total_query = total_query.where(Task.team == current_user.team)

        total_result = await self.db.execute(total_query)
        summary["Total"] = total_result.scalar()

        return summary
