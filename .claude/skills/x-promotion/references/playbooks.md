# Playbooks

Post shapes for the situations that actually come up, plus the routine for the first 24
hours. Every shape here is built around the same three mechanics: the anchor is an original
post (replies and reposts take a 0.75 discount and can't leave the network), the highest
weights sit on forwarding actions (copy-link 20.0, DM 5.0, quote 5.0), and the whole
opportunity fits inside 48 hours.

## Contents

- [Openings that work, and why](#openings-that-work-and-why)
- [Launch or major release](#launch-or-major-release)
- [Open-source repo](#open-source-repo)
- [Feature ship](#feature-ship)
- [Technical writeup or blog post](#technical-writeup-or-blog-post)
- [Build in public](#build-in-public)
- [Hiring](#hiring)
- [The first 24 hours](#the-first-24-hours)
- [Diagnosing a post that flopped](#diagnosing-a-post-that-flopped)

---

## Openings that work, and why

The first line decides whether anything else gets read. Four openings that reliably
create a forwardable or answerable post:

**The number.** `Cut our CI from 34 minutes to 3.` Concrete, checkable, and the natural
response is "how" — which is a reply, weighted 5.0.

**The killed problem.** `You should never have to hand-write another API client.` Names a
pain the audience already feels; forwardable to whoever on their team owns that pain.

**The contradiction.** `Turns out the slow part of our build wasn't the compiler.` Creates
a gap the reader wants closed — that's dwell and a click, and it invites correction from
people who know the domain.

**The artifact.** A GIF or screenshot that shows the thing working, with one line of
context. Strongest when the product is visual, because it makes the claim self-evidently
true and therefore worth passing on.

What to avoid, and why it's mechanical rather than taste: engagement bait ("RT if you
agree", "reply GO for the link") raises predicted reply probability but also raises
predicted report, mute, and not-interested probability — weighted -234, -58.8, and -43.2
respectively, against a reply's 5.0. Those negative predictions are personalized, so bait
that plays well with one crowd suppresses the post everywhere else.

## Launch or major release

**Structure:** one original post carrying the whole story, plus proof media. Details go in
replies for people who want them, not because the replies will be seen by strangers — they
won't be.

```
[What it is, concretely, in one line]

[The surprising specific — a number, a constraint beaten, a thing people
assume can't be done]

[Link]
```

Attach: a 15–30 second screen recording (under 10 seconds earns no video-quality-view
credit at all), or a screenshot that makes the claim obviously true.

**Example:**

> Shipped Fathom: point it at a Postgres database and it generates a fully typed TypeScript
> client, including the joins.
>
> Schema with 240 tables, 1100 columns → client in 4.2 seconds. No codegen config, no
> annotations in the schema.
>
> github.com/…

Why it ranks: the number is checkable so it invites "does this handle X?" replies; a
backend engineer reading it can DM it to whoever owns their data layer, which is the
20.0-weighted action; and it's an original post so it's eligible for out-of-network
retrieval and, under 1000 followers, for the cold-start boost.

**Reply chain** (write these, but understand they're for people who already engaged —
the conversation-dedup filter keeps only one post per conversation in any feed):

1. The constraint that made it hard, and how you got around it
2. What it deliberately does not do
3. How to try it in one command

## Open-source repo

Lead with the problem, not the repo. "I open-sourced X" is about you; "X is now solved" is
about the reader, and the reader is the one who forwards it.

```
[The problem, stated as something the reader has personally suffered]

[What the repo does about it, one line]

[Link] — [license / status note if it matters]
```

**Example:**

> Every OpenAPI generator I tried produced clients that broke on `oneOf`.
>
> So I wrote one that doesn't: full discriminated-union support, generates real TypeScript
> unions instead of `any`.
>
> MIT, no dependencies: github.com/…

Ask for stars in the *replies*, if at all — not in the anchor post. A post whose main ask
is "star this" is transactional and gets forwarded by nobody.

## Feature ship

Before/after is the entire shape. Visual if the feature is visual, numbers if it isn't.

```
[What changed, in the user's language not the changelog's]

before: [state]
after: [state]

[Link or "shipping today to everyone"]
```

Keep it to one feature per post. Bundling three ships into one post means each competes for
the same reader attention, and posting them as three separate posts on the same day means
the second is worth ~63% of the first to any viewer who sees both, the third ~44%. Space
them across days.

## Technical writeup or blog post

Lead with the finding as a standalone claim. Most people will never click; the post has to
be worth reading on its own, and the ones who do click are worth 0.2 apiece.

```
[The finding, stated as a claim someone could disagree with]

[The mechanism or evidence, 1-2 lines]

[Link]
```

**Example:**

> Prepared statements made our queries slower, not faster.
>
> Postgres was picking a generic plan after the fifth execution and ignoring our partition
> constraints. Forcing a custom plan cut p99 from 890ms to 40ms.
>
> [link]

Why this works: it's disagreeable in the productive sense — people with Postgres experience
will reply to confirm, qualify, or push back, and that's the 5.0-weighted action. It's also
exactly the kind of thing someone copy-links into a team channel.

Links carry a small positive weight (0.2) and nothing in the ranking code penalizes posts
containing URLs. Put the link in the post; don't play the "link in replies" game.

## Build in public

The recurring format that survives repetition, because it varies along a real axis rather
than repeating a pitch. One decision, one number, one open question.

```
[Week N / Day N]: [the decision you made and why]

[The number that came out of it]

[The thing you're still unsure about]
```

The open question is the engine — it's a genuine reply hook rather than a manufactured one,
and for mutual follows an original post's reply weight is boosted to 20.0. Ask something you
actually want an answer to; readers can tell the difference and the negative-feedback
weights punish the fake version hard.

Cadence: no more than one per day. The author-diversity decay makes the second post of the
day worth ~63% of the first to any viewer who sees both.

## Hiring

Sell the problem, not the perks. The people worth hiring are filtering on interesting work.

```
Hiring [role] to own [the specific hard problem].

[Why the problem is hard / interesting]

[Location, comp range if you can — it dramatically improves reply rate]
[Link]
```

Hiring posts get forwarded more than almost anything else — "this is you" DMed to a friend
is exactly the 5.0-weighted DM share, and copy-link at 20.0. Write it so it's easy to
forward to one specific person: name the role precisely, name the problem, name the
constraints.

## The first 24 hours

The window is real, not motivational: the cold-start boost expires at 24 hours and the age
filter removes the post from For You entirely at 48.

**Before posting**
- Have the proof asset ready (video 15–30s, not under 10s).
- Line up 3–5 people who'd genuinely find it useful. Ask them to **quote** with their own
  take — a quote is a new original post that reaches their followers and beyond, while a
  retweet can't leave their follower graph at all and gets deduplicated against yours.
- Post when your audience is awake, not when you finish the work.

**First hour**
- Reply to every reply, with substance. Replies are 5.0-weighted and each one is a fresh
  chance at a conversation the model can learn is worth surfacing.
- Do not post anything else. A second post from you dilutes the first for anyone who sees
  both.

**Rest of day one**
- Reply into relevant conversations on bigger accounts. Be clear about why: this earns you
  readers on the *conversation page*, not in For You. In the feed a reply only reaches people
  who follow both you and the account you replied to — a smaller audience than an original
  post, not a bigger one.
- If someone quotes you with a good point, reply to the quote.

**Day two**
- One follow-up original post with something genuinely new: a result, a fix that came out of
  the feedback, a surprising piece of usage data. Not a rephrase of day one — the diversity
  re-ranker penalizes near-duplicate embeddings, so the rephrase competes with the original
  and loses.

**What not to do**
- Don't repost your own post. It takes the 0.75 discount, deduplicates against the original,
  and can't reach anyone who doesn't already follow you.
- Don't blast the same text from multiple accounts. That is the pattern the spam-labeling
  rules exist to catch, and a high-recall spam label removes out-of-network reach while
  leaving follower reach intact — so it's invisible from the inside.
- Don't use link shorteners or redirect chains. URL resolution chains are explicitly
  inspected by the labeling rules.

## Diagnosing a post that flopped

Work through these in order before rewriting anything:

1. **Was it an original post?** A reply or repost takes the 0.75 discount and is dropped
   entirely for anyone who doesn't follow the author.
2. **Was it inside 48 hours of relevance?** Nothing older survives the age filter, so
   late-breaking commentary on a two-day-old topic has no distribution path.
3. **Is the subject semantically clear?** Out-of-network retrieval is embedding- and
   cluster-based. A post that could be about anything has no neighborhood to be retrieved
   into.
4. **Was it the second, third, or fourth post that day?** 0.625, 0.438, 0.344.
5. **Was it buried in a thread?** Only the top-scoring post per conversation appears in any
   given feed.
6. **Do followers see it normally while strangers don't?** That's the signature of a
   recommendation-only drop rule — spam at high recall, do-not-amplify, malicious URL,
   abusive-user labels. Check `x.com/i/under_the_hood` for the account's labels. This is a
   labeling problem, not a content problem, and posting more won't fix it.
7. **Only now**: was the post actually worth forwarding to one specific person? If not, the
   ceiling was low regardless of mechanics.

Some variance is designed in: `InventoryHoldoutFilter` drops a configured percentage of
posts deterministically per post and viewer. Not every underperforming post has a cause you
can find.
