/** The show rig of each place: lasers, smoke, fire and the like, played by the song itself.
 *  Smoke gathers in a quiet part, puffs come closer together while the tension builds, everything holds still for the last beat, and the drop sets it all off. */
import { type G, R, blend, clamp, dice, letters, wide } from "./px";
import { mix } from "./habits";

type What = "flame" | "jet" | "spark" | "water" | "bubble" | "snow";
/** The figures lasers can draw. Every place that has lasers uses its own few. */
type Fig = "sheet" | "close" | "fan" | "swap" | "bunch" | "wave" | "tunnel" | "rain" | "scissors" | "star" | "grid" | "flick" | "climb" | "count" | "own";
/** One drop's own laser show. `hits` are the sixteen steps of its bar, from the song's own kicks. */
export type Cue = { figs: Fig[]; colours: string[]; speed: number; beams: number; seed: number; text: string; hits?: number[] };
export const HUE: Record<string, string> = { red: "#ff3b57", orange: "#ff8a3b", gold: "#ffd23b", lime: "#b6ff3b", green: "#4fff8a", mint: "#4fffd2", ice: "#4fd8ff", blue: "#4f7dff", violet: "#a06bff", pink: "#ff4fc3", white: "#f2f4ff" };
/** What a drop gets when nobody made something for it: always the same for this drop, and like no other. */
export function signature(song: string, drop: number, genre = "", idea?: { figs?: string[]; colours?: string[] }): Cue {
  let h = 7; for (const c of song) h = (Math.imul(h, 31) + c.charCodeAt(0)) | 0; const r = (n: number) => mix(h + drop * 977, n), feel = FEEL.find(([x]) => x.test(genre)), pool: Fig[] = [...(feel?.[1] ?? (["fan", "swap", "wave", "scissors", "tunnel"] as Fig[]))].filter((f) => f !== "grid" && f !== "flick"), names = Object.keys(HUE);
  const a = pool.splice(Math.floor(r(1) * pool.length), 1)[0], b = pool[Math.floor(r(2) * pool.length)], first = Math.floor(r(3) * 10), figs = (idea?.figs?.length ? idea.figs : [a, b]) as Fig[];
  return { figs: drop % 2 ? [figs[0], "own", figs[1] ?? a] : ["own", ...figs], colours: idea?.colours?.length ? [...idea.colours.slice(drop % idea.colours.length), ...idea.colours.slice(0, drop % idea.colours.length)] : [names[first], names[(first + 3 + Math.floor(r(4) * 4)) % 10]], speed: (feel?.[2] ?? 1) * [.75, 1, 1, 1.5][Math.floor(r(5) * 4)], beams: 6 + Math.floor(r(6) * 4) + Math.min(2, drop), seed: Math.floor(r(7) * 999999), text: "" };
}
type Kit = {
  gear: string; // what the place picker says
  rays?: string[]; from?: [number, number][]; beams?: number; figs?: { calm: Fig; build: Fig[]; go: Fig[] };
  hit: What[]; puff?: What; at: number[]; fog: string; mist: number; fire?: string[];
  tall?: number; // how high the fire goes
  above?: boolean; // the smoke comes down from the ceiling
  near?: boolean; // whether anything stands at the front corners, beside the booth
};
const FIRE = ["#ffe9a0", "#ffb53a", "#f2701f", "#b8281c"], GHOST = ["#efffe9", "#9dff8f", "#3fd68a", "#1d7a5c"], TRUSS: [number, number][] = [[.22, .07], [.5, .05], [.78, .07]];
const WIDE = [.07, .2, .8, .93], TWO = [.09, .91];
export const RIGS: Record<string, Kit> = {
  // built for it: lasers and everything else
  warehouse: { gear: "Lasers, smoke jets, sparks, flames", rays: ["#4fff8a", "#ff3b57"], from: TRUSS, beams: 7, figs: { calm: "sheet", build: ["close", "count", "climb"], go: ["tunnel", "swap", "scissors", "bunch", "rain", "fan"] }, hit: ["jet", "spark", "flame"], puff: "jet", at: WIDE, fog: "#b9c2e0", mist: 1, near: true },
  festival: { gear: "Lasers, big flames, smoke jets", rays: ["#4fd8ff", "#ff4fa3", "#7dff9b"], from: TRUSS, beams: 7, figs: { calm: "wave", build: ["climb", "close", "count"], go: ["fan", "scissors", "wave", "swap"] }, hit: ["flame", "jet"], puff: "jet", at: [.05, .17, .3, .7, .83, .95], fog: "#c4c0e8", mist: .4, tall: 1.3, near: true },
  club: { gear: "Ceiling lasers, smoke from above", rays: ["#ff4fa3", "#4fd8ff"], from: [[.14, .03], [.38, .03], [.62, .03], [.86, .03]], beams: 4, figs: { calm: "sheet", build: ["count", "swap"], go: ["rain", "swap", "scissors"] }, hit: ["jet"], puff: "jet", at: [.12, .32, .68, .88], above: true, fog: "#d8b8e0", mist: .7 },
  rave: { gear: "Lasers in the trees, ground fog", rays: ["#4fffd2", "#e6ff4f", "#ff4fa3"], from: [[.07, .12], [.44, .06], [.93, .12]], beams: 6, figs: { calm: "wave", build: ["tunnel", "climb"], go: ["wave", "bunch", "tunnel"] }, hit: ["jet"], puff: "jet", at: [.1, .9], fog: "#a8d8c8", mist: 1.2, near: true },
  arcade: { gear: "Grid lasers, sparks", rays: ["#4fffd2", "#ff4fa3", "#ffe14f"], from: TRUSS, beams: 5, figs: { calm: "grid", build: ["grid"], go: ["grid", "rain"] }, hit: ["spark"], puff: "spark", at: TWO, fog: "#b8c8e8", mist: .15 },
  space: { gear: "Star lasers, airlock steam", rays: ["#8fb8ff", "#b08fff"], from: [[.5, .2]], beams: 14, figs: { calm: "star", build: ["tunnel", "count"], go: ["star", "tunnel"] }, hit: ["jet"], puff: "jet", at: WIDE, fog: "#b8c8f0", mist: .6 },
  // one cheap laser and a borrowed smoke machine
  basement: { gear: "One green laser, a small smoke machine", rays: ["#7dff9b"], from: [[.5, .1]], beams: 3, figs: { calm: "bunch", build: ["flick", "count"], go: ["flick", "bunch"] }, hit: ["jet"], puff: "jet", at: [.09], fog: "#cbb8d9", mist: .55 },
  desert: { gear: "Fire towers, slow lasers", rays: ["#ffb13b", "#4fd8ff"], from: [[.3, .3], [.7, .3]], beams: 4, figs: { calm: "sheet", build: ["climb", "bunch"], go: ["bunch", "sheet"] }, hit: ["flame"], puff: "flame", at: [.06, .22, .78, .94], fog: "#e0c09a", mist: .5, tall: 1.5 },
  // no lasers here
  villa: { gear: "Fountain, cold sparks. No lasers", hit: ["water", "spark"], puff: "water", at: [.36], fog: "#e6d8c8", mist: .1 },
  beach: { gear: "Torches and bonfire flames", hit: ["flame"], puff: "flame", at: [.13, .87], fog: "#e0c8b8", mist: .1, tall: .75 },
  rooftop: { gear: "Cold sparks", hit: ["spark"], puff: "spark", at: TWO, fog: "#c9c4e6", mist: .12 },
  "house-party": { gear: "Bubble machine", hit: ["bubble"], puff: "bubble", at: TWO, fog: "#dcc8dc", mist: .15, near: true },
  "ski-lodge": { gear: "Snow machine, cold sparks", hit: ["snow", "spark"], puff: "snow", at: TWO, fog: "#e6ecf6", mist: .15 },
  pool: { gear: "Water jets, bubbles", hit: ["water", "bubble"], puff: "water", at: [.24, .38, .62, .76], fog: "#c8eef0", mist: .1 },
  boat: { gear: "Water cannons, cold sparks", hit: ["water", "spark"], puff: "water", at: [.05, .95], fog: "#c8dcec", mist: .25 },
  haunted: { gear: "Green ghost fire, creeping fog", hit: ["flame"], puff: "jet", at: [.1, .9], fog: "#9fd6b0", mist: 1.5, fire: GHOST, near: true },
  nye: { gear: "Cold sparks, balloons", hit: ["spark"], puff: "spark", at: WIDE, fog: "#e6dcc0", mist: .2, near: true },
};
const SECS: Record<What, number> = { flame: .85, jet: 1.15, spark: 1.9, water: 1.1, bubble: 6, snow: 5 };

