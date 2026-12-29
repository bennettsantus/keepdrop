# Learning log

How we're building the loop, and what broke along the way. Newest lessons go at the top of the list.

This is a small, manual version of what a recommendation system does: try something, measure it, change the next try. No model is being trained. It's a person and Claude running a feedback loop by hand, with very little data. That's what makes it interesting, because most of the hard parts show up right away.

## The loop, in machine learning terms

| What we do | The idea behind it |
|---|---|
| Try new hook types | Explore |
| Reuse a winning opening on 3 more posts | Exploit |
| Change one thing per test | A controlled experiment |
| Score at 48 hours | Delayed feedback |
| Read skip rate before anything else | A fast signal that stands in for the slow goal |
| Wait for about 200 views | Telling signal from noise |
| Keep a one page test board | Memory between runs |
| Compare with every similar post, not the best one | Avoiding cherry-picked data |
| Treat a result from one business as a lead in the next | Not assuming a model works on new data |

Want to try a real model? Read [what to do first](ideas.md#before-you-train-a-model-on-this).

## What went wrong so far

### Our cleanest test might get blocked

**What happened.** We planned to post the same video twice with two different openings, so only the opening changed. Then we read that Instagram may limit a trial reel if it detects you've shared the same content before. It doesn't say if that covers normal reels, or how close is too close.

**Why it's a problem.** If the second copy gets held back, it looks like it lost. The platform changed the result, not the opening.

**What changed.** We compare types instead of twins: 3 or 4 posts of each kind, with new topics and new footage. It's slower and messier, but it answers a better question. A twin test tells you which of two posts did better. A group test tells you what to do next time.

### Our bar for a winner was too low

**What happened.** We planned to trust a 10 point gap in skip rate once each version had 50 views.

**Why it's wrong.** Take two versions that are truly equal and give each one 50 views. One of them still looks at least 10 points better 37% of the time. That's luck, not a result.

| Views on each | Fake winners |
|---|---|
| 25 | 48% |
| 50 | 37% |
| 100 | 18% |
| 200 | 5% |
| 400 | Under 1% |

**What changed.** A 10 point gap now needs about 200 views on each version. Run [`luck.py`](luck.py) to see it yourself.

### We changed two things at once

**What happened.** Two videos tried a new kind of hook and a new visual style on the same day. Both did badly, at 77% and 98% skip.

**Why it's a problem.** We can't say which change did it.

**What changed.** One change per test. If two things have to change, we call it a first look and don't draw a conclusion.

### We copied one good post

**What happened.** One opening got a 40% skip rate, so we picked it to use again. Two other posts with the same opening had got 63% and 69%.

**Why it's a problem.** The best post in a small pile is often the luckiest one.

**What changed.** A new idea gets compared with every past post like it.

### We planned tests and never finished them

**What happened.** One test for the ending ask was never run. Another was posted and never scored.

**Why it's a problem.** An unscored test costs the same work and teaches nothing.

**What changed.** A one page test board opens every session. If a test sits for 3 days, we run it or delete it.

### We only scored the hooks

**What happened.** Captions and ending asks had writing rules, but nobody checked if they worked. "Send this to a friend" stayed on most posts and got about 3 sends in total.

**What changed.** Every part has its own number now: skip rate for the opening, percent watched for the video, saves, sends and comments for the ask.

### We judged a video on one platform

**What happened.** Our best video got about 1,800 views on Instagram and 32 on YouTube.

**What changed.** Each platform is scored on its own.

## Open questions

- With so few views, should we test big differences only, and stop testing small ones?
- How long does a winning opening last before people get tired of it?
- Could a simple bandit pick the next post better than we do? A bandit is a method that shifts more tries toward what's working while still testing other options.
- How well does skip rate predict the things we care about, like people coming back?

## Add an entry

Use the same three lines: what happened, why it's a problem, what changed. Losing tests count. If a rule changes because of it, update the [playbook](../skills/reel-loop/references/playbook.md) in the same commit.
