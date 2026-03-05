from fastapi import FastAPI
from dotenv import load_dotenv
import os
from telegram_webhook import router as telegram_router

# Load environment variables from .env file
load_dotenv()

app = FastAPI(title="Voice Task Automation Bot API")

# Include the Telegram webhook router with a prefix
app.include_router(telegram_router, prefix="/telegram", tags=["Telegram"])

@app.get("/")
async def root():
    """
    Root endpoint to confirm the backend is running.
    """
    return {
        "message": "Voice Task Bot Backend Running"
    }

if __name__ == "__main__":
    import uvicorn
    # For local development run: uvicorn main:app --reload
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
