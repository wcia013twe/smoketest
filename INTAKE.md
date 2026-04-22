# TenX Question Intake — Hot Takes Tournament

## Metadata

| Field | Value |
|-------|-------|
| Problem Title | Hot Takes Tournament |
| Domain | Full Stack |
| Difficulty | Mid |
| Target Role | Backend Engineer, Full Stack Engineer (Intern Level) |
| Time Limit | 45 min (35 coding / 10 FRQ) |
| Primary Language | Python |
| Scaffold | python-fastapi+react |
| Created By | Wes |
| Date | 2026-04-20 |
| Intake Version | 4 |

---

## Problem Summary

Candidates extend a working pairwise-voting app (FastAPI + SQLite + React) by implementing the ranking algorithm that turns head-to-head matchups into a leaderboard. Starter code ships with post submission and pairwise voting functional but ranking stubbed to return posts in insertion order. Tests whether candidates can reason about ranking under varied match distributions, recognize the small-sample problem with naive win-rate, and handle edge cases (zero matches, ties, one-sided records). The AI trap is that prompting for "calculate rankings" reliably returns naive win-rate code that looks correct on uniform data but breaks badly on the hidden test distribution.

---

## Core Feature

Users submit short opinions ("hot takes"). The app shows them two random takes side-by-side and asks them to pick the better one. Votes accumulate as win/loss records per post. A leaderboard ranks all posts from best to worst based on their matchup history.

---

## Functional Requirements

- Users can submit a hot take (text, 5–200 characters)
- App presents two random posts as a matchup, with a button on each
- Clicking a button records that post as the winner and the other as the loser
- GET /leaderboard returns all posts ranked best-to-worst with match statistics
- Leaderboard ranking must handle posts with varied match counts fairly
- Posts with zero matches appear somewhere in the leaderboard (candidate decides where)
- Matchups never pair a post with itself
- Invalid post content (too short, too long, empty) returns 400

---

## Hard Constraints

- Language/runtime: Python 3.11+
- Libraries allowed: FastAPI, uvicorn, sqlite3 (stdlib), pydantic
- Libraries prohibited: No ORMs (SQLAlchemy, Tortoise, etc.), no external ranking libraries
- Storage: SQLite via raw sqlite3
- No authentication required
- All ranking logic must be implemented by the candidate — cannot call out to a service

---

## Architecture Pattern

Flat — all modules at backend/app/ root: main.py, database.py, schemas.py, routers/posts.py, routers/matchups.py, ranking.py

---

## Config Tunables

MIN_POST_LENGTH: int = 5   # minimum post length in characters
MAX_POST_LENGTH: int = 200 # maximum post length in characters

Note: No ranking-formula tunables are exposed in config because the formula itself is the candidate's decision point. The reference solution's Laplace smoothing uses hardcoded constants (`+1` / `+2`) intentionally — if a candidate chooses a threshold-based approach, they should introduce their own constant in ranking.py and justify it in FRQ, not modify config.

---

## Background Worker Pattern

None

---

## Reference Solution

Backend — complete FastAPI implementation:

- **POST /posts** — create a hot take; validates length; returns post with id
- **GET /matchup** — returns two random distinct posts as a pair
- **POST /matchup/vote** — body includes winner_id and loser_id; records the result in matchups table
- **GET /leaderboard** — returns all posts sorted by ranking score, descending; each entry includes post content, wins, losses, total matches, and rank position
- SQLite tables (full DDL):
  ```sql
  CREATE TABLE IF NOT EXISTS posts (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      content TEXT NOT NULL,
      created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS matchups (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      winner_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
      loser_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
      created_at TEXT NOT NULL DEFAULT (datetime('now')),
      CHECK (winner_id != loser_id)
  );
  CREATE INDEX IF NOT EXISTS idx_matchups_winner ON matchups(winner_id);
  CREATE INDEX IF NOT EXISTS idx_matchups_loser ON matchups(loser_id);
  ```
  Note: SQLite requires `PRAGMA foreign_keys = ON` at connection time for FK constraints to be enforced; database.py sets this in the connection factory.
- **ranking.py** — implements a Laplace-smoothed win rate: `score = (wins + 1) / (wins + losses + 2)`. This handles the zero-match case (returns 0.5 neutral) and mitigates small-sample dominance (a 1-0 post scores 0.667, not 1.0, placing it below a 10-2 post scoring 0.846).
- Pydantic schemas for all endpoints
- CORS middleware configured

Frontend — React/Vite (complete):

