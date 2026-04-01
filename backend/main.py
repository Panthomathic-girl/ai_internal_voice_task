"""
Voice-to-Task AI Automation System — Backend Entry Point
==========================================================
FastAPI application that serves:
  - Authentication (JWT with SQL revocation)
  - User Management CRUD
  - Task Management CRUD
  - Telegram Webhook for voice note reception
  - Auto table creation on startup
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load .env before anything else
load_dotenv()

from database.connection import async_engine
from database.base import Base

# Import all models so Base.metadata knows about them
from table_models.users import User  # noqa: F401
from table_models.tasks import Task  # noqa: F401

# Import routers
from routers.auth_router import router as auth_router
from routers.users_router import router as users_router
from routers.tasks_router import router as tasks_router
from telegram_webhook import router as telegram_router


# ────────────────────────────────────────────
#  Application Lifespan (startup / shutdown)
# ────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup: Create all database tables if they don't exist.
    Shutdown: Dispose of the database engine connection pool.
    """
    # ── Startup ──
    async with async_engine.begin() as conn:
        # Create all tables defined in Base.metadata
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Database tables created/verified successfully.")

    yield  # Application runs

    # ── Shutdown ──
    await async_engine.dispose()
    print("🔌 Database connection pool closed.")


# ────────────────────────────────────────────
#  FastAPI Application
# ────────────────────────────────────────────
app = FastAPI(
    title="Voice-to-Task AI Automation System",
    description=(
        "API for the Voice-to-Task system that converts leadership voice notes "
        "into structured, trackable tasks. Includes JWT authentication, "
        "user management, task CRUD, and Telegram bot integration."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)


# ────────────────────────────────────────────
#  CORS Middleware
# ────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],           # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ────────────────────────────────────────────
#  Register Routers
# ────────────────────────────────────────────
app.include_router(auth_router)                                     # /auth/*
app.include_router(users_router)                                    # /users/*
app.include_router(tasks_router)                                    # /tasks/*
app.include_router(telegram_router, prefix="/telegram", tags=["Telegram"])  # /telegram/*
app.include_router(telegram_router, prefix="/ai", tags=["AI Input"])        # /ai/*


# ────────────────────────────────────────────
#  Health Check
# ────────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    """Root endpoint to confirm the backend is running."""
    return {
        "status": "running",
        "service": "Voice-to-Task AI Automation System",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for monitoring services."""
    return {"status": "healthy"}


# ────────────────────────────────────────────
#  Run with `python main.py` (development)
# ────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
