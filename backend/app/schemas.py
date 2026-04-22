# TenX Assessment — do not modify this header
from pydantic import BaseModel


class PostCreate(BaseModel):
    content: str


class PostResponse(BaseModel):
    id: int
    content: str
    author_id: str
    created_at: str


class LeaderboardEntry(BaseModel):
    id: int
    content: str
    author_username: str
    upvotes: int
    downvotes: int
    score: float
    user_vote: str | None


class VoteRequest(BaseModel):
    post_id: int
    direction: str


class VoteResponse(BaseModel):
    post_id: int
    direction: str | None


class UserResponse(BaseModel):
    id: str
    username: str
    created_at: str
