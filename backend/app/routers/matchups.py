# TenX Assessment — do not modify this header
from fastapi import APIRouter, HTTPException

from app.database import connection
from app.schemas import MatchupResponse, Post, VoteRequest, VoteResponse

router = APIRouter(tags=["matchups"])


@router.get("/matchup", response_model=MatchupResponse)
def get_matchup() -> MatchupResponse:
    with connection() as conn:
        rows = conn.execute(
            "SELECT id, content FROM posts ORDER BY RANDOM() LIMIT 2"
        ).fetchall()
    if len(rows) < 2:
        raise HTTPException(
            status_code=409,
            detail="Not enough posts for a matchup (need at least 2)",
        )
    a, b = rows[0], rows[1]
    return MatchupResponse(
        post_a=Post(id=a["id"], content=a["content"]),
        post_b=Post(id=b["id"], content=b["content"]),
    )


@router.post("/matchup/vote", response_model=VoteResponse)
def record_vote(payload: VoteRequest) -> VoteResponse:
    if payload.winner_id == payload.loser_id:
        raise HTTPException(status_code=400, detail="winner_id and loser_id must differ")
    with connection() as conn:
        rows = conn.execute(
            "SELECT id FROM posts WHERE id IN (?, ?)",
            (payload.winner_id, payload.loser_id),
        ).fetchall()
        found = {r["id"] for r in rows}
        if payload.winner_id not in found or payload.loser_id not in found:
            raise HTTPException(status_code=404, detail="one or both posts not found")
        conn.execute(
            "INSERT INTO matchups (winner_id, loser_id) VALUES (?, ?)",
            (payload.winner_id, payload.loser_id),
        )
    return VoteResponse(ok=True)
