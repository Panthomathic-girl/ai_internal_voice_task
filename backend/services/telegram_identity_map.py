from typing import Dict, Optional


# Static mapping between Telegram numeric IDs used by the bot
# and telegram usernames returned by Doodle 360.
USER_MAPPING: Dict[int, Dict[str, str]] = {
    1872261349: {
        "full_name": "DinaKaran",
        "telegram_username": "@VermaShalini22",
    },
    1952503403: {
        "full_name": "Vikeshkaran P",
        "telegram_username": "@Suriya_db"
    },
    5640636329: {
        "full_name": "Abinash Baskar",
        "telegram_username": "@abinashbaskar_db"
    },

}


def normalize_username(username: Optional[str]) -> Optional[str]:
    if not username:
        return None
    username = username.strip()
    if not username:
        return None
    return username if username.startswith("@") else f"@{username}"


def get_username_for_telegram_id(telegram_id: int) -> Optional[str]:
    user = USER_MAPPING.get(telegram_id)
    if not user:
        return None
    return normalize_username(user.get("telegram_username"))


def get_telegram_id_for_username(telegram_username: Optional[str]) -> Optional[int]:
    normalized = normalize_username(telegram_username)
    if not normalized:
        return None

    for telegram_id, user in USER_MAPPING.items():
        if normalize_username(user.get("telegram_username")) == normalized:
            return telegram_id
    return None


def get_username_from_update(
    telegram_id: int,
    telegram_username: Optional[str],
) -> Optional[str]:
    normalized = normalize_username(telegram_username)
    if normalized:
        return normalized
    return get_username_for_telegram_id(telegram_id)
