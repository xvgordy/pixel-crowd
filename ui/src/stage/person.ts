/** Draws one dancer: facing you, from the side or from behind. Measured on a grid 16 wide and 32 tall, then fitted to any height in whole pixels. */
import { type Extra, behind, bodyOf, feet, headOf, held, legsOf, sheet } from "./outfits";
import { type G, blend, dice } from "./px";

export type Arm = "down" | "half" | "up" | "out" | "clap" | "phone" | "cup" | "wave" | "thumb";
export type Turn = "" | "left" | "right" | "away";
/** `stride` is how far apart the legs are, seen from the side. */
export type Pose = { turn?: Turn; stride?: number; dx: number; dy: number; low: number; hx: number; hy: number; l: number; r: number; al: Arm; ar: Arm; eyes: "open" | "shut" | "wide"; mouth: "flat" | "smile" | "open" | "sad" };
export type Look = { skin: string; hair: string; cut: number; top: string; legs: string; shoes: string; kind: number; id?: string; wide?: number } & Extra;
export type Glow = { x: number; y: number; w: number; h: number; c: string }[];

const SKIN = ["#f3c9a5", "#e2a97e", "#c98a5e", "#a5683f", "#7d4a2d", "#5b3521", "#f7d7bd"];
const HAIR = ["#1d1420", "#3a2318", "#5d3a1e", "#8a5a2b", "#c9974a", "#e8cf86", "#7a2f2a", "#2c2f55", "#c2478a", "#3f8f8a"];
const TOPS = ["#c8433f", "#e0793a", "#e8b93f", "#5f9e52", "#3b8f8c", "#3c6fb0", "#6a53a6", "#b34f8c", "#e9e2d0", "#3b3a4a", "#8a8f9c", "#7a3b46", "#24505c", "#dd8f8f"];
const LEGS = ["#2b3352", "#3d4668", "#23212e", "#4b4038", "#6b6356", "#38455a"];

export function anyone(seed: number): Look {
  const r = dice(seed * 7919 + 13), p = <T,>(a: T[]) => a[Math.floor(r() * a.length) % a.length];
  return { skin: p(SKIN), hair: p(HAIR), cut: Math.floor(r() * 6), top: p(TOPS), legs: p(LEGS), shoes: r() > .5 ? "#e8e2d4" : "#1c1a22", kind: Math.floor(r() * 5) };
}

const L = (skin: number, hair: string, cut: number, top: string, legs: string, shoes: string, kind = 0): Look => ({ skin: SKIN[skin], hair, cut, top, legs, shoes, kind });
export const KNOWN: Record<string, Look> = {
  rail: L(1, "#1d1420", 0, "#23212e", "#2b3352", "#c8433f"), purist: L(4, "#1d1420", 3, "#d9b35a", "#4b4038", "#e8e2d4"), birthday: L(0, "#8a5a2b", 2, "#e86aa6", "#e9e2d0", "#e86aa6"),
  bedroom: L(2, "#1d1420", 1, "#4a5568", "#23212e", "#e8e2d4"), drinks: L(6, "#5d3a1e", 1, "#5b7fa6", "#6b6356", "#4b4038"), dad: L(6, "#b9b3ab", 4, "#7b8f6a", "#6b6356", "#4b3a2c"),
  surfer: L(1, "#e8cf86", 2, "#3fa7a3", "#e0793a", "#c98a5e"), raver: L(0, "#59d98c", 5, "#23212e", "#6a53a6", "#e8e2d4"), critic: L(3, "#1d1420", 3, "#1f1d26", "#23212e", "#1c1a22"),
  crew: L(2, "#3a2318", 1, "#f2c230", "#2b3352", "#e8e2d4"), shuffler: L(5, "#1d1420", 5, "#d14b3c", "#d14b3c", "#ffffff"), couple: L(1, "#7a2f2a", 2, "#8fb7d9", "#e9e2d0", "#c8433f"),
  newbie: L(6, "#c9974a", 1, "#7fc0a0", "#3d4668", "#e8e2d4"), "night-nurse": L(3, "#3a2318", 5, "#3fa3b5", "#3fa3b5", "#e8e2d4"),
};
for (const [id, l] of Object.entries(KNOWN)) l.id = id;

