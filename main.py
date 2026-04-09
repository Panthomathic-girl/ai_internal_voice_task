"""
Voice-to-Task AI Automation System — Backend Entry Point
==========================================================
FastAPI application that serves:
  - Telegram Webhook for voice/text task creation via Doodle 360
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load .env before anything else
load_dotenv()

from backend.telegram_webhook import router as telegram_router


# ────────────────────────────────────────────
#  FastAPI Application
# ────────────────────────────────────────────
app = FastAPI(
    title="Voice-to-Task AI Automation System",
    description=(
        "API for the Voice-to-Task system that converts leadership voice notes "
        "into structured, trackable tasks via Telegram bot integration with Doodle 360."
    ),
    version="1.0.0",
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
    uvicorn.run("main:app", host="0.0.0.0", port=2026, reload=True)
