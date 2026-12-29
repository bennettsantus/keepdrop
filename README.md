<div align="center">

# KeepDrop

**Keep what works. Drop the rest. Know what to post next.**

A free Claude skill that plans, tests and improves content for any business, and remembers what it learns.

[![License: MIT](https://img.shields.io/badge/license-MIT-7fe8a4?style=flat-square)](LICENSE)
[![Agent skill](https://img.shields.io/badge/agent%20skill-SKILL.md-ffe08f?style=flat-square)](skills/keepdrop/SKILL.md)

<img src="docs/img/hero.gif" width="720" alt="Two phones show reels on one topic with different openings. Phone A opens on a still card that says 5 lifting tips. Phone B opens on muscle fibers shrinking over 10 weeks off. At 23 views, A looks better. At 200 views, B wins with a 34 percent skip rate against 46 percent.">

<sub>At 23 views, the worse opening looks better. KeepDrop waits until the numbers can back it up.</sub>

</div>

## Start

```bash
npx skills add bennettsantus/keepdrop
```

Then tell Claude:

> Set up KeepDrop for my bakery. The number I care about is orders.

> Run my content session for the bakery.

Only need one thing? Ask for 3 hooks, a script, or why a post flopped. [See a full plan](examples/plan.md).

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

## How it works

| Step | What happens |
|---|---|
| **1. Score** | Posts that are 48 hours old get their real numbers |
| **2. Learn** | Each one gets a short lesson: keep, change, drop or unclear |
| **3. Choose** | It suggests what to try next. Half of the new posts build on a winner |
| **4. Make** | You get 3 hooks, a script and one clear test, and you pick |
| **5. Post** | Nothing goes out until you say yes |

A session can't finish with a step missing, unless you give a reason.

## A memory that stays small

More posts shouldn't mean more to read. Each post is saved as one row, and Claude reads a brief of 3,000 characters at most: the goal, the rules, what works, what doesn't and what's due.

- **It stays focused.** 3 open tests and 10 rules at most. A new rule replaces the old one.
- **It adapts.** Every business starts with the same hooks and cutoffs. After 12 scored posts on a platform, the cutoffs come from its own numbers.
- **It doesn't mix businesses.** Each one has its own goal, rules, posts and lessons.
- **It's private.** Everything is saved in `~/.keepdrop` on your computer.

The model behind it is small on purpose. It pulls hook types with few posts toward your average, so one lucky post doesn't win. The `check` command tells you if it beats a simple median yet.

## What it can and can't do

| | |
|---|---|
| **Best at** | Short video: hooks, scripts, [building it](skills/keepdrop/references/build.md) and scoring skip rate |
| **Also does** | [Picking channels](skills/keepdrop/references/distribution.md) like search, email, communities and partners. It can save results for any kind of post, but its scoring is made for video |
| **Doesn't do** | Post for you, pull your numbers, or promise a viral video |

## The two checks that matter most

**Before you post, look at the first 3 seconds.** If the first and last frame look the same, fix that first.

<img src="docs/img/first-3-seconds.png" width="720" alt="Four frames of one opening. At 0 seconds the picture is already moving. At half a second the first words appear. At one and a half seconds something changes. At 3 seconds the viewer wants the rest.">

**After 48 hours, read the curve from left to right.** Fix only the first big drop. The [scoring guide](skills/keepdrop/references/scoring.md) explains each spot.

<img src="docs/img/retention-curve.png" width="720" alt="An example retention curve over 30 seconds with five numbered points: a cliff at 3 seconds, a slide until 10 seconds, a sudden step down at 15 seconds, a bump up at 20 seconds and a drop near the end.">

## What's in here

| Path | What it is |
|---|---|
| [`SKILL.md`](skills/keepdrop/SKILL.md) | What Claude follows |
| [`references`](skills/keepdrop/references) | Guides for hooks and scripts, building, scoring, channels, new businesses and careful topics |
| [`assets`](skills/keepdrop/assets) | Starter hooks, a business profile, a test board, a post template and a kit that draws reels from code |
| [`scripts`](skills/keepdrop/scripts) | The memory, a CSV scorer, a video cutter and a sound effects tool |
| [`docs`](docs) | [What went wrong and what our tests showed](docs/learning-log.md), and [ideas to test](docs/ideas.md) |
| [`tests`](tests) | Run them with `python3 -m unittest discover tests` |

## Help make it better

Ran a test? [Share the result](https://github.com/bennettsantus/keepdrop/issues/new?template=share-a-result.md), even if it lost.

## Credits

The opening check started from [claude-virality-skill](https://github.com/Ootto-AI/claude-virality-skill) by Ootto, MIT licensed. We rewrote it and changed the parts our own tests disagreed with. Their license is in [NOTICE](NOTICE).

Made by Ben Santus while building [Peptide AI](https://peptideai.co). MIT licensed.
