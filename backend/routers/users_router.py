"""
Users Router — CRUD API endpoints for user management.
=========================================================
All endpoints require authentication.
Only admin and leadership users can manage other users.
"""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from database.connection import get_db
from table_models.users import User
from schemas.users import UserResponse, UserUpdate
from services.user_service import UserService
from auth.dependencies import get_current_active_user, require_role

router = APIRouter(prefix="/users", tags=["Users"])


# ────────────────────────────────────────────
#  GET /users/me  →  Current authenticated user
# ────────────────────────────────────────────
@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile",
)
async def get_my_profile(
    current_user: User = Depends(get_current_active_user),
):
    """Return the profile of the currently authenticated user."""
    return current_user


# ────────────────────────────────────────────
#  GET /users  →  List all users (admin/leadership only)
# ────────────────────────────────────────────
@router.get(
    "/",
    response_model=dict,
    summary="List all users",
    description="Retrieve all users with optional filters. Admin/Leadership only.",
)
async def list_users(
    role: Optional[str] = Query(None, description="Filter by role"),
    team: Optional[str] = Query(None, description="Filter by team"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(require_role("admin", "leadership", "project_manager")),
    db: AsyncSession = Depends(get_db),
):
    """
    List all users with optional filters.
    Only accessible by admin and leadership users.
    """
    service = UserService(db)
    users, total = await service.get_all_users(
        role=role,
        team=team,
        is_active=is_active,
        page=page,
        page_size=page_size,
    )

    return {
        "users": [UserResponse.model_validate(u) for u in users],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


# ────────────────────────────────────────────
#  GET /users/{user_id}  →  Get a specific user
# ────────────────────────────────────────────
@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get a user by ID",
)
async def get_user(
    user_id: uuid.UUID,
    current_user: User = Depends(require_role("admin", "leadership", "project_manager")),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve a specific user by their UUID. Admin/Leadership only."""
    service = UserService(db)
    user = await service.get_user_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID '{user_id}' not found.",
        )
    return user


# ────────────────────────────────────────────
#  PATCH /users/{user_id}  →  Update a user
# ────────────────────────────────────────────
@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update a user's profile",
)
async def update_user(
    user_id: uuid.UUID,
    update_data: UserUpdate,
    current_user: User = Depends(require_role("admin", "leadership")),
    db: AsyncSession = Depends(get_db),
):
    """
    Update a user's profile fields.
    Only admin and leadership users can update other users.
    """
    service = UserService(db)
    try:
        user = await service.update_user(user_id, update_data)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID '{user_id}' not found.",
        )
    return user


# ────────────────────────────────────────────
#  PATCH /users/me  →  Update own profile
# ────────────────────────────────────────────
@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Update your own profile",
)
async def update_my_profile(
    update_data: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update the current user's own profile.
    Assignees cannot change their own role or active status.
    """
    # Restrict assignees from self-promoting
    if current_user.role.value == "assignee":
        if update_data.role is not None or update_data.is_active is not None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot change your own role or active status.",
            )

    service = UserService(db)
    try:
        user = await service.update_user(current_user.id, update_data)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    return user


# ────────────────────────────────────────────
#  DELETE /users/{user_id}  →  Deactivate a user
# ────────────────────────────────────────────
@router.delete(
    "/{user_id}",
    summary="Deactivate a user",
    description="Soft-deletes a user by setting is_active=False and revoking tokens.",
)
async def deactivate_user(
    user_id: uuid.UUID,
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """
    Deactivate a user account.
    This is a soft-delete: the user's is_active flag is set to False
    and their tokens are revoked. Admin only.
    """
    service = UserService(db)
    user = await service.deactivate_user(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID '{user_id}' not found.",
        )

    return {
        "message": f"User '{user.full_name}' has been deactivated.",
        "user": UserResponse.model_validate(user),
    }
