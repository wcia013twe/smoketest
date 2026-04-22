# Hot Takes — Scoring Rubric

## Implementation Quality

**What this dimension measures:** End-to-end wiring across three features.

**Strong (4-5):**
- All three features complete: vote upsert, composite ranking, frontend hooks
- Feature 1's `post_stats` stays in sync with votes on every write (create, flip, toggle-off)
- Leaderboard JOIN is correct — `post_stats` read via LEFT JOIN, not N+1 per post
- `user_vote` is per-user (LEFT JOIN on `votes` filtered by requesting user)
- `useVote` handles all three transitions (create, flip, toggle-off)

**Adequate (2-3):**
- Features 1 and 2 complete; Feature 3 partially wired (vote fires but UI doesn't reflect toggle-off)
- Vote upsert works but `post_stats` update has an edge case bug (e.g., toggle-off doesn't decrement)
- Leaderboard returns correct data but `user_vote` is always `null`

**Weak (0-1):**
- Feature 1 broken — straight INSERT without upsert raises PRIMARY KEY violation on second vote
- Leaderboard returns zeros for all posts because `post_stats` is never populated
- Frontend hooks are stubs or absent

---

## Robustness and Edge Cases

**What this dimension measures:** Vote toggle semantics, zero-vote handling, error rollback.

**Strong (4-5):**
- All three vote transitions work correctly: none→up, up→down (flip), up→up (toggle-off)
- Zero-vote posts appear in leaderboard with a valid float score and `user_vote=null`
- `useVote` reverts optimistic UI on network error (stores previous state before update)
- `user_vote` is per-user — user B's leaderboard shows `null` even when user A has voted

**Adequate (2-3):**
- Toggle-off works but flip decrements the wrong counter (e.g., doesn't decrement old direction)
- `useVote` has optimistic update but no rollback on error
- Zero-vote posts appear but with an inconsistent score (e.g., `null` instead of float)

**Weak (0-1):**
- Second vote from same user raises PRIMARY KEY violation or silently creates a duplicate row
- No rollback in `useVote` — silent state corruption on network error
- Zero-vote posts cause a ZeroDivisionError or crash the leaderboard endpoint

---

## Security Awareness

**What this dimension measures:** Auth validation, content validation, SQL safety.

**Strong (4-5):**
- 401 on missing `X-User-ID` header for both `POST /posts` and `POST /votes`
- 401 on unknown user (UUID present but not in users table) — not just malformed format
- 400 for content below 5 chars or above 200 chars, with exact boundary correctness (5 accepted, 4 rejected; 200 accepted, 201 rejected)
- All SQL uses parameterized queries — no f-string or `%` concatenation carrying user input

**Adequate (2-3):**
- Auth works but boundary conditions are off by one (e.g., 4 chars accepted instead of rejected)
- SQL is parameterized except one inline format string for a non-critical field
- Auth check on `POST /posts` but not on `POST /votes` (or vice versa)

**Weak (0-1):**
- No auth enforcement — any string (or no header) accepted
- SQL injection via f-string concatenation of user-controlled values
- Content length not validated at all

---

## Scalability and Performance

**What this dimension measures:** Query efficiency, vote atomicity.

**Strong (4-5):**
- Leaderboard uses a single JOIN query — `post_stats` read once via LEFT JOIN, not fetched per post
- `post_stats` update happens in the same `with connection()` block as the vote write (atomic)
- `votes` PRIMARY KEY `(user_id, post_id)` constraint prevents duplicate-vote race conditions
- Python-side sort over fetched rows is acceptable at this scale; SQL ORDER BY with computed column is a bonus signal

**Adequate (2-3):**
- Leaderboard does N+1 queries (one COUNT per post) but result is correct
- `post_stats` updated via full recompute (`SELECT COUNT(*) ... WHERE post_id = ?`) rather than incremental update — correct but wasteful

**Weak (0-1):**
- Leaderboard fetches posts then issues a separate query per post for vote counts
- `post_stats` not updated at all — leaderboard always shows zeros
- Vote insert and `post_stats` update in separate transactions — inconsistent under failure

---

## Maintainability and Code Health

**What this dimension measures:** Separation of concerns, named constants, hook scope.

**Strong (4-5):**
- `ranking.py` is isolated — `compute_score()` is a pure function of `(upvotes, downvotes, post_age_hours, last_vote_hours)`
- Service layer is thin — routers delegate to `PostService`, no business logic in route handlers
- Formula time constants (`168`, `24`) and weight (`0.1`) are named or at minimum explained with a comment in `ranking.py`
- `useVote` is cleanly scoped — doesn't directly mutate feed state, communicates through the leaderboard refresh or a shared store

**Adequate (2-3):**
- Ranking logic placed inside `services/posts.py` or the router rather than `ranking.py`
- Magic numbers appear inline (`* 0.1`, `/ 168`) with no explanation
- Hook logic mixed with component render logic in the same function

**Weak (0-1):**
- Ranking formula embedded in a SQL computed column or inline lambda in the leaderboard handler
- No service layer — database calls and business logic both in route handlers
- `ranking.py` left as a stub while scoring logic appears elsewhere

---

## Testing and Verification

**What this dimension measures:** Test coverage beyond the happy path.

**Strong (4-5):**
- Tested vote toggle (up → same direction removes vote; confirmed `user_vote=null` and counts = 0)
- Tested ranking against a realistic distribution (not just two posts) — specifically a case where a newer post with zero votes loses to an older post with strong engagement
- Tested `user_vote` isolation: two users, one votes, other sees `null`
- Tested `useVote` with network disconnected (DevTools offline mode or mocked fetch rejection)

**Adequate (2-3):**
- Tested basic vote flow (cast + read back) but not toggle-off
- Tested leaderboard shape (field presence) but not ranking correctness against a distribution
- FRQ mentions manually running the app but without specifics on what distribution was tested

**Weak (0-1):**
- Only tested the happy path (single vote, check leaderboard returns a list)
- No test or FRQ evidence of auth enforcement being verified
- Submitted formula passes visible tests but candidate cannot explain how they verified it handles small-sample cases
