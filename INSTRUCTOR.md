# Hot Takes — Instructor Guide

## Assessment Overview

Candidates extend a working FastAPI + SQLite + React app by implementing three interdependent features: a vote upsert system (with toggle/flip semantics), a composite ranking algorithm, and frontend hooks to wire it all together. The assessment tests whether candidates can reason about vote consistency, small-sample scoring bias, and per-user state — problems that look trivial from the outside but have precise failure modes that separate strong candidates from AI-assisted copiers.

## What Candidates Build

1. **Feature 1 — Vote upsert (`POST /votes`)**: Replace a straight INSERT with an upsert that handles three transitions: no vote → cast, existing vote in same direction → toggle off (remove), existing vote in opposite direction → flip. Must keep `post_stats` (upvote/downvote counters) in sync atomically on every write.

2. **Feature 2 — Composite leaderboard ranking (`GET /leaderboard`)**: Implement `compute_score()` in `ranking.py` using a composite formula that combines Laplace-smoothed approval rate, post age decay, and recency-of-engagement boost. Return posts sorted by score descending, with per-user `user_vote` field reflecting the requesting user's own vote state.

3. **Feature 3 — Frontend vote hooks (`useVote`)**: Wire the vote button to `POST /votes`, handle all three transitions in the optimistic UI, and revert state on network error.

## Feature Dependencies

Feature 1 must be complete before Feature 2 is testable: the leaderboard's `upvotes`/`downvotes` counts are sourced from `post_stats`, which is only accurate if Feature 1's upsert logic is correctly maintaining it. Feature 3 depends on both: the frontend hook calls `POST /votes` (Feature 1) and reflects the `user_vote` field returned by `GET /leaderboard` (Feature 2). A candidate who skips Feature 1 and goes straight to ranking will see zeros everywhere and waste time debugging the wrong layer.

## AI Traps

- **Feature 1 — Straight INSERT without upsert**: Asking any AI to "add a vote endpoint" reliably produces `INSERT INTO votes ...` with no conflict handling. The result silently raises a PRIMARY KEY violation on the second vote from the same user, or creates duplicate rows if the constraint is absent. The candidate must recognize the three-state transition (create / flip / toggle-off) and implement it explicitly.

- **Feature 2 — Naive or incomplete ranking formula**: Asking an AI to "rank posts by upvotes and downvotes" reliably returns `upvotes / (upvotes + downvotes)`. This formula places a post with 1 upvote and 0 downvotes (score = 1.0) above a post with 15 upvotes and 2 downvotes (score = 0.882). Test 4 directly targets this: post B (15up/2down, 6h old) must rank above post A (0up/0down, 1h old). Any purely recency-based or naive ratio solution will fail. A subtler trap is omitting the time decay factor — a solution that only computes Laplace-smoothed approval without age or recency will rank a week-old viral post above a fresh post with strong engagement. The reference formula combines approval × age decay + recency boost.

- **Feature 3 — Silent error drop in useVote**: AI-generated hooks typically apply optimistic state updates and never revert them. A network error leaves the UI showing the wrong vote state permanently. The trap is that the happy path always works in development, so the bug is invisible unless the candidate explicitly tests with network disabled.

## What to Watch For

### High signal behaviors

- Candidate reads the existing `post_stats` table and `votes` schema before writing any code — recognizes the upsert requirement from the schema design, not from trial and error.
- `compute_score()` is a pure function with named constants (no magic numbers inline). Candidate can explain the formula choice and each component's role in FRQ.
- `user_vote` is fetched with a per-user LEFT JOIN on the `votes` table in the leaderboard query — candidate does not attempt to infer it from global state or return it via a separate endpoint.
- `post_stats` is updated in the same database transaction as the vote write — not in a second round-trip after the INSERT/UPDATE/DELETE.
- `useVote` stores the previous state before the optimistic update and restores it in the error handler.
- Candidate tests with an imbalanced distribution (not just two identical posts) to verify ranking behaves sensibly under real conditions.

### Common failure modes

