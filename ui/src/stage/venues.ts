/** The eight places, seen from behind the decks: the far wall, the floor, and what glows. */
import { type Env, type G, R, blend, clamp, dice, letters, sky, sunHeight, weave, wide } from "./px";
import { MORE } from "./more";

export type Live = { t: number; beat: number; bass: number; energy: number; drop: number; calm: boolean };
export type Venue = {
  wall: number; // where the floor starts, as a share of the height
  dark: string; // the light in the room at night, before any lamps
  lamps: string[];
  party: number; // the hour it is here when no city is chosen
  outside: boolean;
  back(g: G, w: number, h: number, y: number, e: Env): void;
  glow(g: G, w: number, h: number, y: number, e: Env, l: Live): void;
};

function floor(g: G, w: number, h: number, y: number, a: string, b: string, line: string, lanes: number) {
  weave(g, 0, y, w, h - y, [a, b]);
  const d = h - y, cx = w / 2;
  for (let i = 1; i < 9; i++) R(g, line, 0, y + d * Math.pow(i / 9, 1.7), w, 1);
  if (lanes) for (let i = -lanes; i <= lanes; i++) for (let j = 0; j < d; j++) { const x = cx + i * (w / lanes / 2.2) * (.55 + (j / d) * 1.15); if (x >= 0 && x < w) R(g, line, x, y + j, 1, 1); }
}
const tiles = (g: G, x: number, y: number, w: number, h: number, tw: number, th: number, base: string, gap: string, seed: number, vary = .12) => {
  const r = dice(seed); R(g, gap, x, y, w, h);
  for (let j = 0, row = 0; j < h; j += th, row++) for (let i = row % 2 ? -tw / 2 : 0; i < w; i += tw) {
    const a = Math.max(0, i), ww = Math.min(w, i + tw - 1) - a, hh = Math.min(h - j, th - 1);
    if (ww > 0 && hh > 0) R(g, blend(base, r() > .5 ? "#000000" : "#ffffff", r() * vary), x + a, y + j, ww, hh);
  }
};
const ball = (g: G, c: string, x: number, y: number, q: number) => { for (let j = -q; j <= q; j++) { const m = Math.round(Math.sqrt(q * q - j * j)); R(g, c, x - m, y + j, m * 2 + 1, 1); } };
/** A string of bulbs hanging between points. */
function bulbs(w: number, y: number, sag: number, spans: number, each: (x: number, y: number, i: number) => void, wire?: (x: number, y: number) => void) {
  const s = w / spans; let i = 0;
  for (let x = 0; x < w; x++) { const f = (x % s) / s, yy = y + sag * 4 * f * (1 - f); wire?.(x, yy); if (x % 14 === 7) each(x, yy + 1, i++); }
}
const palm = (g: G, x: number, y: number, h: number, trunk: string, leaf: string) => {
  for (let j = 0; j < h; j++) R(g, trunk, x + Math.sin(j / h * 1.6) * 5, y - j, 3, 1);
  const tx = x + Math.sin(1.6) * 5 + 1, ty = y - h;
  for (const [dx, dy] of [[-1, -.3], [1, -.3], [-.8, .25], [.8, .25], [-.35, -.6], [.35, -.6]]) for (let k = 0; k < 17; k++) R(g, k % 3 ? leaf : blend(leaf, "#ffffff", .12), tx + dx * k, ty + dy * k + k * k * .045, 3, 2);
};
const waves = (g: G, w: number, y0: number, y1: number, t: number, a: string, b: string) => { for (let y = y0 + 2; y < y1; y += 3) for (let x = 0; x < w; x += 13) { const s = Math.sin(x * .31 + y * 1.7 + t * (1 + (y - y0) * .02)); if (s > .35) R(g, s > .8 ? b : a, x + s * 5, y, 3 + s * 6, 1); } };

