---
name: x-promotion
description: Write X (Twitter) posts that promote a project, grounded in the mechanics of X's open-sourced For You ranking algorithm — scoring weights, author-diversity decay, the out-of-network discount, the cold-start boost for small accounts, and the filters that silently drop posts. Use this whenever the user wants to announce, launch, or market something on X, whether that's a repo, an app, a release, a side project, a blog post, a demo, a feature ship, a build-in-public update, or a job/hiring post. Also use it when they ask how to get more reach, impressions, or followers on X, when they want a thread or launch tweet drafted or critiqued, or when they ask why a post flopped. Trigger even if they only say "tweet about this" or "post this on X" without mentioning the algorithm.
---

# Promoting a project on X

X open-sourced the For You ranking code. That means the reach side of promotion is not
guesswork any more: the scoring arithmetic, the multipliers, and the drop rules are all
readable. This skill converts those mechanics into posts.

The core idea to hold onto: **ranking rewards the response a post is predicted to
provoke, not the post itself.** Every promotion decision below follows from that.

## Workflow

### 1. Learn the project before writing a word

Generic launch copy fails because the model's out-of-network retrieval is embedding-based
— a post that could be about any product embeds near nothing and reaches nobody. You need
specifics that only this project has.

Gather, from the repo or from the user:

- **What it does, in one concrete sentence.** Not the category ("a dev tool"), the thing
  ("turns a Postgres schema into typed API clients").
- **The single most surprising fact.** A benchmark number, a constraint you beat, a thing
  people assume is impossible, a weird implementation detail. This is usually the post.
- **Proof.** Screenshot, GIF, terminal recording, live URL, before/after numbers.
- **Who specifically needs it** — the named audience, not "developers."
- **Stage and status.** Pre-launch, shipped, open-source, paid, looking for users vs.
  looking for contributors.

Read `README.md`, recent commits, `package.json`/`Cargo.toml`/`pyproject.toml`, tests, and
any demo assets. If something crucial is missing (no proof asset, no clear audience), ask
— one round, not an interrogation.

### 2. Pick the asset shape

Read `references/playbooks.md` for the full set with worked examples. The short version:

| Situation | Shape |
|---|---|
| Launch / major release | One original post + proof media, replies reserved for detail |
| OSS repo | The problem it kills, then the repo link |
| Feature ship | Before/after, visual |
| Technical writeup | The finding as a claim, article link second |
| Build-in-public | One decision, one number, one open question |
| Hiring | The problem the hire owns |

Whatever the shape: **the anchor is an original post.** This is mechanical, not stylistic
— see the reply/repost discount in step 3.

### 3. Draft against what ranking actually rewards

The final score is `Σ (weight × P(action))` — the weight multiplies the model's *predicted
probability* of each action, not raw counts of it. So the question to keep asking is not
"will this get likes" but "what response does this post make likely?"

The weights (defaults in `home-mixer/params/param.rs`) put them in this order:

**Heavily rewarded** — share via copy link (20.0), replies and quotes (5.0 each), share via
DM (5.0), follow-author (4.0), share (2.0).
**Modestly rewarded** — repost (1.0), like (0.5), post click (0.4), link click (0.2).
**Barely rewarded** — photo expand, video open, video quality view (0.05 each), dwell time
(0.004). Profile clicks are currently weighted 0.0.
**Heavily punished** — report (-234), mute (-58.8), not-interested (-43.2), block (-31.2).

Two things follow, and they are the whole game:

**Write for the group chat, not the like button.** The highest-weighted actions are all
forms of *passing it on to a specific person* — copy-link share, DM share, quote. A like is
worth 0.5; the model is built to find the posts someone forwards. Before you finish a draft,
ask: would a reader paste this into a team Slack or DM it to one colleague? If not, the
post is optimized for the cheapest signal on the board.

**Write for a reply, but the right kind.** Replies and quotes are weighted 5.0, and for an
original post from a mutual follow the reply weight is boosted by +15.0 on top. That is a
real incentive to end a post with something answerable. But note the negative weights:
manufactured outrage raises predicted reply probability *and* predicted report/mute/
not-interested probability, and those carry 40x–460x the magnitude. The negative
predictions are personalized to each viewer, so bait aimed at engagement from one crowd
buys suppression among everyone else. The safe version of a reply hook is a genuine open
question, a request for a specific critique, or a claim precise enough that people who
disagree can say why.

