import os


class Settings:
    # AI Services (Google Gemini)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

    # Telegram Bot
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

    # Doodle 360 HTTP API
    DOODLE360_BASE_URL = os.getenv(
        "DOODLE360_BASE_URL",
        # "https://api.doodle360.in/api/v1/open",
        "http://doodlebluelive.com:2099/api/v1/open",
    ).rstrip("/")
    DOODLE360_API_KEY = os.getenv("DOODLE360_API_KEY")
    DOODLE360_TIMEOUT_SECONDS = int(os.getenv("DOODLE360_TIMEOUT_SECONDS", "20"))


settings = Settings()
