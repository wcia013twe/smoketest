# TenX Assessment — do not modify this header
import math


# The composite score should reflect:
#   - net vote ratio (upvotes vs downvotes), with smoothing for low samples
#   - post age (fresher posts rank higher, all else equal)
#   - recency of engagement (recently-voted posts get a small boost)
#   - sample size confidence (posts with very few votes shouldn't dominate)
#
# Implementation: Laplace-smoothed approval rate with time decay factors.
#
#   approval = (upvotes + 1) / (upvotes + downvotes + 2)
#     - Pulls small samples toward 0.5 prior.  0up/0down -> 0.5; 15up/2down -> 0.842
#
#   age_factor = exp(-age_hours / 168)       # half-life about 1 week
#   recency_boost = exp(-last_vote_hours / 24) * 0.1  if available else 0
#
#   score = approval * age_factor + recency_boost
def compute_score(
    upvotes: int,
    downvotes: int,
    post_age_hours: float,
    last_vote_hours: float | None,
) -> float:
    # Laplace-smoothed approval rate
    approval = (upvotes + 1) / (upvotes + downvotes + 2)

    # Age decay: posts decay with a ~1-week half-life
    age_factor = math.exp(-post_age_hours / 168.0)

    # Recency boost from last vote activity
    recency_boost = 0.0
    if last_vote_hours is not None:
        recency_boost = math.exp(-last_vote_hours / 24.0) * 0.1

    return approval * age_factor + recency_boost
