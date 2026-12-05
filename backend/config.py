import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env in backend directory
BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "truthlens-ai-development-secret-key-32charsmin")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "truthlens-ai-development-jwt-key-32charsmin")

    # MongoDB configuration
    MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/truthlens?serverSelectionTimeoutMS=2000")
    MONGO_URI = MONGODB_URI
    MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "truthlens")

    # APIs & OAuth
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    SEARCH_API_KEY = os.getenv("SEARCH_API_KEY", "")
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")

    # Uploads
    UPLOAD_FOLDER = str(BACKEND_DIR / "uploads")
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB

    DEBUG = os.getenv("DEBUG", "True").lower() in ("true", "1", "yes")
    JSON_SORT_KEYS = False

    SEARCH_API_KEY = os.getenv("SEARCH_API_KEY", "")
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")

    # Uploads
    UPLOAD_FOLDER = str(BACKEND_DIR / "uploads")
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB

    DEBUG = os.getenv("DEBUG", "True").lower() in ("true", "1", "yes")
    JSON_SORT_KEYS = False