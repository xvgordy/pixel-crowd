/** Things that come and go: scenes on the floor and what the show table sets off. */
import { type G, R, blend, clamp, dice, letters, wide } from "./px";
import { type Glow, type Look, type Pose, anyone, person } from "./person";

export type Scene = { what: string; at: number; secs: number; seed: number };
export type Fx = { what: string; at: number; secs: number };
export type View = { g: G; w: number; h: number; y: number; t: number; beat: number; bass: number; energy: number; calm: boolean; lamps: string[]; feet: (z: number) => number; tall: (z: number) => number; dim: (c: string) => string };
export const FX_SECS: Record<string, number> = { confetti: 6, ball: 16, smoke: 2.6, laser: 9, balloons: 15, sparks: 4, wall: 26, fireworks: 9, gold: 30 };

const still: Pose = { dx: 0, dy: 0, low: 0, hx: 0, hy: 0, l: 0, r: 0, al: "down", ar: "down", eyes: "open", mouth: "smile" };
const shaded = (v: View, k: Look): Look => ({ ...k, skin: v.dim(k.skin), hair: v.dim(k.hair), top: v.dim(k.top), legs: v.dim(k.legs), shoes: v.dim(k.shoes) });

/** Where the follow spot points: across and down, as shares of the picture. */
export function follow(s: Scene, t: number): [number, number] | null { const f = (t - s.at) / s.secs, x = s.seed % 2 ? f : 1 - f; return s.what === "surf" ? [x * 1.24 - .12, .52] : s.what === "conga" ? [(x * 1.7 - .35) - (s.seed % 2 ? 1 : -1) * .1, .72] : s.what === "battle" ? [.5, .66] : s.what === "pizza" ? [x * 1.3 - .15, .46] : s.what === "cat" ? [x, .96] : null; }
/** Where in the crowd a scene is drawn, so that nearer people stand in front of it. */
export const DEPTH: Record<string, number> = { surf: .88, conga: .9, ball: 1, pizza: .36, cat: 2 };

/** Where a line of people or the pizza is right now: the middle, half its length, how deep in the room, and how much room it needs. */
export function through(s: Scene, t: number, w: number): [number, number, number, number] {
  const f = (t - s.at) / s.secs, dir = s.seed % 2 ? 1 : -1, across = dir > 0 ? f : 1 - f; if (s.what === "pizza") return [across * 1.3 - .15 + dir * .03, 30 / w, .36, .1];
  const tall = (22 + .9 * 47) * .5 / w; return [across * 1.7 - .35 - dir * 4 * tall + dir * .03, 5.4 * tall, .9, .14];
}
export function scene(v: View, s: Scene) {
  const a = v.t - s.at, f = a / s.secs, dir = s.seed % 2 ? 1 : -1, across = dir > 0 ? f : 1 - f, { g, w } = v, glow: Glow = [];
  if (s.what === "surf") {
    const x = Math.round((across * 1.24 - .12) * w), y = Math.round(v.feet(.6) - v.tall(.6) * 1.6 + Math.sin(v.t * 5) * 2), k = shaded(v, anyone(s.seed + 7));
    g.save(); g.translate(x, y); g.rotate(-Math.PI / 2 * dir); person(g, 0, 24, 47, k, { ...still, al: "up", ar: "up", mouth: "open", l: Math.max(0, Math.sin(v.t * 9)) * 2, r: Math.max(0, -Math.sin(v.t * 9)) * 2 }, glow); g.restore();
  } else if (s.what === "conga") {
    for (let i = 8; i >= 0; i--) { const z = .9, b = v.beat + i * .5, x = (across * 1.7 - .35) * w - dir * i * v.tall(z) * .5; if (x > -30 && x < w + 30) person(g, x, v.feet(z), v.tall(z), shaded(v, anyone(s.seed + i * 13)), { ...still, dy: Math.abs(Math.sin(b * Math.PI)) * 2.4, dx: Math.sin(b * Math.PI) * 1.6, l: Math.max(0, Math.sin(b * Math.PI)) * 3, r: Math.max(0, -Math.sin(b * Math.PI)) * 3, al: i ? "out" : "up", ar: i ? "out" : "up", mouth: "open", turn: dir > 0 ? "right" : "left", stride: Math.cos(b * Math.PI) * .8 }, glow); }
  } else if (s.what === "ball") ball(v, a, s.secs, s.seed);
  else if (s.what === "pizza") {
    const z = .36, x = (across * 1.3 - .15) * w, h = v.tall(z) * 1.05, y = v.feet(z), step = Math.sin(v.t * 9), k: Look = { ...anyone(3), top: "#c8433f", cut: 1, kind: 0 };
    person(g, x, y, h, shaded(v, k), { ...still, l: Math.max(0, step) * 2, r: Math.max(0, -step) * 2, ar: "up", al: "up", turn: dir > 0 ? "right" : "left", stride: Math.cos(v.t * 9) * .8 }, glow); R(g, v.dim("#c8433f"), x - h * .15, y - h * 1.02, h * .3, 2);
    for (let i = 0; i < 4; i++) { R(g, v.dim(i % 2 ? "#d9b98a" : "#f4e9d8"), x - h * .26, y - h * 1.12 - i * 3, h * .52, 3); }
  } else if (s.what === "cat") cat(v, across, dir, f);
  else if (s.what === "photo" && a > 1 && a < 1.5) { const x = w * (.25 + (s.seed % 50) / 100), y = v.feet(.6) - v.tall(.6) * .7; g.globalAlpha = .8 * (1 - (a - 1) * 2); R(g, "#ffffff", x - 5, y - 1, 11, 3); R(g, "#ffffff", x - 1, y - 5, 3, 11); g.globalAlpha = 1; }
}

