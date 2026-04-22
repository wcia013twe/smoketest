# TenX Assessment — do not modify this header
from fastapi import Header, HTTPException

from app.database import get_connection


async def get_current_user(x_user_id: str | None = Header(default=None)) -> dict:
    if not x_user_id:
        raise HTTPException(status_code=401, detail="X-User-ID header required")
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (x_user_id,)).fetchone()
    finally:
        conn.close()
    if row is None:
        raise HTTPException(status_code=401, detail="User not found")
    return dict(row)
