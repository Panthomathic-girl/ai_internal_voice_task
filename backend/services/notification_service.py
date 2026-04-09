import requests
import logging
from backend.config import settings

logger = logging.getLogger(__name__)

class NotificationService:
    def __init__(self):
        self.bot_token = settings.TELEGRAM_BOT_TOKEN

    def send_telegram_notification(self, telegram_user_id: int, message: str):
        """Sends a message via Telegram bot."""
        if not self.bot_token or not telegram_user_id:
            logger.warning("Missing Bot Token or User ID for notification.")
            return

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": telegram_user_id,
            "text": message,
            "parse_mode": "HTML"
        }
        
        try:
            resp = requests.post(url, json=payload)
            if resp.status_code != 200:
                logger.error(f"Telegram Notification Error: {resp.text}")
        except Exception as e:
            logger.error(f"Failed to send Telegram notification: {e}")

    def notify_assignee(self, user_full_name: str, telegram_user_id: int, task_title: str, assigned_by: str):
        """Standard notification for a new task."""
        message = (
            f"🔔 <b>New Task Assigned!</b>\n\n"
            f"<b>Title:</b> {task_title}\n"
            f"<b>Assigned By:</b> {assigned_by}\n\n"
            f"Please check the <a href='http://localhost:3000'>Saran Tracker Dashboard</a> for details."
        )
        self.send_telegram_notification(telegram_user_id, message)

    def notify_pm_assignment(self, pm_name: str, telegram_user_id: int, task_title: str, admin_name: str):
        """Notify a PM when a task has been assigned through the bot."""
        message = (
            f"🔔 <b>New Task Assigned by {admin_name}</b>\n\n"
            f"<b>PM:</b> {pm_name}\n"
            f"<b>Task:</b> {task_title}\n\n"
            f"Please check your dashboard for details."
        )
        self.send_telegram_notification(telegram_user_id, message)

    def confirm_to_leadership(self, leadership_telegram_id: int, task_count: int):
        """Confirm task creation to the assigner."""
        message = f"✅ Success! I've created <b>{task_count}</b> task(s) from your voice note."
        self.send_telegram_notification(leadership_telegram_id, message)
