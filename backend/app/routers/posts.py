# TenX Assessment — do not modify this header
from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import get_current_user
from app.config import MAX_POST_LENGTH, MIN_POST_LENGTH
from app.database import connection
from app.schemas import LeaderboardEntry, PostCreate, PostResponse
from app.services.posts import PostService

router = APIRouter(tags=["posts"])
_service = PostService()


@router.post("/posts", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
def create_post(
    payload: PostCreate,
    current_user: dict = Depends(get_current_user),
) -> PostResponse:
    content = payload.content
    if not (MIN_POST_LENGTH <= len(content) <= MAX_POST_LENGTH):
        raise HTTPException(
            status_code=400,
            detail=f"content must be between {MIN_POST_LENGTH} and {MAX_POST_LENGTH} characters",
        )
    with connection() as conn:
        cur = conn.execute(
            "INSERT INTO posts (author_id, content) VALUES (?, ?)",
            (current_user["id"], content),
        )
        post_id = cur.lastrowid
        row = conn.execute(
            "SELECT id, content, author_id, created_at FROM posts WHERE id = ?",
            (post_id,),
        ).fetchone()
    return PostResponse(
        id=row["id"],
        content=row["content"],
        author_id=row["author_id"],
        created_at=row["created_at"],
    )


@router.get("/leaderboard", response_model=list[LeaderboardEntry])
def leaderboard(current_user: dict = Depends(get_current_user)) -> list[LeaderboardEntry]:
    entries = _service.get_leaderboard(user_id=current_user["id"])
    return [LeaderboardEntry(**e) for e in entries]
