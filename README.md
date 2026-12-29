<div align="center">

# KeepDrop

**Keep what works. Drop the rest. Know what to post next.**

A free Claude skill for any small account: a personal brand, a service, a product or an app. It helps you make the video, run a fair test and build the next one from the result.

[![License: MIT](https://img.shields.io/badge/license-MIT-7fe8a4?style=flat-square)](LICENSE)
[![Agent skill](https://img.shields.io/badge/agent%20skill-SKILL.md-ffe08f?style=flat-square)](skills/keepdrop/SKILL.md)
[![Reels, TikTok, Shorts](https://img.shields.io/badge/made%20for-Reels%20%C2%B7%20TikTok%20%C2%B7%20Shorts-ff7a70?style=flat-square)](#the-strategy)

<img src="docs/img/hero.gif" width="720" alt="Two phones show reels on one topic with different openings. Phone A opens on a still card that says 5 lifting tips. Phone B opens on muscle fibers shrinking over 10 weeks off. At 23 views, A looks better. At 200 views, B wins with a 34 percent skip rate against 46 percent.">

<sub>At 23 views, the worse opening looks better. KeepDrop waits until the numbers can back it up.</sub>

[Start](#start-in-one-minute) · [Strategy](#the-strategy) · [Two week plan](#your-first-two-weeks) · [Our tests](#what-our-tests-showed) · [Learning log](docs/learning-log.md)

</div>

## Start in one minute

```bash
npx skills add bennettsantus/keepdrop
```

Then ask Claude:

> Plan a reel for my bakery about why sourdough goes flat.

You get 3 hooks, the first 3 seconds frame by frame, a script with a picture for every line, a caption, and one clear test. [See a full example](examples/plan.md).

<details>
<summary><b>Other ways to install</b></summary>

<br>

**Claude Code plugin**

```text
/plugin marketplace add bennettsantus/keepdrop
/plugin install keepdrop@keepdrop
```

**Claude app**

Download this repo, zip the `skills/keepdrop` folder, and upload it as a skill. Anthropic keeps the current steps here: [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

**By hand**

```bash
git clone https://github.com/bennettsantus/keepdrop
mkdir -p ~/.claude/skills
cp -r keepdrop/skills/keepdrop ~/.claude/skills/
```

</details>

## What it does

| Part | What you get |
|---|---|
| **Build** | Hooks, scripts, tools that [cut a talking video](skills/keepdrop/references/build.md#cutting-a-talking-video) and [add sound effects](skills/keepdrop/references/build.md#sound), and a kit that [makes a reel from code](#5-build-the-opening-first) |
| **Test** | One clear change per post, scored after 48 hours |
| **Learn** | A [memory](#a-memory-that-stays-small) for each business, and a [log of what we got wrong](docs/learning-log.md) |

## A memory that stays small

More posts shouldn't mean more to read. KeepDrop saves each post as one row, and Claude reads a brief of 3,000 characters at most: the goal, the rules, what works, what doesn't and what's due.

> Run my weekly content session for the bakery.

- **It won't skip steps.** A session can't finish with an unscored post or a missing lesson, unless you give a reason.
- **It reuses winners.** Half of the new posts have to copy one, with one change.
- **It stays focused.** 3 open tests and 10 rules at most. A new rule replaces the old one.
- **It adapts.** Everyone starts with the same hooks and cutoffs. After 12 scored posts on a platform, the cutoffs come from your own numbers.
- **It's private.** Everything stays in `~/.keepdrop` on your computer.

The model behind it is small on purpose. It pulls hook types with few posts toward your average, so one lucky post doesn't win. `check` tells you if it beats a simple median yet.

## Use it for any business

Each business gets its own [profile](skills/keepdrop/assets/business-profile.md): who buys, the moment they start looking, the proof you can show, what you can't say, and the one number that matters. The loop stays the same and the profile does the rest.

> Set up a profile for my window cleaning business, then plan my first week.

It also helps you pick [where to put your effort](skills/keepdrop/references/distribution.md): short video, search, communities, email, partners, outreach or ads.

Run more than one? Each keeps its own memory, so results never get mixed.

## Why a loop

Most reel advice comes from pages with millions of views. On a small account, one lucky day can look like a formula. So don't copy a formula. Run a loop:

**Plan** one test → **post** it → **score** it after 48 hours → **keep or drop** it → build the next post from the result.

## The strategy

### 1. Pick one person and one moment

"Fitness people" is a topic. "Someone who just got back to the gym after 3 weeks off" is a moment. People stop for moments.

### 2. Write 3 hooks, each a different type

| Type | Example |
|---|---|
| Something happened to you | You stopped lifting. Here's what changed. |
| Two things that don't match | You came back to the gym. Your bench didn't. |
| Wrong belief | The scale can't tell fat from muscle. |
| Twist | He blamed the flour. It was the fridge. |

Keep it to about 9 words, and make sure the video answers it. The playbook has [12 to fill in](skills/keepdrop/references/playbook.md#2-write-the-hook).

### 3. Win the first 3 seconds

<img src="docs/img/first-3-seconds.png" width="720" alt="Four frames of one opening. At 0 seconds the picture is already moving. At half a second the first words appear. At one and a half seconds something changes. At 3 seconds the viewer wants the rest.">

Look at your frames at 0, 0.5, 1.5 and 3 seconds. If the first and last look the same, fix that before anything else. In our own reels, the opening was the biggest problem.

### 4. Keep one picture changing

Our best reel stays on one picture and changes it, instead of cutting to a new scene on every line. Get to the first real point by second 4. End on the payoff, not after it.

### 5. Build the opening first

Make the four opening frames before the rest of the video, and fix them until they pass. It's the cheapest place to find out an idea doesn't work.

You can film it, record your screen, use AI video, or draw it with code. The skill comes with a small pixel kit that made the pictures on this page. It needs Node and ffmpeg.

```bash
cd skills/keepdrop/assets/pixel-kit
node reel.mjs --opening opening.png   # the 4 frames to check
node reel.mjs reel.mp4                # a 7 second vertical reel, silent
```

Talking to camera? Film one messy take. This cuts the pauses, the ums and the lines you said twice, and adds captions:

```bash
python3 skills/keepdrop/scripts/roughcut.py take.mp4 words.json cut.mp4 --captions
```

The [build guide](skills/keepdrop/references/build.md) covers how to get `words.json`, all four ways to make a video, and how to draw your own scene.

### 6. Make one ask that fits the job

| Job of the post | Ask | Judge it by |
|---|---|---|
| Reach new people | Send it, or follow for part 2 | Skip rate, sends, follows |
| Build trust | Save it, or answer a question | Percent watched, saves, real comments |
| Get action | One next step, like commenting a word | Replies, clicks, signups |

### 7. Change one thing at a time

The hook type, the look, the length, the ask or the time. Write down what you're comparing it with before you post. If two things change at once, you won't know which one did it.

Use new footage for each version. Instagram says a trial reel may get less reach if it looks like something you've already shared, and [a held back copy looks like a losing test](skills/keepdrop/references/scoring.md#held-back-is-not-the-same-as-lost).

### 8. Score it after 48 hours

**The opening.** Skip rate is the share of viewers who leave in the first few seconds. Lower is better.

| Skip rate | What to do |
|---|---|
| Under 40% | Use this opening's shape on your next 3 posts |
| 40 to 59% | Keep the topic, sharpen the hook |
| 60% or more | Change the first frame and first line |

**The rest of the video.** Read the retention curve from left to right and fix only the first big drop.

<img src="docs/img/retention-curve.png" width="720" alt="An example retention curve over 30 seconds with five numbered points: a cliff at 3 seconds, a slide until 10 seconds, a sudden step down at 15 seconds, a bump up at 20 seconds and a drop near the end.">

| Spot | What it means | Fix |
|---|---|---|
| 1 | A cliff in the first 3 seconds | The hook or first frame |
| 2 | A steep slide after it | Cut the slow setup |
| 3 | A sudden step down | One bad moment. Open the video at that second |
| 4 | A bump up | People replayed it. Put that part earlier next time |
| 5 | A drop near the end | It already felt over. End sooner |

**The winner.** Don't call one until both versions have enough views. At 50 views each, two equal videos still look 10 or more points apart [about 37% of the time](docs/learning-log.md#our-bar-for-a-winner-was-too-low).

| Gap in skip rate | Views needed on each |
|---|---|
| 10 points | About 200 |
| 15 points | About 90 |
| 20 points | About 50 |

That compares two posts. To learn if a type of hook works for you, post 3 or 4 of each type and [compare the groups](skills/keepdrop/references/scoring.md#testing-a-type-not-a-pair).

These cutoffs come from one small account. Treat them as a starting point and move them as your numbers improve.

## Your first two weeks

| When | Do |
|---|---|
| Day 1 | Fill in a [profile](skills/keepdrop/assets/business-profile.md). Write 5 moments and 10 hooks. Copy the [test board](skills/keepdrop/assets/test-board.md) |
| Week 1 | Post 4 videos with 4 hook types. Keep the length and look the same |
| Day 8 | Score them. Find the opening with the lowest skip rate |
| Week 2 | Use that opening's shape on 3 new topics. Then remake your best idea with new footage and a different kind of opening |
| Day 15 | Score again. Pick one thing to keep and one to stop |

Two weeks won't prove much on a small account. It gives you a baseline to beat.

## What to ask it

| Say this | You get |
|---|---|
| "Write 3 hooks for a video about ____" | 3 types, each checked against the first 3 seconds |
| "Here are my last 10 posts" and the numbers | What to build on, what to stop, and the next post |
| "This got a 78% skip rate. Why?" | The one change that matters most, written out |
| "Did version B win?" | Win, tie, or too few views to tell |
| "Set up my first two weeks" | A plan and a test board |
| "Where should I focus to get customers?" | One main channel, one support, and a small test for each |
| "Set up a profile for my new business" | A few questions, then a profile you can reuse |

You can also score a spreadsheet yourself. It needs Python 3 and nothing else.

```bash
python3 skills/keepdrop/scripts/score.py examples/posts.csv
```

```text
Hook test: You killed your starter wins: 24 points lower skip than 3 sourdough tips
Opening test: No winner yet. Starts on the cut against Starts on the title: too early,
12 points apart but needs about 137 views on each
```

The numbers in `examples` are made up to show the format.

## What our tests showed

From one small account for a peptide and GLP-1 tracking app. Last updated December 28, 2026.

| What we tried | Result | What we did |
|---|---|---|
| Same hook, but a phone covers the person's face | Skip rate got worse twice: 49% to 71%, and 56% to 74% | Dropped it |
| One picture that keeps changing, opening on "You stopped lifting" | 31% skip, about 41% of the video watched. Our best so far | Reusing that opening |
| A direct ask for the app against a soft one | 346 views against 472, almost no saves or sends on either | Called it a tie |
| "Send this to a friend" on most posts | About 3 sends in total | One ask per post, and we rotate it |

**Hooks by type.** The middle skip rate for every reel with 50 or more Instagram views, through December 27.

| Hook type | Posts | Middle skip rate |
|---|---|---|
| "You" plus something that happened | 3 | 38% |
| A running list, like "things only lifters do" | 5 | 44% |
| Something a person would say, in quotation marks | 24 | 67% |
| "If you..." or naming the group | 3 | 76% |

Only the quote hooks have enough posts to say much, and we stopped using them. The rest are leads.

One account and small numbers. Use them as examples of how to read a test, not as rules for your niche.

## What's in here

| Path | What it is |
|---|---|
| [`skills/keepdrop/SKILL.md`](skills/keepdrop/SKILL.md) | What Claude follows |
| [`references/playbook.md`](skills/keepdrop/references/playbook.md) | The full strategy, hooks to fill in and 4 script shapes |
| [`references/any-business.md`](skills/keepdrop/references/any-business.md) | What changes for a service, a product, an app or a person |
| [`references/distribution.md`](skills/keepdrop/references/distribution.md) | Picking channels, finding the leak and a weekly review |
| [`references/build.md`](skills/keepdrop/references/build.md) | Four ways to make the video, and the order that saves time |
| [`references/scoring.md`](skills/keepdrop/references/scoring.md) | Cutoffs and how to read a curve |
| [`references/careful-topics.md`](skills/keepdrop/references/careful-topics.md) | Rules for health, money and legal topics |
| [`assets/business-profile.md`](skills/keepdrop/assets/business-profile.md) | One page about the business, to copy |
| [`assets/posts-template.csv`](skills/keepdrop/assets/posts-template.csv) | One row per post, ready for the scoring script |
| [`assets/test-board.md`](skills/keepdrop/assets/test-board.md) | A one page board to copy |
| [`scripts/keepdrop.py`](skills/keepdrop/scripts/keepdrop.py) | The memory. Run it with `-h` to see every command |
| [`scripts/score.py`](skills/keepdrop/scripts/score.py) | Scores a CSV and calls the tests |
| [`scripts/addsounds.py`](skills/keepdrop/scripts/addsounds.py) | Puts sound effects on a video at exact times and saves the credits you owe |
| [`scripts/roughcut.py`](skills/keepdrop/scripts/roughcut.py) | Cuts pauses, filler words and repeated lines, and makes captions |
| [`assets/pixel-kit`](skills/keepdrop/assets/pixel-kit) | Makes a vertical reel from code |
| [`docs/ideas.md`](docs/ideas.md) | Advice we collected, what we know about it and how to test it |
| [`docs/learning-log.md`](docs/learning-log.md) | What went wrong, why, and what we changed |

## Help make it better

This is a working project, not a finished one. We use it on our own posts and update it when a test changes our mind.

Ran a test? [Share the result](https://github.com/bennettsantus/keepdrop/issues/new?template=share-a-result.md), even if it lost. Results that disagree with ours are the most useful.

## Credits

The opening check started from [claude-virality-skill](https://github.com/Ootto-AI/claude-virality-skill) by Ootto, MIT licensed. We rewrote it and changed the parts our own tests disagreed with. Their license is in [NOTICE](NOTICE).

Made by Ben Santus while building [Peptide AI](https://peptideai.co). MIT licensed.
