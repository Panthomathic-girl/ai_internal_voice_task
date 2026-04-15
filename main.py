"""
Voice-to-Task AI Automation System — Backend Entry Point
==========================================================
FastAPI application that serves:
  - Telegram Long Polling for voice/text task creation via Doodle 360
  - REST API endpoints for health checks and task listing
"""

import asyncio
import logging

# Configure logging so that INFO-level messages appear in the terminal
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import requests

# Load .env before anything else
load_dotenv()

from backend.config import settings
from backend.telegram_webhook import router as telegram_router, _process_update, TelegramUpdate

logger = logging.getLogger(__name__)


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
        "mode": "long_polling",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for monitoring services."""
    return {"status": "healthy", "mode": "long_polling"}


# ────────────────────────────────────────────
#  Telegram Long Polling
# ────────────────────────────────────────────
TELEGRAM_BASE_URL = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}"


def _delete_existing_webhook():
    """
    Remove any existing Telegram webhook so that Long Polling can work.
    Telegram only allows one mode at a time (Webhook OR Long Polling).
    """
    try:
        resp = requests.get(f"{TELEGRAM_BASE_URL}/deleteWebhook", timeout=10)
        data = resp.json()
        if data.get("ok"):
            logger.info("✅ Old Telegram webhook deleted successfully.")
        else:
            logger.warning("⚠️ Could not delete webhook: %s", data)
    except Exception as e:
        logger.error("❌ Failed to delete webhook: %s", e)


async def _run_long_polling():
    """
    Continuously fetch new messages from Telegram using Long Polling.
    This replaces the need for Telegram to push data via HTTPS webhooks.
    """
    offset = 0
    logger.info("🚀 Telegram Long Polling started...")

    while True:
        try:
            # Ask Telegram: "Do you have any new messages for me?"
            # timeout=30 means Telegram holds the connection open for 30 seconds
            # before returning an empty response if no messages arrive.
            response = requests.get(
                f"{TELEGRAM_BASE_URL}/getUpdates",
                params={"offset": offset, "timeout": 30},
                timeout=35,  # slightly longer than Telegram's timeout to avoid client-side timeout
            )
            data = response.json()

            if not data.get("ok"):
                logger.error("❌ Telegram getUpdates error: %s", data)
                await asyncio.sleep(5)
                continue

            updates = data.get("result", [])

            for update_data in updates:
                try:
                    # Parse the raw JSON into the existing Pydantic model
                    update = TelegramUpdate(**update_data)
                    # Process it using the EXISTING logic (AI, Doodle 360, notifications)
                    await _process_update(update)
                except Exception as e:
                    logger.error("❌ Error processing update %s: %s", update_data.get("update_id"), e)

                # Move the offset forward so we don't process this message again
                offset = update_data["update_id"] + 1

        except requests.exceptions.Timeout:
            # This is normal — Telegram returned no new messages in 30 seconds
            continue
        except requests.exceptions.ConnectionError as e:
            logger.error("❌ Connection error during polling: %s. Retrying in 5s...", e)
            await asyncio.sleep(5)
        except Exception as e:
            logger.error("❌ Unexpected error in polling loop: %s. Retrying in 5s...", e)
            await asyncio.sleep(5)


@app.on_event("startup")
async def startup_event():
    """
    On server startup:
    1. Delete any existing webhook (so Long Polling can work)
    2. Start the Long Polling loop in the background
    """
    _delete_existing_webhook()
    asyncio.create_task(_run_long_polling())
    logger.info("✅ Long Polling background task launched.")


# ────────────────────────────────────────────
#  Run with `python main.py` (development)
# ────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