function ball(v: View, a: number, secs: number, seed: number) {
  const { g, w } = v, hop = 1.25, i = Math.floor(a / hop), f = (a % hop) / hop, r = dice(seed), xs = Array.from({ length: Math.ceil(secs / hop) + 2 }, () => .1 + r() * .8); xs[0] = seed % 2 ? -.1 : 1.1; xs[xs.length - 2] = seed % 2 ? 1.2 : -.2;
  const x = Math.round((xs[i] + (xs[i + 1] - xs[i]) * f) * w), y = Math.round(v.feet(.55) - v.tall(.55) * 1.1 - Math.sin(f * Math.PI) * v.h * .3), q = 9, c = ["#ff5d5d", "#f4e9d8", "#3bc9b0", "#f4e9d8", "#ffb13b", "#f4e9d8"];
  for (let j = -q; j <= q; j++) for (let k = -q; k <= q; k++) if (j * j + k * k <= q * q) { const n = Math.floor(((Math.atan2(j, k) + a * 2.2) / Math.PI + 4) * 3) % 6; R(g, v.dim(j * j + k * k < 6 ? "#ffffff" : c[n]), x + k, y + j, 1, 1); }
}

function cat(v: View, across: number, dir: number, f: number) {
  const { g, w, h } = v, sit = f > .42 && f < .62, x = Math.round((sit ? .42 + (dir > 0 ? 0 : .16) : across) * w), y = h - 5, c = blend("#e8954a", v.dim("#e8954a"), .35), e = "#2a1b16", s = Math.sin(v.t * 10), P = (px: number, py: number, pw: number, ph: number, col = c) => R(g, col, dir > 0 ? x + px : x - px - pw, y + py, pw, ph);
  R(g, v.dim("#5b3e2f"), 0, h - 5, w, 5); R(g, v.dim("#7a5644"), 0, h - 5, w, 1); // the front rail it walks on
  if (sit) { P(-5, -13, 9, 13); P(-3, -21, 9, 8); P(-3, -24, 2, 3); P(4, -24, 2, 3); P(-9, -3, 5, 2); P(-1, -18, 1, 2, e); P(3, -18, 1, 2, e); for (const j of [-11, -8, -5]) P(-5, j, 4, 1, v.dim("#b5662b")); P(-1, -10, 4, 8, v.dim("#f7e3c8")); }
  else { P(-10, -12, 18, 6); P(6, -17, 8, 7); P(6, -20, 2, 3); P(12, -20, 2, 3); P(-9, -6, 2, 6 + s); P(-5, -6, 2, 6 - s); P(3, -6, 2, 6 - s); P(6, -6, 2, 6 + s); P(-13, -19 + s, 2, 8); P(-13, -20 + s, 4, 2); P(11, -15, 1, 2, e); for (const j of [-7, -3, 1]) P(j, -12, 2, 4, v.dim("#b5662b")); }
}

