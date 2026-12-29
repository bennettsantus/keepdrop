---
name: reel-loop
description: Plan, build, score and fix short videos for Instagram Reels, TikTok and YouTube Shorts, using a test loop built for small accounts. Use when the user wants a reel idea, a hook, a script, a posting plan or a simple reel made from code, wants a talking video cut down, shares numbers from a post, asks why a video flopped, asks which of two versions won, or wants to know what to post next.
---

# Reel Loop

Small accounts can't copy a viral page and can't trust one good day. This skill runs a loop instead: plan one test, post it, score it, then build the next post from the result.

## Which part to run

| The user wants | Run |
|---|---|
| A hook, script, idea or plan | Part 1 |
| To read numbers, or pick a winner | Part 2 |
| To know why a post flopped | Part 3 |
| To make the video | `references/build.md` |
| To cut a talking video | `references/build.md`, then `scripts/roughcut.py`. Show the list of cuts before making them |
| To get started from zero | The two week plan in `references/playbook.md` |

If the user has a test board, read it first. If not, copy `assets/test-board.md` and fill it in as you go. If the topic is health, money, legal or anything for kids, read `references/careful-topics.md` before writing.

## Part 1: Plan a post

1. **Name the viewer and their moment.** One sentence. "Someone who just got back to the gym after 3 weeks off" works. "Fitness people" doesn't.
2. **Start from a result.** Say which past post this one builds on, what is different, and what number would prove it wrong. No past posts? Say it's a first try.
3. **Write 3 hooks, each a different type.** See the hook types below. Run each through the opening check. Pick one and say why.
4. **Write the script.** Pick a shape from `references/playbook.md`. Put a picture next to every line. Get to the first real point by second 4. End on the payoff, not after it.
5. **Pick one ask.** Save, a simple question, send, or comment a word. One per post. If you promise something in a DM, it has to be real and someone has to send it.
6. **Name the one test.** Change one thing: the hook, the picture, the length, the ask or the time. Everything else stays the same as the post it's compared with.
7. **Show the user the full post before it goes anywhere.** The video plan, on-screen text, caption and time. Never post or schedule without a clear yes.

### Hook types

| Type | Shape |
|---|---|
| Something happened to you | You stopped X. Here's what changed. |
| Two things that don't match | You came back to the gym. Your bench didn't. |
| Wrong belief | The scale can't tell fat from muscle. |
| Twist | He blamed X. It was Y. |
| Choice | A or B? You have 5 seconds. |
| Open question | I asked 20 people one thing. Only 2 got it right. |

There are 12 to fill in, in `references/playbook.md`.

Rules for hooks:

- Keep it to about 9 words. Read it aloud, it should take about 3 seconds.
- Name a moment the person is in, not a topic.
- The video has to answer the hook. A hook that never pays off costs trust and watch time.
- Any number must be real. If the user can't source it, cut it.
- Take the structure of a hook you admire, never its words.
- Compare a new hook with every past post that opened the same way, not only the best one.

### Opening check

Write down what is on screen at 0, 0.5, 1.5 and 3 seconds. Then check:

1. The first frame is already moving. No black, empty or still frame.
2. The first frame shows something this viewer knows at a glance. A small brand's logo doesn't count.
3. The main thing fills at least 40% of the frame.
4. Something big happens before second 3. A number races, something falls, breaks or appears.
5. The hook text is big, high contrast and easy to read on a phone.
6. If there's a voice, the first word comes within half a second and isn't filler.
7. It makes sense with the sound off.
8. It's about the viewer, not the account or the product.

If a point fails, fix it or say why this post skips it. Don't tick a box that isn't true.

### Pictures and captions

- One picture that keeps changing often beats a new scene on every line. Zoom in or change one thing before cutting away.
- Show a few words at a time, not a lone word, unless the word is the whole point.
- Keep text out of the top 11%, the bottom 23% and the right 12% of a vertical video. The app's buttons and caption sit there.
- The first caption line repeats the hook with the words people would search for.

## Part 2: Score a post

Read `references/scoring.md`. It has the cutoffs, how to read a retention curve, and how many views a test needs.

For a batch, save the numbers as a CSV and run:

```bash
python3 scripts/score.py posts.csv
```

Then report in this order:

1. What the last posts taught us, in one or two sentences.
2. One line per part: hook, video, ask. Each marked keep, change or drop, with its number.
3. Test results: win, tie, or too few views to tell.
4. The next post, built from that.

Update the test board. Move winners to "Build on these" and losers to "Stop doing". If a test went wrong because of how it was run, write down what happened, why it's a problem and what changes next time.

## Part 3: Find out why it flopped

1. Check the views first. Under 50, there is nothing to read yet. Say so.
2. Look at the frames at 0, 0.5, 1, 2 and 3 seconds. If 0.5 and 3 look the same, start there.
3. Use the numbers to pick the part that failed. High skip means the opening. Low skip with short watch time means the middle. Good watch time with no saves or comments means the ask.
4. Give one change, the one that matters most, and write it out in full.

If the user can't share frames or numbers, ask for the one that would settle it.

## Rules that don't bend

- Never call a winner the views can't support. "Too few views to tell" is a real answer.
- Never invent a stat, a result, a review or a customer.
- Never promise a post will go viral.
- Judge a post by its job. One made for saves can lose on views and still win.
- Say when two things changed at once, because then the test can't tell you which one did it.

## Output for a plan

```
VIEWER AND MOMENT:
BUILDS ON:            past post and its number
TEST:                 the one change, what it's compared with, what would prove it wrong
HOOKS:                3, with the pick and the reason
OPENING:              0s / 0.5s / 1.5s / 3s
CHECK:                points passed, and any skipped with the reason
SCRIPT:               line -> picture
ASK:
CAPTION:
```
