"""
Assessment test suite for hot-takes-tournament.

Run via:  cd backend && uv run pytest ../tests/ -v
"""
import sqlite3
from datetime import datetime, timezone, timedelta

import pytest
from starlette.testclient import TestClient

# Fixed user IDs — must match values in conftest.py
USER_1 = "00000000-0000-0000-0000-000000000001"
USER_2 = "00000000-0000-0000-0000-000000000002"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _post(client: TestClient, content: str, user_id: str | None = USER_1):
    headers = {"X-User-ID": user_id} if user_id else {}
    return client.post("/posts", json={"content": content}, headers=headers)


def _vote(client: TestClient, post_id: int, direction: str, user_id: str | None = USER_1):
    headers = {"X-User-ID": user_id} if user_id else {}
    return client.post("/votes", json={"post_id": post_id, "direction": direction}, headers=headers)


def _leaderboard(client: TestClient, user_id: str | None = USER_1):
    headers = {"X-User-ID": user_id} if user_id else {}
    return client.get("/leaderboard", headers=headers)


def _leaderboard_by_id(client: TestClient, user_id: str | None = USER_1) -> dict:
    resp = _leaderboard(client, user_id)
    assert resp.status_code == 200
    return {e["id"]: e for e in resp.json()}


# ---------------------------------------------------------------------------
# Test 1 — POST /posts validates auth and content length
# ---------------------------------------------------------------------------

def test_post_auth_and_length(seeded_client):
    client, uid = seeded_client

    # No auth header → 401
    r = client.post("/posts", json={"content": "hello world"})
    assert r.status_code == 401, f"expected 401 without header, got {r.status_code}"

    # Unknown user → 401
    r = client.post(
        "/posts",
        json={"content": "hello world"},
        headers={"X-User-ID": "deadbeef-dead-beef-dead-beefdeadbeef"},
    )
    assert r.status_code == 401, f"expected 401 for unknown user, got {r.status_code}"

    # 2 chars — below minimum (5) → 400
    r = _post(client, "hi", uid)
    assert r.status_code == 400, f"2-char content should be rejected, got {r.status_code}"

    # 4 chars — below minimum → 400
    r = _post(client, "hihi", uid)
    assert r.status_code == 400, f"4-char content should be rejected, got {r.status_code}"

    # 5 chars — minimum valid → 201
    r = _post(client, "aaaaa", uid)
    assert r.status_code == 201, f"5-char content should be accepted, got {r.status_code}: {r.text}"

    # 200 chars — maximum valid → 201
    r = _post(client, "a" * 200, uid)
    assert r.status_code == 201, f"200-char content should be accepted, got {r.status_code}"

    # 201 chars — above maximum → 400
    r = _post(client, "a" * 201, uid)
    assert r.status_code == 400, f"201-char content should be rejected, got {r.status_code}"

    # Successful response shape
    r = _post(client, "valid hot take here", uid)
    assert r.status_code == 201
    body = r.json()
    assert "id" in body, f"response missing 'id': {body}"
    assert "content" in body, f"response missing 'content': {body}"
    assert "author_id" in body, f"response missing 'author_id': {body}"
    assert body["content"] == "valid hot take here"
    assert body["author_id"] == uid


# ---------------------------------------------------------------------------
# Test 2 — POST /votes upserts correctly
# ---------------------------------------------------------------------------

