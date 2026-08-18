#!/usr/bin/env python3
"""Score candidate X posts using the real For You ranking arithmetic.

What is real here and what is not — this distinction is the whole point of the
script, so keep it visible when reporting results:

  REAL   the action weights, the out-of-network discount, the author-diversity
         decay curve, and the cold-start eligibility rules. All lifted from
         home-mixer/params/param.rs and home-mixer/scorers/*.rs.

  PRIOR  the per-action probabilities. Phoenix predicts these from the viewer's
         history and the post; nothing in the open-source repo lets you compute
         them. The BASELINE dict below is an informed guess at a competent
         post's rates, and each draft adjusts it via feature multipliers.

So the output ranks drafts against each other under a stated model. It does not
predict views, and saying otherwise would be making things up. Use it to answer
"which of these five drafts is built to travel", not "how many impressions".

Usage:
    python score_draft.py drafts.json
    python score_draft.py drafts.json --followers 400 --json

Input schema (drafts.json):
    {
      "followers": 400,
      "drafts": [
        {
          "id": "A",
          "text": "...",
          "kind": "original",          # original | reply | repost | quote
          "features": {"reply": 2.0, "share_via_copy_link": 3.0}
        }
      ]
    }

`features` multiplies the baseline probability for that action. A draft you
think doubles the chance someone replies gets {"reply": 2.0}.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# --- REAL: home-mixer/params/param.rs:308-476 -------------------------------

WEIGHTS = {
    "share_via_copy_link": 20.0,
    "reply": 5.0,
    "quote": 5.0,
    "share_via_dm": 5.0,
    "follow_author": 4.0,
    "share": 2.0,
    "retweet": 1.0,
    "favorite": 0.5,
    "click": 0.4,
    "open_link": 0.2,
    "photo_expand": 0.05,
    "video_open": 0.05,
    "vqv": 0.05,
    "quoted_click": 0.05,
    "post_unexplored": 0.02,
    "cont_dwell_time": 0.004,
    "profile_click": 0.0,
    "dwell": 0.0,
    # negatives
    "report": -234.0,
    "mute_author": -58.8,
    "not_interested": -43.2,
    "block_author": -31.2,
    "not_dwelled": -0.02,
}

# REAL: ranking_scorer.rs:186-193 — original posts from mutual follows only.
BIDIRECTIONAL_REPLY_BOOST = 15.0

# REAL: OonWeightFactor / TopicOonWeightFactor, ranking_scorer.rs:710-729
OON_WEIGHT_FACTOR = 0.75
TOPIC_OON_WEIGHT_FACTOR = 0.5

# REAL: AuthorDiversityDecay / AuthorDiversityFloor, ranking_scorer.rs:643-645
DIVERSITY_DECAY = 0.5
DIVERSITY_FLOOR = 0.25

# REAL: author_cold_start.rs — ColdStartFollowerCap, ColdStartImpressionThreshold,
# ColdStartMaxPostAgeSecs, ColdStartSlotMin/Max
COLD_START_FOLLOWER_CAP = 1000
COLD_START_IMPRESSION_THRESHOLD = 1000
COLD_START_MAX_POST_AGE_SECS = 86400
COLD_START_SLOT_RANGE = (15, 16)

# REAL: candidates_util.rs:19-40 — MinVideoDurationMs
MIN_VIDEO_DURATION_MS = 10_000

# --- PRIOR: estimated rates for a competent post. Not from the repo. --------

BASELINE = {
    "favorite": 0.020,
    "reply": 0.0020,
    "retweet": 0.0040,
    "quote": 0.0005,
    "share": 0.0010,
    "share_via_dm": 0.0008,
    "share_via_copy_link": 0.0003,
    "follow_author": 0.0010,
    "click": 0.0300,
    "open_link": 0.0100,
    "photo_expand": 0.0200,
    "video_open": 0.0200,
    "vqv": 0.0100,
    "quoted_click": 0.0020,
    "profile_click": 0.0050,
    "post_unexplored": 0.0000,
    "dwell": 0.0000,
    "cont_dwell_time": 3.0,  # seconds, not a probability
    "report": 0.00002,
    "mute_author": 0.00005,
    "block_author": 0.00003,
    "not_interested": 0.00020,
    "not_dwelled": 0.30,
}


def diversity_multiplier(k: int) -> float:
    """REAL: (1 - floor) * decay^k + floor. k = same-author posts ranked above."""
    return (1.0 - DIVERSITY_FLOOR) * (DIVERSITY_DECAY**k) + DIVERSITY_FLOOR


def cold_start_eligible(draft: dict, followers: int, impressions: int, age_secs: int) -> bool:
    """REAL: author_cold_start.rs:138-143 and :257-284."""
    return (
        draft.get("kind", "original") in ("original", "quote")
        and followers <= COLD_START_FOLLOWER_CAP
        and impressions < COLD_START_IMPRESSION_THRESHOLD
        and age_secs <= COLD_START_MAX_POST_AGE_SECS
    )


def probabilities(draft: dict) -> dict:
    """Baseline priors adjusted by this draft's feature multipliers."""
    probs = dict(BASELINE)
    for action, multiplier in draft.get("features", {}).items():
        if action not in probs:
            raise KeyError(f"unknown action {action!r} in draft {draft.get('id')}")
        probs[action] *= multiplier
    return probs


