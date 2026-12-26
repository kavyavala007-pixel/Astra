"""Environment-driven configuration for the CRISISIQ backend."""

from pathlib import Path
import os

ROOT_DIR = Path(__file__).resolve().parent.parent

APP_NAME = os.getenv("APP_NAME", "CRISISIQ")
APP_ENV = os.getenv("APP_ENV", "development")
APP_VERSION = "0.1.0"

_raw_origins = os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
)
CORS_ORIGINS = [origin.strip() for origin in _raw_origins.split(",") if origin.strip()]

_db_env = os.getenv("DATABASE_PATH", "database/crisisiq.db")
DATABASE_PATH = Path(_db_env) if Path(_db_env).is_absolute() else ROOT_DIR / _db_env