/** How each kind of music likes its lasers: which figures first, and how fast they move. */
const FEEL: [RegExp, Fig[], number][] = [
  [/dubstep|trap/, ["scissors", "swap", "rain", "flick"], .5], [/drum and bass/, ["rain", "swap", "scissors", "bunch"], .5],
  [/trance|melodic|afro/, ["wave", "fan", "sheet", "star", "tunnel"], .75], [/techno|hardstyle/, ["swap", "tunnel", "rain", "grid"], 1], [/house|disco|garage/, ["fan", "bunch", "wave", "scissors"], 1],
];
export type Music = { song?: string; genre?: string; section: string; build: number; energy: number; bass: number; soon?: boolean };
type Shot = { what: What; x: number; near: boolean; at: number; power: number; seed: number };

export class Rig {
  amount = .8; // from the settings: 0 is off
  private shots: Shot[] = []; private step = -1; private hitBeat = -999; private mist = 0; private ray = 0; private t = 0; private side = 0; private n = 0; private venue = "";
  cue: Cue | null = null; private trial: { cue: Cue; at: number } | null = null; private own: Cue | null = null; get hasLasers() { return !!RIGS[this.venue]?.rays; }
  /** Show one now, for a few seconds, without waiting for the drop. */
  tryOut(cue: Cue) { this.trial = { cue, at: this.t }; }
  hush = 0; // the held breath before a drop
  private nth = 0; private song = ""; // each drop of a song gets more than the one before

