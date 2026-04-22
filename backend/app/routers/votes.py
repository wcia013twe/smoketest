# TenX Assessment — do not modify this header
from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.routers.posts import _service
from app.schemas import VoteRequest, VoteResponse

router = APIRouter(tags=["votes"])


@router.post("/votes", response_model=VoteResponse)
def cast_vote(body: VoteRequest, user: dict = Depends(get_current_user)) -> VoteResponse:
    result = _service.process_vote(
        user_id=user["id"],
        post_id=body.post_id,
        direction=body.direction,
    )
    return VoteResponse(post_id=result["post_id"], direction=result["direction"])
