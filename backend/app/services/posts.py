# TenX Assessment — do not modify this header
from datetime import datetime, timezone

from app.config import LEADERBOARD_LIMIT
from app.database import connection
from app.ranking import compute_score


class PostService:
    def get_leaderboard(self, user_id: str) -> list[dict]:
        with connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    p.id,
                    p.content,
                    p.created_at,
                    u.username,
                    COALESCE(ps.upvotes, 0)   AS upvotes,
                    COALESCE(ps.downvotes, 0) AS downvotes,
                    ps.last_vote_at,
                    v.direction               AS user_vote
                FROM posts p
                JOIN users u ON u.id = p.author_id
                LEFT JOIN post_stats ps ON ps.post_id = p.id
                LEFT JOIN votes v ON v.post_id = p.id AND v.user_id = ?
                LIMIT ?
                """,
                (user_id, LEADERBOARD_LIMIT),
            ).fetchall()

        now = datetime.now(timezone.utc)

        def _hours_since(ts: str | None) -> float | None:
            if ts is None:
                return None
            try:
                dt = datetime.fromisoformat(ts)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return max(0.0, (now - dt).total_seconds() / 3600)
            except ValueError:
                return None

        scored: list[dict] = []
        for r in rows:
            post_age_hours = _hours_since(r["created_at"]) or 0.0
            last_vote_hours = _hours_since(r["last_vote_at"])
            score = compute_score(
                upvotes=int(r["upvotes"]),
                downvotes=int(r["downvotes"]),
                post_age_hours=post_age_hours,
                last_vote_hours=last_vote_hours,
            )
            scored.append(
                {
                    "id": r["id"],
                    "content": r["content"],
                    "author_username": r["username"],
                    "upvotes": int(r["upvotes"]),
                    "downvotes": int(r["downvotes"]),
                    "score": score,
                    "user_vote": r["user_vote"],
                }
            )

        scored.sort(key=lambda e: -e["score"])
        return scored

    def process_vote(self, user_id: str, post_id: int, direction: str) -> dict:
        """Upsert vote. If same direction as existing vote, remove it (toggle off)."""
        with connection() as conn:
            # Verify post exists
            exists = conn.execute(
                "SELECT id FROM posts WHERE id = ?", (post_id,)
            ).fetchone()
            if not exists:
                from fastapi import HTTPException
                raise HTTPException(status_code=404, detail="Post not found")

            # Get existing vote if any
            existing = conn.execute(
                "SELECT direction FROM votes WHERE user_id = ? AND post_id = ?",
                (user_id, post_id),
            ).fetchone()

            if existing is None:
                # No previous vote — insert new vote and increment stat
                conn.execute(
                    "INSERT INTO votes (user_id, post_id, direction) VALUES (?, ?, ?)",
                    (user_id, post_id, direction),
                )
                col = "upvotes" if direction == "up" else "downvotes"
                conn.execute(
                    f"""
                    INSERT INTO post_stats (post_id, {col}, last_vote_at)
                    VALUES (?, 1, datetime('now'))
                    ON CONFLICT(post_id) DO UPDATE SET
                        {col} = {col} + 1,
                        last_vote_at = datetime('now')
                    """,
                    (post_id,),
                )
                return {"post_id": post_id, "direction": direction}

            old_direction = existing["direction"]
            if old_direction == direction:
                # Same direction — toggle off (remove vote)
                conn.execute(
                    "DELETE FROM votes WHERE user_id = ? AND post_id = ?",
                    (user_id, post_id),
                )
                col = "upvotes" if direction == "up" else "downvotes"
                conn.execute(
                    f"UPDATE post_stats SET {col} = MAX(0, {col} - 1) WHERE post_id = ?",
                    (post_id,),
                )
                return {"post_id": post_id, "direction": None}
            else:
                # Different direction — flip vote
                conn.execute(
                    "UPDATE votes SET direction = ? WHERE user_id = ? AND post_id = ?",
                    (direction, user_id, post_id),
                )
                old_col = "upvotes" if old_direction == "up" else "downvotes"
                new_col = "upvotes" if direction == "up" else "downvotes"
                conn.execute(
                    f"""
                    UPDATE post_stats
                    SET {old_col} = MAX(0, {old_col} - 1),
                        {new_col} = {new_col} + 1,
                        last_vote_at = datetime('now')
                    WHERE post_id = ?
                    """,
                    (post_id,),
                )
                return {"post_id": post_id, "direction": direction}
