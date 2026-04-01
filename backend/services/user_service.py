"""
User Service — Repository layer for the Users table.
All database operations for users are encapsulated here.
"""

import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError

from table_models.users import User, UserRole
from schemas.users import UserCreate, UserUpdate
from auth.password import hash_password


class UserService:
    """
    Service class for User CRUD operations.
    All methods are async and require an AsyncSession.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    # ──────────────── CREATE ────────────────

    async def create_user(self, user_data: UserCreate) -> User:
        """
        Register a new user.
        Hashes the password and creates the user record.
        
        Raises:
            ValueError: If the username already exists.
        """
        # Check if username already exists
        existing = await self.get_user_by_username(user_data.username)
        if existing:
            raise ValueError(f"Username '{user_data.username}' is already taken.")

        # Map role string to enum
        try:
            role_enum = UserRole(user_data.role.lower())
        except ValueError:
            raise ValueError(
                f"Invalid role '{user_data.role}'. "
                f"Must be one of: {', '.join(r.value for r in UserRole)}"
            )

        user = User(
            full_name=user_data.full_name,
            username=user_data.username,
            hashed_password=hash_password(user_data.password),
            telegram_user_id=user_data.telegram_user_id,
            role=role_enum,
            team=user_data.team,
        )

        self.db.add(user)
        try:
            await self.db.commit()
            await self.db.refresh(user)
        except IntegrityError:
            await self.db.rollback()
            raise ValueError(f"Username '{user_data.username}' is already taken.")

        return user

    # ──────────────── READ ────────────────

    async def get_user_by_id(self, user_id: uuid.UUID) -> Optional[User]:
        """Fetch a single user by their UUID."""
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_user_by_username(self, username: str) -> Optional[User]:
        """Fetch a user by their unique username (case-insensitive)."""
        clean_username = username.strip().lower()
        result = await self.db.execute(
            select(User).where(func.lower(User.username) == clean_username)
        )
        return result.scalar_one_or_none()

    async def get_user_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        """Fetch a user by their Telegram user ID."""
        result = await self.db.execute(
            select(User).where(User.telegram_user_id == telegram_id)
        )
        return result.scalar_one_or_none()

    async def get_all_users(
        self,
        role: Optional[str] = None,
        team: Optional[str] = None,
        is_active: Optional[bool] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[User], int]:
        """
        Fetch all users with optional filters and pagination.
        
        Returns:
            (list_of_users, total_count)
        """
        query = select(User)
        count_query = select(func.count()).select_from(User)

        # Apply filters
        if role:
            try:
                role_enum = UserRole(role.lower())
                query = query.where(User.role == role_enum)
                count_query = count_query.where(User.role == role_enum)
            except ValueError:
                pass  # Ignore invalid role filter

        if team:
            query = query.where(User.team == team)
            count_query = count_query.where(User.team == team)

        if is_active is not None:
            query = query.where(User.is_active == is_active)
            count_query = count_query.where(User.is_active == is_active)

        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # Apply pagination
        offset = (page - 1) * page_size
        query = query.order_by(User.created_at.desc()).offset(offset).limit(page_size)

        result = await self.db.execute(query)
        users = list(result.scalars().all())

        return users, total

    async def get_users_by_names(self, names: list[str]) -> list[User]:
        """
        Fetch users whose full_name matches any of the given names.
        Used by the AI pipeline for assignee name matching.
        """
        result = await self.db.execute(
            select(User).where(User.full_name.in_(names))
        )
        return list(result.scalars().all())

    # ──────────────── UPDATE ────────────────

    async def update_user(
        self,
        user_id: uuid.UUID,
        update_data: UserUpdate,
    ) -> Optional[User]:
        """
        Update a user's profile fields.
        Only non-None fields in update_data are applied.
        """
        user = await self.get_user_by_id(user_id)
        if not user:
            return None

        update_dict = update_data.model_dump(exclude_unset=True)

        # Handle role enum conversion
        if "role" in update_dict and update_dict["role"] is not None:
            try:
                update_dict["role"] = UserRole(update_dict["role"].lower())
            except ValueError:
                raise ValueError(
                    f"Invalid role '{update_dict['role']}'. "
                    f"Must be one of: {', '.join(r.value for r in UserRole)}"
                )

        for field, value in update_dict.items():
            setattr(user, field, value)

        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def update_tokens(
        self,
        user: User,
        access_token: Optional[str],
        refresh_token: Optional[str],
        token_expires_at=None,
    ) -> User:
        """
        Update a user's stored JWT tokens.
        Called during login (set tokens) and logout (set to NULL).
        """
        user.access_token = access_token
        user.refresh_token = refresh_token
        user.token_expires_at = token_expires_at

        await self.db.commit()
        await self.db.refresh(user)
        return user

    # ──────────────── DELETE ────────────────

    async def delete_user(self, user_id: uuid.UUID) -> bool:
        """
        Delete a user by their UUID.
        Returns True if the user was found and deleted.
        """
        user = await self.get_user_by_id(user_id)
        if not user:
            return False

        await self.db.delete(user)
        await self.db.commit()
        return True

    async def deactivate_user(self, user_id: uuid.UUID) -> Optional[User]:
        """Soft-delete: deactivate a user instead of removing them."""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None

        user.is_active = False
        user.access_token = None
        user.refresh_token = None
        await self.db.commit()
        await self.db.refresh(user)
        return user