  private fire(what: What, power: number, where: "all" | "far" | "near" | "one", kit: Kit) {
    const far = kit.at, add = (x: number, near: boolean) => this.shots.push({ what, x, near, at: this.t, power, seed: ++this.n * 37 });
    if (what === "snow") { add(.5, false); return; }
    if (kit.above || !kit.near) { if (where === "near") return; if (where === "all") where = "far"; }
    if (where === "one") add(far[this.side++ % far.length], false);
    else { if (where !== "near") far.forEach((x) => add(x, false)); if (where !== "far") { add(.025, true); add(.975, true); } }
    if (this.shots.length > 44) this.shots.splice(0, this.shots.length - 44);
  }
  /** The drop itself. */
  hit(venue: string, beat: number, power: number, calm: boolean) {
    if (!this.amount || beat - this.hitBeat < 4 && beat >= this.hitBeat) return;
    this.hitBeat = beat; this.own = this.cue; const kit = RIGS[venue] ?? RIGS.basement; if (kit.rays) this.ray = this.amount * (calm ? .45 : Math.min(1, .8 + .1 * this.nth)); // the lasers come in with the drop, all at once
    kit.hit.slice(0, 1 + this.nth + +(power > .7)).forEach((w) => this.fire(w, (.6 + power * .5) * (calm ? .5 : 1), calm ? "far" : "all", kit)); this.nth++;
  }
  move(dt: number, t: number, beat: number, m: Music, venue: string, calm: boolean) {
    this.t = t; if (venue !== this.venue) { this.venue = venue; this.shots = []; }
    if ((m.song ?? "") !== this.song) { this.song = m.song ?? ""; this.nth = 0; }
    const kit = RIGS[venue] ?? RIGS.basement, b = Math.floor(beat), since = b - Math.floor(this.hitBeat), A = this.amount;
    const wantMist = kit.mist * ({ breakdown: 1, build: .75, drop: .5, groove: .32, silence: .12 }[m.section] ?? .3) * A;
    this.mist += (wantMist - this.mist) * Math.min(1, dt * .5);
    const wantRay = !kit.rays ? 0 : (m.section === "drop" ? Math.min(1, .75 + .1 * this.nth) : m.section === "build" ? .16 + .6 * Math.pow(m.build, 1.4) : m.section === "breakdown" ? .15 : m.section === "groove" ? (m.soon ? .12 : .3) * m.energy : 0) * A * (calm ? .45 : 1);
    this.ray += (wantRay - this.ray) * Math.min(1, dt * (wantRay > this.ray ? 5 : m.section === "build" ? 4 : 1.6));
    const last = m.section === "build" && m.build > .93; this.hush += ((last ? 1 : 0) - this.hush) * Math.min(1, dt * (last ? 9 : 14));
    this.shots = this.shots.filter((s) => t - s.at < SECS[s.what] && t >= s.at);
    if (b === this.step || !A) return;
    this.step = b;
    if (m.section === "build" && !last) { const gap = m.build < .4 ? 8 : m.build < .7 ? 4 : m.build < .86 ? 2 : 1; if (b % gap === 0) kit.puff && this.fire(kit.puff, (.28 + .4 * m.build) * (calm ? .6 : 1), gap > 2 ? "one" : "far", kit); }
    else if (m.section === "drop" && since > 0 && since < 64 && !calm) {
      if (since < 34 && b % 4 === 0) this.fire(kit.hit[(b / 4) % kit.hit.length], since < 17 ? .85 : .6, b % 8 ? "far" : "all", kit);
      else if (since < 17 && b % 2 === 0) kit.puff && this.fire(kit.puff, .4, "one", kit);
      else if (since >= 34 && b % 16 === 0) this.fire(kit.hit[0], .7, "far", kit);
    } else if (m.section === "groove" && m.energy > .55 && b % 32 === 0) kit.puff && this.fire(kit.puff, .5, "far", kit);
  }

