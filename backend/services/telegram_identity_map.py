from typing import Dict, Optional


# Static mapping between Telegram numeric IDs used by the bot
# and telegram usernames returned by Doodle 360.
USER_MAPPING: Dict[int, Dict[str, str]] = {
    #Super Admin
    1872261349: {
        "full_name": "Saravanan Manoharan",
        "telegram_username": "@Saran Jay",
    },
    #Admin
    # 1872261349: {
    #     "full_name": "Dinakaran S",
    #     "telegram_username": "@VermaShalini22"
    # },
    934716295: {
        "full_name": "Dinakaran S",
        "telegram_username": "@Dinakaran0"
    },
    574743714: {
        "full_name": "Akash K S",
        "telegram_username": "@ksakash"
    },
    #PM's Under DinaKaran S
    1952503403: {
        "full_name": "Vikeshkaran P",
        "telegram_username": "@Suriya_db"
    },
    # 5013265314: {
    #     "full_name": "Vikeshkaran P",
    #     "telegram_username": "@Amuuuuuuu"
    # },

    1724554221: {
        "full_name": "Vennila S",
        "telegram_username": "@Vennilas"
    },
    1067815316: {
        "full_name": "Ashok Kumar V",
        "telegram_username": "@ashok_dd"
    },
    1853574518: {
        "full_name": "Ashikha Kripakar",
        "telegram_username": "@ashikha_kripakar"
    },
    608741098: {
        "full_name": "Amit Kumar",
        "telegram_username": "@Amitravikumar"
    },
   5640636329: {
        "full_name": "Abinash Baskar",
        "telegram_username": "@abinashbaskar_db"
    },
    #PM's Comes Under Akash K S
    748321244: {
        "full_name": "Vasu  P",
        "telegram_username": "@Vasu_Purushothaman"
    },
    1262822761: {
        "full_name": "Suganya Ramasamy",
        "telegram_username": "@suganya_01"
    },
    2131534861: {
        "full_name": "Mohamed Abdul Ibrahim Khaja Mohideen",
        "telegram_username": "@md_ab_ibrahim"
    },
    1563534974: {
        "full_name": "Kalpana G",
        "telegram_username": "@kalpanakrishna"
    },
    5916704776: {
        "full_name": "Deeshik B",
        "telegram_username": "@Deeshik"
    }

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
