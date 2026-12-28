# Reel Loop

A Claude skill for small accounts that want to know why a short video worked.

Most reel advice comes from pages with millions of views. When your posts get a few hundred, one lucky day can look like a formula. Reel Loop plans one clear test per post, scores it after 48 hours, and only calls a winner when the numbers can back it up.

Works for Instagram Reels, TikTok and YouTube Shorts.

## What it does

- **Plans a post.** Three hooks, an 8 point check on the first 3 seconds, a script where every line has a picture, and one ask.
- **Scores a post.** Reads the hook, the video and the ending ask separately, so you know which part to change.
- **Calls tests honestly.** Win, tie, or too few views to tell.
- **Fixes a flop.** Finds the one change that matters most and rewrites it.
- **Keeps a test board.** One page with what to build on, what to stop, what's running and what's next.

## What our tests showed

These are from one small account for a peptide and GLP-1 tracking app, December 2026. Skip rate is the share of viewers who leave in the first few seconds, so lower is better.

| What we tried | Result | What we did |
|---|---|---|
| Same hook, but a phone covers the person's face | Skip rate got worse twice: 49% to 71%, and 56% to 74% | Dropped it |
| One picture that keeps changing, opening on "You stopped lifting" | 31% skip, about 41% of the video watched. Our best so far | Reusing that opening |
| A direct ask for the app against a soft one | 346 views against 472, almost no saves or sends on either | Called it a tie |
| "Send this to a friend" on most posts | About 3 sends in total | One ask per post, and we rotate it |

One account and small numbers. Use them as examples of how to read a test, not as rules for your niche.

## Install

**Claude Code**

```bash
git clone https://github.com/bennettsantus/reel-loop
mkdir -p ~/.claude/skills
cp -r reel-loop/reel-loop ~/.claude/skills/
```

**Claude app**

Download this repo, zip the inner `reel-loop` folder, and upload it as a skill. Anthropic keeps the current steps here: [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

## Try it

- "Plan a reel for my bakery about why sourdough goes flat."
- "Here are my last 10 posts. What should I build on and what should I stop?"
- "This reel got a 78% skip rate. What's wrong with the opening?"
- "I posted two hooks on the same video. Did one win?"

## Score a batch from the command line

Needs Python 3 and nothing else.

```bash
python3 reel-loop/scripts/score.py examples/posts.csv
```

The numbers in `examples/posts.csv` are made up to show the format.

## Credits

The opening check started from [claude-virality-skill](https://github.com/Ootto-AI/claude-virality-skill) by Ootto, MIT licensed. We rewrote it and changed the parts our own tests disagreed with. Their license is in [NOTICE](NOTICE).

Made by Ben Santus while building [Peptide AI](https://peptideai.co).

MIT licensed.
