# Ideas we collected, and how to test them

Creators share a lot of advice, usually with numbers we can't check. This page turns each piece into something you can test. Nothing here is a rule until our own posts agree.

Like and comment counts are what we saw on December 28, 2026.

| Where it came from | What they say | What we know | What we did | What to record |
|---|---|---|---|---|
| [claude-virality-skill](https://github.com/Ootto-AI/claude-virality-skill) by Ootto | Something big should happen before second 3 | Fits our best reel, not proven | Built the [opening check](../skills/reel-loop/SKILL.md#opening-check) | `big_change_by_3s` |
| [Editing talking videos with Claude](https://www.instagram.com/reel/DegOQG6Tydw/) by aidendjohnston | Film one messy take and let Claude cut it | Our cutter works on made-up clips, not tried on a real take | Built [`roughcut.py`](../skills/reel-loop/scripts/roughcut.py) | `look` |
| [Trial reels](https://www.instagram.com/p/DhFfS0OkpKN/) by ashharrisprod | Copies with only a new hook get blocked | His numbers are his own. Instagram does say trial reels can get less reach when you've shared the same content before | Stopped [testing twins](../skills/reel-loop/references/scoring.md#held-back-is-not-the-same-as-lost) | `new_footage` |
| [10 repos list](https://www.instagram.com/reel/DgbGANVBN5A/) by raycfu | One desk shot with a list on top | 5,513 likes, 6,159 comments. He asks for a comment, so many are just the word | Added the list shape to the [playbook](../skills/reel-loop/references/playbook.md#4-write-the-script) | `look`, `ask` |
| [3 sound tools](https://www.instagram.com/reel/DfzwscexBOa/) by jaytonburnett | Sounds should land on the exact frame | No numbers given | Built [`addsounds.py`](../skills/reel-loop/scripts/addsounds.py) | `sound` |
| [Editing styles repo](https://www.instagram.com/reel/DhRqnZ4Nyap/) by brodyautomates | A free pack can copy big channels' styles | The previews look good | Added [borrowing a look](../skills/reel-loop/references/build.md#borrowing-a-look) | `look` |
| [Telling a story](https://www.instagram.com/reel/DgYgDxbx_Ez/) by it.iss.joao | Don't name the topic first. Open on the odd part and hold back the reason | He shows about 5 million followers across 3 accounts, and he sells coaching. Fits our best hook type | Added [hold back the reason](../skills/reel-loop/references/playbook.md#hold-back-the-reason) | `reason_held_back` |

## Before you train a model on this

Start with a table. A model comes later, and maybe never.

1. **Write down every post the same way.** Copy [`posts-template.csv`](../skills/reel-loop/assets/posts-template.csv). One row per post per platform. The scoring script reads the same file.
2. **Fill in the choices before you post.** Hook type, look, length and the rest. If you fill them in after you see the views, you'll remember winners differently.
3. **Always read the numbers at the same age.** 48 hours is ours. A 10 day old post and a 2 day old post don't compare.
4. **Keep platforms apart.** Our best Instagram video got 32 views on YouTube.
5. **Compare middles by type first.** With under 100 posts, that tells you most of what a model would.
6. **Give a model a dumb rival.** Guess the middle skip rate for every new post. If the model can't beat that on posts it hasn't seen, it hasn't learned anything.
7. **Test it on the newest posts,** not a random mix. You want to know if it can call the next post.
8. **Use few inputs.** A common rule of thumb is at least 10 posts for each one. With 60 posts, that's about 6.
9. **Predict skip rate before views.** One lucky push can multiply views. Skip rate jumps around less.
10. **Keep trying new things.** If you only post what already won, the data can't show you anything new.

`goal_count` is the number that matters from your [business profile](../skills/reel-loop/assets/business-profile.md). Keep private numbers out of a public repo.
