"""
OMAR IT Cyber Academy - Configuration
Loads secrets and runtime settings from environment variables (.env supported).
API keys remain strictly in Backend environment variables and are NEVER sent to the Frontend.
"""
import os
import secrets

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_dotenv_file(path=None):
    env_path = path or os.path.join(BASE_DIR, ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            os.environ.setdefault(key, val)


load_dotenv_file()


class Config:
    APP_NAME = os.environ.get("APP_NAME", "OMAR IT Cyber Academy")
    ENV = os.environ.get("APP_ENV", "development")
    DEBUG = os.environ.get("APP_DEBUG", "false").lower() == "true"
    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = int(os.environ.get("PORT", "8000"))
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH", os.path.join(BASE_DIR, "data", "omar_it.db")
    )
    UPLOAD_FOLDER = os.environ.get(
        "UPLOAD_FOLDER", os.path.join(BASE_DIR, "static", "uploads")
    )
    MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_BYTES", str(5 * 1024 * 1024)))
    SESSION_COOKIE_NAME = "omar_it_session"
    SESSION_LIFETIME_DAYS = int(os.environ.get("SESSION_LIFETIME_DAYS", "7"))
    COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "false").lower() == "true"

    # Initial Admin Bootstrap (override in .env before production deployment)
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@omarit.local")
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "omar_admin")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "OmarIT@2026!Admin")
    ADMIN_FULL_NAME = os.environ.get("ADMIN_FULL_NAME", "Omar Amer Abdi")

    # Backend-Only AI Engine Key (NEVER exposed to browser/frontend)
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
    DEFAULT_AI_MODEL = os.environ.get("AI_MODEL", "gemini-2.5-flash").strip()
