# Ranking mechanics, with sources

Every number in this skill, traced to the file it comes from in X's open-sourced For You
algorithm (`github.com/twitter/the-algorithm` / the `x-algorithm` repo). Read this when you
need to justify a recommendation, or reason about a case the skill doesn't cover.

## Contents

- [How a post is scored](#how-a-post-is-scored)
- [The action weights](#the-action-weights)
- [Score adjustments after the weighted sum](#score-adjustments-after-the-weighted-sum)
- [The cold-start boost](#the-cold-start-boost)
- [Pre-scoring filters](#pre-scoring-filters)
- [Post-selection filters and visibility](#post-selection-filters-and-visibility)
- [How posts are found in the first place](#how-posts-are-found-in-the-first-place)
- [What the repo does not tell you](#what-the-repo-does-not-tell-you)

---

## How a post is scored

`home-mixer/scorers/ranking_scorer.rs`

```
Final Score = Σ (weight_i × P(action_i))
```

Phoenix (`phoenix/`) predicts a probability for each action a viewer might take on each
candidate post. `RankingScorer` multiplies each prediction by its weight and sums them.

The critical detail, stated explicitly in `home-mixer/params/param.rs:279-307` and in the
repo README: **the weights scale predicted probabilities, not raw engagement counts.** The
comment in the source calls out the common misreading directly — you cannot conclude "one
report cancels 468 likes," because the report weight is large to compensate for the fact
that the baseline probability of a report is more than 1000x lower than that of a like.

The same source notes two reasons brigading doesn't work the way people assume: the model
predicts *your* likelihood of an action rather than summing counts, and recommendations are
personalized, so hostile signals mostly affect ranking for viewers similar to the hostile
accounts. It also notes that an engagement only counts for ranking if it happens on a post
served in the Home Timeline — engagement from people who navigated directly to the post
(via a link in a group chat, say) has no ranking impact.

## The action weights

All from `home-mixer/params/param.rs:308-476`. These are in-repo production defaults and
are tuned continuously.

### Positive

| Action | Weight | Param |
|---|---|---|
| Share via copy link | 20.0 | `ShareViaCopyLinkWeight` |
| Reply | 5.0 | `ReplyWeight` |
| Quote | 5.0 | `QuoteWeight` |
| Share via DM | 5.0 | `ShareViaDmWeight` |
| Follow author | 4.0 | `FollowAuthorWeight` |
| Share | 2.0 | `ShareWeight` |
| Repost | 1.0 | `RetweetWeight` |
| Favorite (like) | 0.5 | `FavoriteWeight` |
| Post click | 0.4 | `ClickWeight` |
| Open link | 0.2 | `OpenLinkWeight` |
| Photo expand | 0.05 | `PhotoExpandWeight` |
| Video open | 0.05 | `VideoOpenWeight` |
| Video quality view | 0.05 | `VqvWeight` |
| Quoted-post click | 0.05 | `QuotedClickWeight` |
| Post unexplored | 0.02 | `PostUnexploredWeight` |
| Continuous dwell time | 0.004 | `ContDwellTimeWeight` |
| Profile click | 0.0 | `ProfileClickWeight` |
| Dwell | 0.0 | `DwellWeight` |
| Click dwell time | 0.0 | `ContClickDwellTimeWeight` |

### Negative

| Action | Weight | Param |
|---|---|---|
| Report | -234.0 | `ReportWeight` |
| Mute author | -58.8 | `MuteAuthorWeight` |
| Not interested | -43.2 | `NotInterestedWeight` |
| Block author | -31.2 | `BlockAuthorWeight` |
| Not dwelled | -0.02 | `NotDwelledWeight` |

### Conditional modifiers

**Mutual-follow reply boost** (`BidirectionalFollowReplyWeightBoost`, +15.0). Applied in
`ranking_scorer.rs:186-193`. Eligibility (`ranking_scorer.rs:180-184`): the post is not a
reply, not a repost, and the author is a mutual follow of the viewer. So for an original
post between mutuals the effective reply weight is 20.0. The parallel dwell boost
(`BidirectionalFollowDwellWeightBoost`) is currently 0.0.

**Video duration gate** (`home-mixer/util/candidates_util.rs:19-40`,
`MinVideoDurationMs` = 10,000). The video-quality-view weight applies only when the video
is longer than 10 seconds. It is also zeroed when the *viewer's* follower count is at or
above `MAX_FOLLOWERS_THRESHOLD` (10,000, `candidates_util.rs:4`).

**Post-unexplored bonus** is in-network only by default
(`PostUnexploredWeightInNetworkOnly` = true).

**Click-dwell low-favorite-rate penalty** exists (`EnableClickDwellLowFavRatePenalty`) but
defaults to off. Relevant only if it is switched on: it discounts click-dwell credit for
posts with an unusually low like rate — a clickbait check.

## Score adjustments after the weighted sum

### Author diversity decay

`ranking_scorer.rs:643-645`, params `AuthorDiversityDecay` = 0.5, `AuthorDiversityFloor` =
0.25, enabled by default.

```
multiplier(k) = (1 - floor) × decay^k + floor
```

where `k` is how many higher-scoring posts by the same author are already in the slate:

| k | Multiplier |
|---|---|
| 0 | 1.000 |
| 1 | 0.625 |
| 2 | 0.438 |
| 3 | 0.344 |
| 4 | 0.297 |
| → | 0.250 floor |

This is per-slate, per-viewer. It is why volume-posting the same announcement is
self-defeating: post two is worth ~63% of post one to the same viewer.

### Out-of-network discount

`ranking_scorer.rs:710-729, 772-783`, param `OonWeightFactor` = 0.75 (0.5 for topic
requests, via `TopicOonWeightFactor`).

The 0.75 multiplier applies to:

- every post from an author the viewer does not follow, **and**
- in-network **replies and reposts**, because
  `EnableOonRescoreForInNetworkRepliesRetweets` defaults to true
  (`ranking_scorer.rs:776-783`).

The second half is the non-obvious one: your own reply or repost is discounted 25% even
for the followers who already chose to see you. Original posts are not.

There is also `NEW_USER_OON_WEIGHT_FACTOR` = 0.00001 (`home-mixer/params/config.rs:38`),
applied to viewers whose account is younger than `NewUserAgeThresholdSecs` and who follow
at least 5 accounts. That threshold defaults to 0, so it is effectively inactive — but it
shows the system can near-eliminate out-of-network content for brand-new viewers.

### VMRanker diversity re-rank

`home-mixer/scorers/vm_ranker.rs` calling the `vm-ranker/` service. It reorders the ranked
list with a determinantal point process over post embeddings, trading a little score for
less similarity between neighbours. Practical consequence: several near-identical posts
suppress each other beyond the author-diversity decay.

## The cold-start boost

`home-mixer/scorers/author_cold_start.rs`. Enabled by default
(`EnableViewerColdStart` = true).

One eligible post per slate is lifted to the score of a randomly chosen slot between
`ColdStartSlotMin` (15) and `ColdStartSlotMax` (16) — see `cold_start_target`,
`author_cold_start.rs:182-191`.

Eligibility (`apply_cold_start`, `author_cold_start.rs:257-284`, plus
`cold_start_base_eligible` at `:138-143`):

| Requirement | Value | Source |
|---|---|---|
| Not a reply | `in_reply_to_tweet_id.is_none()` | `:139` |
| Not a repost | `retweeted_tweet_id.is_none()` | `:140` |
| Author followers ≤ 1000 | `ColdStartFollowerCap` | `:141`, param |
| Post impressions < 1000 | `ColdStartImpressionThreshold` | `:281`, param |
| Post age ≤ 24h (treatment arm) | `ColdStartMaxPostAgeSecs` = 86400 | `:201-206` |
| Position < 0.85 × non-zero candidates | `LowImpressionsMaxPositionRatio` | `:271, 280` |

A Thompson-sampling variant for picking which eligible post gets boosted exists
(`EnableColdStartThompsonSampling`) but defaults to off; by default the highest-scoring
eligible post wins (`pick_by_score`, `:208-213`).

Note what this means for a small account: an original post is structurally advantaged, and
a reply or repost throws the advantage away.

## Pre-scoring filters

`home-mixer/filters/`, run in the order listed in the repo README. The ones that matter for
promotion:

**`AgeFilter`** (`age_filter.rs`) — posts older than 48 hours are removed. Hard shelf life.

**`OONRetweetReplyFilter`** (`oon_retweet_reply_filter.rs:13-19`) — removes any reply or
repost from an author the viewer doesn't follow, and any reply whose ancestors failed to
load. This is why reposts cannot travel out-of-network.

**`RetweetDeduplicationFilter`** (`retweet_deduplication_filter.rs:20-27`) — deduplicates on
`retweeted_tweet_id.unwrap_or(tweet_id)`, so a repost collapses against the original post.

**`SelfReplyChainFilter`** (`self_reply_chain_filter.rs:30-45`) — a reply is kept only if the
first non-self ancestor author is the viewer or someone the viewer follows. Self-threads
(where every ancestor is the author) always pass.

Read this together with `OONRetweetReplyFilter` above, because the two stack and the
combination is counter-intuitive. The OON filter already removed every reply whose author
the viewer doesn't follow, so a reply is only a candidate for your own followers to begin
with. This filter then narrows that further to followers who *also* follow whoever you
replied to.

So replying under a large account does **not** put you in front of that account's audience
in For You — it reaches the intersection of your followers and theirs, which is strictly
smaller than the reach of an original post. The genuine value of replying under big accounts
is the conversation page, a surface this repository does not govern.

**`NewUserMinEngagementFilter`** (`new_user_min_engagement_filter.rs`) — for new or
returning viewers, out-of-network posts below an engagement threshold are removed entirely.

**`MutedKeywordFilter`**, **`AuthorSocialgraphFilter`**, **`PreviouslySeenPostsFilter`**,
**`PreviouslyServedPostsFilter`** — the viewer's own mutes, blocks, and impression history.

**`InventoryHoldoutFilter`** — a configured percentage of posts is dropped
deterministically per post and viewer. Some variance is by design.

### Quote posts are original posts

`home-mixer/models/candidate.rs:13-16` — a candidate carries `in_reply_to_tweet_id`,
`retweeted_tweet_id`, and `quoted_tweet_id` as separate fields. A quote sets only
`quoted_tweet_id`, so as far as every filter and multiplier above is concerned it is an
original post:

| | Reply | Repost | Quote |
|---|---|---|---|
| Reaches out-of-network | no (dropped) | no (dropped) | **yes** |
| Gets 0.75 OON discount in-network | yes | yes | **no** |
| Cold-start eligible | no | no | **yes** |
| Mutual-follow reply boost eligible | no | no | **yes** |

This asymmetry is the single most actionable fact in the repo for promotion: ask supporters
to quote, not to retweet.

## Post-selection filters and visibility

**`DedupConversationFilter`** (`dedup_conversation_filter.rs:19-36`) — keeps only the
highest-scoring post per conversation id. A thread cannot occupy multiple feed slots.

**`VFFilter` / `AncillaryVFFilter`** — apply the verdict from `visibility-filtering/`, which
returns ALLOW, INTERSTITIAL, or DROP per post and viewer. A post whose ancestor, quoted post,
or reposted post was dropped is dropped too.

**Recommendation-only drop rules** (`visibility-filtering/rules/registry.rs:135-167`) — these
apply *only* when the post is a recommendation to a non-follower. Followers still see the
post normally:

- `SPAM_HIGH_RECALL_DROP`, `SPAM_HIGH_RECALL_USER_DROP`
- `DO_NOT_AMPLIFY_DROP`, `DO_NOT_AMPLIFY_NON_FOLLOWER_USER_DROP`
- `MALICIOUS_URL_DROP`
- `ABUSIVE_HIGH_RECALL_USER_DROP`
- `COMPROMISED_USER_DROP`, `READ_ONLY_USER_DROP`
- `IMPERSONATION_HIGH_PRECISION_USER_DROP`
- NSFW and gore variants at both post and account level
- `DropTweetsWithDmcaMediaRule`, `DropTweetsWithGeoRestrictedMediaRule`

Evaluation short-circuits on the first rule that says drop.

Where the labels come from: `scarecrow/` + `botmaker/` (event-triggered rules),
`agatha/` (blocks/reports relative to favorites), `bdsm/` (inauthentic behavior patterns
from an account's action sequence), `user-cred-v2/` (PageRank over the follow and
engagement graph), `grox/` and `media-model-proxy/` (content classifiers).

**Diagnostic:** X's Under the Hood tool at `x.com/i/under_the_hood` shows the
visibility-affecting labels on an account and its posts. When someone's out-of-network reach
collapses while follower reach looks normal, that tool — not more posting — is the next step.

## How posts are found in the first place

Ranking only orders what retrieval surfaced. Three sources
(`home-mixer/sources/`):

- **`thunder/`** — in-network: recent posts from followed accounts, held in memory.
- **`phoenix/` retrieval** — a two-tower model embedding viewers and posts into the same
  space; returns the posts nearest the viewer's embedding.
- **`simclusters/`** — clusters accounts and posts by who engages with what, then retrieves
  within clusters.

Both out-of-network paths are similarity-based. Two consequences worth acting on: a post
whose subject is semantically vague has no neighborhood to be retrieved into, and an account
that posts coherently about one subject accumulates a stable cluster identity that keeps
surfacing it to that cluster.

Hash-based embeddings (README, Key Design Decisions §3) mean a brand-new post is
representable immediately — there's no vocabulary warm-up period for new terms.

## What the repo does not tell you

Be straight about the boundary when explaining advice:

- **How text becomes a prediction.** Phoenix's learned weights decide that. No readable rule
  says "posts with numbers get higher predicted reply probability."
- **Grox prompts.** The LLM prompts used by the content classifiers are deliberately not
  published.
- **Some botmaker rules.** Withheld to limit gaming.
- **Live parameter values.** The repo defaults are synced from production periodically, but X
  runs experiments continuously; treat every figure here as a current default, not a
  constant.

So: mechanical claims are firm, content craft claims are informed inference. Say which is
which.
