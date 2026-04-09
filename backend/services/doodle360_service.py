import logging
from typing import Any, Dict, List, Optional

import requests
from backend.config import settings


logger = logging.getLogger(__name__)


class Doodle360Service:
    """
    Thin client for the Doodle 360 APIs used by the Telegram AI webhook.
    """

    def __init__(self):
        self.base_url = settings.DOODLE360_BASE_URL
        self.api_key = settings.DOODLE360_API_KEY
        self.timeout = settings.DOODLE360_TIMEOUT_SECONDS

    def _headers(self) -> Dict[str, str]:
        headers = {
            "Accept": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _post_headers(self) -> Dict[str, str]:
        headers = self._headers()
        headers["Content-Type"] = "application/json"
        return headers

    def _ensure_base_url(self) -> None:
        if not self.base_url:
            raise ValueError("DOODLE360_BASE_URL is not configured.")

    def verify_telegram_user(self, telegram_username: str) -> Optional[Dict[str, Any]]:
        self._ensure_base_url()
        # Keep the @ prefix — the Doodle 360 API expects it
        url = f"{self.base_url}/users/verify-telegram/{telegram_username}"

        try:
            response = requests.get(url, headers=self._headers(), timeout=self.timeout)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            data = response.json()
            return data.get("data", data)
        except requests.RequestException as exc:
            logger.error("Doodle 360 verify-telegram failed for %s: %s", telegram_username, exc)
            raise


    def get_allotted_pms(self, admin_telegram_username: str) -> List[Dict[str, Any]]:
        self._ensure_base_url()
        url = f"{self.base_url}/admin/{admin_telegram_username}/allotted-pms"

        try:
            response = requests.get(url, headers=self._headers(), timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            items = data.get("data", data)
            return items if isinstance(items, list) else []
        except requests.RequestException as exc:
            logger.error(
                "Doodle 360 allotted-pms failed for admin %s: %s",
                admin_telegram_username,
                exc,
            )
            raise

    def get_tasks_list(self) -> List[Dict[str, Any]]:
        """Fetch all tasks from Doodle 360."""
        self._ensure_base_url()
        url = f"{self.base_url}/tasks/list"

        try:
            response = requests.get(url, headers=self._headers(), timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            items = data.get("data", data)
            return items if isinstance(items, list) else []
        except requests.RequestException as exc:
            logger.error("Doodle 360 get-tasks-list failed: %s", exc)
            raise

    def create_task(self, payload: List[Dict[str, Any]]) -> Dict[str, Any]:
        self._ensure_base_url()
        url = f"{self.base_url}/tasks/create"

        try:
            response = requests.post(
                url,
                headers=self._post_headers(),
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()
            return data.get("data", data)
        except requests.RequestException as exc:
            logger.error("Doodle 360 create-task failed: %s", exc)
            raise

