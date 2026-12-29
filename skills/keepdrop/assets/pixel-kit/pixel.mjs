// A tiny pixel canvas: rectangles, text, and GIF, PNG or MP4 output through ffmpeg.
import { spawn } from 'node:child_process';

export const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const BAYER = [0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5].map(v => (v + .5) / 16 - .5);
export const dither = (x, y) => BAYER[(y & 3) * 4 + (x & 3)];

// 5 by 7 letters, one hex byte per row.
const G = { A:'0e11111f111111',B:'1e11111e11111e',C:'0e11101010110e',D:'1e11111111111e',E:'1f10101e10101f',F:'1f10101e101010',G:'0e11101711110f',H:'1111111f111111',I:'0e04040404040e',J:'0101010101110e',K:'11121418141211',L:'1010101010101f',M:'111b1515111111',N:'11191513111111',O:'0e11111111110e',P:'1e11111e101010',Q:'0e11111115120d',R:'1e11111e141211',S:'0f10100e01011e',T:'1f040404040404',U:'1111111111110e',V:'11111111110a04',W:'11111115151b11',X:'11110a040a1111',Y:'11110a04040404',Z:'1f01020408101f',
  0:'0e11131519110e',1:'040c040404040e',2:'0e11010204081f',3:'1f02040201110e',4:'02060a121f0202',5:'1f101e0101110e',6:'0608101e11110e',7:'1f010204080808',8:'0e11110e11110e',9:'0e11110f01020c',
  '%':'18190204081303','.':'00000000000c0c',',':'000000000c0408','+':'0004041f040400','?':'0e110102040004',"'":'0c040800000000' };

export class Canvas {
  constructor(w, h) { this.w = w; this.h = h; this.d = Buffer.alloc(w * h * 3); }
  set(x, y, c) { if (x < 0 || y < 0 || x >= this.w || y >= this.h) return; const i = (y * this.w + x) * 3; this.d[i] = c[0]; this.d[i + 1] = c[1]; this.d[i + 2] = c[2]; }
  rect(x, y, w, h, c) { for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) this.set(i, j, c); }
  paint(x, y, w, h, fn) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const c = fn(i, j); if (c) this.set(x + i, y + j, c); } }
  text(s, x, y, c, { k = 1, shadow } = {}) {
    const pass = (ox, oy, col) => [...s].forEach((ch, n) => { const g = G[ch]; if (!g) return;
      for (let r = 0; r < 7; r++) { const b = parseInt(g.substr(r * 2, 2), 16); for (let q = 0; q < 5; q++) if (b >> (4 - q) & 1) this.rect(x + ox + n * 6 * k + q * k, y + oy + r * k, k, k, col); } });
    if (shadow) { for (const [a, b] of [[k, 0], [-k, 0], [0, k], [0, -k], [k, k]]) pass(a, b, shadow); }
    pass(0, 0, c);
  }
  center(s, cx, y, c, o = {}) { this.text(s, Math.round(cx - (s.length * 6 * (o.k || 1) - (o.k || 1)) / 2), y, c, o); }
}

export async function save(path, frames, { fps = 15, scale = 4, colors = 96 } = {}) {
  const { w, h } = frames[0], up = `scale=iw*${scale}:ih*${scale}:flags=neighbor`;
  const gif = path.endsWith('.gif'), mp4 = path.endsWith('.mp4');
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', `${w}x${h}`, '-r', String(fps), '-i', '-',
    ...(gif ? ['-vf', `${up},split[a][b];[a]palettegen=max_colors=${colors}[p];[b][p]paletteuse=dither=none`] : mp4 ? ['-vf', up, '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart'] : ['-vf', up, '-frames:v', '1']), path], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (const f of frames) if (!ff.stdin.write(f.d)) await new Promise(r => ff.stdin.once('drain', r));
  ff.stdin.end();
  const code = await new Promise(r => ff.on('close', r));
  if (code) throw new Error(`ffmpeg failed on ${path}`);
}

// A phone outline with a screen drawn by fn(x, y).
export function phone(c, x, y, w, h, fn) {
  c.rect(x - 3, y - 2, w + 6, h + 4, hex('#4b4263')); c.rect(x - 2, y - 3, w + 4, h + 6, hex('#4b4263'));
  c.rect(x - 1, y - 1, w + 2, h + 2, hex('#0b0813')); c.paint(x, y, w, h, fn);
}
export const INK = { bg: hex('#14101f'), panel: hex('#1f1930'), dim: hex('#8f86a8'), white: hex('#f6f1ff'), gold: hex('#ffe08f'), green: hex('#7fe8a4'), red: hex('#ff7a70'), dark: hex('#0b0813') };
