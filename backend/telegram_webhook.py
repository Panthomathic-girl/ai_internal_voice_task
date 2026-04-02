from difflib import SequenceMatcher
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field
import logging
import requests

from services.ai_pipeline_service import AIPipelineService
from services.doodle360_service import Doodle360Service
from services.notification_service import NotificationService
from services.telegram_identity_map import (
    get_telegram_id_for_username,
    get_username_from_update,
    normalize_username,
)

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

def _pick_best_pm_match(
    mentioned_pm_name: Optional[str],
    allotted_pms: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    if not mentioned_pm_name:
        return None

    target = mentioned_pm_name.strip().lower()
    best_match = None
    best_score = 0.0

    for pm in allotted_pms:
        pm_name = (pm.get("pm_name") or pm.get("full_name") or pm.get("name") or "").strip()
        if not pm_name:
            continue

        score = SequenceMatcher(None, target, pm_name.lower()).ratio()
        if target in pm_name.lower():
            score = max(score, 0.95)

        if score > best_score:
            best_score = score
            best_match = pm

    return best_match if best_score >= 0.75 else None


def _build_doodle_task_payload(
    task_data: Dict[str, Any],
    admin: Dict[str, Any],
    pm: Dict[str, Any],
    transcript: Optional[str],
    audio_file_url: Optional[str],
) -> Dict[str, Any]:
    admin_first_name = admin.get("firstName") or ""
    admin_last_name = admin.get("lastName") or ""
    admin_full_name = " ".join(part for part in [admin_first_name, admin_last_name] if part).strip()
    return {
        "task_title": task_data.get("task_title") or task_data.get("title") or "New Task from AI",
        "date_assigned": date.today().isoformat(),
        "team": task_data.get("team") or admin_first_name or "Leadership",
        "account_name": task_data.get("account_name") or "Testing1",
        "task_type": task_data.get("task_type") or "Proposal",
        "task_description": task_data.get("description") or task_data.get("details") or "",
        "assigned_to": pm.get("pm_name") or pm.get("full_name") or "PM",
        "assigned_by": admin_full_name or "Admin",
        "priority": task_data.get("priority") or "High",
        "deadline": task_data.get("deadline") or date.today().isoformat(),
        "status": "Pending",
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "comments": transcript or "",
        "task_health": "On Track",
    }


async def _process_update(update: TelegramUpdate):
    if not update.message:
        return {"status": "ok"}

    sender_telegram_id = update.message.from_user.id
    notif_service = NotificationService()
    doodle_service = Doodle360Service()
    ai_service = AIPipelineService()

    # Resolve Telegram username from the update or identity map
    sender_telegram_username = get_username_from_update(
        sender_telegram_id,
        update.message.from_user.username,
    )

    if not sender_telegram_username:
        logger.warning(
            "Telegram user could not be resolved for numeric ID %s",
            sender_telegram_id,
        )
        return {"status": "unauthorized"}

    # 1. Verify user via Doodle 360
    try:
        admin = doodle_service.verify_telegram_user(sender_telegram_username)
    except requests.RequestException:
        notif_service.send_telegram_notification(
            sender_telegram_id,
            "❌ There was an error connecting to the verification service. Please try again later."
        )
        return {"status": "error", "message": "authorization_lookup_failed"}

    if not admin:
        logger.warning("Unauthorized access attempt by Telegram ID: %s", sender_telegram_id)
        notif_service.send_telegram_notification(
            sender_telegram_id,
            f"❌ Unauthorized access. Your Telegram account ({sender_telegram_username}) is not recognized by the system."
        )
        return {"status": "unauthorized"}

    admin_name = (
        " ".join(
            part for part in [admin.get("firstName"), admin.get("lastName")] if part
        ).strip()
        or update.message.from_user.first_name
        or "Admin"
    )

    # 2. Fetch allotted PMs from Doodle 360
    try:
        allotted_pms = doodle_service.get_allotted_pms(sender_telegram_username)
    except requests.RequestException:
        notif_service.send_telegram_notification(
            sender_telegram_id,
            "❌ I could not verify your allotted PM list right now. Please try again shortly.",
        )
        return {"status": "error", "message": "allotted_pms_lookup_failed"}

    if not allotted_pms:
        notif_service.send_telegram_notification(
            sender_telegram_id,
            "⚠️ You don't have any allotted PMs in the system. Please ensure your account is set up correctly."
        )
        return {"status": "error", "message": "no_pms_allotted"}

    if update.message.voice:
        file_id = update.message.voice.file_id
        logger.info("Processing voice note from %s", admin_name)
        extracted_tasks = await ai_service.process_voice_note(file_id, admin_name, allotted_pms)
    elif update.message.text:
        text_content = update.message.text.strip()
        if text_content.startswith("/"):
            return {"status": "ok"}
        logger.info("Processing text message from %s", admin_name)
        extracted_tasks = await ai_service.process_text_message(text_content, admin_name, allotted_pms)
    else:
        return {"status": "ok"}

    if not extracted_tasks:
        notif_service.send_telegram_notification(
            sender_telegram_id,
            "❌ I could not identify a task from your message. Please try again with the PM name and task details.",
        )
        return {"status": "ok", "created_count": 0}

    created_count = 0
    invalid_pm_found = False

    for task_data in extracted_tasks:
        matched_pm = _pick_best_pm_match(task_data.get("mentioned_pm_name"), allotted_pms)
        if not matched_pm:
            invalid_pm_found = True
            notif_service.send_telegram_notification(
                sender_telegram_id,
                "The PM you have mentioned is not allotted to you. Please kindly allot tasks to your allotted PM.",
            )
            continue

        # Create task in Doodle 360
        payload = _build_doodle_task_payload(
            task_data=task_data,
            admin=admin,
            pm=matched_pm,
            transcript=task_data.get("transcript"),
            audio_file_url=task_data.get("audio_file_url"),
        )
        try:
            doodle_service.create_task([payload])
        except requests.RequestException:
            logger.exception("Failed to create task in Doodle 360")
            notif_service.send_telegram_notification(
                sender_telegram_id,
                "❌ I extracted the task, but saving it failed. Please try again in a moment.",
            )
            continue

        created_count += 1
        pm_name = matched_pm.get("pm_name") or matched_pm.get("full_name") or matched_pm.get("name") or "PM"
        notif_service.send_telegram_notification(
            sender_telegram_id,
            f"✅ Task successfully assigned to <b>{pm_name}</b>.",
        )


        logger.info("DEBUG matched_pm keys/values: %s", matched_pm)
        pm_telegram_id = get_telegram_id_for_username(
            matched_pm.get("telegramId") or matched_pm.get("telegram_username")
        )
        if pm_telegram_id:
            notif_service.notify_pm_assignment(
                pm_name,
                int(pm_telegram_id),
                payload["task_title"],
                admin_name,
            )
        else:
            logger.warning(
                "No numeric Telegram ID mapping found for PM username %s",
                matched_pm.get("telegramId") or matched_pm.get("telegram_username"),
            )

    if created_count:
        notif_service.confirm_to_leadership(sender_telegram_id, created_count)
    elif not invalid_pm_found:
        notif_service.send_telegram_notification(
            sender_telegram_id,
            "❌ No task was created from this message.",
        )

    return {"status": "ok", "created_count": created_count}


# --- Webhook Endpoints ---

@router.post("/webhook")
async def telegram_webhook(update: TelegramUpdate):
    """
    Backward-compatible Telegram webhook endpoint.
    """
    return await _process_update(update)


@router.post("/telegram-webhook")
async def ai_telegram_webhook(update: TelegramUpdate):
    """
    Input API intended for Doodle 360 integration.
    """
    return await _process_update(update)