export function effects(v: View, list: Fx[]) {
  const { g, w, h, t } = v;
  for (const e of list) {
    const a = t - e.at, f = a / e.secs, r = dice(Math.round(e.at * 100) + 3);
    if (e.what === "smoke") for (let j = 0; j < 5; j++) { const x = w * (.1 + j * .2); for (let i = 0; i < 26; i++) { const q = clamp(a * 2.1 - i * .035 - (j % 2) * .12), up = q * h * .72 * (1 - i / 60), s = 3 + q * 12 * (i / 26 + .4); if (q > 0 && q < 1) { g.globalAlpha = .34 * (1 - q); R(g, "#f1edf7", x + (r() - .5) * 26 * q - s / 2, h - up - s / 2, s, s); } } }
    if (e.what === "laser") { g.globalCompositeOperation = "lighter"; const k = clamp(a * 2) * clamp((e.secs - a) * 1.5); for (let s = 0; s < 2; s++) for (let i = 0; i < 6; i++) { const x0 = s ? w - 6 : 6, swing = Math.sin(t * (v.calm ? .4 : 1.1) + i * .5 + s) * .35, ang = (s ? Math.PI : 0) + (s ? -1 : 1) * (.12 + i * .13 + swing), L = w * 1.1; g.fillStyle = v.lamps[i % v.lamps.length]; g.globalAlpha = .55 * k; for (let d = 0; d < L; d += 2) { const x = x0 + Math.cos(ang) * d, y = 26 + Math.sin(ang) * d; if (y > h) break; g.fillRect(Math.round(x), Math.round(y), 2, 1); } } g.globalCompositeOperation = "source-over"; }
    if (e.what === "balloons") for (let i = 0; i < 24; i++) { const x = r() * w, d = r() * 3, sp = 26 + r() * 20, y = -16 + (a - d) * sp, c = v.lamps[i % v.lamps.length], X = x + Math.sin(t * 1.2 + i) * 9; if (a > d && y < h) { for (let j = -6; j <= 7; j++) { const m = Math.round(Math.sqrt(Math.max(0, 49 - j * j)) * .82); R(g, v.dim(c), X - m, y + j, m * 2 + 1, 1); } R(g, blend(c, "#ffffff", .5), X - 3, y - 4, 2, 2); R(g, v.dim("#d9cfe0"), X + Math.sin(t * 2 + i), y + 8, 1, 8); } }
    if (e.what === "sparks") for (let s = 0; s < 4; s++) { const x = w * [.06, .3, .7, .94][s]; for (let i = 0; i < 34; i++) { const q = (a * 1.9 + i / 34) % 1, vx = (r() - .5) * 52, vy = 96 + r() * 70; if (a < e.secs - .6 || q > a - e.secs + .6) R(g, q < .3 ? "#fff6cf" : q < .65 ? "#ffd05a" : "#ff8a3a", x + vx * q, h - vy * q + 104 * q * q, 1 + +(q < .5), 1 + +(q < .5)); } }
    if (e.what === "fireworks") for (let i = 0; i < 9; i++) { const at = i * .85 + r() * .3, x = w * (.1 + r() * .8), y = h * (.07 + r() * .22), c = v.lamps[i % v.lamps.length], q = (a - at) / 1.5; if (q > -.4 && q < 0) R(g, "#fff1cf", x, y + (h * .4) * -q * 2, 1, 4); if (q >= 0 && q < 1) for (let k = 0; k < 38; k++) { const an = (k / 38) * 6.283, d = (k % 3 ? 34 : 20) * (1 - Math.pow(1 - q, 3)); g.globalAlpha = 1 - q * q; R(g, k % 4 ? c : "#ffffff", x + Math.cos(an) * d, y + Math.sin(an) * d + q * q * 12, 2 - +(q > .6), 2 - +(q > .6)); } }
    if (e.what === "gold") { g.globalAlpha = .1 * clamp(a) * clamp(e.secs - a); g.globalCompositeOperation = "lighter"; R(g, "#ffb13b", 0, 0, w, h); g.globalCompositeOperation = "source-over"; g.globalAlpha = 1; for (let i = 0; i < 46; i++) { const q = (t * .09 + i * .618) % 1, x = (i * 97.3 + Math.sin(t + i) * 9) % w; g.globalAlpha = Math.abs(Math.sin(t * 2.2 + i * 1.7)) * clamp(a) * clamp(e.secs - a); R(g, "#ffe9a8", x, q * h, 1, 1); } }
    g.globalAlpha = 1; void f;
  }
}

/** The light wall stands at the back, behind everyone. */
export function wall(v: View, e: Fx) {
  const { g, w, y, t } = v, a = t - e.at, on = clamp(a * 1.5) * clamp((e.secs - a) * 1.5), cols = 34, cw = Math.floor((w * .5) / cols), x0 = Math.round(w / 2 - (cols * cw) / 2), rows = 15, H = Math.min(y - 12, rows * 5), y0 = y - H - 5;
  g.globalAlpha = on; R(g, "#0f0b16", x0 - 3, y0 - 3, cols * cw + 5, H + 6);
  const mode = Math.floor(v.beat / 32) % 3;
  for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) {
    const m = Math.abs(i - cols / 2 + .5) / (cols / 2); let lit = 0;
    if (mode === 0) lit = +((rows - j) / rows < (v.bass * .55 + v.energy * .5) * (1 - m * .55) + Math.sin(i * 1.7 + t * 6) * .07);
    else if (mode === 1) lit = +(Math.abs(Math.sin(v.beat * Math.PI / 4 + m * 3 - j * .28)) > .72);
    else { const d = Math.hypot(i - cols / 2 + .5, (j - rows / 2) * 1.2); lit = +(Math.abs(((v.beat * 3) % 14) - d) < 1.5); }
    R(g, lit ? v.lamps[(mode === 0 ? Math.floor(((rows - j) / rows) * 3) : i + j) % v.lamps.length] : "#1d1628", x0 + i * cw, y0 + j * 5, cw - 1, 4);
  }
  g.globalAlpha = 1;
}

export type Float = { text: string; x: number; y: number; c: string; at: number };
export function floats(g: G, t: number, list: Float[]) {
  for (const f of list) { const a = t - f.at; if (a < 0) continue; const x = Math.round(f.x - wide(f.text, 2) / 2 + Math.sin(a * 5 + f.x) * 2), y = Math.round(f.y - a * 16); for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1], [2, 2]]) letters(g, f.text, x + dx, y + dy, "#120c1e", 2); letters(g, f.text, x, y, f.c, 2); }
}
