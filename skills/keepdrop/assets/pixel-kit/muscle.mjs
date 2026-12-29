// Muscle cross-section. Fibers shrink with weeks off, then grow back.
// scene(t) returns a function that gives the color at x, y, with 0, 0 at the center of the arm.
// t runs 0 to 1 and loops. The shrinking is exaggerated so it reads on a phone.
import { hex, dither } from './pixel.mjs';
const P = { bg0:'#14101f',bg1:'#1d1730',skinD:'#8a4b3c',skin:'#c9785a',skinL:'#eba67c',fatD:'#c98f3a',fat:'#eec05c',fatL:'#ffe08f',gap:'#3a0f22',wall:'#6a1b2f',m0:'#7f1d33',m1:'#a92a3b',m2:'#cf4247',m3:'#ec6a5a',m4:'#ffa183',bone0:'#a58f7a',bone1:'#d9c7a8',bone2:'#f6ecd2',mar0:'#8d3a3f',mar1:'#c25a50',art:'#ff4d4d',artL:'#ffb0a0',vein:'#4a63c9',veinL:'#8ea6ff' };
for (const k in P) P[k] = hex(P[k]);
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const RX = 60, RY = 52, BONE = { x: 3, y: 12, r: 12 };

// Bundles hold fibers. Both are placed once and then only change size.
const bundles = [];
for (let n = 0; n < 4000 && bundles.length < 17; n++) {
  const a = rnd() * 6.283, r = Math.sqrt(rnd()), x = Math.cos(a) * RX * .86 * r, y = Math.sin(a) * RY * .86 * r;
  if (Math.hypot(x - BONE.x, y - BONE.y) < BONE.r + 9 || bundles.some(b => Math.hypot(b.x - x, b.y - y) < 19)) continue;
  bundles.push({ x, y, tone: rnd() * .5 - .25 });
}
const fibers = [];
for (let j = -12; j <= 12; j++) for (let i = -12; i <= 12; i++) {
  const x = (i + (j & 1) * .5) * 7.6 + (rnd() - .5) * 2.2, y = j * 6.6 + (rnd() - .5) * 2.2;
  if ((x / RX) ** 2 + (y / RY) ** 2 > .93 || Math.hypot(x - BONE.x, y - BONE.y) < BONE.r + 5) continue;
  const near = bundles.map(b => [Math.hypot(b.x - x, b.y - y), b]).sort((a, b) => a[0] - b[0]);
  const b = near[0][1], pull = near[1][0] - near[0][0] < 7 ? .10 : .05;
  fibers.push({ x: x + (b.x - x) * pull, y: y + (b.y - y) * pull, r: 3.9 + rnd() * .7, tone: b.tone + rnd() * .3 - .15 });
}
const VESSELS = [{ x: -26, y: 14, r: 4.2, a: 1 }, { x: -18, y: 19, r: 4.6, a: 0 }, { x: 34, y: -10, r: 3.2, a: 1 }, { x: 39, y: -4, r: 3.4, a: 0 }];
const ease = x => x < 0 ? 0 : x > 1 ? 1 : x * x * (3 - 2 * x);
export const size = t => t < .5 ? 1 - ease((t - .07) / .38) : ease((t - .58) / .34);
export const weeks = t => Math.round((1 - size(t)) * 10);

export function scene(t) {
  const s = size(t), growing = t > .58 && t < .95, arm = .80 + .20 * s, fr = .66 + .36 * s;
  const beat = Math.max(0, Math.sin(t * 6.283 * 7)) ** 3, mus = [P.m0, P.m1, P.m2, P.m3, P.m4];
  const live = fibers.map(f => {
    const wave = growing ? Math.max(0, Math.sin(t * 75 - f.x * .09 - f.y * .05)) ** 4 : 0;
    return { x: f.x * arm, y: f.y * arm, r: f.r * arm * (fr + wave * .05), tone: f.tone + wave * .9 };
  });
  return (px, py) => {
    const x = px + .5, y = py + .5, d = dither(px, py);
    const out = (Math.hypot(x / (RX * arm), y / (RY * arm)) - 1) * RY * arm, lit = (-x * .6 - y * .8) / 60;
    if (out > 11) return Math.hypot(x, y) / 92 + d * .35 < 1 ? P.bg1 : P.bg0;
    if (out > 7) return out > 10 || lit + d * .5 < -.5 ? P.skinD : lit + d * .5 > .45 ? P.skinL : P.skin;
    if (out > 2) { const n = Math.sin(x * .9 + Math.sin(y * .7) * 2) * Math.sin(y * .8 + x * .2); return n > .55 || n + lit * .6 + d * .4 < -.35 ? P.fatD : n + lit > .5 ? P.fatL : P.fat; }
    if (out > 0) return P.wall;
    const bx = x - BONE.x * arm, by = y - BONE.y * arm, bd = Math.hypot(bx, by);
    if (bd < BONE.r) { const l = (-bx * .6 - by * .8) / BONE.r; return bd < 5.5 ? (l + d * .6 > .1 ? P.mar1 : P.mar0) : bd > BONE.r - 1.2 || l + d * .5 < -.45 ? P.bone0 : l + d * .5 > .35 ? P.bone2 : P.bone1; }
    for (const v of VESSELS) { const vx = x - v.x * arm, vy = y - v.y * arm, vd = Math.hypot(vx, vy), r = v.r + (v.a ? beat * .9 : 0);
      if (vd < r + 1.2) return vd > r ? P.gap : (-vx - vy) / r > .7 ? (v.a ? P.artL : P.veinL) : (v.a ? P.art : P.vein); }
    for (const f of live) { const fx = x - f.x, fy = y - f.y; if (Math.abs(fx) > 6 || Math.abs(fy) > 6) continue;
      const q = Math.hypot(fx, fy) / f.r; if (q >= 1) continue;
      const v = 2 + (-fx * .62 - fy * .78) / f.r * 1.9 + f.tone * 1.6 - (q > .82 ? .9 : 0) + d * .8;
      return mus[Math.max(0, Math.min(4, Math.round(v)))]; }
    return P.gap;
  };
}
