/** Small tools for drawing in whole pixels. */
export type G = CanvasRenderingContext2D;
export type Env = { night: number; hour: number; up: number; down: number; rain: number; snow: number; cloud: number };

export const R = (g: G, c: string, x: number, y: number, w: number, h: number) => { g.fillStyle = c; g.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)); };

export function dice(seed: number) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

export const hex = (c: string): [number, number, number] => [parseInt(c.slice(1, 3), 16), parseInt(c.slice(3, 5), 16), parseInt(c.slice(5, 7), 16)];
export const rgb = (c: number[]) => `rgb(${c.map((v) => Math.round(Math.max(0, Math.min(255, v)))).join(",")})`;
export const blend = (a: string, b: string, t: number) => { const x = hex(a), y = hex(b); return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * t).toString(16).padStart(2, "0")).join(""); };
export const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v));

const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
/** A gradient of a few flat colours with a woven edge between them, as old games did it. */
export function weave(g: G, x: number, y: number, w: number, h: number, colours: string[]) {
  if (w < 1 || h < 1) return;
  x = Math.round(x); y = Math.round(y); w = Math.round(w); h = Math.round(h);
  const im = g.createImageData(w, h), cs = colours.map(hex), n = cs.length - 1;
  for (let j = 0; j < h; j++) {
    const v = (j / Math.max(1, h - 1)) * n, i = Math.min(n - 1, Math.floor(v)), f = v - i;
    for (let k = 0; k < w; k++) {
      const c = f * 16 > B4[(j & 3) * 4 + (k & 3)] + .5 ? cs[i + 1] : cs[i], o = (j * w + k) * 4;
      im.data[o] = c[0]; im.data[o + 1] = c[1]; im.data[o + 2] = c[2]; im.data[o + 3] = 255;
    }
  }
  g.putImageData(im, x, y);
}

const SKY: [number, string[]][] = [ // sun height, colours from top to horizon
  [-1, ["#0b0a1f", "#131233", "#1f1c4a", "#2d2a5e"]],
  [-.35, ["#17143a", "#2c2159", "#5a2f6e", "#a0486f"]],
  [-.05, ["#2b2a63", "#6a3b7d", "#d0606b", "#f7a35c"]],
  [.18, ["#4a6fb5", "#8fa3cc", "#f0b98d", "#ffd98a"]],
  [.6, ["#3f86d6", "#62a6e6", "#94c8ef", "#cfe8f2"]],
];
export function sunHeight(e: Env) { // -1 deep night, 0 at the horizon, 1 noon
  const { hour: h, up, down } = e;
  if (h >= up && h <= down) return Math.sin(((h - up) / (down - up)) * Math.PI);
  const since = h > down ? h - down : h < up ? up - h : 0;
  return -Math.min(1, since / 2.2);
}
export function sky(g: G, w: number, h: number, e: Env) {
  const s = sunHeight(e);
  let i = 0; while (i < SKY.length - 2 && s > SKY[i + 1][0]) i++;
  const [a, ca] = SKY[i], [b, cb] = SKY[i + 1], t = clamp((s - a) / (b - a));
  const grey = s > .1 ? "#8c97a8" : "#2a2a40";
  weave(g, 0, 0, w, h, ca.map((c, k) => blend(blend(c, cb[k], t), grey, e.cloud * .6)));
  const r = dice(7);
  if (s < 0) for (let k = 0; k < w * .35; k++) { const x = r() * w, y = r() * r() * h * .9; if (r() > e.cloud * .9) R(g, r() > .8 ? "#fff3d0" : "#8f8bc4", x, y, 1, 1); }
  const day = s > 0, x = day ? w * (.12 + .76 * clamp((e.hour - e.up) / (e.down - e.up))) : w * .78, y = day ? h * (1 - .82 * s) : h * .24, q = day ? 7 : 6;
  if (e.cloud < .85) {
    const c = day ? (s < .3 ? "#ffe08a" : "#fff6cf") : "#f1ecd8";
    for (let j = -q; j <= q; j++) { const m = Math.round(Math.sqrt(q * q - j * j)); R(g, c, x - m, y + j, m * 2, 1); }
    if (!day) { R(g, "#d3cdb8", x - 3, y - 2, 2, 2); R(g, "#d3cdb8", x + 1, y + 2, 3, 2); }
  }
  const n = Math.round(2 + e.cloud * 12), cc = s > .3 ? ["#ffffff", "#dfe9f2"] : s > -.3 ? ["#f3a986", "#a85f7d"] : ["#2b2851", "#211e42"];
  for (let k = 0; k < n; k++) {
    const cx = r() * w, cy = h * (.12 + r() * .5), l = 14 + r() * 34;
    R(g, cc[1], cx - l / 2, cy + 2, l, 2); R(g, cc[0], cx - l / 2 + 3, cy, l - 8, 2); R(g, cc[0], cx - l / 4, cy - 2, l / 2 - 2, 2);
  }
}

/** A 3 by 5 letter set for signs inside the picture. */
const FONT: Record<string, string> = { Q: "755 71", J: "111 57", A: "757 55", B: "756 57", C: "744 47", D: "655 56", E: "746 47", F: "746 44", G: "745 57", H: "557 55", I: "722 27", K: "556 55", L: "444 47", M: "577 55", N: "655 55", O: "755 57", P: "757 44", R: "756 55", S: "747 17", T: "722 22", U: "555 57", V: "555 52", W: "557 75", X: "552 55", Y: "557 22", Z: "712 47", "!": "222 02", "?": "712 02", "1": "262 27", "3": "717 17", "5": "747 17", "6": "747 57", "7": "711 22", "8": "757 57", "9": "757 17", "2": "717 47", "4": "557 11", "0": "755 57", " ": "000 00" };
export function letters(g: G, text: string, x: number, y: number, c: string, k = 1) {
  g.fillStyle = c;
  for (const ch of text) {
    const d = (FONT[ch] ?? FONT[" "]).replace(" ", "");
    for (let r = 0; r < 5; r++) for (let b = 0; b < 3; b++) if (+d[r] & (4 >> b)) g.fillRect(Math.round(x + b * k), Math.round(y + r * k), k, k);
    x += 4 * k;
  }
}
export const wide = (text: string, k = 1) => text.length * 4 * k - k;
