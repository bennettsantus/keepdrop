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

## Sound

- A voice should start within half a second.
- Put sounds on the changes, not under everything.
- Keep music well below the voice.
- Only use sounds and music you have the rights to.
