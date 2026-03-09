"""
Async PostgreSQL database connection using SQLAlchemy 2.0 + asyncpg.
Provides:
  - async_engine: The async database engine
  - AsyncSessionLocal: Session factory for creating db sessions
  - get_db: FastAPI dependency that yields an async session
"""

import os
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError(
        "DATABASE_URL is not set. "
        "Please configure it in the .env file. "
        "Example: postgresql+asyncpg://user:password@localhost:5432/voice_task_db"
    )

# ---------- Async Engine ----------
async_engine = create_async_engine(
    DATABASE_URL,
    echo=False,          # Set True for SQL query logging during development
    pool_size=10,        # Connection pool size
    max_overflow=20,     # Extra connections beyond pool_size
    pool_pre_ping=True,  # Verify connections before using them
)

# ---------- Async Session Factory ----------
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Keep attributes accessible after commit
)


# ---------- FastAPI Dependency ----------
async def get_db() -> AsyncSession:
    """
    FastAPI dependency that provides an async database session.
    The session is automatically closed after the request completes.
    
    Usage in a router:
        @router.get("/items")
        async def get_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
