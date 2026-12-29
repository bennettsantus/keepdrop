# Build the video

Four ways to make one. Pick by what the idea needs, not by what looks newest.

| Way | Good for | Watch out for |
|---|---|---|
| Phone footage | A person doing one small action | Shaky setup, a slow start |
| Screen recording | Showing a product do one thing | Tiny text. Zoom in |
| Made with code | Explaining something you can't film | Takes a few rounds to look good |
| AI video | A shot you can't get any other way | Odd hands and movement. Use the platform's AI label |

## The order that saves time

1. **Get the script approved first.** Fixing words is free.
2. **Make the four opening frames,** at 0, 0.5, 1.5 and 3 seconds. Run the opening check on them.
3. **Fix the opening until it passes.** Don't build the rest yet.
4. **Build the whole video.** Vertical, 1080 by 1920, 30 frames a second.
5. **Look at one frame per second** from start to end. Check for overlapping text, broken movement and anything unreadable at phone size.
6. **Watch it once on mute** and once with sound.
7. **Show the user** the finished video before it goes anywhere.

## Making it with code

`assets/pixel-kit` is a small starter that needs Node and ffmpeg, and nothing else.

```bash
cd assets/pixel-kit
node reel.mjs --opening opening.png   # the 4 frames to check
node reel.mjs reel.mp4                # the full 7 second reel, silent
```

| File | What it does |
|---|---|
| `pixel.mjs` | Draws pixels and text, and saves GIF, PNG or MP4 |
| `muscle.mjs` | A sample scene: muscle fibers shrinking and growing back |
| `reel.mjs` | Puts a scene and timed text into a vertical reel |

To make a new one, write a scene file that returns a color for every x and y at time t, then copy `reel.mjs` and change the scene and the lines.

What makes these look good:

- Use few colors, and one light direction for everything.
- Keep small movement going all the time, like a pulse, so no frame is still.
- Let one thing change a lot. That change is the story.
- Make the last frame flow into the first, so it loops.
- If sizes or speeds are exaggerated, say so on screen.

## Borrowing a look

A free style pack can save you the build. [explainer-video](https://github.com/doorlessai/explainer-video) has more than 130 looks made in code, MIT licensed, and says each one can go vertical. We've read its code and watched its previews, but we haven't run it.

Before you use any pack:

- **Borrow the light, the pace and the layout.** Leave a known channel's characters, logo and exact look alone. People should be able to tell it's you.
- **Check the voice.** Free voices often come from edge-tts, which runs on Microsoft Edge's read aloud service. We found nothing public from Microsoft that clearly allows it in videos for a business. Use your own voice, or one whose license covers it.
- **Judge the moving previews, not the covers.** Cover art can be made separately from the video.
- **Check every label in a science scene.** A clean 3D model can still be wrong.
- **Test it like anything else.** Post 3 in the new look against 3 in your usual one.

## Cutting a talking video

Film one take and leave the mistakes in. If you mess up a line, pause and say it again.

1. **Get the time of every word.** [WhisperX](https://github.com/m-bain/whisperX) does this for free: `whisperx take.mp4 --output_format json`
2. **Look at the plan.** This changes nothing. It lists every cut and why.
3. **Make the cut,** with captions if you want them.

```bash
python3 scripts/roughcut.py take.mp4 take.json
python3 scripts/roughcut.py take.mp4 take.json cut.mp4 --captions
```

It takes out long pauses, words like um and uh, and lines you said twice. When a line repeats, it keeps the later take. It can't tell which one sounded better, so read the list first. If you repeat a line on purpose, add `--keep-repeats`.

It also saves the new word times, so other tools can line up pictures with what you're saying.

After the cut:

- Add a picture each time you name something. Show the thing for as long as you talk about it.
- Change something about every 3 seconds: a picture, a small zoom or a hard cut.
- Captions work at 3 words or fewer, and leave just before the next one.
- Watch it once with sound. Cuts that look fine on paper can clip a breath.

These steps came from [a reel by aidendjohnston](https://www.instagram.com/reel/DegOQG6Tydw/) about editing with Claude Code. The script is our own.

## Sound

- A voice should start within half a second.
- Put sounds on the changes, not under everything.
- Keep music well below the voice.
- Only use sounds and music you have the rights to. Songs from games, shows and films usually aren't free to use.

Four steps:

1. **List the moments.** Watch it on mute. Write down the time of each cut, tap, card or number that lands. Most short videos need 4 to 8 sounds.
2. **Get the sounds.** Search [Openverse](https://openverse.org) for sound effects and filter for CC0, which needs no credit. Or make them with [earshot](https://github.com/Leonxlnx/earshot), a free tool that builds sounds in code. We haven't tested earshot ourselves, so read its page before you install it.
3. **Put them on the video.** Make a list and run the script. It checks the licenses you wrote down, places each sound and saves the credits you owe.

```text
time,file,volume,license,credit
0.0,sounds/whoosh.wav,-8,cc0,
2.4,sounds/pop.wav,-12,cc-by,"Pop by Sam, freesound.org/..., CC BY 4.0"
```

```bash
python3 scripts/addsounds.py cues.csv
python3 scripts/addsounds.py cues.csv video.mp4 out.mp4
```

4. **Listen on a phone.** If you notice a sound more than the thing it goes with, turn it down 6 dB or take it out. Claude can place a sound but can't hear if it feels right.

The idea of splitting it into timing, finding and checking came from [a reel by jaytonburnett](https://www.instagram.com/reel/DfzwscexBOa/). The script is our own.