const cache = new Map<string, string>();
const dark = (c: string, t = .28) => { const k = c + t; let v = cache.get(k); if (!v) cache.set(k, (v = blend(c, "#120c1e", t))); return v; };
const lite = (c: string) => { const k = c + "l"; let v = cache.get(k); if (!v) cache.set(k, (v = blend(c, "#ffffff", .28))); return v; };

/** x is the middle, y the feet, h the height. Returns where the top of the head is. */
export function person(g: G, x: number, y: number, h: number, k: Look, p: Pose, glow: Glow, t = 0, beat = 0, dim: (c: string) => string = (c) => c): number {
  const u = h / 32, big = h > 34, w = k.wide ?? 1;
  const ox = x + p.dx * u, drop = p.low * 7, by = y - p.dy * u;
  const F = (c: string, ax: number, ay: number, aw: number, ah: number) => {
    const x0 = Math.round(ox + ax * u * w), x1 = Math.round(ox + (ax + aw) * u * w), y0 = Math.round(by + (ay + drop) * u), y1 = Math.round(by + (ay + ah + drop) * u);
    g.fillStyle = c; g.fillRect(x0, y0, Math.max(1, x1 - x0), Math.max(1, y1 - y0));
  };
  const shine = (ax: number, ay: number, aw: number, ah: number, c: string) => glow.push({ x: Math.round(ox + ax * u), y: Math.round(by + (ay + drop) * u), w: Math.max(1, Math.round(aw * u)), h: Math.max(1, Math.round(ah * u)), c }), seed = k.hair.charCodeAt(2) + k.top.charCodeAt(3);
  const s1 = p.turn === "right" ? 1 : p.turn === "left" ? -1 : 0, gone = p.turn === "away", step = (p.stride ?? 0) * s1 * 3.5;
  const at = (side: number, more = 0) => (s1 ? -1.9 - more / 2 - side * step - side * .5 * s1 : side < 0 ? -4.2 - more : .4);
  behind(k, F);
  // legs do not sink with the body, they fold
  const leg = (side: number, lift: number) => {
    const x0 = Math.round(ox + at(side) * u * w - p.low * side * -1.5 * u), ww = Math.max(1, Math.round(3.8 * u * w)), top = Math.round(by + (-11.5 + drop) * u), bot = Math.round(y - p.dy * u - lift * u);
    g.fillStyle = side < 0 ? k.legs : dark(k.legs, .2);
    if (s1 && Math.abs(step) > .6) { const knee = Math.round(top + (bot - top) * .45), hip = Math.round(ox + (-1.9 - side * step * .35) * u * w); g.fillRect(Math.min(hip, x0 + (x0 < hip ? 1 : 0)), top, ww + Math.min(2, Math.abs(hip - x0)), Math.max(1, knee - top)); g.fillRect(x0, knee, ww, Math.max(1, bot - knee)); } // the thigh starts at the hip, the foot is ahead or behind
    else g.fillRect(x0, top, ww, Math.max(1, bot - top));
    g.fillStyle = k.shoes; const sh = Math.max(1, Math.round(1.7 * u)); g.fillRect(x0 - (s1 ? (s1 < 0 ? 1 : 0) : side < 0 ? 1 : 0), bot - sh, ww + 1, sh);
  };
  leg(-1, p.l); leg(1, p.r);
  if (k.leg) feet(k, (side, c, up, hh, more) => { const lift = side < 0 ? p.l : p.r, x0 = Math.round(ox + at(side, more) * u * w - p.low * side * -1.5 * u), y1 = Math.round(y - p.dy * u - lift * u - up * u), hh2 = Math.max(1, Math.round(hh * u)); g.fillStyle = side < 0 ? c : dark(c, .16); g.fillRect(x0, y1 - hh2, Math.max(1, Math.round((3.8 + more) * u)), hh2); });

  const arm = (side: number, a: Arm) => {
    const s = side, X = (v: number, ww: number) => (s < 0 ? -v - ww : v), sleeve = k.kind === 1 || k.body === "tank" || k.body === "ring" || k.body === "towel" ? k.skin : dark(k.top, s > 0 ? .3 : .12), skin = k.skin;
    if (a === "down") { F(sleeve, X(4.6, 2.2), -20.6, 2.2, 5); F(skin, X(4.9, 1.9), -15.6, 1.9, 5); }
    else if (a === "half") { F(sleeve, X(4.6, 2.2), -20.6, 2.2, 5.4); F(skin, X(5.4, 2), -17.4, 2, 2.4); F(skin, X(6.2, 2), -21, 2, 4.4); }
    else if (a === "out") { F(sleeve, X(4.6, 4), -20.4, 4, 2.2); F(skin, X(8.4, 3.6), -21.4, 3.6, 2.1); }
    else if (a === "clap") { F(sleeve, X(4.6, 2.2), -20.6, 2.2, 5); F(skin, X(.2, 4.6), -17.6, 4.6, 2); F(skin, X(0, 1.6), -20.4, 1.6, 3.2); }
    else if (a === "thumb") { F(sleeve, X(4.6, 2.2), -20.6, 2.2, 5); F(skin, X(5.2, 4), -17.8, 4, 2); F(skin, X(8, 2.8), -19, 2.8, 2.8); F(skin, X(8.8, 1.2), -16.4, 1.2, 2.8); }
    else if (a === "cup") { F(sleeve, X(4.6, 2.2), -20.6, 2.2, 5); F(skin, X(5, 2.8), -17, 2.8, 2); F("#d9423c", X(5.6, 2.8), -20.6, 2.8, 3.6); F("#ffffff", X(5.6, 2.8), -21, 2.8, .8); }
    else if (a === "phone") {
      F(sleeve, X(4.6, 2.2), -23.4, 2.2, 5); F(skin, X(4.8, 1.9), -29, 1.9, 6); F("#15131c", X(4.2, 3.2), -33.4, 3.2, 5);
      glow.push({ x: Math.round(ox + X(4.7, 2.2) * u * w), y: Math.round(by + (-32.6 + drop) * u), w: Math.max(1, Math.round(2.2 * u)), h: Math.max(1, Math.round(3.2 * u)), c: "#bfe4ff" });
    } else { const t = a === "wave" ? 2 : .6; F(sleeve, X(4.6, 2.3), -24.4, 2.3, 6); F(skin, X(4.6 + t * .5, 2), -29.6, 2, 5.6); F(lite(skin), X(4.4 + t, 2.4), -32, 2.4, 2.6); }
  };
  const back = (a: Arm) => a === "down" || a === "out";
  /** From the side: a bent arm that swings against the legs, held out in front, or up in the air. */
  const swing = (near: boolean) => {
    const a = near ? p.al : p.ar, bare = k.kind === 1 || k.body === "tank" || k.body === "ring" || k.body === "towel", sleeve = bare ? dark(k.skin, near ? .08 : .3) : dark(k.top, near ? .16 : .4), skin = near ? k.skin : dark(k.skin, .25), sw = (near ? -1 : 1) * step * .55, X = (v: number, ww: number) => (s1 < 0 ? -v - ww : v);
    if (a === "up" || a === "wave" || a === "phone") { F(sleeve, X(near ? -3.4 : 1.4, 2.3), -24.2, 2.3, 5.6); F(skin, X(near ? -3.8 : 2, 2), -30.4, 2, 6.4); F(skin, X(near ? -4 : 2.2, 2.2), -33, 2.2, 2.8); if (a === "phone") shine(X(near ? -4 : 2, 2.4), -35.6, 2.4, 3.4, "#bfe4ff"); }
    else if (a === "out" || a === "clap") { const yy = near ? -19.6 : -20.8; F(sleeve, X(-.6, 4), yy, 4, 2.3); F(skin, X(3.4, 4.4), yy + .1, 4.4, 2); }
    else if (a === "down" && !p.stride) { F(sleeve, -1.1, -20.4, 2.3, 5); F(skin, -.9, -15.4, 1.9, 4.6); }
    else { F(sleeve, -1.2 + sw, -20.4, 2.4, 4.8); F(skin, X(.1, 3.6) + sw, -16.8, 3.6, 1.9); F(skin, X(2.4, 1.9) + sw, -19, 1.9, 2.6); }
  };
  if (s1) swing(false);
  else { if (back(p.al)) arm(-1, p.al); if (back(p.ar)) arm(1, p.ar); }

  // body
  if (s1) { F(k.top, -3.5, -21, 7, 10.2); F(dark(k.top), s1 > 0 ? -3.5 : 1.7, -21, 1.8, 10.2); } else { F(k.top, -4.6, -21, 9.2, 10.2); F(dark(k.top), 2.4, -21, 2.2, 10.2); }
  if (s1) { if (k.kind === 2) { F(lite(k.top), -3.5, -18, 7, 1.2); F(lite(k.top), -3.5, -15.2, 7, 1.2); } }
  else if (k.kind === 2) { F(lite(k.top), -4.6, -18, 7, 1.2); F(lite(k.top), -4.6, -15.2, 7, 1.2); }
  else if (gone) { if (k.kind === 3) F(lite(k.top), -3, -18.6, 6, 4.6); }
  else if (k.kind === 3) F(lite(k.top), -1.8, -18.6, 3.4, 3);
  else if (k.kind === 4) { F(dark(k.top, .5), -.5, -21, 1, 10.2); F(k.id ? k.top : "#e9e2d0", -1.6, -21, 1.1, 4); }
  const B: typeof F = s1 ? (c, ax, ay, aw, ah) => { const a0 = Math.max(-3.9, ax * .8), a1 = Math.min(3.9, (ax + aw) * .8); if (a1 > a0) F(c, a0, ay, a1 - a0, ah); } : gone ? (c, ax, ay, aw, ah) => { if (aw >= 1.2 || ah > 8) F(c, ax, ay, aw, ah); } : F;
  legsOf(k, B); bodyOf(k, B, shine, t, seed);
  F(dark(k.skin, .22), -1.6, -22.6, 3.2, 2);

  // head
  const hx = p.hx, hy = p.hy, H = (c: string, ax: number, ay: number, aw: number, ah: number) => F(c, ax + hx, ay + hy, aw, ah);
  if (k.cut === 2 || k.cut === 3) H(dark(k.hair, .15), -4.8, -30, 9.6, k.cut === 2 ? 11 : 7.6);
  if (k.cut === 5) { H(dark(k.hair, .1), -1.6, -35, 3.4, 3.4); }
  H(k.skin, -3.9, -30.4, 7.8, 8.4); H(dark(k.skin, .16), 2.4, -29, 1.5, 7);
  if (!s1 && !gone) { H(k.skin, -4.6, -27, .8, 2); H(dark(k.skin, .16), 3.8, -27, .8, 2); }
  if (k.cut !== 4) { H(k.hair, -4.2, -31.8, 8.4, 2.8); H(k.hair, -4.2, -30, 1.4, k.cut === 0 ? 1.5 : 3.4); H(dark(k.hair, .2), 2.8, -30, 1.4, k.cut === 0 ? 1.5 : 3.4); if (k.cut === 1) H(k.hair, -3, -29.4, 3.6, 1.2); H(lite(k.hair), -2.4, -31.8, 2.6, .9); }
  else { H(k.hair, -4.4, -28.6, 1.2, 3.4); H(k.hair, 3.2, -28.6, 1.2, 3.4); H(lite(k.skin), -2, -30.4, 2.4, .9); }
  const ink = "#1a1018";
  /** Only what is on the side of the face that can be seen. */
  const E: typeof H = !s1 ? H : (c, ax, ay, aw, ah) => { if (ay < -29.4) return H(c, ax, ay, aw, ah); const a0 = s1 > 0 ? Math.max(ax, .2) : ax, a1 = s1 > 0 ? ax + aw : Math.min(ax + aw, -.2); if (a1 > a0) H(c, a0, ay, a1 - a0, ah); };
  const seen: typeof H = gone ? (c, ax, ay, aw, ah) => { if (ay + ah < -28.4) H(c, ax, ay, aw, ah); } : E, hush = gone ? () => {} : shine;
  if (gone) { if (k.cut === 4) { H(dark(k.skin, .08), -3.9, -30.4, 7.8, 8.4); H(k.hair, -4.2, -27.6, 8.4, 2.6); } else { H(k.hair, -4.2, -31, 8.4, k.cut === 2 ? 11 : k.cut === 0 ? 5 : 6.6); H(dark(k.hair, .2), 2.6, -30, 1.6, k.cut === 0 ? 4 : 5.6); if (k.cut !== 2) H(dark(k.skin, .2), -2, -23.6, 4, 1.6); } }
  else if (s1) {
    if (k.cut !== 4) { const ww = 4, x0 = s1 > 0 ? -4.2 : .2; H(k.hair, x0, -31, ww, k.cut === 2 ? 11 : k.cut === 0 ? 4 : 6.2); H(dark(k.hair, .2), s1 > 0 ? -4.2 : 2.8, -30, 1.4, k.cut === 0 ? 3 : 5.2); } H(dark(k.skin, .14), s1 > 0 ? -.6 : -.5, -27, 1.1, 2); // hair at the back, an ear
    H(k.skin, s1 > 0 ? 3.8 : -4.8, -26.4, 1, 1.5); // a nose
    if (h > 23) { const o = (v: number, ww: number) => (s1 > 0 ? v : -v - ww); if (p.eyes === "shut") H(ink, o(1.4, 1.9), -26.2, 1.9, .7); else { const e = p.eyes === "wide" ? 2.2 : 1.6; if (big) H("#ffffff", o(1.3, 1.9), -27.4, 1.9, e); H(ink, o(big ? 2.1 : 1.8, 1.1), -27.2, 1.1, e); } if (p.mouth === "open") H("#7c1f2c", o(1.8, 2), -25, 2, 2); else H(ink, o(2, 1.8), -24.2, 1.8, .7); }
  } else if (h > 23) {
    if (p.eyes === "shut") { H(ink, -2.6, -26.2, 1.9, .7); H(ink, .8, -26.2, 1.9, .7); }
    else { const e = p.eyes === "wide" ? 2.2 : 1.6; if (big) { H("#ffffff", -2.7, -27.4, 1.9, e); H("#ffffff", .8, -27.4, 1.9, e); H(ink, -2.1, -27.2, 1.1, e); H(ink, 1.2, -27.2, 1.1, e); } else { H(ink, -2.2, -27.2, 1.2, e); H(ink, 1.1, -27.2, 1.2, e); } }
    const m = p.mouth;
    if (m === "open") { H("#7c1f2c", -1.5, -25, 3, 2.2); if (big) H("#ffffff", -1.1, -25, 2.2, .7); }
    else if (m === "smile") { H(ink, -1.4, -24, 2.8, .8); if (big) { H(ink, -2.1, -24.7, .8, .8); H(ink, 1.3, -24.7, .8, .8); } }
    else if (m === "sad") { H(ink, -1.2, -24.4, 2.4, .8); if (big) { H(ink, -1.9, -23.7, .8, .8); H(ink, 1.1, -23.7, .8, .8); } }
    else H(ink, -1.2, -24.1, 2.2, .7);
  }
  if (k.id) props(k.id, B, seen, glow, hush, p);
  headOf(k, H, hush, hx, hy, t, seed, gone ? null : E);
  if (k.body === "ghost") sheet(H);
  if (s1) swing(true);
  else { if (!back(p.al)) arm(-1, p.al); if (!back(p.ar)) arm(1, p.ar); }
  if (k.carry) { const up = p.ar === "up" || p.ar === "wave"; held(g, k.carry, ox + (up ? 5.6 : 6.2) * u, by + ((up ? -31 : -15.5) + drop) * u, u, t, beat, glow, dim); }
  return by + (-33 + drop + hy) * u;
}