  /** Light that fire and sparks throw on the people. */
  lights(pool: (c: string, x: number, y: number, rx: number, ry: number, a: number) => void, w: number, h: number, y: number) {
    const kit = RIGS[this.venue]; if (!kit) return; let near = 0, far = 0;
    for (const s of this.shots) { const f = (this.t - s.at) / SECS[s.what], v = s.what === "flame" ? s.power * (1 - f) : s.what === "spark" ? .5 * s.power * (1 - f) : 0; if (s.near) near = Math.max(near, v); else far = Math.max(far, v); }
    const c = kit.fire ? kit.fire[1] : "#ff9c4a";
    if (far > .02) for (const x of [.15, .85]) pool(c, w * x, y, w * .26, h * .32, far * .95);
    if (near > .02) for (const x of [0, 1]) pool(c, w * x, h * .8, w * .22, h * .5, near * .9);
  }

  /** Smoke, fire and water. Far ones go behind the crowd, near ones at the corners in front. */
  shoot(g: G, w: number, h: number, y: number, near: boolean) {
    const kit = RIGS[this.venue]; if (!kit) return;
    for (const s of this.shots) {
      if (s.near !== near) continue;
      const a = this.t - s.at, T = SECS[s.what], f = a / T, r = dice(s.seed), x = s.x * w, base = near ? h : y + 7, k = near ? 1.65 : 1, dir = s.x < .5 ? 1 : -1;
      if (s.what === "flame") {
        const top = h * .34 * (kit.tall ?? 1) * s.power * k * Math.min(1, a / .11) * (f < .45 ? 1 : 1 - (f - .45) / .55), c = kit.fire ?? FIRE, n = Math.max(2, Math.round(top / 2.2));
        g.globalCompositeOperation = "lighter";
        for (let i = 0; i < n; i++) { const q = i / n, wide = (6 + Math.sin(q * 2.8) * 13) * k * (1 - q * .8), sway = Math.sin(this.t * 17 + q * 7 + s.seed) * q * 4.4 * k; for (let j = 0; j < 3; j++) { const m = [1, .66, .3][j]; g.globalAlpha = [.5, .6, .7][j] * (1 - q * .55); const ww = Math.max(1, wide * m * (.8 + r() * .4)); R(g, c[Math.min(3, (q > .62 ? 1 : 0) + 2 - j + (j === 0 ? 1 : 0))], x + sway - ww / 2, base - q * top, ww, 3); } }
        for (let i = 0; i < 7; i++) { const q = (f * 1.3 + r()) % 1; g.globalAlpha = (1 - q) * .9; R(g, c[1], x + (r() - .5) * 34 * q * k, base - top * (.6 + q * .7), 1, 1); }
      } else if (s.what === "jet") {
        const lean = near ? dir * .35 : 0, from = kit.above ? 8 : base, sign = kit.above ? -1 : 1;
        for (let i = 0; i < 40; i++) { const q = a * 2.5 - i * .021 - r() * .08; if (q <= 0) continue; const z = 1 - Math.exp(-q * 1.7), up = (z + q * .1 * (r() - .3)) * h * .5 * s.power * k, sz = (1.6 + z * 13 * (.5 + r() * .6)) * (near ? 1.35 : 1); g.globalAlpha = clamp(.5 * (1 - f) * (1 - f) * 1.7 * clamp(1.5 - q * .55), 0, .42); R(g, i % 3 ? "#eef0fb" : kit.fog, x + (r() - .5) * (26 * z + 34 * q * q * .25) * k + lean * up - sz / 2, from - sign * up - sz / 2, sz, sz); }
      } else if (s.what === "spark") {
        g.globalCompositeOperation = "lighter";
        for (let i = 0; i < 46; i++) { const q = (a * 1.7 + r()) % 1, vx = (r() - .5) * 46 * k, up = (90 + r() * 62) * s.power * k * (h / 280); if (q > a * 1.7 || f > .72 && q < (f - .72) * 3.4) continue; g.globalAlpha = 1 - q * q; const z = 1 + +(q < .45); R(g, q < .3 ? "#fffbe6" : q < .66 ? "#ffe08a" : "#ffa24a", x + vx * q, base - up * q * 1.9 + up * 1.35 * q * q, z, z); }
      } else if (s.what === "water") {
        for (let i = 0; i < 44; i++) { const q = a * 1.5 - i * .012; if (q <= 0 || q > 1) continue; const up = h * .3 * s.power * k * 4 * q * (1 - q), xx = x + dir * q * 34 * k + (r() - .5) * 7 * q; g.globalAlpha = .85 * (1 - q * .5); R(g, i % 4 ? "#7fe3f2" : "#ffffff", xx, base - up, i % 3 ? 2 : 3, i % 3 ? 2 : 3); }
      } else if (s.what === "bubble") {
        for (let i = 0; i < 9; i++) { const late = r() * 1.6, q = (a - late) / 4.4, z = 2 + Math.round(r() * 3), dx = dir * (10 + r() * 150), up = (.35 + r() * .5) * h; if (q < 0 || q > 1) continue; const px = Math.round(x + dx * Math.sqrt(q) + Math.sin(this.t * 2 + i) * 4), py = Math.round(base - up * q); g.globalAlpha = .75 * Math.min(1, (1 - q) * 5); const c = ["#bff4ff", "#ffd0f0", "#e6ffd6"][i % 3]; R(g, c, px - z + 1, py - z, z * 2 - 1, 1); R(g, c, px - z + 1, py + z, z * 2 - 1, 1); R(g, c, px - z, py - z + 1, 1, z * 2 - 1); R(g, c, px + z, py - z + 1, 1, z * 2 - 1); R(g, "#ffffff", px - z + 2, py - z + 2, 1, 1); }
      } else for (let i = 0; i < 120; i++) { const q = a / 5, px = (r() * 1.2 - .1) * w + Math.sin(this.t * 1.4 + i) * 9, py = (r() * 1.3 - .75 + q * 1.2) * h, z = 1 + +(i % 4 === 0); g.globalAlpha = .85 * Math.min(1, (1 - q) * 3) * Math.min(1, a * 3); R(g, "#ffffff", px, py, z, z); }
      g.globalAlpha = 1; g.globalCompositeOperation = "source-over";
    }
  }

