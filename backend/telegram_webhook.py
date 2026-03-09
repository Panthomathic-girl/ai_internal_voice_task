from fastapi import APIRouter, Request, Depends
from pydantic import BaseModel, Field
from typing import Optional
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database.connection import get_db
from table_models.users import User, UserRole
from services.ai_pipeline_service import AIPipelineService
from services.task_service import TaskService
from services.notification_service import NotificationService
from schemas.tasks import TaskCreate

logger = logging.getLogger(__name__)
router = APIRouter()

# --- Pydantic Models for Webhook ---
class FromUser(BaseModel):
    id: int
    first_name: str
    username: Optional[str] = None

class Voice(BaseModel):
    file_id: str

class Message(BaseModel):
    message_id: int
    from_user: FromUser = Field(..., alias="from")
    text: Optional[str] = None
    voice: Optional[Voice] = None

    class Config:
        populate_by_name = True

class TelegramUpdate(BaseModel):
    update_id: int
    message: Optional[Message] = None

# --- Webhook Endpoint ---

@router.post("/webhook")
async def telegram_webhook(update: TelegramUpdate, db: AsyncSession = Depends(get_db)):
    """
    Handles internal Telegram bot updates.
    Converts voice notes to tasks automatically.
    """
    if not update.message:
        return {"status": "ok"}

    sender_telegram_id = update.message.from_user.id
    
    # 1. Verify Sender (Must be a registered Leadership user)
    result = await db.execute(
        select(User).where(User.telegram_user_id == sender_telegram_id)
    )
    user = result.scalar_one_or_none()

    if not user or user.role not in [UserRole.LEADERSHIP, UserRole.ADMIN]:
        print(f"Unauthorized access attempt by Telegram ID: {sender_telegram_id}")
        return {"status": "unauthorized"}

    # 2. Process Voice Message
    if update.message.voice:
        file_id = update.message.voice.file_id
        print(f"Processing voice note from {user.full_name}...")

        ai_service = AIPipelineService()
        task_service = TaskService(db)
        notif_service = NotificationService()

        try:
            # AI Magic: Transcript -> JSON
            extracted_tasks = await ai_service.process_voice_note(file_id, sender_telegram_id)
            
            created_count = 0
            for task_data in extracted_tasks:
                # Defensive key check to prevent 'task_title' KeyError
                title = task_data.get("task_title") or task_data.get("title") or "New Task from Voice"
                desc = task_data.get("description") or task_data.get("details") or ""
                assignee_id = task_data.get("assigned_to")
                
                # Validate deadline format (YYYY-MM-DD)
                deadline_val = task_data.get("deadline")
                if deadline_val:
                    try:
                        from datetime import date
                        if isinstance(deadline_val, str):
                            date.fromisoformat(deadline_val)
                    except ValueError:
                        deadline_val = None # Ignore invalid date strings like "next Tuesday"
                
                new_task = TaskCreate(
                    task_title=title,
                    description=desc,
                    assigned_to=assignee_id,
                    assigned_by=user.id,  # Leadership user who sent the voice note
                    priority=task_data.get("priority", "Medium"),
                    deadline=deadline_val,
                    account_name=task_data.get("account_name"),
                    task_type=task_data.get("task_type", "Follow up"),
                    created_by_bot=True,
                    transcript=task_data.get("transcript"),
                    audio_file_url=task_data.get("audio_file_url")
                )

                # Save to DB (create_task takes only task_data)
                created_task = await task_service.create_task(new_task)
                created_count += 1

                # Send Notification to Assignee
                if created_task.assignee and created_task.assignee.telegram_user_id:
                    notif_service.notify_assignee(
                        created_task.assignee.full_name,
                        created_task.assignee.telegram_user_id,
                        created_task.task_title,
                        user.full_name
                    )

            # Confirm back to Leadership
            notif_service.confirm_to_leadership(sender_telegram_id, created_count)
            print(f"Successfully created {created_count} tasks.")

        except Exception as e:
            logger.error(f"Error in task extraction pipeline: {e}")
            notif_service.send_telegram_notification(
                sender_telegram_id, 
                "❌ Sorry, I encountered an error while processing your voice note. Please try again or create the task manually."
            )

    return {"status": "ok"}