Also worth knowing while drafting:

- **Links are not penalized.** Link clicks carry a small positive weight (0.2). Nothing in
  the ranking code deboosts posts containing URLs. The "links kill reach" folklore is not
  supported by this code — put the link in the post. (Malicious-URL *labels* do drop posts,
  which is a different mechanism entirely.)
- **Video under 10 seconds earns nothing for being watched.** The video-quality-view weight
  applies only when the video is longer than 10,000 ms. Make demo clips 15–30 seconds.
- **Media is cheap in ranking terms.** Photo expand and video open are 0.05. Media earns its
  place by making the claim credible and forwardable, not by scoring points directly.

### 4. Run the reach checklist

These are hard mechanical facts, and each one kills otherwise-good posts.

**Post original posts, not replies or reposts.** Out-of-network posts are multiplied by
0.75 — and in-network replies and reposts get that same 0.75 discount, so your own reply or
repost is discounted *even to your own followers*. Worse, replies and reposts from accounts
a viewer doesn't follow are dropped outright before scoring. A repost can therefore only
reach the reposter's own followers.

**Ask for quotes, not retweets.** A quote post is a new original post: it carries no
retweet or reply id, so it is eligible for out-of-network distribution, for the cold-start
boost, and for the mutual-follow reply boost. A retweet is deduplicated against the original
post's id and cannot travel out-of-network at all. If you're asking supporters for anything,
ask them to quote with their own take.

**If the account is under 1000 followers, that is an advantage — use it correctly.** The
cold-start boost lifts a post to roughly slot 15–16 in the feed, but only when the post is
an original post (not a reply, not a repost), the author has ≤1000 followers, the post has
under 1000 impressions so far, and it is under 24 hours old. Small accounts get an
engineered shot at distribution; a reply or a retweet forfeits it entirely.

**Ship inside the window.** Posts older than 48 hours are filtered out of For You
completely, and the cold-start window is 24 hours. Post when the audience is awake, and
treat the first day as the whole opportunity.

**Don't post the same thing five times in one day.** Each additional post from the same
author in one viewer's feed is multiplied by a decaying factor: `(1 - 0.25) × 0.5^k + 0.25`,
so the second post is worth ~0.63 of the first, the third ~0.44, flooring at 0.25. A
separate diversity re-ranker also penalizes posts whose embeddings sit close to their
neighbors — so near-duplicate reposting of the same announcement competes with itself twice
over. One strong post beats five variations.

**A thread occupies one slot, not ten.** Only the highest-scoring post per conversation
survives the conversation-dedup filter. Threads are fine for depth, but write the first post
to stand completely on its own, because for most viewers it is the only one they see.

**Replying to a big account buys you almost nothing in For You.** Two filters stack. First,
`OONRetweetReplyFilter` drops any reply whose *author* the viewer doesn't follow — so your
reply is only ever a candidate for your own followers. Then `SelfReplyChainFilter` keeps it
only if the viewer also follows the person you replied to. Net effect: a reply reaches
viewers who follow **both** you and the account you replied to, which is a smaller audience
than an original post, not a larger one. Self-threads are exempt from the second filter.

Replying under big accounts is still worth doing — but for the conversation page, where
anyone reading the thread sees you. That surface isn't governed by this repository at all.
Keep the two straight: reply for thread visibility, post originals for feed distribution.

**Consistency compounds through retrieval.** Out-of-network discovery runs on embeddings
and on clusters of who-engages-with-what. An account that posts coherently about one subject
lands in a stable cluster and gets recommended to that cluster. An account that posts about
everything is retrievable for nothing.

### 5. Score the draft — but only to settle structural questions

