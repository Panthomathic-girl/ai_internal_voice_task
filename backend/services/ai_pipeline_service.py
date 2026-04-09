import os
import logging
import requests
import json
from typing import Optional, List, Dict, Any
from datetime import date, datetime, timedelta
from backend.config import settings

logger = logging.getLogger(__name__)

class AIPipelineService:
    def __init__(self):
        self.groq_api_key = settings.GROQ_API_KEY
        self.telegram_bot_token = settings.TELEGRAM_BOT_TOKEN

    async def process_voice_note(
        self,
        file_id: str,
        sender_name: str,
        allowed_pms: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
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
            tasks = await self._extract_tasks_with_llm(transcript, sender_name, allowed_pms)
            
            # Add transcript reference to each task for audit
            for task in tasks:
                task["transcript"] = transcript
                task["audio_file_url"] = f"https://api.telegram.org/file/bot{self.telegram_bot_token}/{file_id}"
            
            return tasks
        finally:
            # Cleanup
            if os.path.exists(file_path):
                os.remove(file_path)

    async def process_text_message(
        self,
        text: str,
        sender_name: str,
        allowed_pms: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Process a plain text message from Telegram.
        Skips download/transcription — goes directly to LLM extraction.
        """
        if not text or len(text.strip()) < 3:
            return []

        tasks = await self._extract_tasks_with_llm(text, sender_name, allowed_pms)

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

    async def _extract_tasks_with_llm(
        self,
        transcript: str,
        sender_name: str,
        allowed_pms: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Extracts structured JSON using Groq Llama 3 models."""
        pm_lines = []
        for pm in allowed_pms:
            pm_name = pm.get("pm_name") or pm.get("full_name") or pm.get("name") or "Unknown"
            pm_id = pm.get("doodle_id") or pm.get("id")
            pm_telegram_username = pm.get("telegramId") or pm.get("telegram_username")
            pm_lines.append(
                f"{pm_name} (id: {pm_id}, telegram_username: {pm_telegram_username})"
            )

        # Pre-compute upcoming dates so the LLM doesn't miscalculate day-of-week
        today = date.today()
        now = datetime.now()
        upcoming_dates = []
        for i in range(8):
            d = today + timedelta(days=i)
            label = "Today" if i == 0 else ("Tomorrow" if i == 1 else d.strftime("%A"))
            upcoming_dates.append(f"  - {label}: {d.strftime('%Y-%m-%d')} ({d.strftime('%A')})")
        upcoming_dates_str = "\n".join(upcoming_dates)

        prompt = f"""
        Extract tasks from this transcript spoken by {sender_name}.
        Allowed Project Managers for this admin: {', '.join(pm_lines) if pm_lines else 'None provided'}
        
        Current Date & Time: {now.strftime('%Y-%m-%d %H:%M:%S')} ({today.strftime('%A')})
        
        UPCOMING DATES REFERENCE (use this to resolve day references like "this Friday", "coming Monday", "tomorrow", etc.):
{upcoming_dates_str}
        
        Transcript: "{transcript}"
        
        RULES:
        1. Extract the PM name exactly as mentioned in the transcript into "mentioned_pm_name".
        2. Also return "matched_pm_id", "matched_pm_name", and "matched_pm_telegram_username" only when the mentioned PM clearly matches one person from the Allowed Project Managers list.
        3. If multiple tasks are mentioned, return multiple objects in the "tasks" array.
        4. Priority should be "High", "Medium", or "Low".
        5. task_type MUST be one of: Pre-sales Call/Meeting, RFP, Proposal, Delivery, Escalation, Email Reply, Profile Sourcing, Resource Allocation, Sign off, Contracts, Payment follow up, Kick off Meeting, Client Meeting setup/Invite, Follow up, Project Status, Approach/Plan, Prototype.
        6. DEADLINE DATE: Use the UPCOMING DATES REFERENCE above to resolve day names. "Coming Friday" or "this Friday" means the NEXT Friday from today. Do NOT guess — use only the reference table.
        7. DEADLINE TIME: If the user mentions a specific time (e.g., "by 1 pm", "before 3 pm", "at 5:30"), extract it into "deadline_time" in HH:MM:SS (24-hour) format. Examples: "1 pm" = "13:00:00", "9 am" = "09:00:00", "5:30 pm" = "17:30:00". If no time is mentioned, set "deadline_time" to null.
        8. IDENTIFY THE PROJECT/ACCOUNT: Look for project names or client names mentioned (e.g., "for the Comviva project", "work on Cloud App"). Extract this into "account_name" and keep the "task_title" concise.
        9. Return null for any PM matching field when the transcript mentions no PM or the match is unclear.
        
        OUTPUT FORMAT (JSON ONLY):
        {{
          "tasks": [
            {{
              "mentioned_pm_name": "String or null",
              "matched_pm_id": "String or null",
              "matched_pm_name": "String or null",
              "matched_pm_telegram_username": "String or null",
              "task_title": "String",
              "description": "String",
              "priority": "High/Medium/Low",
              "deadline": "YYYY-MM-DD or null",
              "deadline_time": "HH:MM:SS or null",
              "account_name": "String or null",
              "task_type": "One of the types above"
            }}
          ]
        }}
        """

        if not self.groq_api_key:
            return [{
                "mentioned_pm_name": None,
                "matched_pm_id": None,
                "matched_pm_name": None,
                "matched_pm_telegram_username": None,
                "task_title": "Mock Task",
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