export const VENUES: Record<string, Venue> = {
  basement: {
    wall: .4, dark: "#4a3f63", lamps: ["#ff5d5d", "#ffb13b", "#ff7ac0"], party: 23, outside: false,
    back(g, w, h, y) {
      tiles(g, 0, 0, w, y, 13, 6, "#7a4b45", "#3c2529", 4);
      for (let i = 0; i < 5; i++) R(g, i % 2 ? "#4d3428" : "#5b3e2f", 0, i * 2, w, 2);
      for (let x = 20; x < w; x += 58) { R(g, "#6b4937", x, 0, 9, 15); R(g, "#432c22", x + 7, 0, 2, 15); }
      R(g, "#8d9196", 0, 19, w, 4); R(g, "#5c5f68", 0, 22, w, 1); for (let x = 32; x < w; x += 74) { R(g, "#b0b3b5", x, 17, 4, 8); }
      const s = w * .8; // stairs and the door at the top
      R(g, "#241a22", s - 6, y - 62, 42, 62); R(g, "#d8b36a", s + 2, y - 60, 20, 30); R(g, "#f7dc9a", s + 4, y - 58, 16, 28); R(g, "#8c5b34", s + 18, y - 60, 4, 30);
      for (let i = 0; i < 6; i++) { R(g, "#8a6a4e", s - 6 - i * 1, y - 30 + i * 5, 36 + i * 1.6, 2); R(g, "#5a4233", s - 6 - i, y - 28 + i * 5, 36 + i * 1.6, 3); }
      const b = w * .12; // a boiler, and washing on a line
      R(g, "#9aa0a3", b, y - 52, 24, 46); R(g, "#6f757c", b + 18, y - 52, 6, 46); R(g, "#c8433f", b + 6, y - 36, 5, 5); R(g, "#e9e2d0", b + 4, y - 48, 9, 6); R(g, "#8d9196", b + 9, 22, 4, y - 74); R(g, "#2f2a33", b + 2, y - 6, 4, 6); R(g, "#2f2a33", b + 18, y - 6, 4, 6);
      const m = w * .3; R(g, "#e4e2dc", m, y - 27, 26, 27); R(g, "#b9b7b4", m + 21, y - 27, 5, 27); ball(g, "#55616d", m + 12, y - 12, 8); ball(g, "#8fb4c9", m + 12, y - 12, 5); R(g, "#8d8b88", m + 2, y - 25, 15, 3);
      R(g, "#d9cfc0", w * .3 - 14, 34, w * .32, 1); ["#e0793a", "#3c6fb0", "#e9e2d0", "#5f9e52", "#e9e2d0"].forEach((c, i) => { R(g, c, w * .3 + i * 24, 35, 13, 17); R(g, blend(c, "#000000", .22), w * .3 + i * 24 + 10, 35, 3, 17); });
      const c = w * .55; R(g, "#5c7f58", c, y - 22, 52, 14); R(g, "#76996c", c + 2, y - 14, 48, 9); R(g, "#48684a", c, y - 14, 5, 14); R(g, "#48684a", c + 47, y - 14, 5, 14); R(g, "#48684a", c + 25, y - 22, 1, 14);
      floor(g, w, h, y, "#6b6470", "#4d4757", "#433d4c", 5);
    },
    glow(g, w, _h, _y, _e, l) {
      const c = ["#ffd98a", "#ff9f6b", "#8fe3d0", "#ff9fc4"];
      bulbs(w, 12, 11, 4, (x, y, i) => R(g, (i + Math.floor(l.beat)) % 2 || l.energy < .15 ? c[i % 4] : blend(c[i % 4], "#3a2a3a", .5), x, y, 3, 3), (x, y) => R(g, "#1c1420", x, y, 1, 1));
    },
  },
  warehouse: {
    wall: .43, dark: "#3a3c5c", lamps: ["#5a7dff", "#ff4d6a", "#e8f0ff"], party: 2, outside: false,
    back(g, w, h, y, e) {
      R(g, "#565c6c", 0, 0, w, y); for (let x = 0; x < w; x += 6) { R(g, "#474c5c", x, 0, 2, y); R(g, "#666d7e", x + 3, 0, 1, y); }
      R(g, "#3a3e4d", 0, y - 14, w, 14); for (let x = 0; x < w; x += 16) for (let k = 0; k < 8; k++) R(g, "#d9a93a", x + k, y - 14 + k * .5, 1, 3);
      const dw = Math.min(150, w * .3), dx = w / 2 - dw / 2, dh = 74; // the big door, open to the street
      R(g, "#23252f", dx - 5, y - dh - 5, dw + 10, dh + 5);
      const o = document.createElement("canvas"); o.width = Math.round(dw); o.height = dh; const s = o.getContext("2d")!; sky(s, o.width, dh, e);
      const r = dice(3); for (let x = 0; x < dw; x += 11) { const bh = 12 + r() * 26; R(s, "#20223a", x, dh - bh, 11, bh); for (let k = 0; k < 5; k++) if (r() > .45) R(s, "#ffd98a", x + 2 + (k % 2) * 4, dh - bh + 3 + Math.floor(k / 2) * 6, 2, 2); }
      R(s, "#2b2d3a", 0, dh - 7, dw, 7); g.drawImage(o, Math.round(dx), Math.round(y - dh));
      for (let i = 0; i < 4; i++) R(g, i % 2 ? "#8a90a0" : "#a3a9b8", dx, y - dh + i * 4, dw, 4);
      for (const px of [w * .08, w * .24, w * .75, w * .91]) { R(g, "#7a5136", px, 0, 7, y); R(g, "#543524", px + 5, 0, 2, y); for (let j = 8; j < y; j += 13) R(g, "#96694a", px + 1, j, 1, 2); }
      R(g, "#2a2d3a", 0, 14, w, 2); R(g, "#2a2d3a", 0, 26, w, 2); for (let x = 0; x < w; x += 12) for (let k = 0; k < 12; k++) R(g, "#2a2d3a", x + ((Math.floor(x / 12) % 2) ? k : 12 - k), 15 + k, 1, 1);
      const p = w * .13; R(g, "#a87a45", p, y - 24, 34, 24); for (let i = 0; i < 4; i++) R(g, "#7c5630", p, y - 19 + i * 6, 34, 1); R(g, "#b98a52", p + 8, y - 42, 24, 18); R(g, "#7c5630", p + 8, y - 34, 24, 1);
      const q = w * .8; ball(g, "#23252f", q + 12, 56, 17); ball(g, "#3a3e4d", q + 12, 56, 15);
      floor(g, w, h, y, "#5a5c68", "#3f404c", "#363742", 0);
      R(g, "#c9a035", w * .2, y + 6, w * .6, 1);
    },
    glow(g, w, _h, y, _e, l) {
      const q = w * .8 + 12, a = l.t * (l.calm ? .4 : 1.3); for (let k = 0; k < 4; k++) for (let j = 3; j < 14; j++) R(g, "#7d8496", q + Math.cos(a + k * Math.PI / 2) * j, 56 + Math.sin(a + k * Math.PI / 2) * j, 3, 3); ball(g, "#b8becb", q, 56, 2);
      const ex = w * .5 - wide("EXIT") / 2; R(g, "#0d3b2b", ex - 4, y - 91, wide("EXIT") + 8, 9); letters(g, "EXIT", ex, y - 89, "#59f0a7");
      for (let i = 0; i < 9; i++) { const x = (i + .5) * w / 9, on = (i + Math.floor(l.beat)) % 3 === 0 && l.energy > .1; R(g, "#15161e", x - 4, 27, 8, 6); R(g, on ? "#eaf2ff" : "#4a5da8", x - 2, 32, 5, 2); }
    },
  },
  beach: {
    wall: .42, dark: "#5b4d78", lamps: ["#ff9c4a", "#ffd36b", "#ff6f7f"], party: 19.4, outside: true,
    back(g, w, h, y, e) {
      sky(g, w, y - 16, e); const s = sunHeight(e), deep = s > .2 ? "#2f7fa8" : s > -.3 ? "#5a4a7c" : "#171a3a", near = s > .2 ? "#56b0bd" : s > -.3 ? "#b9677a" : "#262c56";
      R(g, blend(deep, "#000000", .25), 0, y - 24, w * .22, 8); R(g, blend(deep, "#000000", .25), w * .02, y - 29, w * .11, 6);
      weave(g, 0, y - 17, w, 20, [deep, near]);
      const px = w * .62; for (let x = px; x < w; x += 9) { R(g, "#3a2b33", x, y - 21, 2, 15); } R(g, "#54404a", px - 4, y - 23, w, 3); R(g, "#8f5f55", w * .82, y - 33, 20, 10); R(g, "#b8433f", w * .82 - 2, y - 36, 24, 4);
      weave(g, 0, y + 2, w, h - y - 2, ["#d9b27c", "#c79b66", "#b48858"]); const r = dice(8); for (let i = 0; i < w * 1.3; i++) R(g, r() > .5 ? "#a97d50" : "#e8c795", r() * w, y + 4 + r() * (h - y), 1 + r() * 2, 1);
      const t = w * .2; R(g, "#5b83a8", t, y - 38, 30, 20); R(g, "#7aa3c4", t, y - 38, 22, 20); R(g, "#e9e2d0", t - 3, y - 42, 36, 4); R(g, "#2f4560", t + 5, y - 33, 13, 8); R(g, "#e9e2d0", t - 5, y - 18, 40, 2); for (const k of [0, 12, 26]) R(g, "#c9b998", t + k, y - 16, 2, 22); for (let k = 0; k < 6; k++) R(g, "#c9b998", t + 30 + k * 2, y - 16 + k * 4, 6, 1);
      for (const [x, c, d] of [[.34, "#f4e9d8", "#e0793a"], [.365, "#3bc9b0", "#f4e9d8"], [.39, "#ffd36b", "#c8433f"]] as const) { const X = w * x; for (let j = 0; j < 34; j++) { const m = Math.sin((j + 2) / 37 * Math.PI) * 4 + .8; R(g, c, X - m, y + 8 - j, m * 2, 1); } R(g, d, X, y - 24, 1, 31); }
      palm(g, w * .06, y + 6, 62, "#5a4038", s > .2 ? "#3f8f52" : "#26463f"); palm(g, w * .95, y + 8, 74, "#5a4038", s > .2 ? "#3f8f52" : "#26463f");
    },
    glow(g, w, _h, y, e, l) {
      waves(g, w, y - 16, y + 1, l.t, sunHeight(e) > .2 ? "#a7dbe0" : "#8a7fae", "#fff1d6"); R(g, "#f4e9d8", 0, y + 1 + Math.sin(l.t * .7) * 1.4, w, 1);
      const x = w * .54, f = y + 4; R(g, "#4b2f28", x - 9, f, 19, 3); R(g, "#6b4434", x - 6, f - 2, 13, 2);
      for (let i = 0; i < 9; i++) { const q = Math.sin(l.t * 7 + i * 2.1) * 2 + l.bass * 7, hh = (9 - Math.abs(i - 4) * 1.8) * 1.7 + q; R(g, "#ff7a3a", x - 8 + i * 2, f - hh, 2, hh); R(g, "#ffb84a", x - 8 + i * 2, f - hh * .62, 2, hh * .62); if (Math.abs(i - 4) < 3) R(g, "#fff0b8", x - 8 + i * 2, f - hh * .3, 2, hh * .3); }
      for (let i = 0; i < 7; i++) { const a = (l.t * .5 + i / 7) % 1; R(g, "#ffb84a", x + Math.sin(i * 5 + a * 6) * 7, f - 18 - a * 34, 1, 1); }
      bulbs(w, 24, 13, 3, (bx, by, i) => R(g, i % 2 ? "#ffd98a" : "#fff2cc", bx, by, 2, 3), (bx, by) => R(g, "#2a2030", bx, by, 1, 1));
    },
  },
  rooftop: {
    wall: .46, dark: "#46406e", lamps: ["#ff7ac0", "#6fd3ff", "#ffd36b"], party: 21.5, outside: true,
    back(g, w, h, y, e) {
      sky(g, w, y, e); const s = sunHeight(e), r = dice(21);
      for (const [far, c, min, max] of [[1, s > .2 ? "#93aac6" : "#38346a", 26, 62], [0, s > .2 ? "#6d83a5" : "#26234f", 16, 50]] as const) for (let x = -4; x < w;) { const bw = 13 + r() * 20, bh = min + r() * max; R(g, c, x, y - bh, bw, bh); if (r() > .7) R(g, c, x + bw / 2, y - bh - 9, 1, 9); for (let j = 4; j < bh - 3; j += 5) for (let i = 2; i < bw - 3; i += 4) if (r() > (s > .2 ? .82 : .52)) R(g, s > .2 ? "#c9dbe9" : r() > .25 ? "#ffd98a" : "#8fd8ff", x + i, y - bh + j, 2, far ? 1 : 2); x += bw + (r() > .6 ? 3 : 0); }
      const t = w * .16; R(g, "#6b4a3a", t, y - 66, 26, 24); R(g, "#543827", t + 19, y - 66, 7, 24); for (let i = 0; i < 7; i++) R(g, "#3f2b25", t + i * 2 - 1, y - 67 - i, 28 - i * 4, 1); R(g, "#8d8378", t, y - 58, 26, 1); R(g, "#8d8378", t, y - 48, 26, 1); for (const k of [1, 12, 23]) R(g, "#3f2b25", t + k, y - 42, 2, 42);
      const b = w * .68, bw = w * .2; R(g, "#5a3b2f", b, y - 23, bw, 23); for (let i = 0; i < bw; i += 5) R(g, "#6e4a3a", b + i, y - 21, 3, 21); R(g, "#d9b98a", b - 2, y - 25, bw + 4, 3); R(g, "#3a2a2a", b + 2, y - 50, 2, 26); R(g, "#3a2a2a", b + bw - 4, y - 50, 2, 26); for (let i = 0; i < bw + 6; i += 8) R(g, (i / 8) % 2 ? "#f4e9d8" : "#e05d6a", b - 3 + i, y - 55, 8, 6); ["#59c98c", "#e8b93f", "#c8433f", "#8fd8ff", "#e9e2d0"].forEach((c, i) => { R(g, c, b + 9 + i * 7, y - 33, 3, 8); R(g, c, b + 10 + i * 7, y - 36, 1, 3); });
      R(g, "#b8c6d4", 0, y - 17, w * .67, 1); for (let x = 0; x < w * .67; x += 34) R(g, "#8c98a8", x, y - 17, 2, 17); g.globalAlpha = .16; R(g, "#cfe8f2", 0, y - 16, w * .67, 16); g.globalAlpha = 1;
      floor(g, w, h, y, "#8a6a58", "#63493f", "#523b35", 9);
      for (const x of [w * .03, w * .6]) { R(g, "#b5b0a6", x, y - 8, 20, 11); ball(g, "#3f7f4f", x + 10, y - 13, 8); ball(g, "#58a062", x + 7, y - 15, 5); }
    },
    glow(g, w, _h, _y, _e, l) {
      bulbs(w, 20, 17, 3, (x, y, i) => R(g, (i + Math.floor(l.beat / 2)) % 4 ? "#ffe2a0" : "#fff8e2", x, y, 3, 3), (x, y) => R(g, "#201a30", x, y, 1, 1));
      bulbs(w, 36, 12, 4, (x, y) => R(g, "#ffd98a", x, y, 2, 3), (x, y) => R(g, "#201a30", x, y, 1, 1));
    },
  },
  festival: {
    wall: .37, dark: "#4b4180", lamps: ["#ff4fa3", "#4fd8ff", "#ffe14f", "#7dff9b"], party: 22, outside: true,
    back(g, w, h, y, e) {
      sky(g, w, y, e); const s = sunHeight(e), hill = s > .2 ? "#5f9a62" : "#2c2a58"; for (let x = 0; x < w; x++) { const a = 13 + Math.sin(x * .017 + 1) * 9 + Math.sin(x * .05) * 3; R(g, hill, x, y - a, 1, a); }
      const f = w * .8, fy = y - 42; for (let k = 0; k < 90; k++) R(g, "#8a86b8", f + Math.cos(k / 90 * 6.283) * 33, fy + Math.sin(k / 90 * 6.283) * 33, 2, 2); for (let j = 0; j < 42; j++) { R(g, "#6d6a9c", f - j * .42, fy + j, 2, 1); R(g, "#6d6a9c", f + j * .42, fy + j, 2, 1); }
      for (const [x, c] of [[.06, "#e05d6a"], [.17, "#ffb13b"], [.28, "#3bc9b0"], [.58, "#e86aa6"]] as const) { const X = w * x, W = 38; for (let j = 0; j < 14; j++) R(g, j % 2 ? c : blend(c, "#ffffff", .1), X + W / 2 - (j + 2) * 1.35, y - 30 + j, (j + 2) * 2.7, 1); for (let i = 0; i < W; i += 6) R(g, (i / 6) % 2 ? c : "#f4e9d8", X + i, y - 16, 6, 4); R(g, "#4a3b4a", X + 2, y - 12, W - 4, 12); R(g, "#ffd98a", X + 7, y - 10, W - 14, 7); }
      weave(g, 0, y, w, h - y, s > .2 ? ["#6fa858", "#5a8f4c"] : ["#57785a", "#41604e"]); const r = dice(5); for (let i = 0; i < w * 1.8; i++) R(g, r() > .5 ? "#3d5a45" : "#7da868", r() * w, y + 3 + r() * (h - y), 1, 1 + r() * 2);
      for (let x = 0; x < w; x += 4) if (r() > .25) { const q = 3 + r() * 4; R(g, r() > .8 ? "#5b4a78" : "#2b2648", x, y - q, 3, q + 2); } // more people, far away
      for (const x of [.12, .36, .47, .66]) { const X = w * x; R(g, "#c9bfd6", X, y - 50, 1, 52); }
    },
    glow(g, w, _h, y, _e, l) {
      const f = w * .8, fy = y - 42, a = l.t * .22; for (let k = 0; k < 10; k++) { const q = a + k * .6283; for (let j = 4; j < 32; j += 4) R(g, (k + Math.floor(l.beat)) % 2 ? "#6b5fd0" : "#ff4fa3", f + Math.cos(q) * j, fy + Math.sin(q) * j, 1, 1); R(g, ["#ffe14f", "#4fd8ff", "#ff4fa3", "#7dff9b"][k % 4], f + Math.cos(q) * 33 - 2, fy + Math.sin(q) * 33, 5, 4); }
      [.12, .36, .47, .66].forEach((x, i) => { const X = w * x + 1, c = ["#ffb13b", "#e86aa6", "#4fd8ff", "#7dff9b"][i]; for (let k = 0; k < 16; k++) R(g, c, X + k, y - 50 + Math.sin(l.t * 3 + k * .4 + i) * 1.6, 1, 9); });
    },
  },
  "house-party": {
    wall: .43, dark: "#5a4a6e", lamps: ["#ff7ac0", "#8f7dff", "#ffb13b"], party: 23.5, outside: false,
    back(g, w, h, y, e) {
      R(g, "#b8836b", 0, 0, w, y); for (let x = 0; x < w; x += 16) { R(g, "#aa7661", x, 0, 8, y); for (let j = 6; j < y; j += 15) { R(g, "#cf9d80", x + 3, j + (x / 16 % 2) * 7, 2, 4); R(g, "#cf9d80", x + 2, j + 1 + (x / 16 % 2) * 7, 4, 2); } }
      R(g, "#efe3cf", 0, 0, w, 4); R(g, "#efe3cf", 0, y - 7, w, 7); R(g, "#cdbba2", 0, y - 7, w, 1);
      const wx = w * .1, ww = 62; const o = document.createElement("canvas"); o.width = ww; o.height = 44; const s = o.getContext("2d")!; sky(s, ww, 44, e); R(s, "#2a3a34", 0, 34, ww, 10); ball(s, "#2a3a34", 12, 32, 9); ball(s, "#2a3a34", 48, 34, 7); g.drawImage(o, Math.round(wx), 20);
      R(g, "#efe3cf", wx - 3, 17, ww + 6, 3); R(g, "#efe3cf", wx - 3, 64, ww + 6, 4); R(g, "#efe3cf", wx - 3, 17, 3, 48); R(g, "#efe3cf", wx + ww, 17, 3, 48); R(g, "#efe3cf", wx + ww / 2 - 1, 17, 2, 48); R(g, "#7a4e78", wx - 13, 13, 13, 66); R(g, "#7a4e78", wx + ww, 13, 13, 66); for (let k = 0; k < 13; k += 4) { R(g, "#5e3a60", wx - 13 + k, 13, 1, 66); R(g, "#5e3a60", wx + ww + k, 13, 1, 66); } R(g, "#d8b36a", wx - 17, 11, ww + 34, 2);
      const d = w * .74, dw = 50; R(g, "#efe3cf", d - 4, y - 78, dw + 8, 78); R(g, "#e6d7a8", d, y - 74, dw, 74); tiles(g, d, y - 40, dw, 24, 6, 6, "#a8cfc4", "#8fb5ab", 2, .06); R(g, "#dfe4e4", d + 27, y - 62, 18, 62); R(g, "#b8bfc2", d + 41, y - 62, 4, 62); R(g, "#8d9498", d + 27, y - 42, 18, 1); R(g, "#6b6f74", d + 38, y - 54, 1, 7); R(g, "#6b6f74", d + 38, y - 37, 1, 12); for (const [a, b, c] of [[30, 58, "#e05d6a"], [34, 52, "#ffd84a"], [31, 33, "#3c6fb0"]] as const) R(g, c, d + a, y - b, 3, 3); R(g, "#9a6b4a", d, y - 18, 25, 18); R(g, "#d9c7a8", d, y - 20, 26, 3);
      const b = w * .56; R(g, "#6e4a36", b, y - 62, 36, 62); for (let j = 0; j < 4; j++) { R(g, "#472e24", b + 2, y - 60 + j * 15, 32, 12); const r = dice(j + 9); for (let x = 3; x < 32;) { const q = 2 + Math.floor(r() * 3), bh = 7 + Math.floor(r() * 4); if (x + q < 34) R(g, ["#c8433f", "#3c6fb0", "#e8b93f", "#5f9e52", "#e9e2d0", "#6a53a6"][Math.floor(r() * 6)], b + x, y - 48 + j * 15 - bh, q, bh); x += q + (r() > .85 ? 3 : 0); } }
      const c = w * .28; R(g, "#c2605a", c, y - 27, 76, 16); for (let i = 0; i < 3; i++) R(g, "#d67a6e", c + 4 + i * 23, y - 15, 22, 8); R(g, "#9c4a4a", c - 3, y - 18, 7, 18); R(g, "#9c4a4a", c + 72, y - 18, 7, 18); R(g, "#f0c25a", c + 10, y - 24, 11, 9); R(g, "#3f8f8a", c + 54, y - 24, 11, 9);
      [["#3bc9b0", "#ffb13b"], ["#e86aa6", "#2b3352"], ["#ffd84a", "#c8433f"]].forEach(([a, z], i) => { const X = c + 2 + i * 26; R(g, "#2a2430", X - 1, 26, 20, 26); R(g, a, X, 27, 18, 24); i === 0 ? ball(g, z, X + 9, 38, 6) : i === 1 ? R(g, z, X + 4, 32, 10, 14) : [0, 1, 2].forEach((k) => R(g, z, X + 3, 31 + k * 6, 12, 3)); });
      R(g, "#2a2430", w * .53, y - 52, 2, 52); R(g, "#ffe2a0", w * .53 - 7, y - 64, 16, 12); R(g, "#2a2430", w * .53 - 5, y - 2, 12, 2);
      floor(g, w, h, y, "#a8744c", "#7f5438", "#6a452f", 8); g.globalAlpha = .5; for (let j = 0; j < 30; j++) R(g, j % 6 < 3 ? "#4d7a86" : "#c25a55", w / 2 - (90 + j * 2.2), y + 14 + j, (90 + j * 2.2) * 2, 1); g.globalAlpha = 1;
    },
    glow(g, w, h, y, _e, l) {
      const x = w / 2, q = 10; R(g, "#8d8b98", x, 0, 1, 14); ball(g, "#8f93ad", x, 24, q); for (let j = -q; j < q; j += 3) for (let i = -q; i < q; i += 3) if (i * i + j * j < q * q - 8) { const s = Math.sin(i * 1.3 + j * 2.1 + l.t * 2); R(g, s > .5 ? "#ffffff" : s > 0 ? "#c9cfe8" : "#6d7192", x + i, 24 + j, 2, 2); }
      if (l.energy > .08) for (let i = 0; i < 46; i++) { const a = i * 2.4 + l.t * .16, d = 30 + (i * 37 % 100) / 100 * w * .5, X = x + Math.cos(a) * d, Y = 40 + Math.abs(Math.sin(a * 1.3)) * h * .7; if (Y < y || i % 3 === 0) { g.globalAlpha = .55; R(g, ["#fff6dc", "#ffb6dc", "#bfe4ff"][i % 3], X, Y, 3, 2); g.globalAlpha = 1; } }
    },
  },
  "ski-lodge": {
    wall: .44, dark: "#5c4560", lamps: ["#ffb13b", "#ff7a4a", "#8fd8ff"], party: 20, outside: false,
    back(g, w, h, y, e) {
      for (let j = 0; j < y; j += 9) { R(g, "#94613d", 0, j, w, 9); R(g, "#b07a4e", 0, j + 1, w, 2); R(g, "#6b432b", 0, j + 8, w, 1); }
      const ww = Math.round(w * .4), wx = Math.round(w / 2 - ww / 2), wh = 72, o = document.createElement("canvas"); o.width = ww; o.height = wh; const s = o.getContext("2d")!; sky(s, ww, wh, e); const d = sunHeight(e) > .1;
      for (const [k, c, cap, base, a] of [[.011, d ? "#8fa6c4" : "#3d4478", d ? "#ffffff" : "#aab4e0", 34, 1.3], [.02, d ? "#6b86ab" : "#2a3060", d ? "#eef5fb" : "#8790c8", 50, 4]] as const) for (let x = 0; x < ww; x++) { const p = Math.abs(((x * k * 1.7 + a) % 1) - .5) * 2, q = Math.abs(((x * k * 4 + a) % 1) - .5), top = base - 26 * (1 - p) + q * 7; R(s, c, x, top, 1, wh); R(s, cap, x, top, 1, 5 + q * 9 + (1 - p) * 7); }
      R(s, d ? "#eef5fb" : "#8b94cc", 0, 61, ww, 11); for (let x = 4; x < ww; x += 17) for (let k = 0; k < 15; k++) R(s, k % 4 === 3 ? (d ? "#ffffff" : "#aab4e0") : "#24443f", x - k * .32, 50 + k, k * .64 + 1, 1);
      g.drawImage(o, wx, y - 90); R(g, "#6b432b", wx - 5, y - 95, ww + 10, 5); R(g, "#6b432b", wx - 5, y - 18, ww + 10, 5); for (let k = 0; k <= 3; k++) R(g, "#6b432b", wx - 5 + k * (ww + 5) / 3, y - 95, 5, 80);
      for (let k = 0; k < 7; k++) { R(g, "#5a3826", w / 2 - k * w * .09 - 6, k * 4 - 6, w * .09 + 7, 6); R(g, "#5a3826", w / 2 + k * w * .09 - 1, k * 4 - 6, w * .09 + 7, 6); }
      const f = w * .1; tiles(g, f, 26, 54, y - 26, 11, 8, "#8d8a90", "#5b5860", 12, .22); R(g, "#1d1418", f + 11, y - 32, 32, 32); R(g, "#6b432b", f - 4, y - 42, 62, 5); R(g, "#c8433f", f + 5, y - 37, 6, 9); R(g, "#ffffff", f + 5, y - 37, 6, 2); R(g, "#3f8f52", f + 44, y - 37, 6, 9); R(g, "#ffffff", f + 44, y - 37, 6, 2);
      const k = w * .82; for (const [a, c] of [[0, "#e05d6a"], [6, "#e05d6a"], [16, "#3bc9b0"], [22, "#3bc9b0"]] as const) { R(g, c, k + a, y - 58, 4, 58); R(g, blend(c, "#ffffff", .4), k + a, y - 60, 3, 3); R(g, "#2a2430", k + a, y - 26, 4, 6); } R(g, "#ffb13b", k + 34, y - 48, 15, 46); R(g, "#ffd98a", k + 36, y - 50, 11, 3); R(g, "#2a2430", k + 34, y - 34, 15, 4); R(g, "#2a2430", k + 34, y - 18, 15, 4);
      floor(g, w, h, y, "#8a5c3c", "#6b4530", "#583725", 7);
    },
    glow(g, w, _h, y, e, l) {
      const x = w * .1 + 27, f = y - 3; R(g, "#4b2f28", x - 12, f, 24, 3); for (let i = 0; i < 11; i++) { const hh = (10 - Math.abs(i - 5) * 1.6) * 1.8 + Math.sin(l.t * 6 + i * 2.3) * 2 + l.bass * 5; R(g, "#ff7a3a", x - 11 + i * 2, f - hh, 2, hh); R(g, "#ffc85a", x - 11 + i * 2, f - hh * .55, 2, hh * .55); }
      const ww = w * .4, wx = w / 2 - ww / 2, n = 26; for (let i = 0; i < n; i++) { const a = (l.t * (.06 + (i % 5) * .012) + i * .137) % 1; R(g, "#ffffff", wx + ((i * 71 + Math.sin(l.t + i) * 5) % ww + ww) % ww, y - 88 + a * 66, 1 + (i % 2), 1 + (i % 2)); }
      void e; for (const X of [w * .3, w * .7]) { R(g, "#3a2a2a", X, 0, 1, 30); R(g, "#6b432b", X - 13, 30, 27, 2); for (const d of [-12, 0, 11]) { R(g, "#f4e9d8", X + d, 25, 2, 5); R(g, "#ffe08a", X + d, 22 + Math.round(Math.sin(l.t * 8 + d) * .5), 2, 3); } }
    },
  },
  pool: {
    wall: .4, dark: "#514a82", lamps: ["#3be0d0", "#ff7ac0", "#ffe14f"], party: 20.6, outside: true,
    back(g, w, h, y, e) {
      sky(g, w, y, e); const s = sunHeight(e), day = s > .2;
      palm(g, w * .04, y, 76, "#5a4038", day ? "#3f8f52" : "#234a48"); palm(g, w * .93, y, 66, "#5a4038", day ? "#3f8f52" : "#234a48"); palm(g, w * .66, y - 30, 46, "#5a4038", day ? "#4a9c5a" : "#2b5650");
      const b = w * .14, bw = w * .5; R(g, "#efe6da", b, y - 60, bw, 8); R(g, "#cfc3b4", b, y - 53, bw, 2); R(g, "#e6d9c9", b + 8, y - 51, bw - 16, 43); R(g, "#cbbba6", b + bw - 44, y - 51, 36, 43); R(g, day ? "#9cc9dc" : "#ffdb93", b + 16, y - 46, bw - 70, 36); for (let i = 0; i < 5; i++) R(g, "#5b5560", b + 16 + i * (bw - 72) / 4, y - 46, 2, 36); R(g, "#7a5a48", b + bw - 32, y - 38, 13, 30); R(g, "#e86aa6", b + 26, y - 21, 26, 7); R(g, "#3f8f8a", b + bw * .4, y - 31, 9, 17);
      for (let x = 0; x < w; x += 9) { const q = 6 + Math.sin(x) * 2; ball(g, day ? "#4a9c5a" : "#2a5a50", x, y - 6, Math.round(q)); }
      weave(g, 0, y - 4, w, h - y + 4, ["#e9ddc9", "#cdbda6"]); const px = w * .2, pw = w * .6; R(g, "#ffffff", px - 5, y + 1, pw + 10, 27); weave(g, px, y + 3, pw, 23, ["#2ea8c4", "#4fcbd8"]);
      for (const [x, c] of [[.05, "#ffb13b"], [.86, "#3bc9b0"]] as const) { const X = w * x; R(g, "#ffffff", X, y + 8, 34, 4); R(g, c, X + 2, y + 5, 30, 3); R(g, "#ffffff", X + 26, y - 1, 9, 6); R(g, "#c9bba8", X + 3, y + 12, 2, 5); R(g, "#c9bba8", X + 29, y + 12, 2, 5); R(g, "#8d8378", X + 12, y - 30, 2, 38); for (let j = 0; j < 9; j++) for (let i = 0; i < 4; i++) R(g, i % 2 ? c : "#ffffff", X + 13 - (j * 2.3 + 3) + i * (j * 1.15 + 1.5), y - 38 + j, j * 1.15 + 2, 1); }
    },
    glow(g, w, _h, y, _e, l) {
      const px = w * .2, pw = w * .6; for (let j = y + 5; j < y + 25; j += 3) for (let x = px + 2; x < px + pw - 9; x += 15) { const s = Math.sin(x * .2 + j + l.t * 1.8); if (s > .2) R(g, "#a8f3f0", x + s * 5, j, 3 + s * 5, 1); }
      const f = px + pw * (.7 + Math.sin(l.t * .12) * .12), b = Math.sin(l.t * 1.4); for (let j = 0; j < 5; j++) R(g, j < 2 ? "#ff9fc4" : "#e86aa6", f - 10 + j, y + 11 + j + b, 24 - j * 2, 1); for (let j = 0; j < 12; j++) R(g, "#ff9fc4", f - 9 + (j < 3 ? j - 3 : 0), y + 1 + j + b, 3, 1); R(g, "#ffffff", f - 13, y + 2 + b, 2, 2); R(g, "#2a2430", f - 14, y + 3 + b, 1, 1);
      bulbs(w, 18, 14, 3, (x, yy, i) => R(g, ["#ffe14f", "#ff7ac0", "#3be0d0"][i % 3], x, yy, 3, 3), (x, yy) => R(g, "#201a30", x, yy, 1, 1));
    },
  },
};
Object.assign(VENUES, MORE);
export const nightness = (e: Env) => clamp(.62 - sunHeight(e) * 1.5);
