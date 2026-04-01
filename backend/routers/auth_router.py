"""
Authentication Router
======================
Endpoints: /register, /login, /logout, /refresh

Security model:
- On login, JWT tokens are generated AND stored in the user's DB row.
- On logout, tokens in the DB row are set to NULL, revoking them instantly.
- On refresh, the refresh token is verified against the DB before issuing new tokens.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from database.connection import get_db
from table_models.users import User
from schemas.users import (
    UserCreate,
    UserLogin,
    UserResponse,
    TokenResponse,
    RefreshTokenRequest,
)
from services.user_service import UserService
from auth.jwt_handler import (
    create_access_token,
    create_refresh_token,
    decode_token,
    ACCESS_TOKEN_EXPIRE_MINUTES,
)
from auth.password import verify_password
from auth.dependencies import get_current_active_user

from jose import JWTError, ExpiredSignatureError

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ────────────────────────────────────────────
#  POST /auth/register
# ────────────────────────────────────────────
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Create a new user account with a hashed password.",
)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new user.
    
    - **full_name**: Display name (e.g. "Vikesh")
    - **username**: Unique login username
    - **password**: Will be hashed with bcrypt before storage
    - **role**: "leadership", "assignee", or "admin"
    - **team**: Optional team assignment (e.g. "Dina", "Akash")
    """
    service = UserService(db)
    try:
        user = await service.create_user(user_data)
        return user
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


# ────────────────────────────────────────────
#  POST /auth/login
# ────────────────────────────────────────────
@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and get JWT tokens",
    description="Authenticate with username and password. Returns access + refresh tokens.",
)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db),
):
    """
    Login with username and password.
    
    On success:
    1. Generates a 60-minute access token and 7-day refresh token.
    2. Stores both tokens in the user's database row (for SQL revocation).
    3. Returns both tokens + user info.
    """
    service = UserService(db)

    # Fetch user
    print(f"DEBUG: Login attempt for username: '{credentials.username}'")
    user = await service.get_user_by_username(credentials.username)
    if not user:
        print(f"DEBUG: User '{credentials.username}' not found in DB")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    
    print(f"DEBUG: User found: {user.username}, active: {user.is_active}")

    # Check if account is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact an administrator.",
        )

    # Verify password
    is_valid = verify_password(credentials.password, user.hashed_password)
    print(f"DEBUG: Password verification for '{user.username}': {is_valid}")
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    # Generate tokens
    token_data = {"sub": str(user.id)}
    access_token, expires_at = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    # Store tokens in DB (SQL revocation mechanism)
    await service.update_tokens(
        user=user,
        access_token=access_token,
        refresh_token=refresh_token,
        token_expires_at=expires_at,
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user),
    )


# ────────────────────────────────────────────
#  POST /auth/logout
# ────────────────────────────────────────────
@router.post(
    "/logout",
    summary="Logout and revoke tokens",
    description="Sets access_token and refresh_token to NULL in the database, instantly revoking them.",
)
async def logout(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Logout the current user.
    
    Sets access_token and refresh_token to NULL in the user's DB row.
    Any subsequent request with the old token will fail the SQL revocation
    check in get_current_user.
    """
    service = UserService(db)
    await service.update_tokens(
        user=current_user,
        access_token=None,
        refresh_token=None,
        token_expires_at=None,
    )
    return {"message": "Successfully logged out. Tokens have been revoked."}


# ────────────────────────────────────────────
#  POST /auth/refresh
# ────────────────────────────────────────────
@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token",
    description="Use a valid refresh token to get a new access token.",
)
async def refresh_token(
    body: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Refresh an expired access token.
    
    1. Verifies the refresh token is valid and not expired.
    2. **Checks that the refresh token matches the one stored in the DB.**
       If it doesn't match (user logged out, or token was rotated), rejects.
    3. Issues a new access token and updates the DB row.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired refresh token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_token(body.refresh_token)

        # Ensure it's a refresh token
        if payload.get("type") != "refresh":
            raise credentials_exception

        user_id = payload.get("sub")
        if not user_id:
            raise credentials_exception

    except (ExpiredSignatureError, JWTError):
        raise credentials_exception

    # Fetch user and verify refresh token against DB
    service = UserService(db)
    user = await service.get_user_by_id(user_id)

    if not user:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    # SQL Revocation Check for refresh token
    if user.refresh_token is None or user.refresh_token != body.refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked. Please log in again.",
        )

    # Issue new access token (rotate)
    token_data = {"sub": str(user.id)}
    new_access_token, new_expires_at = create_access_token(token_data)

    # Update only the access token in DB (refresh token stays the same)
    await service.update_tokens(
        user=user,
        access_token=new_access_token,
        refresh_token=user.refresh_token,  # Keep existing refresh token
        token_expires_at=new_expires_at,
    )

    return TokenResponse(
        access_token=new_access_token,
        refresh_token=user.refresh_token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user),
    )
