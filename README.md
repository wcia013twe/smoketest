# Hot Takes

A TenX take-home assessment.

## Getting started

```bash
make dev          # start backend on :8000
make dev-frontend # start frontend on :5173
```

Open http://localhost:5173 in your browser.

Your identity is set automatically — a UUID is stored in your browser's localStorage and sent as `X-User-ID` on every request.

## Submitting

When you're done, run:

```bash
tenx-submit
```

---

## The App

Hot Takes is a social opinion board where users post short opinions and vote them up or down. Posts surface on a live leaderboard ranked by score. Your job is to make that ranking work end-to-end.

The app already accepts posts and displays the leaderboard view, but the ranking is incomplete: `ranking.py` contains a stub, the leaderboard returns posts in insertion order, and the frontend shows `—` for score fields because the backend never computes them.

## API

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/posts` | Required | Create a new hot take |
| `POST` | `/votes` | Required | Cast or toggle a vote on a post |
| `GET`  | `/leaderboard` | Required | Return all posts ranked by score |
| `GET`  | `/me` | Required | Return the current user's profile |

**POST /votes** — request body:

```json
{ "post_id": 1, "direction": "up" }
```

`direction` is `"up"` or `"down"`. Voting the same direction again removes the vote (toggle). Voting the opposite direction flips it. Response:

```json
{ "post_id": 1, "direction": "up" }
```

`direction` is `null` when a vote was removed.

**GET /leaderboard** — returns an array ordered best-to-worst by `score`:

```json
[
  {
    "id": 1,
    "content": "pineapple belongs on pizza",
    "author_username": "alice",
    "upvotes": 14,
    "downvotes": 3,
    "score": 0.73,
    "user_vote": "up"
  }
]
```

`user_vote` is `"up"`, `"down"`, or `null`.

## Features to Implement

**Feature 1 — Voting infrastructure (`POST /votes`)**

The route is defined but the service logic is not yet implemented. Implement vote storage and the `post_stats` aggregates (`upvotes`, `downvotes`, `last_vote_at`) so subsequent leaderboard calls reflect current vote counts. Each user has at most one vote per post; toggling and direction-flipping must both be handled correctly.

**Feature 2 — Ranking algorithm (`ranking.py`)**

`compute_score` currently returns `0.0`. Implement a score that accounts for upvotes, downvotes, post age, and engagement recency. The function signature and the inline comments describe the expected inputs and the general shape of the formula. Posts with no votes should not dominate the leaderboard.

**Feature 3 — Frontend score display**

The leaderboard view renders but shows `—` for upvotes, downvotes, and score. Wire the `useLeaderboard` hook so it calls `GET /leaderboard` and passes the live fields through to the components.

## Constraints

- Python 3.11+
- Allowed libraries: FastAPI, uvicorn, sqlite3 (stdlib), pydantic
- No ORMs (SQLAlchemy, Tortoise, etc.)
- All database access via raw `sqlite3`
- All ranking logic must live in `ranking.py` — no external ranking libraries

## What's Already Working

- `POST /posts` — fully implemented; validates content length (5–200 characters)
- `GET /me` — fully implemented
- `X-User-ID` auth — wired on every request
- Database schema — all tables (`posts`, `users`, `votes`, `post_stats`) are created on startup
- Seed data — 20 users, 50 posts, and 200+ votes loaded automatically on first boot
- Frontend views — feed, submit, and leaderboard views all render without errors; navigation works
