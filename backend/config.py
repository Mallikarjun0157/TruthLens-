import os
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")


def _env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


class Config:
    ENV = os.getenv("FLASK_ENV", "development").lower()
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-this-secret-key")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-only-change-this-jwt-secret")
    MONGODB_URI = os.getenv(
        "MONGODB_URI",
        "mongodb://localhost:27017/truthlens?serverSelectionTimeoutMS=2000"
    )
    MONGO_URI = MONGODB_URI
    MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "truthlens")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    SEARCH_API_KEY = os.getenv("SEARCH_API_KEY", "")
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
    UPLOAD_FOLDER = str(BACKEND_DIR / "uploads")
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024
    DEBUG = _env_bool("DEBUG", False)
    JSON_SORT_KEYS = False
    JWT_ACCESS_TOKEN_EXPIRES = 60 * 60
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://127.0.0.1:5000,http://localhost:5000"
        ).split(",")
        if origin.strip()
    ]

    @classmethod
    def validate(cls):
        if cls.ENV == "production":
            if cls.SECRET_KEY.startswith("dev-only") or cls.JWT_SECRET_KEY.startswith("dev-only"):
                raise RuntimeError("Set strong SECRET_KEY and JWT_SECRET_KEY values in production.")
            if not cls.MONGODB_URI or "localhost" in cls.MONGODB_URI or "127.0.0.1" in cls.MONGODB_URI:
                raise RuntimeError("Set a production MONGODB_URI connection string in environment variables.")
            if cls.DEBUG:
                raise RuntimeError("DEBUG must be disabled in production.")