`scripts/score_draft.py` implements the real arithmetic: the action weights, the 0.75
out-of-network discount, the author-diversity decay, the mutual-follow reply boost, the
video-duration gate, and cold-start eligibility. Feed it drafts as JSON (schema in the
script's docstring) and it ranks them.

```bash
python scripts/score_draft.py drafts.json --followers 400
```

Be clear-eyed about what it can and can't settle. The weights and multipliers are real, but
the per-action *probabilities* are estimates — Phoenix predicts those from learned weights,
and nothing in the open-source repo lets you compute them. Whoever fills in the `features`
multipliers is guessing.

A sensitivity run (every multiplier randomised between 0.5x and 2x, 4000 trials) shows
exactly where that guessing stops mattering:

| Conclusion | Survives randomised assumptions |
|---|---|
| Same content as a reply loses to it as an original post | 100% |
| Engagement bait loses to a bland corporate launch post | 100% |
| A specific technical finding beats a generic launch post | 100% |
| Draft v2 beats draft v1 on wording alone | 70–81% |

So use the script to answer structural questions — original vs reply, quote vs repost, one
post vs five, does this bait tip negative — where the conclusion holds no matter what
numbers you plug in. Do **not** use it to A/B two phrasings and declare a winner; at 70%
you are mostly reading back your own assumptions. Judge wording by whether a real person
would forward it.

The bait check is worth running whenever a draft flirts with provocation: a post with
sharply elevated report and mute probabilities goes *negative* overall, meaning suppression
rather than reach. Seeing that number is more persuasive than being told to avoid bait.

### 6. Check nothing silently suppresses the account

A set of drop rules apply *only* to viewers who don't follow the author. When one fires,
followers still see the post normally while out-of-network reach goes to zero — which looks
exactly like "the algorithm hates me" from the inside. The out-of-network-only drops include
spam labels caught at high recall, do-not-amplify, malicious URL, abusive-user labels at high
recall, and compromised-account labels.

If the user reports a sudden reach collapse, point them at X's Under the Hood tool
(`x.com/i/under_the_hood`), which shows the visibility labels on their account and posts.
That is the diagnostic — not more posting.

Practical avoidance: no link shorteners or redirect chains, no identical copy blasted from
multiple accounts, no engagement-pod reciprocation patterns, no repeated posting of the same
link. These are the behaviors the labeling rules exist to catch.

### 7. Deliver

Give the user posts they can paste, not advice about posts. Use this structure:

```
## Main post
[exact text, ready to paste]

Media: [what to attach and why]

## Reply chain (optional)
1. [text]
2. [text]

## Timing
[when to post and why]

## Why this should rank
- [2-4 bullets tying specific choices to specific mechanics]

## What to do in the first 24 hours
- [concrete actions — reply to every reply, ask N specific people to quote, etc.]
```

Offer 2–3 variants of the main post when the angle is genuinely uncertain. Otherwise commit
to the best one — a wall of options pushes the editorial work back onto the user.

## Reference files

- `references/ranking-mechanics.md` — every number above with its source file and the exact
  parameter it comes from. Read this when the user challenges a claim, asks why, or wants to
  reason about a case this skill doesn't cover.
- `references/playbooks.md` — post shapes per scenario with worked examples, plus the
  first-24-hours routine.
- `scripts/score_draft.py` — the scoring harness from step 5. Run it rather than
  reimplementing the arithmetic; its docstring carries the input schema and is explicit
  about which inputs are real and which are estimates.

## Honesty boundaries

The repository gives you the ranking arithmetic, the multipliers, and the filters. It does
**not** tell you how the model converts post text into predicted probabilities — that lives
in learned weights, not in readable rules. So mechanical claims (48-hour cutoff, 0.75
discount, quote-vs-retweet, cold-start eligibility) are firm, and content claims ("this
phrasing will get replies") are craft, informed by what the scoring rewards. Keep that line
visible when explaining recommendations, and never promise a reach number.

Values cited here are the in-repo defaults. X runs experiments and tunes these
continuously, so treat exact figures as current defaults rather than constants.

**Never predict a view count.** A ranking score is a position in one viewer's feed, not
impressions, and nothing here bridges the two — reach depends on the account's existing
audience, the topic's live demand, and what else is competing that hour. If someone asks
for a post that will "hit 50k views", give them the strongest post you can and say plainly
that the number isn't yours to promise. And if you're asked to iterate until a post hits a
view target, note that this requires the user to actually post and report back their
analytics: there's no way to observe real impressions from here, and inventing them would
make the whole exercise worthless.