type D = (c: string, x: number, y: number, w: number, h: number) => void;
/** What makes each known person easy to spot. */
function props(id: string, F: D, H: D, _g: Glow, shine: (x: number, y: number, w: number, h: number, c: string) => void, p: Pose) {
  switch (id) {
    case "rail": H("#c8433f", -4.4, -32.6, 8.8, 3.2); H("#8f2a2a", -5.4, -29.6, 6.4, 1.1); F("#c8433f", -2.6, -18.8, 1.2, 4); F("#c8433f", -.6, -18.8, 1.2, 4); break;
    case "purist": F("#ffffff", -3, -21, .8, 4); F("#ffffff", 2.2, -21, .8, 4); H("#e8b93f", -4.8, -25.4, .9, 1.8); H("#e8b93f", 4, -25.4, .9, 1.8); break;
    case "birthday": H("#ffd84a", -3.4, -34, 6.8, 2.6); H("#ffd84a", -3.4, -35.6, 1.3, 1.8); H("#ffd84a", -.6, -36.2, 1.3, 2.4); H("#ffd84a", 2.1, -35.6, 1.3, 1.8); for (let i = 0; i < 6; i++) F("#fff6df", -4.4 + i * 1.4, -20.6 + i * 1.5, 1.8, 1.8); break;
    case "bedroom": F("#15131c", -3.6, -22.4, 7.2, 1.4); F("#3bc9b0", -4.8, -23, 1.8, 3); F("#3bc9b0", 3, -23, 1.8, 3); H("#15131c", -4.2, -32.4, 8.4, 2.4); break;
    case "drinks": F("#e9e2d0", -.5, -21, 1, 10); break;
    case "dad": H("#2a2430", -3, -27.8, 2.4, 2.4); H("#2a2430", .6, -27.8, 2.4, 2.4); H("#cfe4ee", -2.6, -27.4, 1.6, 1.5); H("#cfe4ee", 1, -27.4, 1.6, 1.5); F("#5b6d4c", -4.6, -21, 2, 10.2); F("#e9e2d0", -2.6, -21, 5, 10.2); H("#b9b3ab", -2.2, -25.2, 4.4, 1); F("#ffd84a", 5.6, -11.4, 1.6, 2.2); break;
    case "surfer": F("#f4e9d8", -5, -21.6, 10, 3); F("#e0793a", -5, -20.6, 10, .9); H("#e8cf86", -4.8, -22.4, 2, 4); H("#e8cf86", 2.8, -22.4, 2, 4); break;
    case "raver": { const up = p.al === "up"; H("#23212e", -4, -28.2, 8, 2.6); H("#8cf0ff", -3.4, -27.8, 6.8, 1.6); shine(-8.6, up ? -36 : -14, 1.3, 7, "#7dff9b"); shine(7.4, p.ar === "up" ? -36 : -14, 1.3, 7, "#ff7de9"); break; }
    case "critic": F("#1f1d26", -2.4, -23, 4.8, 2.4); H("#e9e2d0", -3, -27.8, 2.5, 2.4); H("#1a1018", -2.4, -27.2, 1.2, 1.2); H("#e9e2d0", .6, -27.8, 2.5, 2.4); H("#1a1018", 1.2, -27.2, 1.2, 1.2); F("#e9e2d0", 4, -16.4, 3.4, 4.4); break;
    case "crew": F("#c8433f", -4.6, -17.6, 9.2, 2.6); break;
    case "shuffler": F("#ffffff", -4.6, -21, .8, 10); F("#ffffff", 3.8, -21, .8, 10); H("#ffffff", -4.3, -30.2, 8.6, 1.2); break;
    case "couple": F("#c8433f", -3.4, -19.4, 1.8, 1.8); break;
    case "newbie": F("#c9704a", -4.6, -21, 1.4, 7); F("#c9704a", 3.2, -21, 1.4, 7); break;
    case "night-nurse": F("#ffffff", 1, -18.6, 2.4, 1.6); F("#e9e2d0", -1.6, -21, 3.2, 1.2); F("#c8433f", 1.8, -18.4, .8, 1.2); break;
  }
}