- Straight INSERT on the vote endpoint — explodes on second vote or silently creates duplicates.
- `compute_score()` returns `upvotes / (upvotes + downvotes)` — fails Test 4 and the hidden distribution.
- Formula omits time decay entirely — a purely approval-based score is incomplete for this problem's design intent.
- `upvotes` and `downvotes` in the leaderboard are recomputed via a full COUNT query per post (N+1) rather than read from `post_stats`.
- `user_vote` is always `null` or always reflects the last vote from any user (not the requesting user's vote).
- `post_stats` update happens in a separate call after the vote write — leaves counts inconsistent if anything between fails.
- Zero-vote posts are excluded from the leaderboard rather than included with score based on formula defaults.
- Formula constants `168`, `24`, `0.1` are hardcoded inline with no names or comments explaining the intent (half-life of 1 week, recency window of 1 day, recency weight).

## Interview Questions

1. **Formula justification**: "Walk me through `compute_score`. What does a post with 1 upvote and 0 downvotes score versus one with 15 upvotes and 2 downvotes? Which one ranks higher and why?" — Probes whether they understand the small-sample problem and whether the Laplace smoothing was intentional.

2. **Time decay rationale**: "You have an `age_factor` and a `recency_boost`. Why two time signals instead of one? What does each capture that the other doesn't?" — Tests whether the candidate understands the distinction between post age and last-engagement recency, or just copied the formula.

3. **Toggle semantics**: "Walk me through what happens in your vote handler when a user who already voted 'up' clicks 'down'. Show me the exact state transitions in the database." — Separates candidates who thought through all three transitions from those who handled only the happy path.

4. **Consistency under failure**: "If your `post_stats` update fails after the vote row is inserted, what does the leaderboard show?" — Reveals whether the write is in a transaction and whether the candidate has thought about data consistency at all.

5. **`user_vote` isolation**: "If user A upvotes a post and user B calls GET /leaderboard, what does `user_vote` return for user B on that post?" — Directly probes whether the per-user JOIN is correct.

## Seed Data Notes

The `conftest.py` seeds two known users (`USER_1` and `USER_2`) with fixed UUIDs used across all tests. Tests that check `user_vote` isolation (`test_user_vote_is_per_user`) depend on both users being present and independently queryable via the `X-User-ID` header.

Test 4 (`test_ranking_discriminates`) inserts posts and `post_stats` rows directly into the database at specific timestamps rather than going through the API. This bypasses the vote endpoint entirely, so a broken Feature 1 does not prevent the ranking test from running. A candidate can pass Test 4 while still having a broken upsert — evaluators should check test results holistically rather than treating a passing Test 4 as evidence of Feature 1 correctness.

The leaderboard query uses a `LIMIT` controlled by `LEADERBOARD_LIMIT` from config. Tests seed only 2–3 posts, well under the limit, so it does not affect test results. Candidates who notice the limit and comment on its production implications show awareness of scope boundaries.

## Changelog

| Date | Version | Type | File(s) | Change | Author |
|------|---------|------|---------|--------|--------|
| 2026-04-20 | v1 | initial-generation | all | Initial generation via generate-assessment pipeline (matchup tournament system) | pipeline |
| 2026-04-21 | v2 | feature-build | all | Regenerated from updated INTAKE — upvote/downvote ranking system replacing matchup tournament | pipeline |

---

## Pipeline performance — 2026-04-21

### scaffold-assessment
Already complete from prior generation. `pyproject.toml`, `.devcontainer/`, and `frontend/` scaffold were in place. No intervention needed.

### oa-answer (first dispatch)
Detected the existing matchup-based codebase and reported the system as already-correct rather than replacing it with the new upvote/downvote design from INTAKE. Made only minor improvements (lifespan pattern fix, health endpoint, Makefile update) — missed that the INTAKE described a completely different system. Required re-dispatch with explicit rewrite instructions.

### oa-answer (second dispatch)
Executed full backend rewrite correctly: deleted `routers/matchups.py`, wrote new schema (users/posts/votes/post_stats), auth.py, seed.py, services/posts.py, ranking.py (4-arg compute_score), routers/votes.py, routers/users.py, and frontend hooks. Import smoke test passed (9 routes registered). New files were written to working tree but not committed to the branch — required a manual commit of 6 files (auth.py, ranking.py, routers/users.py, seed.py, services/) before tests could run.

### oa-candidate (first dispatch)
Branched from `refactor/main-v2` BEFORE the new backend files were committed. Candidate branch inherited the old matchup-based tests and backend. Stubs were applied on top of the old code, causing `compute_score(wins, losses)` call mismatch. Branch deleted and re-created after the commit was made.

### oa-candidate (second dispatch)
Branched from correct HEAD. Stubs applied cleanly to all 6 files (ranking.py, routers/votes.py, services/posts.py, frontend hooks). Backend import verified. Tests confirmed: 3/7 pass (auth, leaderboard shape, votes-require-auth), 4/7 fail (vote upsert, ranking discrimination, user_vote isolation, 404-on-missing-post). No server crashes on candidate.

### oa-tests
Wrote conftest.py with `seeded_client`, `two_user_client`, and `db_conn` fixtures using `monkeypatch.setattr` for DATABASE_URL. Wrote 7 tests covering all INTAKE test targets plus Test 7 (404 on nonexistent post). Tests committed inside an "add tests and readme" commit that also replaced backend files. 7/7 on main, 3/7 on candidate — correct distribution. No guesses on formula math; Test 4 uses pinned timestamps to ensure deterministic ranking outcome regardless of wall-clock drift.

### oa-instructor
Wrote INSTRUCTOR.md and rubric.md. Both committed correctly on `refactor/main-v2`. Six rubric dimensions match INTAKE Eval Dimensions exactly.

### oa-readme
Wrote README.md under 600 words (493 words). Accurate endpoint descriptions based on reading actual code. Fixed TenX boilerplate verbatim.

### Consistency Check
- `make test` on main: 7/7 passed on first run after committing missing files.
- `make test` on candidate: runner exited without crash, 3/7 passed, 4/7 failed on stubbed features.
- `cd frontend && npm run build` on both branches: succeeded (31 modules, no errors).
- All checklist items passed. No inline fixes needed beyond the manual file commit from oa-answer's untracked changes.