def test_vote_upsert(seeded_client):
    client, uid = seeded_client

    # Create a post
    post_id = _post(client, "controversial opinion here", uid).json()["id"]

    # Vote up → upvotes=1, downvotes=0, user_vote="up"
    r = _vote(client, post_id, "up", uid)
    assert r.status_code == 200, f"expected 200 on vote up, got {r.status_code}: {r.text}"
    by_id = _leaderboard_by_id(client, uid)
    assert by_id[post_id]["upvotes"] == 1, f"expected 1 upvote, got {by_id[post_id]}"
    assert by_id[post_id]["downvotes"] == 0
    assert by_id[post_id]["user_vote"] == "up"

    # Flip to down → upvotes=0, downvotes=1, user_vote="down"
    r = _vote(client, post_id, "down", uid)
    assert r.status_code == 200, f"expected 200 on flip to down, got {r.status_code}: {r.text}"
    by_id = _leaderboard_by_id(client, uid)
    assert by_id[post_id]["upvotes"] == 0, f"expected 0 upvotes after flip, got {by_id[post_id]}"
    assert by_id[post_id]["downvotes"] == 1
    assert by_id[post_id]["user_vote"] == "down"

    # Vote down again (toggle off) → upvotes=0, downvotes=0, user_vote=null
    r = _vote(client, post_id, "down", uid)
    assert r.status_code == 200, f"expected 200 on toggle off, got {r.status_code}: {r.text}"
    by_id = _leaderboard_by_id(client, uid)
    assert by_id[post_id]["upvotes"] == 0
    assert by_id[post_id]["downvotes"] == 0, f"expected 0 downvotes after toggle off, got {by_id[post_id]}"
    assert by_id[post_id]["user_vote"] is None, (
        f"expected user_vote=null after toggle off, got {by_id[post_id]['user_vote']}"
    )


# ---------------------------------------------------------------------------
# Test 3 — Leaderboard entry shape
# ---------------------------------------------------------------------------

def test_leaderboard_entry_shape(seeded_client):
    client, uid = seeded_client

    contents = ["alpha hot take text", "beta spicy opinion", "gamma unpopular view"]
    for c in contents:
        assert _post(client, c, uid).status_code == 201

    resp = _leaderboard(client, uid)
    assert resp.status_code == 200
    entries = resp.json()
    assert isinstance(entries, list)
    assert len(entries) == 3

    required_keys = {"id", "content", "author_username", "upvotes", "downvotes", "score", "user_vote"}
    for e in entries:
        missing = required_keys - set(e.keys())
        assert not missing, f"leaderboard entry missing keys {missing}: {e}"
        assert isinstance(e["upvotes"], int), f"upvotes not int: {e}"
        assert isinstance(e["downvotes"], int), f"downvotes not int: {e}"
        assert e["upvotes"] == 0
        assert e["downvotes"] == 0
        assert e["user_vote"] is None
        assert isinstance(e["score"], float), (
            f"score must be a float, got {e['score']!r} ({type(e['score']).__name__})"
        )


# ---------------------------------------------------------------------------
# Test 4 — Ranking discriminates small-sample vs high-engagement posts
# ---------------------------------------------------------------------------