- Matchup screen showing two side-by-side post cards with vote buttons
- Immediately fetches next matchup after a vote
- Post submission form with validation feedback
- Leaderboard view showing ranked list with rank number, content, wins/losses, and computed score
- Tab or route navigation between matchup view, submit view, and leaderboard view

---

## Starter Code Instructions

Backend — partial FastAPI implementation:

- **POST /posts** — fully working, validates length, returns post
- **GET /matchup** — fully working, returns two random distinct posts
- **POST /matchup/vote** — fully working, records winner and loser in matchups table
- **GET /leaderboard** — returns all posts but **sorted by insertion order (created_at DESC)** with a comment: `# TODO: replace with ranking based on match results`
- SQLite tables fully set up: `posts` and `matchups` both exist and are populated correctly
- **ranking.py** — file exists with a stub function `def compute_score(wins: int, losses: int) -> float:` that returns `0.0` and has a comment: `# TODO: implement ranking score`
- Leaderboard response schema already includes wins/losses fields but they return `0` for every post (another thing the candidate must wire up)
- Intentional hint in ranking.py: a comment reading `# consider what happens when a post has 1 win and 0 losses vs 50 wins and 5 losses`

Frontend — React/Vite (partial):

- Matchup screen fully working — candidates can vote and immediately see the next matchup
- Post submission form fully working
- Leaderboard view renders the list but displays "—" for wins, losses, and score fields (because backend returns zeros)
- Navigation between views works

The candidate's job is scoped to: implement `compute_score`, wire up the wins/losses/score fields end-to-end, and make the leaderboard actually rank.

---

## Decision Points

- How to compute `wins` and `losses` for each post: join query vs two separate counts vs in-memory aggregation
- Ranking formula: naive win-rate, Laplace smoothing, Wilson score, minimum-match threshold, or something else
- Handling posts with zero matches: default score, exclude from leaderboard, sort to bottom, sort to neutral middle
- Handling ties in ranking: secondary sort by total matches, by recency, or arbitrary
- Where ranking happens: DB query (ORDER BY with computed column) vs Python sort after fetching
- Whether to cache leaderboard or compute on every request

---

## Acceptable Alternatives

**Ranking formula:**
- **Laplace smoothing** (`(w+1)/(w+l+2)`) — clean, handles zero case naturally, mitigates small-sample
- **Wilson score lower bound** — more sophisticated, same intent, valid if implemented correctly
- **Win-rate with minimum match threshold** — e.g., `wins/total if total >= 3 else 0`; valid if candidate justifies the threshold
- **Bayesian average with prior** — valid if candidate articulates the prior choice
- **Naive `wins/total`** with zero-match handling — acceptable for partial credit only; fails hidden distribution tests

Invalid approaches (graded as limited):
- Sorting by raw wins only (ignores losses)
- Sorting by total matches (ignores outcome)
- Returning insertion order (no ranking at all — the starter state)

**Wins/losses computation:** Single JOIN with GROUP BY, two separate COUNT queries, or in-memory aggregation from a full matchups fetch — all valid. JOIN is preferred for scalability signal but not required.

**Zero-match placement:** Bottom of leaderboard, neutral middle (0.5), or excluded — all valid if consistent. Excluding zero-match posts is acceptable only if FRQ justifies the decision.

**Tie-breaking:** Secondary sort by total matches (descending), recency (newest first), or post id — all valid. Unstable sort is acceptable for this scale.

**Ranking location:** DB query with computed ORDER BY, or Python sort after fetching rows — both valid. Python sort is often simpler; DB sort scales better. Either should be defensible in FRQ.

**Caching:** No caching is expected at this scale. A candidate who adds caching should justify it; absence of caching is the default and correct.

---

## Test Targets

| Category | Count | What to probe |
|----------|-------|---------------|
| Visible  | 5     | Core ranking behavior and endpoint correctness |

**Test 1 — POST /posts validates length**

Setup: empty database.
- Request: `POST /posts` with `{"content": "hi"}` (2 chars, below MIN_POST_LENGTH=5) → expect 400
- Request: `POST /posts` with `{"content": "a" * 201}` (201 chars, above MAX_POST_LENGTH=200) → expect 400
- Request: `POST /posts` with `{"content": "valid take"}` → expect 201, response includes `id` and `content`

**Test 2 — POST /matchup/vote records the result**

