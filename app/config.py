"""Application configuration loaded from environment variables."""

from pathlib import Path
from pydantic import BaseModel
from dotenv import load_dotenv
import os

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings(BaseModel):
    base_dir: Path = BASE_DIR
    db_path: Path = BASE_DIR / "jobs.db"
    resumes_dir: Path = BASE_DIR / "resumes"
    browser_profile_dir: Path = BASE_DIR / "browser_profile"
    templates_dir: Path = BASE_DIR / "templates"
    about_me_path: Path = BASE_DIR / "about_me.md"

    llm_provider: str = os.getenv("LLM_PROVIDER", "groq").lower()
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")

    gemini_fast_model: str = os.getenv("GEMINI_FAST_MODEL", "gemini-flash-lite-latest")
    gemini_pro_model: str = os.getenv("GEMINI_PRO_MODEL", "gemini-flash-lite-latest")
    openai_fast_model: str = os.getenv("OPENAI_FAST_MODEL", "gpt-4o-mini")
    openai_pro_model: str = os.getenv("OPENAI_PRO_MODEL", "gpt-4o")
    groq_fast_model: str = os.getenv("GROQ_FAST_MODEL", "llama-3.3-70b-versatile")
    anthropic_pro_model: str = os.getenv("ANTHROPIC_PRO_MODEL", "claude-3-5-sonnet-latest")

    database_url: str = os.getenv("DATABASE_URL", "")

    scrape_interval_minutes: int = int(os.getenv("SCRAPE_INTERVAL_MINUTES", "120"))

    mail_server: str = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    mail_port: int = int(os.getenv("MAIL_PORT", "587"))
    mail_use_tls: bool = os.getenv("MAIL_USE_TLS", "True").lower() == "true"
    mail_username: str = os.getenv("MAIL_USERNAME", "")
    mail_password: str = os.getenv("MAIL_PASSWORD", "")
    mail_default_sender: str = os.getenv("MAIL_DEFAULT_SENDER", "")
    notify_email: str = os.getenv("NOTIFY_EMAIL", "shabberhussain934@gmail.com")


settings = Settings()
settings.resumes_dir.mkdir(parents=True, exist_ok=True)
settings.browser_profile_dir.mkdir(parents=True, exist_ok=True)
