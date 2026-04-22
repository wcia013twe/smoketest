# TenX Assessment — do not modify this header
import os

MIN_POST_LENGTH: int = 5
MAX_POST_LENGTH: int = 200
LEADERBOARD_LIMIT: int = 50
DATABASE_URL: str = os.environ.get("DATABASE_URL", "app.db")