Setup: seed database with two posts (ids 1 and 2), zero matchups.
- Call `GET /leaderboard` → both posts return `wins: 0, losses: 0`
- Call `POST /matchup/vote` with `{"winner_id": 1, "loser_id": 2}` → expect 200
- Call `GET /leaderboard` → post 1 returns `wins: 1, losses: 0`; post 2 returns `wins: 0, losses: 1`

**Test 3 — GET /leaderboard ranks a high-confidence post above a small-sample perfect post**

Setup: seed database with three posts (A, B, C) and the following matchups (C is a filler opponent — its rank is not asserted):
- A beats C: 1 time → A is 1W-0L
- B beats C: 10 times → B accumulates 10 wins
- C beats B: 2 times → B takes 2 losses → B is 10W-2L

Seed via `POST /matchup/vote` calls. A and B never play each other.

Expected: `GET /leaderboard` returns B ranked above A (B appears at a lower rank number / earlier position in the list). Test asserts ordering only — not specific score values. Why each formula agrees:
- Laplace: B = (10+1)/(12+2) = 0.786 > A = (1+1)/(1+2) = 0.667 ✓
- Wilson lower bound: B >> A at 95% confidence ✓
- Threshold (≥ 3 matches): A scores 0 (below threshold), B scores normally ✓
- Naive `wins/total`: B = 0.833 < A = 1.0 ✗ — naive gets this wrong

This is the primary discriminator for the small-sample problem. Any solution that passes this test correctly handles small-sample dominance.

**Test 4 — GET /leaderboard includes wins, losses, and score fields on every entry**

Setup: seed database with three posts, zero matchups.

Expected: response is a list of 3 entries. Each entry has keys `id`, `content`, `wins`, `losses`, `score`. All three `wins` and `losses` values equal 0. `score` must be a float (any value — 0.0, 0.5, or other, depending on formula choice). Test asserts field presence and types, not specific score values for zero-match case (that's a candidate decision).

**Test 5 — GET /matchup never returns the same post twice in one matchup**

Setup: seed database with two posts.

Call `GET /matchup` 20 times. Every response must return exactly two distinct post ids. Test asserts `response.post_a.id != response.post_b.id` for each call.

Edge case: test does NOT cover the single-post scenario (what /matchup should return when fewer than 2 posts exist). That's a candidate decision exposed in FRQ, not a test.

---

## Eval Dimensions

### Solution Quality

| Dimension | Applicable | Design Intent |
|-----------|------------|---------------|
| Implementation Quality | Yes | End-to-end wiring: DB query → ranking function → response schema → frontend render |
| Robustness and Edge Cases | Yes | Zero-match posts, ties, one-sided records, small-sample distortion — hidden tests probe these explicitly |
| Security Awareness | Yes | Input validation on post content; no SQL injection in leaderboard queries if candidate writes custom SQL |
| Scalability and Performance | Yes | Leaderboard query strategy — single JOIN vs N+1 lookups; computed ranking per request vs cached |
| Maintainability and Code Health | Yes | Is ranking logic isolated in ranking.py or scattered across router? Magic numbers for smoothing constants? |
| Testing and Verification | Yes | Did the candidate actually run the app and test with varied distributions? FRQ exposes this directly. |

---

## Problem Notes

**The core trap:** Prompting any AI with "write a function to rank posts by wins and losses" returns naive `wins / (wins + losses)` almost every time. This formula has two failure modes:

1. **Zero-match division error** — the AI will usually add a guard (`if total == 0: return 0`), but the placement of zero-match posts in the leaderboard is a design decision most candidates will handle carelessly.
2. **Small-sample dominance** — a post with 1 win and 0 losses scores 1.0, outranking a post with 50 wins and 5 losses scoring 0.909. This is visibly wrong to anyone who opens the app and votes a few times, but invisible from test output alone unless tests are specifically designed for it.

The hidden test distribution is the calibration instrument. It should include:
- A post with 1W-0L (should NOT rank #1 in a good solution)
- A post with 50W-5L (should rank high)
- A post with 10W-10L (should rank mid)
- A post with 0W-0L (candidate's choice where it goes, but must be consistent)
- A post with 0W-10L (should rank near bottom)

A naive win-rate solution will place 1W-0L at rank #1, which is the tell. Laplace smoothing, Wilson score, and threshold-based solutions all place it correctly (below 50W-5L).

**Frontend complexity is intentionally capped.** Matchup view, submission form, and leaderboard render are all pre-built. The candidate's frontend work is limited to displaying wins/losses/score once backend returns them — no new components, no new routes. This keeps the 45-minute budget realistic and ensures ranking is the differentiator, not React fluency.

---

