from fastapi import APIRouter, Request
from pydantic import BaseModel, Field
from typing import Optional
import logging

# Set up logging to print to console
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

# --- Pydantic Models for Swagger UI Testing ---

class Voice(BaseModel):
    file_id: str = Field(..., examples=["ABC123voice_file_id"])

class Message(BaseModel):
    text: Optional[str] = Field(None, examples=["Hello from Swagger!"])
    voice: Optional[Voice] = None

class TelegramUpdate(BaseModel):
    update_id: Optional[int] = Field(None, examples=[10001])
    message: Optional[Message] = None

# ----------------------------------------------

@router.post("/webhook")
async def telegram_webhook(update: TelegramUpdate):
    """
    Endpoint for receiving Telegram webhook updates.
    Now uses Pydantic models to support interactive testing via Swagger UI (/docs).
    """
    
    # 1. Print the entire update object to console (as a dict)
    print("\n--- Received Telegram Update ---")
    data = update.model_dump()
    print(data)
    print("--------------------------------\n")

    message = update.message
    if not message:
        return {"status": "ok"}

    # 2. Detect if message type is text or voice
    text = message.text
    voice = message.voice

    if text:
        # Print: Received text message: <text>
        print(f"Received text message: {text}")
    elif voice:
        # If message contains voice, print: Voice message received with file_id: <file_id>
        file_id = voice.file_id
        print(f"Voice message received with file_id: {file_id}")
    else:
        logger.info("Received a message that is neither text nor voice.")

    # 3. Return a success response to Telegram
    return {"status": "ok"}