  /** Smoke lying on the floor at the far end, thicker in the quiet parts. */
  fog(g: G, w: number, h: number, y: number) {
    const kit = RIGS[this.venue]; if (!kit || this.mist < .04) return;
    for (let i = 0; i < 15; i++) { const deep = (i % 5) / 5, sp = (3 + (i * 7) % 5) * (i % 2 ? 1 : -1), rw = 58 + (i * 29) % 52, x = ((((i * 113.7 + this.t * sp) % (w + 2 * rw)) + w + 2 * rw) % (w + 2 * rw)) - rw, yy = y + 4 + deep * deep * (h - y) * .66 + Math.sin(this.t * .5 + i) * 2; g.fillStyle = kit.fog; for (let j = -4; j <= 4; j++) { const half = Math.sqrt(1 - (j / 4.6) ** 2) * rw; g.globalAlpha = .058 * this.mist * (1 - deep * .4); g.fillRect(Math.round(x - half), Math.round(yy + j * 3), Math.round(half * 2), 3); } }
    g.globalAlpha = 1;
  }

  /** Laser beams, over everybody's heads. The figure changes every eight beats and moves with the beat. */
  lasers(g: G, w: number, h: number, beat: number, m: Music, calm: boolean, lamps: string[]) {
    const kit = RIGS[this.venue], trying = this.trial && this.t - this.trial.at < 7 ? this.trial : null; if (!trying) this.trial = null;
    if (!kit?.rays || !trying && this.ray < .03) return;
    const cue = trying ? trying.cue : m.section === "drop" ? this.own : null, into = trying ? (this.t - trying.at) * 2.13 : beat - this.hitBeat; if (trying) beat = into + 64;
    const from = kit.from!, colours = cue ? cue.colours.map((c) => HUE[c] ?? c) : this.venue === "festival" ? [...kit.rays, lamps[0]] : kit.rays, near = !cue && m.section === "build" ? m.build : 0;
    const k = kit.figs!, feel = FEEL.find(([r]) => r.test(m.genre ?? "")), go = feel ? [...k.go].sort((x, y) => (feel[1].indexOf(x) + 1 || 9) - (feel[1].indexOf(y) + 1 || 9)) : k.go, kick = clamp(m.bass * 1.15);
    const fig: Fig = cue ? cue.figs[Math.floor(Math.max(0, into) / 8) % cue.figs.length] : m.section === "breakdown" ? k.calm : near ? k.build[this.nth % k.build.length] : go[(Math.floor(beat / (m.section === "drop" ? 8 : 16)) + this.nth) % go.length];
    // while it builds, beams join one by one and everything moves faster; the last beat is dark
    const full = cue ? cue.beams : kit.beams ?? 6, n = Math.max(2, Math.round(full * (cue ? 1 : near ? .3 + .75 * near : m.section === "drop" ? 1 : .6))), L = Math.hypot(w, h), P = Math.PI, tri = (v: number) => Math.abs(((v % 2) + 2) % 2 - 1);
    const b = (calm ? beat / 4 : beat) * (near ? 1 : cue ? cue.speed : feel?.[2] ?? 1);
    g.globalCompositeOperation = "lighter";
    const ray = (x0: number, y0: number, an: number, c: string, al: number, len = L) => {
      const dx = Math.cos(an), dy = Math.sin(an), pale = blend(c, "#ffffff", .5), flat = Math.abs(dx) > Math.abs(dy);
      for (let d = 4; d < len; d += 2) { const x = x0 + dx * d, y = y0 + dy * d; if (x < -2 || x >= w + 2 || y >= h || y < 0) break; const f = al * (1 - d / L * .85); g.globalAlpha = f * .3; g.fillStyle = c; if (flat) g.fillRect(Math.round(x), Math.round(y) - 1, 2, 3); else g.fillRect(Math.round(x) - 1, Math.round(y), 4, 2); g.globalAlpha = f; g.fillStyle = d < 70 ? pale : c; g.fillRect(Math.round(x), Math.round(y), 2, flat ? 1 : 2); }
    };
    // in a drop's own show the beams flare on the kicks that are really there
    const at = Math.max(0, into) * 4, hit = cue?.hits?.length ? cue.hits[Math.floor(at) % cue.hits.length] * (1 - (at % 1) * .5) : Math.pow(1 - (beat % 1), 1.5), power = trying ? Math.min(1, (this.t - trying.at) * 4, (trying.at + 7 - this.t) * 2) * .95 : this.ray;
    const base = power * (cue ? (calm ? .5 : .3 + .62 * hit) : .46 + .34 * kick) * (trying ? 1 : 1 - this.hush);
    if (fig === "grid") { // straight lines across and down, stepping on the beat
      const s = Math.floor(b) % 4, m2 = near ? 2 + Math.round(near * 5) : 6;
      for (let i = 0; i < m2; i++) { const f = (i + (s % 2) * .5 + .25) / m2; ray(0, h * (.1 + f * .62), 0, colours[i % colours.length], base * (i % 2 === s % 2 ? .9 : .3)); ray(w * f, 0, P / 2, colours[(i + 1) % colours.length], base * (i % 2 === s % 2 ? .3 : .8)); }
    } else from.forEach(([fx, fy], s) => {
      const x0 = fx * w, y0 = fy * h, mid = P / 2 + (.5 - fx) * .5, side = fx < .5 ? 1 : -1;
      for (let i = 0; i < n; i++) {
        const u = i / (n - 1) * 2 - 1; let an = mid, lit = 1, x = x0;
        if (fig === "own") { const sd = cue?.seed ?? 1, A = 1 + sd % 4, B = (sd >> 3) % 4, F = ((sd >> 6) % 628) / 100, S = (sd >> 5) % 2 ? 1 : -1; an = mid + side ** ((sd >> 4) % 2) * (Math.sin(A * u * P / 2 + S * b * P / 8 + F) * (.55 + .3 * Math.cos(b * P / 16)) + u * (.22 + .12 * B)); lit = .4 + .6 * Math.pow(Math.cos((B + 1) * u * P / 2 + b * P / 4) * .5 + .5, 1.5); } // curves that belong to this drop alone
        else if (fig === "sheet") an = mid + u * .95 + Math.sin(b * P / 16 + s) * .12; // a wide, slow sheet
        else if (fig === "close") an = mid + u * (1.15 - near * 1.02) + Math.sin(b * P / 4) * .1 * (1 - near); // closing in as the tension grows
        else if (fig === "climb") an = mid + u * (.12 + 1.35 * near) + Math.sin(b * P / 2 + i) * .05 * near; // from a narrow bundle on the floor up to the walls
        else if (fig === "count") { an = P / 2 + (i / Math.max(1, full - 1) * 2 - 1) * .95; lit = i === n - 1 ? 1 : .6; } // a fan that is counted out, one beam after the other
        else if (fig === "fan") an = mid + u * (.35 + .75 * Math.abs(Math.sin(b * P / 4))); // opens and shuts every two bars
        else if (fig === "swap") { an = mid + u * 1.05; lit = (i + Math.floor(b) + s) % 2 ? .22 : 1; } // every other beam, changing on the beat
        else if (fig === "bunch") an = mid + side * Math.sin(b * P / 4) * .8 + u * .24; // a tight bunch, sweeping
        else if (fig === "wave") an = mid + u * .9 + Math.sin(b * P / 2 + i * .8) * .22; // a wave running through the fan
        else if (fig === "tunnel") { const q = i / n * 2 * P + b * P / 8, r = (.62 - near * .3) * (fx === .5 ? 1.2 : .8); an = mid + Math.cos(q) * r; lit = .45 + .55 * (Math.sin(q) * .5 + .5); } // a turning cone
        else if (fig === "scissors") an = mid + (i % 2 ? 1 : -1) * (.18 + tri(b / 4 + i * .08) * .95); // two halves crossing each other
        else if (fig === "rain") { x = x0 + u * w * .13; an = P / 2 + Math.sin(b * P / 8 + s) * .1; lit = (i + s * 2 + Math.floor(b * 2)) % 4 === 0 ? 1 : .2; } // straight down, chasing along
        else if (fig === "star") { an = i / n * 2 * P + b * P / 32; lit = i % 2 ? .5 + .5 * kick : .8; } // spokes, turning slowly
        else an = mid + u * .5 + (Math.sin(Math.floor(b) * 12.9 + i * 7) * .5); // the cheap one: jumps somewhere else on every beat
        ray(x, y0, an, near && near < .6 ? colours[0] : colours[(s + (fig === "swap" ? 0 : i)) % colours.length], base * lit);
      }
      g.globalAlpha = power * .9; if (fig !== "rain") R(g, "#ffffff", x0 - 1, y0 - 1, 3, 2); // where they come from
    });
    if (cue?.text && Math.floor(Math.max(0, into) / 8) % 3 === 0) { // written in the air, letter by letter
      const k = Math.max(3, Math.min(7, Math.floor(w * .7 / wide(cue.text)))), n2 = Math.min(cue.text.length, Math.floor(into * 2) + 1), word = cue.text.slice(0, n2), x = Math.round(w / 2 - wide(cue.text, k) / 2), y = Math.round(h * .2 - k * 2.5), c = colours[0], on = Math.min(1, power * 1.2) * (.7 + .3 * hit);
      if (n2 < cue.text.length || into % 8 < 5) { g.globalAlpha = .1 * on; g.fillStyle = c; const tx = x + wide(word, k); for (let d = 0; d < 1; d += .012) g.fillRect(Math.round(w / 2 + (tx - w / 2) * d), Math.round(h * .04 + (y + k * 2 - h * .04) * d), 2, 2); }
      g.globalAlpha = .28 * on; for (const [dx, dy] of [[-2, 0], [2, 0], [0, -2], [0, 2]]) letters(g, word, x + dx, y + dy, c, k); g.globalAlpha = .9 * on; letters(g, word, x, y, blend(c, "#ffffff", .35), k);
    }
    g.globalAlpha = 1; g.globalCompositeOperation = "source-over";
  }
}
