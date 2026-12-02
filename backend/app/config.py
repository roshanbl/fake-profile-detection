import os
from pathlib import Path
from pydantic_settings import BaseSettings


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    app_name: str = "ARCHIVE-09 // FAKE PROFILE DETECTION"
    app_version: str = "1.0.0"
    database_url: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{(BASE_DIR / 'data' / 'archive.db').as_posix()}"
    )
    request_timeout_sec: float = 10.0
    max_retries: int = 2
    rate_limit_per_minute: int = 30
    retention_days: int = 90

    # Optional authorized platform API credentials (never logged or exposed)
    instagram_access_token: str = ""
    facebook_access_token: str = ""
    x_bearer_token: str = ""
    tiktok_access_token: str = ""
    linkedin_access_token: str = ""
    youtube_api_key: str = ""
    telegram_bot_token: str = ""
    reddit_user_agent: str = "Archive09Detector/1.0 (detection-only research)"

    model_config = {"env_file": ".env", "extra": "ignore"}

    def ensure_dirs(self) -> None:
        (BASE_DIR / "data").mkdir(parents=True, exist_ok=True)


settings = Settings()
