# Changelog

## 3.0.0, December 29, 2026

- Reel Loop is now KeepDrop, and the skill lives in `skills/keepdrop`.
- New, shorter README. Our test results moved to the learning log.
- Added `keepdrop.py`, a memory for each business. Claude reads one short brief, not the whole history.
- A run can't finish while a post is unscored, a lesson is missing or a winner isn't being reused.
- At most 3 open tests and 10 current rules. A new rule replaces the old one.
- Added the main goal, checked once a week.
- Good and bad skip rates move to the account's own numbers after 12 scored posts.

## 2.2.0, December 28, 2026

- Added a page of [ideas we collected](docs/ideas.md), what we know about each and how to test it.
- Added `posts-template.csv`, one row per post, for the scoring script or your own model.
- Added what to do before training a model on a small account's posts.
- Added hold back the reason, a way to rewrite the first line of a story.

## 2.1.0, December 28, 2026

- Added how to borrow a look from a free style pack, with checks for voices, labels and copying a channel too closely.
- Added how to get creators to show what you made.

## 2.0.0, December 28, 2026

- Works for any business. Each one gets its own profile and test board.
- Added a distribution guide: picking channels, finding the leak and a weekly review.
- New way to test: compare types over several posts, with new footage. `score.py` now handles groups.
- Added `addsounds.py`. It puts sound effects on a video at exact times and keeps track of licenses and credits.
- Dropped the advice to repost a video with a new opening, since copies can be held back.

## 1.2.0, December 28, 2026

- Added `roughcut.py`, which cuts pauses, filler words and repeated lines out of a talking video and makes captions.
- Added a guide to cutting a talking video.
- Added skip rates by hook type, and a hook record on the test board.

## 1.1.0, December 28, 2026

- New README with the full strategy, a two week starter plan and pictures drawn in code.
- Added the playbook, with 12 hooks to fill in, 4 script shapes and posting rules.
- Added a build guide and a pixel kit that makes a vertical reel from code.
- Added the learning log: what we got wrong, why, and what changed.
- Added a worked example plan.
- One line install, plus a Claude Code plugin.
- The skill now lives in `skills/reel-loop`.

## 1.0.0, December 28, 2026

- First version: plan, score and fix short videos, with a scoring script and a test board.