def score(draft: dict, *, in_network: bool, mutual: bool = False, topic: bool = False) -> dict:
    """Weighted sum, then the structural multipliers, in the order the code applies them."""
    probs = probabilities(draft)
    kind = draft.get("kind", "original")

    weights = dict(WEIGHTS)

    # REAL: mutual-follow reply boost applies to original posts only.
    if mutual and kind in ("original", "quote"):
        weights["reply"] += BIDIRECTIONAL_REPLY_BOOST

    # REAL: video-quality-view weight is gated on duration > 10s.
    if draft.get("video_duration_ms", 0) <= MIN_VIDEO_DURATION_MS:
        weights["vqv"] = 0.0

    contributions = {a: weights[a] * probs[a] for a in weights}
    base = sum(contributions.values())

    # REAL: replies and reposts from a non-follower are dropped before scoring.
    dropped = (not in_network) and kind in ("reply", "repost")

    # REAL: OON factor hits out-of-network posts AND in-network replies/reposts.
    oon_factor = 1.0
    if not in_network:
        oon_factor = TOPIC_OON_WEIGHT_FACTOR if topic else OON_WEIGHT_FACTOR
    elif kind in ("reply", "repost"):
        oon_factor = OON_WEIGHT_FACTOR

    final = 0.0 if dropped else base * oon_factor

    return {
        "id": draft.get("id"),
        "kind": kind,
        "base_score": base,
        "oon_factor": oon_factor,
        "final_score": final,
        "dropped": dropped,
        "contributions": dict(
            sorted(contributions.items(), key=lambda kv: -abs(kv[1]))
        ),
    }


def report(data: dict, followers: int, as_json: bool) -> int:
    drafts = data["drafts"]
    results = []
    for draft in drafts:
        oon = score(draft, in_network=False)
        inet = score(draft, in_network=True, mutual=True)
        results.append(
            {
                **oon,
                "in_network_score": inet["final_score"],
                "cold_start_eligible": cold_start_eligible(draft, followers, 0, 3600),
                "text": draft.get("text", ""),
            }
        )

    results.sort(key=lambda r: -r["final_score"])

    if as_json:
        print(json.dumps(results, indent=2))
        return 0

    best = results[0]["final_score"] or 1.0
    print(f"Scored {len(results)} drafts for an account with {followers} followers.")
    print("Ranked by out-of-network score — the reach that decides whether a post travels.\n")

    for rank, r in enumerate(results, 1):
        rel = r["final_score"] / best * 100
        flag = " DROPPED for non-followers" if r["dropped"] else ""
        cold = " cold-start eligible" if r["cold_start_eligible"] else ""
        print(f"{rank}. [{r['id']}] {r['kind']}{flag}{cold}")
        print(f"   OON score {r['final_score']:.5f}  ({rel:.0f}% of best)")
        print(f"   In-network {r['in_network_score']:.5f}")
        top = list(r["contributions"].items())[:4]
        drivers = ", ".join(f"{a} {v:+.4f}" for a, v in top)
        print(f"   Drivers: {drivers}")
        first_line = r["text"].strip().split("\n")[0][:78]
        print(f"   {first_line}\n")

    print("Weights and multipliers are from the repo. The action probabilities are")
    print("estimates — this ranks drafts against each other, it does not predict views.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drafts", type=Path)
    parser.add_argument("--followers", type=int, default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    data = json.loads(args.drafts.read_text())
    followers = args.followers if args.followers is not None else data.get("followers", 500)
    return report(data, followers, args.json)


if __name__ == "__main__":
    sys.exit(main())
