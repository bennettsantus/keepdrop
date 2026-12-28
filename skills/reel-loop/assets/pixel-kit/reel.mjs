// Builds a 7 second vertical reel from code. Silent, 1080 by 1920, and it loops.
//
//   node reel.mjs reel.mp4
//   node reel.mjs --opening opening.png     the 4 frames to check before you render
//
// Needs Node 18 or newer and ffmpeg. To make your own, copy this file, swap in a new
// scene and change LINES.
import { Canvas, INK, save } from './pixel.mjs';
import { scene } from './muscle.mjs';

const W = 135, H = 240, SCALE = 8, FPS = 30, SECONDS = 7;

// When each line shows, in seconds. The app covers the top 11 percent, the bottom 23 percent
// and the right 12 percent, so the text sits high and a little left of center.
const LINES = [
  { from: 0.3, to: 0.9, text: ['YOU', 'STOPPED'], color: INK.white },
  { from: 0.9, to: 2.4, text: ['YOU', 'STOPPED', 'LIFTING'], color: INK.white },
  { from: 2.4, to: 4.0, text: ['10 WEEKS', 'LATER'], note: 'SIZE EXAGGERATED', color: INK.gold },
  { from: 4.0, to: 6.8, text: ['THEN YOU', 'CAME BACK'], color: INK.green },
];

function frame(sec) {
  const c = new Canvas(W, H), draw = scene((.05 + sec / SECONDS * .95) % 1);
  c.paint(0, 0, W, H, (x, y) => draw(x - W / 2, y - 148));
  const line = LINES.find(l => sec >= l.from && sec < l.to);
  if (line) {
    line.text.forEach((s, i) => c.center(s, 64, 28 + i * 17, line.color, { k: 2, shadow: INK.dark }));
    if (line.note) c.center(line.note, 64, 66, INK.dim, { shadow: INK.dark });
  }
  return c;
}

const args = process.argv.slice(2);
if (args[0] === '--opening' && args[1]) {
  const sheet = new Canvas(W * 4 + 15, H);
  [0, .5, 1.5, 3].forEach((sec, i) => { const f = frame(sec); sheet.paint(i * (W + 5), 0, W, H, (x, y) => [...f.d.subarray((y * W + x) * 3, (y * W + x) * 3 + 3)]); });
  await save(args[1], [sheet], { scale: 3 });
} else if (args[0]?.endsWith('.mp4')) {
  await save(args[0], Array.from({ length: FPS * SECONDS }, (_, i) => frame(i / FPS)), { fps: FPS, scale: SCALE });
} else {
  console.error('Usage: node reel.mjs reel.mp4, or node reel.mjs --opening opening.png');
  process.exit(2);
}
console.log(`Saved ${args.at(-1)}`);
