import os
import logging
import requests
import json
from typing import Optional, List, Dict, Any
from datetime import date
from database.connection import AsyncSessionLocal
from table_models.users import User, UserRole
from table_models.tasks import TaskPriority, TaskStatus
from services.user_service import UserService
from sqlalchemy import select

logger = logging.getLogger(__name__)

class AIPipelineService:
    def __init__(self):
        self.groq_api_key = os.getenv("GROQ_API_KEY")
        self.telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN")

    async def process_voice_note(self, file_id: str, sender_telegram_id: int) -> List[Dict[str, Any]]:
        """
        Complete pipeline: 
        1. Download file from Telegram
        2. Transcribe using Groq (Whisper large v3)
        3. Extract JSON using Groq (Llama 3)
        4. Return list of task objects
        """
        # 1. Download the file
        file_path = self._download_telegram_file(file_id)
        if not file_path:
            raise ValueError("Failed to download audio from Telegram.")

        try:
            # 2. Transcribe (Groq Whisper)
            transcript = self._transcribe_audio(file_path)
            logger.info(f"Transcript: {transcript}")

            if not transcript or len(transcript.strip()) < 2:
                return []

            # 3. Extract Tasks (Groq LLM)
            tasks = await self._extract_tasks_with_llm(transcript, sender_telegram_id)
            
            # Add transcript reference to each task for audit
            for task in tasks:
                task["transcript"] = transcript
                task["audio_file_url"] = f"https://api.telegram.org/file/bot{self.telegram_bot_token}/{file_id}"
            
            return tasks
        finally:
            # Cleanup
            if os.path.exists(file_path):
                os.remove(file_path)

    async def process_text_message(self, text: str, sender_telegram_id: int) -> List[Dict[str, Any]]:
        """
        Process a plain text message from Telegram.
        Skips download/transcription — goes directly to LLM extraction.
        """
        if not text or len(text.strip()) < 3:
            return []

        tasks = await self._extract_tasks_with_llm(text, sender_telegram_id)

        # Add the original text as the transcript reference
        for task in tasks:
            task["transcript"] = text
            task["audio_file_url"] = None

        return tasks

    def _download_telegram_file(self, file_id: str) -> Optional[str]:
        """Downloads voice note from Telegram and returns local path."""
        url = f"https://api.telegram.org/bot{self.telegram_bot_token}/getFile?file_id={file_id}"
        resp = requests.get(url).json()
        if not resp.get("ok"):
            return None
        
        file_path_on_telegram = resp["result"]["file_path"]
        download_url = f"https://api.telegram.org/file/bot{self.telegram_bot_token}/{file_path_on_telegram}"
        
        local_filename = f"/tmp/{file_id}.ogg"
        with requests.get(download_url, stream=True) as r:
            with open(local_filename, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        return local_filename

    def _transcribe_audio(self, file_path: str) -> str:
        """Transcribes audio using Groq Whisper-large-v3-turbo."""
        if not self.groq_api_key:
            return "This is a mock transcript. Please set GROQ_API_KEY in .env. Prepare Synnect proposal for Thursday."

        url = "https://api.groq.com/openai/v1/audio/transcriptions"
        headers = {"Authorization": f"Bearer {self.groq_api_key}"}
        with open(file_path, "rb") as audio:
            files = {"file": audio, "model": (None, "whisper-large-v3-turbo")}
            resp = requests.post(url, headers=headers, files=files)
            if resp.status_code != 200:
                logger.error(f"Groq Transcription Error: {resp.text}")
                return ""
            return resp.json().get("text", "")

    async def _extract_tasks_with_llm(self, transcript: str, sender_id: int) -> List[Dict[str, Any]]:
        """Extracts structured JSON using Groq Llama 3 models."""
        
        # Get list of team members for context
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(User).where(User.role.in_([UserRole.ASSIGNEE, UserRole.PROJECT_MANAGER, UserRole.LEADERSHIP]))
            )
            all_members = result.scalars().all()
            member_names = [f"{u.full_name} (UUID: {u.id})" for u in all_members]
            
            # Find the sender
            result = await db.execute(select(User).where(User.telegram_user_id == sender_id))
            sender = result.scalar_one_or_none()
            sender_name = sender.full_name if sender else "Unknown"

        prompt = f"""
        Extract tasks from this transcript spoken by {sender_name}.
        Known Team Members: {', '.join(member_names)}
        
        Today's Date: {date.today().strftime('%Y-%m-%d')} (Day: {date.today().strftime('%A')})
        Transcript: "{transcript}"
        
        RULES:
        1. Match assigned_to to the exactly UUID provided in the Known Team Members list.
        2. If multiple tasks are mentioned, return multiple objects in the "tasks" array.
        3. Priority should be "High", "Medium", or "Low".
        4. task_type MUST be one of: Pre-sales Call/Meeting, RFP, Proposal, Delivery, Escalation, Email Reply, Profile Sourcing, Resource Allocation, Sign off, Contracts, Payment follow up, Kick off Meeting, Client Meeting setup/Invite, Follow up, Project Status, Approach/Plan, Prototype.
        5. deadline MUST be in YYYY-MM-DD format based on Today's Date. If no year is mentioned, use 2026.
        6. IDENTIFY THE PROJECT/ACCOUNT: Look for project names or client names mentioned (e.g., "for the Comviva project", "work on Cloud App"). Extract this into "account_name" and keep the "task_title" concise.
        
        OUTPUT FORMAT (JSON ONLY):
        {{
          "tasks": [
            {{
              "task_title": "String",
              "description": "String",
              "assigned_to": "UUID or null",
              "priority": "High/Medium/Low",
              "deadline": "YYYY-MM-DD or null",
              "account_name": "String or null",
              "task_type": "One of the types above"
            }}
          ]
        }}
        """

        if not self.groq_api_key:
            return [{
                "task_title": "Mock Task",
                "assigned_to": None,
                "priority": "Medium",
                "account_name": "Internal"
            }]

        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {self.groq_api_key}", "Content-Type": "application/json"}
        payload = {
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {"role": "system", "content": "You are a task extraction AI. Return ONLY a valid JSON object with the key 'tasks'."},
                {"role": "user", "content": prompt}
            ],
            "response_format": {"type": "json_object"}
        }
        
        resp = requests.post(url, headers=headers, json=payload)
        if resp.status_code != 200:
            logger.error(f"Groq LLM Error: {resp.text}")
            return []
        
        try:
            result = resp.json()
            raw_json = result['choices'][0]['message']['content']
            data = json.loads(raw_json)
            return data.get("tasks", [])
        except Exception as e:
            logger.error(f"Failed to parse Groq response: {e}")
            return []
