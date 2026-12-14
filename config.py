import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Application configuration for SmartRail."""

    SECRET_KEY = os.environ.get("SMARTRAIL_SECRET_KEY", "smartrail-dev-secret-key-change-in-prod")
    PERMANENT_SESSION_LIFETIME = timedelta(hours=4)

    # Database backend: "mysql" (default if configured) or "sqlite"
    # When DB_BACKEND="auto", SmartRail tries MySQL first and falls back to SQLite if MySQL is unavailable.
    DB_BACKEND = os.environ.get("SMARTRAIL_DB_BACKEND", "auto").lower()

    # MySQL configuration
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "smartrail_db")

    # SQLite fallback path
    SQLITE_PATH = os.environ.get(
        "SMARTRAIL_SQLITE_PATH",
        os.path.join(BASE_DIR, "database", "smartrail.db"),
    )

    # Demonstration & UI flags
    APP_NAME = "SmartRail"
    APP_TAGLINE = "Intelligent Railway Reservation & Operations Platform"
    CONVENIENCE_FEE = 20.0
    AC_GST_RATE = 0.05
