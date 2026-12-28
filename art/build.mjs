// Draws every picture in the README. Run: node art/build.mjs
import { fileURLToPath } from 'node:url';
import { Canvas, INK, dither, hex, phone, save } from '../skills/reel-loop/assets/pixel-kit/pixel.mjs';
import { scene, size, weeks } from '../skills/reel-loop/assets/pixel-kit/muscle.mjs';
const out = n => fileURLToPath(new URL(`../docs/img/${n}`, import.meta.url));
const sh = { shadow: INK.dark };

// ---------- hero: two openings, 200 viewers each ----------
// The skips are a made-up example: 92 of 200 for A, 68 of 200 for B, in a random order.
// The verdict uses the same rule as skills/reel-loop/scripts/score.py.
function verdict(a, b, n) {
  if (n < 50) return 'few';
  const p = a / n, q = b / n, gap = Math.abs(p - q);
  if (gap < .10 || gap < 2 * Math.sqrt(p * (1 - p) / n + q * (1 - q) / n)) return 'early';
  return p > q ? 'B' : 'A';
}
function shuffled(ones, n, seed) {
  let s = seed; const r = () => (s = (s * 48271) % 2147483647) / 2147483647, a = Array.from({ length: n }, (_, i) => +(i < ones));
  for (let i = n - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  let t = 0; return [0, ...a.map(v => t += v)];
}
function pickRun() {
  for (let seed = 1; seed < 40000; seed++) {
    const A = shuffled(92, 200, seed), B = shuffled(68, 200, seed + 90001);
    let first = 0, ok = true;
    for (let n = 50; n <= 200; n++) { const v = verdict(A[n], B[n], n); if (v === 'A') ok = false; if (v === 'B' && !first) first = n; if (first && v !== 'B') ok = false; }
    // Early on, the worse opening looks better. That is the point of the picture.
    if (ok && first > 115 && first < 160 && [22, 28, 34].every(n => (B[n] - A[n]) / n > .1)) return { A, B, first };
  }
  throw new Error('no run found');
}
const run = pickRun();
console.log('B is called at', run.first, 'views');

function card(x, y) { return dither(x, y) * .5 + y / 92 > .62 ? hex('#cfc4ae') : hex('#e4dac4'); }
const frames = [], N = 128;
for (let f = 0; f < N; f++) {
  const c = new Canvas(240, 170), t = (f / N) * .56, n = Math.max(1, Math.min(200, Math.round(200 * Math.max(0, (f - 4) / 88))));
  c.rect(0, 0, 240, 170, INK.bg);
  c.center('SAME VIDEO, TWO OPENINGS', 120, 7, INK.white);
  phone(c, 30, 24, 58, 88, card);
  c.center('5', 59, 42, hex('#5b4f45'), { k: 3 }); c.center('LIFTING', 59, 70, hex('#5b4f45')); c.center('TIPS', 59, 81, hex('#5b4f45'));
  const sc = scene(t); phone(c, 152, 24, 58, 88, (x, y) => sc(x - 40, y - 46));
  c.center(`${weeks(t)} WEEKS`, 181, 32, INK.gold, sh); c.center('OFF', 181, 42, INK.gold, sh);
  c.text('A', 10, 60, INK.dim, { k: 2 }); c.text('B', 220, 60, INK.dim, { k: 2 });
  c.center('VIEWS', 120, 48, INK.dim); c.center(String(n), 120, 60, INK.white, { k: 2 }); c.center('EACH', 120, 80, INK.dim);
  const v = verdict(run.A[n], run.B[n], n), rate = r => Math.round(100 * r[n] / n);
  for (const [cx, r, win] of [[59, run.A, v === 'A'], [181, run.B, v === 'B']]) {
    const col = win ? INK.green : INK.white;
    c.center(`${rate(r)}% SKIP`, cx, 119, col); c.rect(cx - 29, 129, 58, 4, INK.panel); c.rect(cx - 29, 129, Math.round(58 * r[n] / n), 4, win ? INK.green : INK.red);
  }
  const [msg, col] = { few: ['TOO FEW VIEWS', INK.dim], early: ['TOO EARLY', INK.gold], B: ['B WINS', INK.green], A: ['A WINS', INK.green] }[v];
  c.center(msg, 120, 141, col, { k: 2 }); c.center('EXAMPLE NUMBERS', 120, 160, hex('#5f5676'));
  frames.push(c);
}
await save(out('hero.gif'), frames, { fps: 15, scale: 4 });

// ---------- the first 3 seconds ----------
{
  const c = new Canvas(332, 158); c.rect(0, 0, 332, 158, INK.bg);
  const shots = [['0 SEC', 'ALREADY', 'MOVING', .02], ['0.5 SEC', 'FIRST', 'WORDS', .13], ['1.5 SEC', 'SOMETHING', 'CHANGES', .27], ['3 SEC', 'THEY WANT', 'THE REST', .45]];
  shots.forEach(([time, l1, l2, t], i) => {
    const x = 10 + i * 80, sc = scene(t); c.center(time, x + 36, 6, INK.gold);
    phone(c, x, 20, 72, 108, (a, b) => sc(a - 42, b - 58));
    if (i === 1) c.center('YOU STOPPED', x + 36, 32, INK.white, sh);
    if (i === 2) { c.center('YOU STOPPED', x + 36, 32, INK.white, sh); c.center('LIFTING', x + 36, 42, INK.white, sh); }
    if (i === 3) { c.center('10 WEEKS', x + 36, 32, INK.gold, sh); c.center('LATER', x + 36, 42, INK.gold, sh); }
    c.center(l1, x + 36, 137, INK.white); c.center(l2, x + 36, 147, INK.white);
  });
  await save(out('first-3-seconds.png'), [c], { scale: 3 });
}

// ---------- how to read a retention curve ----------
{
  const c = new Canvas(300, 150), x0 = 34, y0 = 122, w = 252, h = 96; c.rect(0, 0, 300, 150, INK.bg);
  const pts = [[0, 100], [1, 88], [2.5, 66], [4, 60], [7, 50], [10, 44], [14, 41], [15, 30], [19, 28], [20, 36], [21.5, 35], [23, 27], [26, 25], [27.5, 12], [30, 7]];
  const at = s => { for (let i = 1; i < pts.length; i++) if (s <= pts[i][0]) { const [a, b] = [pts[i - 1], pts[i]], u = (s - a[0]) / (b[0] - a[0]); return a[1] + (b[1] - a[1]) * u; } return pts.at(-1)[1]; };
  const X = s => Math.round(x0 + s / 30 * w), Y = p => Math.round(y0 - p / 100 * h);
  c.center('WHO IS STILL WATCHING', 160, 8, INK.white);
  for (const p of [0, 50, 100]) { for (let x = x0; x < x0 + w; x += p ? 4 : 1) c.set(x, Y(p), hex('#4b4263')); const s = `${p}%`; c.text(s, x0 - 4 - s.length * 6, Y(p) - 3, INK.dim); }
  let last = Y(100);
  for (let x = 0; x <= w; x++) { const y = Y(at(x / w * 30)); for (let j = y; j < y0; j++) if (dither(x, j) < .1 - (j - y) / 80) c.set(x0 + x, j, hex('#6a1b2f')); for (let j = Math.min(y, last); j <= Math.max(y, last) + 1; j++) c.set(x0 + x, j, hex('#ff8f7a')); last = y; }
  for (const [n, s, dy] of [['1', 2.6, -15], ['2', 7.5, -15], ['3', 15.4, -17], ['4', 20.6, -15], ['5', 27.6, -17]]) { const x = X(s), y = Y(at(s)) + dy; c.rect(x - 5, y - 3, 11, 11, INK.gold); c.rect(x - 4, y - 4, 9, 13, INK.gold); c.text(n, x - 2, y - 1, INK.dark); }
  for (const s of [0, 10, 20, 30]) c.center(s ? `${s}` : '0', X(s), 128, INK.dim); c.center('SECONDS', 160, 139, INK.dim);
  await save(out('retention-curve.png'), [c], { scale: 3 });
}
