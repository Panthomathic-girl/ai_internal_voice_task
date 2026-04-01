import os


class Settings:
    # Core app settings
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")

    # JWT settings
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "fallback-dev-secret-CHANGE-ME")
    JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

    # Primary app database
    DATABASE_URL = os.getenv("DATABASE_URL")

    # Doodle 360 HTTP API settings
    DOODLE360_BASE_URL = os.getenv(
        "DOODLE360_BASE_URL",
        "http://doodlebluelive.com:2099/api/v1/open",
    ).rstrip("/")
    DOODLE360_API_KEY = os.getenv("DOODLE360_API_KEY")
    DOODLE360_TIMEOUT_SECONDS = int(os.getenv("DOODLE360_TIMEOUT_SECONDS", "20"))

    # Doodle 360 staging database credentials
    # Kept here for centralized configuration as requested.
    # These are not used by the current webhook flow because it integrates through HTTP APIs.
    DOODLE360_STAGING_DB_HOST = os.getenv("DATABASE_HOST", "144.24.131.42")
    DOODLE360_STAGING_DB_NAME = os.getenv("DB_NAME", "doodle360_staging")
    DOODLE360_STAGING_DB_USERNAME = os.getenv("DB_USERNAME", "doodle360_user")
    DOODLE360_STAGING_DB_PASSWORD = os.getenv("DB_PASSWORD", "Doodle@123")
    DOODLE360_STAGING_DB_PORT = int(os.getenv("DB_PORT", "3306"))


settings = Settings()