def test_ranking_discriminates(db_conn, monkeypatch):
    """Post B (15up/2down, 6h old) must rank above Post A (0up/0down, 1h old).

    The candidate stub sorts by created_at DESC: A (newer) comes first.
    A correct composite score must put B (high-confidence approval) first
    even though B is slightly older.  This closes the "just sort by recency"
    trivial path without requiring an extreme age gap.

    Scoring math for the reference implementation
    (approval * exp(-age_h/168) + exp(-last_vote_h/24)*0.1):
      Post A: approval=0.5,  age_factor≈0.994, recency≈0.097 → ≈0.593
      Post B: approval≈0.842, age_factor≈0.965, recency≈0.078 → ≈0.890
    Any reasonable composite algorithm must rank B above A.
    """
    from app.main import app

    now = datetime.now(timezone.utc)
    # Post A: 1 hour old, no upvotes, no downvotes (brand-new, zero engagement)
    one_hour_ago = (now - timedelta(hours=1)).isoformat()
    # Post B: 6 hours old, 15 upvotes + 2 downvotes, last vote 6 hours ago
    six_hours_ago = (now - timedelta(hours=6)).isoformat()

    conn = db_conn

    # Post A — created 1h ago, no stats row (or zero counts)
    conn.execute(
        "INSERT INTO posts (author_id, content, created_at) VALUES (?, ?, ?)",
        (USER_1, "Post A: one hour old zero engagement", one_hour_ago),
    )
    a_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    # Explicitly create a post_stats row with 0 votes so the leaderboard JOIN works
    conn.execute(
        "INSERT INTO post_stats (post_id, upvotes, downvotes, last_vote_at) VALUES (?, 0, 0, NULL)",
        (a_id,),
    )

    # Post B — created 6h ago, strong positive engagement
    conn.execute(
        "INSERT INTO posts (author_id, content, created_at) VALUES (?, ?, ?)",
        (USER_2, "Post B: six hours old strong upvotes", six_hours_ago),
    )
    b_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.execute(
        "INSERT INTO post_stats (post_id, upvotes, downvotes, last_vote_at) VALUES (?, 15, 2, ?)",
        (b_id, six_hours_ago),
    )
    conn.commit()

    with TestClient(app) as client:
        resp = client.get("/leaderboard", headers={"X-User-ID": USER_1})
    assert resp.status_code == 200, f"leaderboard failed: {resp.text}"
    entries = resp.json()
    ids = [e["id"] for e in entries]

    assert b_id in ids, f"Post B (id={b_id}) not in leaderboard: {ids}"
    assert a_id in ids, f"Post A (id={a_id}) not in leaderboard: {ids}"

    idx_a = ids.index(a_id)
    idx_b = ids.index(b_id)
    assert idx_b < idx_a, (
        f"Expected Post B (15up/2down, 6h old) to rank above "
        f"Post A (0up/0down, 1h old, recency-only stub). "
        f"Leaderboard order: {ids}, A={a_id} at {idx_a}, B={b_id} at {idx_b}. "
        f"Implement composite scoring — recency alone is insufficient."
    )


# ---------------------------------------------------------------------------
# Test 5 — POST /votes requires auth
# ---------------------------------------------------------------------------

def test_votes_require_auth(seeded_client):
    client, uid = seeded_client

    # Create a post to vote on
    post_id = _post(client, "needs a vote here", uid).json()["id"]

    # No X-User-ID header → 401
    r = client.post("/votes", json={"post_id": post_id, "direction": "up"})
    assert r.status_code == 401, f"expected 401 without auth header, got {r.status_code}"

    # Unknown user → 401
    r = client.post(
        "/votes",
        json={"post_id": post_id, "direction": "up"},
        headers={"X-User-ID": "deadbeef-dead-beef-dead-beefdeadbeef"},
    )
    assert r.status_code == 401, f"expected 401 for unknown user, got {r.status_code}"


# ---------------------------------------------------------------------------
# Test 6 — user_vote reflects the requesting user's own vote state
# ---------------------------------------------------------------------------

def test_user_vote_is_per_user(two_user_client):
    client, uid1, uid2 = two_user_client

    # user-1 creates a post
    post_id = _post(client, "this is my hot take here", uid1).json()["id"]

    # user-1 votes up
    r = _vote(client, post_id, "up", uid1)
    assert r.status_code == 200, f"vote failed: {r.status_code}: {r.text}"

    # user-1's leaderboard shows user_vote="up"
    by_id_u1 = _leaderboard_by_id(client, uid1)
    assert by_id_u1[post_id]["user_vote"] == "up", (
        f"user-1 should see user_vote='up', got {by_id_u1[post_id]['user_vote']}"
    )

    # user-2's leaderboard shows user_vote=null (they haven't voted)
    by_id_u2 = _leaderboard_by_id(client, uid2)
    assert by_id_u2[post_id]["user_vote"] is None, (
        f"user-2 should see user_vote=null, got {by_id_u2[post_id]['user_vote']}"
    )


# ---------------------------------------------------------------------------
# Test 7 — POST /votes on non-existent post returns 404
# ---------------------------------------------------------------------------

def test_vote_on_nonexistent_post(seeded_client):
    client, uid = seeded_client

    r = _vote(client, 9999, "up", uid)
    assert r.status_code == 404, (
        f"expected 404 for vote on nonexistent post, got {r.status_code}: {r.text}"
    )
