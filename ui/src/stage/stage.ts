/** Keeps the picture moving: who stands where, how they dance to the beat they really hear, and the lights. */
import { KNOWN, type Arm, type Glow, type Look, type Pose, anyone, person } from "./person";
import { dress } from "./outfits";
import { type Env, type G, R, blend, clamp, dice, letters, rgb, hex, wide } from "./px";
import { DEPTH, through, FX_SECS, type Float, type Fx, type Scene, type View, effects, floats, follow, scene, wall } from "./extras";
import { RIGS, Rig } from "./rig";
import { SURPRISE_SECS, surprise } from "./more";
import { VENUES, nightness, type Live } from "./venues";
import { Habits, mix } from "./habits";
import { Mosh, ROOM } from "./mosh";

export type Now = {
  ear: { bass: number; mid: number; treble: number; energy: number; bpm: number; phase: number; build: number; section: string; sure: number; next_drop?: number | null; count?: number };
  hype: number; fill: number; holds: number; bored: number; feel: Record<string, number>; venue: string;
  sky: { city: string; hour: number; up: number; down: number; rain: number; snow: number; cloud: number }; minutes: number; song: string; genre?: string;
};
type Who = { id: string; look: Look; plain: Look; x: number; z: number; tx: number; tz: number; rank: number; off: number; dance: string; pep: number; seed: number; here: number; hop: number; heart: number; sx: number; sy: number; sh: number; top: number; ox: number; oz: number; q?: Pose };

const SPOT: Record<string, [number, number]> = { // where each known person likes to stand: across, and how close
  rail: [.2, .8], purist: [.71, .62], birthday: [.6, .78], bedroom: [.86, .74], drinks: [.07, .3], dad: [.93, .42], surfer: [.32, .58], raver: [.44, .76], critic: [.14, .55], crew: [.75, .84], shuffler: [.52, .52], couple: [.4, .4], newbie: [.3, .82], "night-nurse": [.63, .46],
};
const DANCE: Record<string, string> = { rail: "headbang", purist: "two-step", birthday: "arms-up", bedroom: "sway", drinks: "still", dad: "two-step", surfer: "sway", raver: "shuffle", critic: "still", crew: "jump", shuffler: "shuffle", couple: "sway", newbie: "bounce", "night-nurse": "bounce" };
const KINDS = ["bounce", "sway", "jump", "arms-up", "two-step", "bounce", "shuffle", "still"];

export class Stage {
  now: Now = { ear: { bass: 0, mid: 0, treble: 0, energy: 0, bpm: 0, phase: 0, build: 0, section: "silence", sure: 0 }, hype: 35, fill: .35, holds: 90, bored: 0, feel: {}, venue: "basement", sky: { city: "", hour: 23, up: 6.5, down: 18.5, rain: 0, snow: 0, cloud: 0 }, minutes: 0, song: "" };
  calm = false; camera = false; busy = false; lamps: string[] = []; have = new Set<string>(["confetti", "ball"]); w = 480; h = 250; k = 3;
  private g: G; private view: G; private buf = document.createElement("canvas"); private scenes: Scene[] = []; private fx: Fx[] = []; private floats: Float[] = []; private roar = { kind: "", at: -99, part: 0 };
  private cam = { z: 1, x: 0, y: 0, until: 0, next: 70, who: "" }; private pointAt = -99; private back = document.createElement("canvas"); private light = document.createElement("canvas"); private backKey = "";
  private who: Who[] = []; private t = 0; private beat = 0; private bass = 0; private energy = 0; private dropAt = -99; private power = 0; private clash = -99;
  private bits: { x: number; y: number; vx: number; vy: number; c: string; life: number }[] = [];
  private call = { what: "", at: -99, part: 0 }; private point: [number, number] | null = null; private raf = 0; private last = 0;
  onFrame: () => void = () => {};
  private pit: Mosh | null = null; private flips: { p: Who; at: number; way: number }[] = []; private flipped = -99; private pad = document.createElement("canvas");
  /** Somebody goes over backwards, at the top of the jump exactly when the drop lands. From an open pit it is somebody in the middle of it. */
  private flip(at: number) {
    if (this.t - this.flipped < 2) return; this.flipped = this.t; const last = this.flips.map((f) => f.p), pit = this.pit && !this.pit.shut ? this.pit : null;
    const can = this.who.filter((p) => p.here > .95 && p.sh && !last.includes(p) && p.x > .08 && p.x < .92 && p.z > .36 && p.z < .86 && !p.look.carry && (!p.id || ["raver", "shuffler", "surfer", "crew", "newbie"].includes(p.id)));
    can.sort((a, b) => pit ? Math.hypot(a.x - pit.x, a.z - pit.z) - Math.hypot(b.x - pit.x, b.z - pit.z) : Math.random() - .5);
    this.flips = can.slice(0, this.calm ? 1 : pit ? 2 : this.power > .8 ? 2 : 1).map((p, i) => ({ p, at: at + i * .16, way: i % 2 ? -1 : 1 }));
  }
  private sungAt = -1;
  rig = new Rig(); private armed = 0; private fired = -99;
  /** New readings: work out exactly when the next drop is, so that nothing waits for a message. */
  told() { const e = this.now.ear, d = e.next_drop; this.armed = e.section !== "silence" && d != null && d > 0 && d < 1.6 ? this.t + d + this.late : this.t - this.fired < 1 ? 0 : this.armed && this.t < this.armed + .3 && e.section !== "silence" ? this.armed : 0; }
  slow = 0; // how long a picture takes, in ms

  constructor(private canvas: HTMLCanvasElement) {
    this.view = canvas.getContext("2d", { alpha: false })!; this.g = this.buf.getContext("2d", { alpha: false })!;
    for (const [id, [x, z]] of Object.entries(SPOT)) this.who.push({ id, look: KNOWN[id], plain: KNOWN[id], x, z, tx: x, tz: z, rank: 0, off: 0, dance: DANCE[id], pep: 1, seed: id.length * 31 + id.charCodeAt(0), here: 1, hop: -9, heart: -9, sx: 0, sy: 0, sh: 0, top: 0, ox: 0, oz: 0 });
    const mate = this.who.find((p) => p.id === "couple")!; // the second half of the date, and the rest of the matching shirts
    this.who.push({ ...mate, id: "couple-2", look: { ...anyone(5), hair: "#1d1420", cut: 1, top: "#3a3d5c", kind: 0 }, plain: { ...anyone(5), hair: "#1d1420", cut: 1, top: "#3a3d5c", kind: 0 }, x: mate.x + .035, tx: mate.x + .035 });
    const crew = this.who.find((p) => p.id === "crew")!;
    [[-.045, -.03], [.05, -.02], [-.02, -.1], [.03, -.11]].forEach(([dx, dz], i) => this.who.push({ ...crew, id: "crew-" + i, look: KNOWN.crew, plain: { ...anyone(40 + i), top: "#f2c230", kind: 0, id: "crew" }, x: crew.x + dx, tx: crew.x + dx, z: crew.z + dz, tz: crew.z + dz, seed: 90 + i, off: .02 * i }));
    const r = dice(77);
    for (let i = 0; i < 210; i++) {
      const z = Math.pow((i % 21) / 21 + r() * .04, .85) * .95, x = r() * 1.06 - .03, d = KINDS[Math.floor(r() * KINDS.length) % KINDS.length];
      this.who.push({ id: "", look: anyone(i + 100), plain: anyone(i + 100), x, z, tx: x, tz: z, rank: (i + 1) / 210, off: (r() - .5) * .16, dance: d, pep: .45 + r() * .6, seed: i, here: 0, hop: -9, heart: -9, sx: 0, sy: 0, sh: 0, top: 0, ox: 0, oz: 0 });
    }
    for (let go = 0; go < 40; go++) this.apart(.5, 620, 146, true);
    this.habits = new Habits(this.who); this.who.forEach((p, i) => this.at2.set(p, i));
  }

  /** Nobody stands inside anybody else. `still` moves their own place, otherwise only where they are for now. */
  private apart(by: number, W: number, span: number, still = false) {
    const all = still ? this.who : this.who.filter((p) => p.here > .9), at = still ? (p: Who) => p.z : (p: Who) => p.z + p.oz; const row = [...all].sort((a, b) => at(a) - at(b));
    for (let i = 0; i < row.length; i++) for (let j = i + 1; j < row.length; j++) {
      const a = row[i], b = row[j], za = at(a), zb = at(b), ht = 22 + (za + zb) / 2 * 47, rx = ht * ROOM[0] / W, rz = ht * ROOM[1] / span, dz = (zb - za) / rz; if (dz > 1.2) break; if (Math.abs(dz) >= 1) continue;
      const dx = ((still ? b.x - a.x : b.x + b.ox - a.x - a.ox) || .0001) / rx; if (Math.abs(dx) >= 1) continue; const q = Math.hypot(dx, dz) || .01; if (q >= 1) continue;
      const fa = still ? !!a.id : !!this.pit?.has(a), fb = still ? !!b.id : !!this.pit?.has(b); if (fa && fb) continue; const k = (1 - q) / q * by * (fa || fb ? 1 : .5), mx = dx * rx * k, mz = dz * rz * k;
      if (still) { if (!fa) { a.x -= mx; a.z = clamp(a.z - mz, .05 * mix(a.seed, 7), .97 - .13 * mix(a.seed, 7)); } if (!fb) { b.x += mx; b.z = clamp(b.z + mz, .05 * mix(b.seed, 7), .97 - .13 * mix(b.seed, 7)); } } else { if (!fa) { a.ox -= mx; a.oz = clamp(a.z + a.oz - mz, 0, .99) - a.z; } if (!fb) { b.ox += mx; b.oz = clamp(b.z + b.oz + mz, 0, .99) - b.z; } }
    }
    if (still) for (const p of this.who) if (!p.id) { p.x = clamp(p.x, -.04, 1.04); p.tx = p.x; p.tz = p.z; }
  }

  private yard: Mosh | null = null; /** How far from the middle two dancers face each other. */ private face() { return clamp(26 / this.w, .03, .06); }
  private habits!: Habits; private at2 = new Map<Who, number>(); private sign: { text: string; at: number; who: Who } | null = null; style = ""; late = 0;
  private worn = "";
  /** Everyone goes home and changes when the place does. */
  private wear() { if (this.worn === this.now.venue) return; this.worn = this.now.venue; this.who.forEach((p, i) => { p.look = p.id.startsWith("crew-") ? { ...dress(p.plain, this.worn, i), top: "#f2c230", body: "" } : dress(p.plain, this.worn, p.id ? p.seed : i); }); }

  size(cssW: number, cssH: number) {
    const r = window.devicePixelRatio || 1, H = cssH * r, W = cssW * r;
    this.k = Math.max(1, Math.round(H / 262));
    this.w = Math.ceil(W / this.k); this.h = Math.ceil(H / this.k);
    this.canvas.width = this.buf.width = this.w; this.canvas.height = this.buf.height = this.h;
    this.canvas.style.width = (this.w * this.k) / r + "px"; this.canvas.style.height = (this.h * this.k) / r + "px";
    this.light.width = Math.ceil(this.w / 2); this.light.height = Math.ceil(this.h / 2); this.backKey = "";
  }
  start() { const go = (ms: number) => { this.raf = requestAnimationFrame(go); if (ms - this.last < (this.easy ? 28 : 12)) return; const dt = Math.min(.1, (ms - this.last) / 1000 || .03); this.last = ms; const a = performance.now(); this.step(dt); this.draw(); this.slow = this.slow * .95 + (performance.now() - a) * .05; this.pace(ms); this.onFrame(); }; this.raf = requestAnimationFrame(go); }
  stop() { cancelAnimationFrame(this.raf); }
  /** Every picture the screen can show, unless this Mac cannot keep up for two seconds. Then half as many, until it has been easy for a while. */
  private easy = false; private since = 0;
  private pace(ms: number) { const hard = this.slow > (this.easy ? 6 : 11); if (hard === this.easy) this.since = ms; else if (ms - this.since > (this.easy ? 20000 : 2000)) { this.easy = hard; this.since = ms; } }

  /** The picture as it is now, small and sharp. */
  photo() { return this.canvas.toDataURL("image/png"); }
  get clapping() { return this.t - this.call.at < 6 && this.call.what === "clap" && this.call.part > .3; }
  get beatNow() { return this.beat; }
  event(e: { kind: string; text?: string; power?: number; who?: string; what?: string; part?: number; secs?: number; deck?: number; x?: number; wall?: boolean }) {
    const t = this.t, find = (id?: string) => this.who.find((q) => q.id === id);
    if (e.kind === "drop") {
      this.dropAt = t; this.power = e.power ?? .6; this.flip(t); if (this.pit && !this.pit.shut) this.pit.shut = t; this.rig.hit(this.now.venue, this.beat, this.power, this.calm); if (this.power > .45) this.confetti(Math.round(30 + 90 * this.power));
    }
    if (e.kind === "pit") { if (e.what === "open") this.pit = new Mosh(e.x ?? .5, .6, !!e.wall, t); else if (this.pit && !this.pit.shut) { if (e.what === "faded") this.pit.end(t); else this.pit.shut = t; if (e.what === "closed") this.dropAt = Math.max(this.dropAt, t - .2); } }
    if (e.kind === "call") this.call = { what: e.what!, at: t, part: e.part! };
    if (e.kind === "praise") { const p = find(e.who); if (p) { p.hop = t; p.heart = t; } }
    if (e.kind === "story") { const p = find(e.who); if (p) { p.hop = t; if (e.what === "hearts") p.heart = t; if (e.what === "confetti") this.confetti(26); } }
    if (e.kind === "clash") this.clash = t;
    if (e.kind === "cheer" || e.kind === "boo") {
      this.roar = { kind: e.kind, at: t, part: e.part ?? .5 };
      const front = this.who.filter((p) => p.here > .9 && p.z > .3), n = Math.round(3 + (e.part ?? .5) * 7);
      for (let i = 0; i < n && front.length; i++) { const p = front[Math.floor(Math.random() * front.length)]; this.floats.push({ text: e.kind === "boo" ? ["BOO", "BOOO", "BOO!"][i % 3] : ["WOO", "YES!", "WOOO", "YEAH"][i % 4], x: p.sx, y: p.top - 6, c: e.kind === "boo" ? "#ff8a80" : ["#ffe14f", "#3bc9b0", "#f4e9d8"][i % 3], at: t + i * .16 }); }
    }
    if (e.kind === "scene") { this.scenes.push({ what: e.what!, at: t, secs: e.what === "special" ? SURPRISE_SECS[this.now.venue] ?? 10 : e.secs ?? 12, seed: Math.floor(Math.random() * 999) }); if (["battle", "circle", "surf"].includes(e.what!)) this.cam.next = Math.min(this.cam.next, t + 2.5); }
    if (e.kind === "effect") this.effect(e.what!);
    if (e.kind === "goal") this.confetti(50);
    if (e.kind === "anthem") { this.confetti(70); for (const p of this.who) if (p.here > .9 && Math.random() < .3) p.hop = t + Math.random() * .5; }
    if (e.kind === "sign" && e.text && (!this.sign || t - this.sign.at > 14)) { const can = this.who.filter((p) => !p.id && p.here > .98 && p.z > .3 && p.z < .8 && p.x > .12 && p.x < .82 && !p.look.carry && !this.habits.list[this.at2.get(p)!].trip), p = can[Math.floor(Math.random() * can.length)]; if (p) this.sign = { text: e.text, at: t, who: p }; }
    if (e.kind === "unlocked") { this.have.add(e.what!); this.effect(e.what!); }
    if (e.kind === "move" && (e.what === "pad" || e.what === "effect")) this.flick = { at: t, side: e.deck === 1 ? .28 : e.deck === 2 ? .72 : .5 };
    if (e.kind === "move" && e.what === "scratch") this.scratch = t;
  }
  private rang = false; private flick = { at: -99, side: .5 }; private scratch = -99;
  effect(what: string) {
    if (what === "confetti") this.confetti(130); else if (what === "ball") this.scenes.push({ what, at: this.t, secs: 16, seed: Math.floor(Math.random() * 999) });
    else this.fx = [...this.fx.filter((f) => f.what !== what), { what, at: this.t, secs: FX_SECS[what] ?? 6 }];
  }
  /** Cut to someone for a few seconds. */
  look(id: string, secs = 6) { if (!this.camera || this.calm || this.busy || this.t - this.pointAt < 4) return; const p = this.who.find((q) => q.id === id); if (!p || !p.sh) return; this.cam = { z: 2, x: p.sx, y: p.top + p.sh * .4, until: this.t + secs, next: this.t + 95 + Math.random() * 70, who: id }; }
  confetti(n: number) { if (this.calm) n = Math.round(n / 4); if (this.bits.length > 500) return; for (let i = 0; i < n; i++) this.bits.push({ x: Math.random() * this.w, y: -Math.random() * 40, vx: (Math.random() - .5) * 26, vy: 22 + Math.random() * 34, c: ["#ff5d5d", "#ffb13b", "#3bc9b0", "#f4e9d8", "#8f7dff", "#ff7ac0"][i % 6], life: 7 }); }
  pointer(x: number | null, y = 0) { this.point = x === null ? null : this.inside(x, y); if (x !== null) this.pointAt = this.t; }
  /** From a place on the page to a place in the picture, and back, whatever the camera shows. */
  private inside(cx: number, cy: number): [number, number] { const r = window.devicePixelRatio || 1, [a, b] = this.corner(); return [(cx * r / this.k) / this.cam.z + a, (cy * r / this.k) / this.cam.z + b]; }
  private corner(): [number, number] { const { z, x, y } = this.cam, cw = this.w / z, ch = this.h / z; return z === 1 ? [0, 0] : [Math.round(clamp(x - cw / 2, 0, this.w - cw)), Math.round(clamp(y - ch / 2, 0, this.h - ch))]; }
  /** Who is under the pointer: the nearest to you wins. */
  at(cx: number, cy: number, hop = true): string {
    const [x, y] = this.inside(cx, cy);
    const hit = this.who.filter((p) => p.here > .5 && Math.abs(x - p.sx) < p.sh * .26 && y > p.top - 2 && y < p.sy).sort((a, b) => b.z - a.z);
    const p = hit.find((q) => KNOWN[q.id.split("-2")[0].replace(/-\d$/, "")]) && hit[0].id === "" && hit[1]?.id ? hit[1] : hit[0];
    if (!p) return "";
    if (hop) p.hop = this.t;
    return p.id.replace(/^(couple|crew)-\d$/, "$1") || "someone";
  }
  /** Where a person's head is, in page pixels. */
  head(id: string): [number, number] | null { const p = this.who.find((q) => q.id === id); const r = window.devicePixelRatio || 1; const [a, b] = this.corner(), z = this.cam.z; return p ? [(p.sx - a) * z * this.k / r, (p.top - b) * z * this.k / r] : null; }

  private step(dt: number) {
    this.wear();
    const n = this.now, e = n.ear; this.t += dt; this.dt = dt;
    if (e.section !== "silence" && e.bpm > 40) { // keep our own beat between readings, and lean gently towards what was heard
      this.beat += dt * e.bpm / 60; e.phase += dt * e.bpm / 60; if (e.phase >= 1) { e.phase -= 1; if (e.count != null) e.count = (e.count + 1) % 4; } // the reading ages with us
      let d = e.phase - this.late * e.bpm / 60 - (this.beat % 1); d -= Math.round(d); this.beat += d * Math.min(1, dt * 5);
      if (e.count != null && e.phase > .25 && e.phase < .75 && Math.abs(this.late) < .05) { const off = (((e.count - Math.floor(this.beat)) % 4) + 4) % 4; if (off) this.beat += off; } // and count the bar as the song does
    }
    if (this.armed && this.t >= this.armed - .38) this.flip(this.armed - .38);
    if (this.armed && this.t >= this.armed) { if (this.pit && !this.pit.shut) this.pit.shut = this.t; this.armed = 0; this.fired = this.t; this.dropAt = this.t; this.power = Math.max(.6, this.power); this.rig.hit(n.venue, this.beat, .8, this.calm); }
    const f = (a: number, b: number, up: number, dn: number) => a + (b - a) * Math.min(1, dt * (b > a ? up : dn));
    this.bass = f(this.bass, e.bass, 34, 13); this.energy = f(this.energy, e.energy, 5, 3);
    this.rig.move(dt, this.t, this.beat, { ...e, soon: e.next_drop != null, song: n.song, genre: n.genre, section: this.t - this.dropAt < 1 && e.section !== "silence" ? "drop" : e.section }, n.venue, this.calm);
    const seen = clamp(n.fill * n.holds / 170 + n.fill * .4) * clamp(this.w / 560, .6, 1);
    for (const p of this.who) {
      const feel = n.feel[p.id.replace(/-\d$/, "")] ?? n.hype;
      if (p.id) { const [, z] = SPOT[p.id.replace(/-\d$/, "")] ?? [0, p.tz]; const away = clamp((42 - feel) / 42); p.z += ((p.id.includes("-") ? p.tz : z) * (1 - away * .6) - p.z) * Math.min(1, dt * .35); }
      else { const want = p.rank < seen ? 1 : 0; p.here = clamp(p.here + (want - p.here > 0 ? dt / 3 : -dt / 4) * (want === p.here ? 0 : 1)); }
    }
    this.scenes = this.scenes.filter((x) => this.t - x.at < x.secs); this.fx = this.fx.filter((x) => this.t - x.at < x.secs); this.floats = this.floats.filter((x) => this.t - x.at < 2.4);
    const song = this.scenes.find((x) => x.what === "sing"); // the words go up on the beat
    if (song && Math.floor(this.beat) !== this.sungAt && Math.floor(this.beat) % 2 === 0) { this.sungAt = Math.floor(this.beat); const front = this.who.filter((p) => p.here > .9 && p.z > .25); for (let i = 0; i < 3 && front.length; i++) { const p = front[Math.floor(Math.random() * front.length)]; this.floats.push({ text: ["LA", "OH", "LA LA", "HEY", "OOOH"][Math.floor(Math.random() * 5)], x: p.sx, y: p.top - 5, c: ["#ffe14f", "#ff9fc4", "#8fd8ff"][i], at: this.t + i * .1 }); } }
    const ring = this.scenes.find((x) => x.what === "circle" || x.what === "battle"), rushing = this.t - this.dropAt < 1.4;
    const surf = this.scenes.find((x) => x.what === "surf"), sf = surf && follow(surf, this.t), push = clamp((n.hype - 55) / 45) * (e.section === "silence" ? 0 : 1), hurry = e.section === "build" || (e.next_drop != null && e.next_drop < 12);
    this.habits.step({ t: this.t, dt, beat: this.beat, section: e.section, drive: e.section === "silence" ? 0 : this.drive(), soon: e.next_drop ?? null, calm: this.calm, focus: ring ? [.5, .56, .42] : this.pit && !this.pit.shut ? [this.pit.x, this.pit.z, .42] : sf ? [sf[0], .6, .2] : this.roar.kind && this.t - this.roar.at < 1.2 ? [.5, .6, 0] : null });
    if (this.pit) { this.pit.step(this.t, dt, this.beat, e.section === "build" ? e.build : 0, this.t - this.dropAt < 1.5 && e.section !== "silence" ? "drop" : e.section, this.who, this.calm, this.w, this.h - Math.round(this.h * (VENUES[n.venue] ?? VENUES.basement).wall) + 6); if (this.pit.done) this.pit = null; else if (!this.calm) for (const [hx, hz] of this.pit.hits.slice(0, 1)) { const y0 = Math.round(this.h * (VENUES[n.venue] ?? VENUES.basement).wall), fy = y0 + 9 + hz * (this.h - y0 + 6); for (let k = 0; k < 3; k++) this.bits.push({ x: hx * this.w + (Math.random() - .5) * 10, y: fy - (22 + hz * 47) * (.7 + Math.random() * .5), vx: (Math.random() - .5) * 70, vy: 10 + Math.random() * 60, c: ["#e9f4ff", "#ffe9a0", "#a9d8ff"][k % 3], life: .25 + Math.random() * .25 }); } }
    if (ring && !this.pit && !this.yard && !(ring.what === "circle" && rushing)) this.yard = new Mosh(.5, .62, false, this.t, true); else if (this.yard && (!ring || this.pit || ring.what === "circle" && rushing)) this.yard.end(this.t);
    if (this.yard) { this.yard.step(this.t, dt, this.beat, 0, e.section, this.who, this.calm, this.w, this.h - Math.round(this.h * (VENUES[n.venue] ?? VENUES.basement).wall) + 6); if (this.yard.done) this.yard = null; }
    const yard = this.yard, walk = this.scenes.find((x) => x.what === "conga" || x.what === "pizza"), line = walk ? through(walk, this.t, this.w) : null;
    for (let i = 0; i < this.who.length; i++) {
      const p = this.who[i], out = this.habits.away(i, this.t, hurry || !!this.pit); if (out) { p.ox = out[0]; p.oz = out[1]; continue; } // on the way to the bar and back
      let ox = 0, oz = 0;
      if (yard) { const at = yard.place(p), act = ring && (p.id === "shuffler" || p.id === "raver" && ring.what === "battle"); if (act) { ox = (ring.what === "circle" ? .5 : p.id === "raver" ? .5 - this.face() : .5 + this.face()) - p.x; oz = .68 - p.z; } else { ox = at.ox; oz = at.oz; } }
      else if (line && Math.abs(p.x - line[0]) < line[1] && Math.abs(p.z - line[2]) < line[3]) { const back = walk!.what === "conga" || p.z < line[2] + line[3] * .3; oz = line[2] + (back ? -line[3] - (walk!.what === "conga" ? (line[2] + line[3] - p.z) * .3 : 0) : line[3]) - p.z; } // let them through
      const pit = this.pit, fl = this.flips.find((f) => f.p === p && this.t - f.at < 1.1);
      if (pit) {
        const at = pit.place(p); if (fl && !pit.shut) { ox = pit.x + (fl.way > 0 ? -.03 : .035) - p.x; oz = pit.z + .08 - p.z; }
        else if (at.exact) { p.ox = at.ox; p.oz = at.oz; continue; } else { ox = at.ox; oz = at.oz; }
      }
      if (!yard && !p.id && !(pit && !pit.wall && p.z > .5)) { oz += push * .05 * mix(p.seed, 41) + (p.z < .9 ? push * .03 : 0); if (!pit) ox = (.5 - p.x) * push * .07 * mix(p.seed, 43); } // a good floor closes up towards the booth
      p.ox += (ox - p.ox) * Math.min(1, dt * (rushing || pit?.shut ? 7 : pit ? 4 : 2.2)); p.oz += (oz - p.oz) * Math.min(1, dt * (rushing || pit?.shut ? 7 : pit ? 4 : 2.2));
    }
    if (this.pit || yard || line || push > .3) this.apart(this.pit || yard || line ? .35 : .12, this.w, this.h - Math.round(this.h * (VENUES[n.venue] ?? VENUES.basement).wall) + 6);
    const c = this.cam; if (c.z > 1 && (this.t > c.until || n.ear.section === "build" || this.t - this.dropAt < 1 || this.busy || !this.camera || this.calm)) { this.cam = { ...c, z: 1 }; }
    if (this.camera && !this.calm && !this.busy && c.z === 1 && this.t > c.next && n.ear.section === "groove" && !(n.ear.next_drop != null && n.ear.next_drop < 14) && this.t - this.dropAt > 20) {
      const star = ring ? this.who.find((p) => p.id === "shuffler") : this.scenes.find((x) => x.what === "surf") ? null : this.who.filter((p) => p.id && !p.id.includes("-") && p.z > .35)[Math.floor(Math.random() * 9)];
      if (star) this.look(star.id, ring ? 9 : 5.5); else c.next = this.t + 20;
    }
    for (const b of this.bits) { b.life -= dt; b.x += (b.vx + Math.sin(this.t * 3 + b.vy) * 14) * dt; b.y += b.vy * dt; }
    this.bits = this.bits.filter((b) => b.life > 0 && b.y < this.h);
  }

  /** How hard the room goes right now. */
  private drive() { const e = this.now.ear; return clamp(.12 + this.now.hype * .0056 + this.energy * .5) * ({ breakdown: .5, build: .85, drop: 1.25 }[e.section] ?? 1); }
  private pose(p: Who): Pose {
    const i = this.at2.get(p)!, hb = this.habits.list[i], phrase = Math.floor(this.beat / 32), v = mix(p.seed, phrase); // v changes every eight bars, so it is not always the same people
    const n = this.now, e = n.ear, feel = n.feel[p.id.replace(/-\d$/, "")] ?? clamp(n.hype + (p.pep - .75) * 50, 0, 100), silent = e.section === "silence";
    const b = this.beat + p.off, ph = b % 1, on = Math.pow(1 - ph, 2), since = this.t - this.dropAt - hb.lag, inDrop = since > 0 && since < 7 && !silent, r = ((p.seed * 97) % 100) / 100;
    const joy = clamp((feel - 22) / 55), drive = this.drive(), rest = hb.tired && !inDrop && e.section !== "build" && !p.id;
    const amp = (silent ? 0 : Math.max(.17, drive * drive * 1.45 * (.35 + .65 * joy)) * (this.calm ? .6 : 1)) * (rest ? .35 : .8 + .2 * hb.gas); // even a quiet room moves a little
    // a quiet room sways and nods; the big moves come out as it warms up
    const dance = drive < .5 && p.dance !== "still" ? (p.seed % 3 ? "sway" : "bounce") : drive > .85 && p.dance === "still" && p.id !== "drinks" ? "bounce" : rest ? "sway" : drive > .92 && !p.id && v < .4 ? "jump" : p.id || p.dance === "still" ? p.dance : this.moveOf(hb.group, p, phrase);
    const q: Pose = { dx: 0, dy: 0, low: 0, hx: 0, hy: 0, l: 0, r: 0, al: "down", ar: "down", eyes: "open", mouth: joy < .22 ? "sad" : v < joy * .85 ? "smile" : "flat" };
    const hopUp = (x: number) => 4 * x * (1 - x); // up and down as a body falls, landing on the beat
    const both = (a: Arm) => { q.al = q.ar = a; };
    if (p.id === "drinks") q.ar = "cup";
    switch (dance) {
      case "headbang": q.hy = on * 3.4 * amp; q.dy = on * -.6; if (amp > .3) both("half"); break;
      case "two-step": q.dx = Math.sin(b * Math.PI) * 2.4 * amp; q[Math.floor(b) % 2 ? "l" : "r"] = Math.sin(ph * Math.PI) * 2.2 * amp; if (p.id === "purist" && amp > .2) q.eyes = "shut"; if (amp > .45) q[Math.floor(b / 2) % 2 ? "al" : "ar"] = "half"; break;
      case "arms-up": q.dy = Math.sin(ph * Math.PI) * 2.2 * amp; if (amp > .35) both("up"); q.dx = Math.sin(b * Math.PI) * 1.4 * amp; break;
      case "sway": q.dx = Math.sin(b * Math.PI / 2) * 2 * amp; q.hx = Math.sin(b * Math.PI / 2 + .5) * .9 * amp; if (amp > .6) q.ar = "half"; break;
      case "still": q.hy = on * 1.3 * amp; break;
      case "shuffle": { const s = b * 2; q.dx = Math.sin(b * Math.PI) * 3 * amp; q[Math.floor(s) % 2 ? "l" : "r"] = Math.sin((s % 1) * Math.PI) * 3.4 * amp; if (amp > .3) { q.al = Math.floor(b) % 2 ? "half" : "out"; q.ar = Math.floor(b) % 2 ? "out" : "half"; } break; }
      case "jump": q.dy = hopUp(ph) * 5 * amp * p.pep; if (ph < .14 || ph > .9) q.low = .16 * Math.min(1, amp); if (amp > .4) both(r > .5 || p.id ? "up" : "half"); break;
      default: q.dy = Math.sin(ph * Math.PI) * 2.6 * amp; if (amp > .4) both("half");
    }
    if (e.section === "build" && joy > .12) { // they wind up: nodding, then clapping, then jumping twice as fast with their hands up, and one held breath
      const B = e.build, twice = Math.abs(Math.sin(b * Math.PI * 2)), calmer = this.calm ? .5 : 1;
      const eager = B + (mix(p.seed, 61) - .5) * .22; // some see it coming before the others
      if (eager < .4) { q.dy = Math.max(q.dy, Math.sin(ph * Math.PI) * (1.2 + 4 * B) * calmer); if (v < B * 1.6) both("half"); if (v < .5) q.mouth = "smile"; }
      else if (eager < .72 && B < .88) { q.dy = Math.sin(ph * Math.PI) * (2 + 3.4 * B) * calmer; if (v < .3 + B * .7) both(ph < .42 ? "clap" : "half"); q.eyes = "wide"; q.mouth = v < B ? "open" : "smile"; }
      else if (B < .93) { q.dy = twice * (2.4 + 3.6 * B) * calmer; if (v < .95) both(v < .75 ? "up" : "clap"); q.dx += Math.sin(this.t * 13 + p.seed) * 1.1 * calmer; q.eyes = "wide"; q.mouth = "open"; }
      else { q.low = Math.max(q.low, .45 + .3 * v); q.dy = q.dx = q.l = q.r = 0; both(r < .5 ? "half" : "down"); q.eyes = "wide"; q.mouth = "open"; }
      if (B > .55 && !p.id && mix(p.seed, 71) < .07) { q.ar = "phone"; q.al = "down"; q.dy *= .4; } // the ones who film the drop
    }
    if (e.section === "breakdown" && joy > .25 && !p.id) { if (v < .07) q.ar = "phone"; else if (v < .2) { q.eyes = "shut"; q.hx = Math.sin(b * Math.PI / 4) * 1.3; } else if (v > .86) { both("up"); q.dx = Math.sin(b * Math.PI / 4) * 2.2; } }
    if ((e.section === "groove" || e.section === "breakdown") && hb.mate >= 0 && Math.abs(hb.look) > .9 && drive < .8 && !silent) { q.mouth = Math.sin(this.t * 9 + p.seed) > .1 ? "open" : "smile"; if (v > .7) q[hb.look > 0 ? "ar" : "al"] = "half"; if (v > .45 && Math.abs(hb.look) > 1.25) q.turn = hb.look > 0 ? "right" : "left"; } // a word with a friend
    if (!inDrop && since > -.5 && since <= 0 && !silent) q.low = Math.max(q.low, .5); // knees bent, about to go
    if (inDrop && joy > .3) { const s = this.power * (1 - since / 7), film = mix(p.seed, 71) < .07 && !p.id; q.dy = Math.max(q.dy, (since < .45 ? Math.sin(since / .45 * Math.PI) : hopUp(ph)) * (3 + 5 * s) * (film ? .3 : 1) * (this.calm ? .4 : 1)); if (film) { q.ar = "phone"; q.al = "down"; } else if (v < .35 + s) both(since > 2.5 && mix(p.seed, 77) < .4 ? (ph < .5 ? "up" : "half") : "up"); q.low = 0; q.mouth = "open"; }
    if (this.t - this.clash < 2.4 && r < .7) { q.eyes = "shut"; q.mouth = "sad"; q.dy = 0; if (p.id === "bedroom" || r < .2) both("clap"); }
    if (n.bored > .45 && r < n.bored * .6 && !silent) { q.dy = q.l = q.r = 0; q.dx *= .4; q.hy = .6 + on * .5; q.al = "down"; q.ar = p.id === "drinks" ? "cup" : "phone"; q.mouth = "flat"; if (hb.walk && hb.face) { const w = this.t * 7 + p.seed; q.turn = hb.face > 0 ? "right" : "left"; q.stride = Math.sin(w) * .8; q.l = Math.max(0, Math.cos(w)) * 1.8; q.r = Math.max(0, -Math.cos(w)) * 1.8; q.hx = 0; } }
    const ring = this.yard && !this.yard.done ? this.scenes.find((x) => x.what === "circle" || x.what === "battle") : null;
    if (ring && (p.id === "shuffler" || p.id === "raver" && ring.what === "battle")) { // in the middle: two beats out, two beats in, and in a battle they take turns
      const mine = ring.what === "circle" || (Math.floor(this.beat / 8) % 2 === 0) === (p.id === "raver"), w = this.beat * Math.PI, bar = Math.floor(this.beat / 4) % 4;
      q.turn = ring.what === "battle" ? (p.id === "raver" ? "right" : "left") : (["right", "", "left", ""] as const)[bar]; q.hx = 0; q.low = 0;
      if (mine) { q.stride = Math.sin(w * 2) * 1.1; q.l = Math.max(0, Math.cos(w * 2)) * 4; q.r = Math.max(0, -Math.cos(w * 2)) * 4; q.dy = Math.abs(Math.sin(w * 2)) * 2; q.dx = Math.sin(w / 2) * 2.5; q.al = bar % 2 ? "up" : "out"; q.ar = bar === 3 ? "up" : bar ? "out" : "half"; q.mouth = "open"; }
      else { q.stride = .25; q.l = q.r = 0; q.dy = Math.abs(Math.sin(w)) * 1.5; q.dx = 0; q.al = q.ar = ph < .45 ? "clap" : "down"; q.mouth = "smile"; }
    } else if (this.yard && !hb.trip && p.here > .9) this.yard.pose(p, q, this.beat, 0, this.calm);
    if (silent) { q.hx = Math.sin(this.t * .5 + p.seed) * 1.1; q.dy = 0; q.mouth = r > .6 ? "flat" : "smile"; if (r > .82) q.ar = "phone"; if (p.id === "couple") q.hx = .8; }
    const c = this.t - this.call.at;
    if (c < 6 && r < this.call.part) {
      if (this.call.what === "hands") both("up"); else if (this.call.what === "low") { q.low = c < 4 ? 1 : 0; if (c >= 4) { q.dy = Math.sin(clamp((c - 4) * 2) * Math.PI) * 9; both("up"); } }
      else if (this.call.what === "noise") { q.mouth = "open"; q.al = r > .5 ? "up" : "half"; q.ar = "up"; q.dy = Math.abs(Math.sin(this.t * 9 + p.seed)) * 1.6; } else if (this.call.what === "clap") both(ph < .45 ? "clap" : "half");
    }
    const busy = !!this.pit && p.here > .9 && !hb.trip && this.pit.pose(p, q, this.beat, e.section === "build" ? e.build : 0, this.calm); // the pit has its own ways
    const roar = this.t - this.roar.at;
    if (!busy && roar < 3.2 && r < this.roar.part) { if (this.roar.kind === "cheer") { both(r < this.roar.part * .7 ? "up" : "clap"); q.mouth = "open"; q.eyes = "wide"; q.low = 0; q.dy = Math.abs(Math.sin(this.t * 8 + p.seed)) * 3.2; } else { q.al = r % .1 > .05 ? "down" : "thumb"; q.ar = "thumb"; q.mouth = r % .07 > .03 ? "open" : "sad"; q.dy = 0; q.hx = Math.sin(this.t * 7 + p.seed) * .9; } }
    for (const s of this.scenes) {
      const a = this.t - s.at;
      if (s.what === "sing" && r < .92) { q.mouth = Math.floor(b / 2 + r) % 2 ? "open" : "smile"; q.eyes = r < .4 ? "shut" : q.eyes; both(r < .7 ? "up" : "half"); q.dx = Math.sin(b * Math.PI / 2) * 3; q.hx = Math.sin(b * Math.PI / 2) * 1.2; q.low = 0; }
      if (s.what === "lights" && !p.id && r < .72) { q.ar = "phone"; q.al = "down"; q.dy *= .3; q.dx = Math.sin(this.t * 1.6) * 2; }
      if (s.what === "wave") { const front = (a / s.secs) * 2 % 1 * 1.3 - .15, d = Math.abs(p.x - front); if (d < .09) { both("up"); q.dy = 4 * (1 - d / .09); q.mouth = "open"; } }
      if (s.what === "surf") { const x = (s.seed % 2 ? a / s.secs : 1 - a / s.secs) * 1.24 - .12; if (Math.abs(p.x - x) < .07 && Math.abs(p.z - .6) < .18) { both("up"); q.mouth = "open"; q.low = 0; } }
      if (s.what === "sit" && this.t - this.dropAt > 2 && r < .85) { q.low = clamp(a) * 1; q.dy = 0; both("down"); }
      if (s.what === "photo" && Math.abs(p.x - (.25 + (s.seed % 50) / 100)) < .08 && p.z > .45) { both("up"); q.mouth = "smile"; q.dy = 0; }
    }
    if (this.t - this.scratch < 1.1 && r < .5) { q.hx = Math.sin(this.t * 22) * 1.4; if (r < .2) q.ar = "up"; }
    const hop = this.t - p.hop; if (hop < 1.4) { q.ar = "wave"; q.mouth = "smile"; if (hop < .45) q.dy = Math.sin(hop / .45 * Math.PI) * 6; }
    if (!busy && !silent && !inDrop && !q.hx) q.hx = hb.look; else if (silent) q.hx = hb.look + Math.sin(this.t * .5 + p.seed) * .4;
    if (hb.blink - this.t < .12 && q.eyes === "open") q.eyes = "shut";
    if (this.t - hb.cup < 70 && !p.id && (q.ar === "down" || q.ar === "half")) q.ar = "cup";
    if (hb.trip && this.t > hb.trip.at) { const s = this.t * 9 + p.seed; q.dy = hb.walk ? Math.abs(Math.sin(s)) * .8 : 0; q.l = hb.walk ? Math.max(0, Math.sin(s)) * 2.4 : 0; q.r = hb.walk ? Math.max(0, -Math.sin(s)) * 2.4 : 0; q.dx = 0; q.low = 0; q.hx = hb.walk ? hb.face * 1.6 : 0; q.al = "down"; q.ar = this.t - hb.cup < 1 ? "cup" : "down"; q.mouth = "flat"; }
    const level: Partial<Record<Arm, number>> = { down: 0, half: 1, up: 2 };
    for (const [k, side] of [["al", 0], ["ar", 1]] as const) { const w = level[q[k]]; if (w != null) q[k] = (["down", "half", "up"] as const)[this.habits.arm(i, side, w, this.dt)]; else this.habits.list[i].arms[side] = q[k] === "wave" || q[k] === "phone" ? 2 : 1; }
    if (this.sign?.who === p && this.t - this.sign.at < 11) { q.al = q.ar = "up"; q.mouth = "open"; }
    if (p.look.carry && q.ar !== "phone") q.ar = "up";
    if (p.id === "raver" && q.al === "down" && amp > .15) both("half");
    if (n.venue === "space" && !silent) { q.dy = q.dy * .8 + Math.abs(Math.sin(this.t * 1.1 + p.seed)) * 2.2 * amp; const s = this.scenes.find((x) => x.what === "special"); if (s) { const a = this.t - s.at; q.dy += Math.sin(clamp(a / s.secs) * Math.PI) * (9 + r * 16); q.l = 1.5 + Math.sin(this.t * 2 + p.seed); q.r = 1.5 - Math.sin(this.t * 2 + p.seed); q.al = "out"; if (!p.look.carry) q.ar = "out"; q.eyes = "wide"; } }
    if (this.calm) { q.dy = Math.min(q.dy, 2.5); }
    return q;
  }

  private dt = .03;
  /** Friends mostly move alike, and change what they do every eight bars. When the song suggests a move, many pick that one. */
  private moveOf(group: number, p: Who, phrase: number) { const own = mix(p.seed, phrase + 7); if (this.style && own < .45) return this.style; if (own < .7) return KINDS[Math.floor(mix(group, phrase) * 7)]; return own < .88 ? p.dance : KINDS[Math.floor(mix(p.seed, phrase + 3) * 7)]; }

  /** Five ways for the lamps to move; every song gets its own. Returns across, down and brightness. */
  private lamp(i: number, n: number): [number, number, number] {
    let h = 0; for (const ch of this.now.song) h = (h * 31 + ch.charCodeAt(0)) >>> 0; const way = this.calm ? 0 : h % 5, sp = this.calm ? .12 : .3, a = this.t * sp * (i % 2 ? 1 : -1) + i * 2.1, bar = Math.floor(this.beat / 4), step = Math.floor(this.beat);
    if (way === 1) return [.12 + .76 * ((i + step * .5) % n) / Math.max(1, n - 1), .62 + (step % 2) * .12, step % n === i ? 1.35 : .5];
    if (way === 2) return [.5 + (i - (n - 1) / 2) * .3, .66, .75 + .6 * Math.pow(1 - (this.beat % 1), 2)];
    if (way === 3) return [.5 + Math.sin(this.beat * Math.PI / 8 + i * .9) * .44, .6 + .12 * Math.cos(this.beat * Math.PI / 8 + i), 1];
    if (way === 4) return [bar % 2 ? .24 + i * .08 : .76 - i * .08, .56 + i * .12, 1.05];
    return [.5 + Math.sin(a) * .42, .62 + Math.cos(a * 1.3) * .16, 1];
  }

  private env(): Env { const n0 = this.now, s = n0.sky, v = VENUES[this.now.venue] ?? VENUES.basement; const e = s.city ? { hour: s.hour, up: s.up, down: s.down, rain: s.rain, snow: s.snow, cloud: s.cloud } : { hour: (v.party + n0.minutes * 2.2 / 60) % 24, up: 6.5, down: 19, rain: 0, snow: 0, cloud: .15 }; const x = { ...e, night: 0 }; x.night = nightness(x); return x; }

  private draw() {
    const { g, w, h } = this, base = VENUES[this.now.venue] ?? VENUES.basement, v = { ...base, lamps: this.lamps.length ? this.lamps : base.lamps }, e = this.env(), y = Math.round(h * v.wall), n = this.now;
    const key = [n.venue, w, h, Math.floor(e.hour * 6), e.up, e.down, e.cloud].join();
    if (key !== this.backKey) { this.backKey = key; this.back.width = w; this.back.height = h; v.back(this.back.getContext("2d")!, w, h, y, e); }
    g.globalCompositeOperation = "source-over"; g.globalAlpha = 1; g.imageSmoothingEnabled = false; g.drawImage(this.back, 0, 0);
    const since = this.t - this.dropAt, drop = since < 6 ? Math.min(1, since / .18) * (1 - since / 6) * this.power : 0;
    const live: Live = { t: this.t, beat: this.beat, bass: this.bass, energy: this.energy, drop, calm: this.calm };

    const span = h - y, dimTo = v.dark, dimBy = v.outside ? e.night * .5 : .42;
    const V: View = { g, w, h, y, t: this.t, beat: this.beat, bass: this.bass, energy: this.energy, calm: this.calm, lamps: v.lamps, feet: (z) => y + 9 + z * (span + 6), tall: (z) => 22 + z * 47, dim: (c) => c };
    const led = this.fx.find((f) => f.what === "wall"); if (led) wall(V, led);
    const todo = this.scenes.filter((s) => (DEPTH[s.what] ?? 9) < 1).sort((a, b) => DEPTH[a.what] - DEPTH[b.what]);
    const glow: Glow = [], seen = this.who.filter((p) => p.here > 0).sort((a, b) => a.z + a.oz - b.z - b.oz);
    this.rig.shoot(g, w, h, y, false);
    g.fillStyle = "#120c1e";
    for (const p of seen) {
      while (todo.length && DEPTH[todo[0].what] < p.z + p.oz) scene(V, todo.shift()!);
      const s = p.here * p.here * (3 - 2 * p.here), side = p.x < .5 ? -1 : 1, x = (p.x + p.ox + side * (1 - s) * .5) * w, pz = p.z + p.oz, ht = 22 + pz * 47, fy = y + 9 + pz * (span + 6), q = (p.q = this.pose(p));
      if (s < 1) { q.l = Math.max(0, Math.sin(this.t * 11 + p.seed)) * 2; q.r = Math.max(0, -Math.sin(this.t * 11 + p.seed)) * 2; }
      g.globalAlpha = .3; const sw = ht * .3; R(g, "#120c1e", x - sw / 2, fy - 1, sw, Math.max(1, ht * .05)); g.globalAlpha = 1;
      const fl = this.flips.find((f) => f.p === p), fa = fl ? (this.t - fl.at) / .92 : -1;
      if (fl && fa > 0 && fa < 1) { // over backwards, drawn small and turned in eight steps so that it stays made of pixels
        const c = this.pad, size = Math.ceil(ht * 1.5), pg = c.getContext("2d")!; c.width = c.height = size; const turn = Math.round(clamp((fa - .1) / .8) * 8) / 8 * Math.PI * 2 * -fl.way, up = Math.sin(fa * Math.PI) * ht * 1.25;
        person(pg, size / 2, size / 2 + ht / 2, ht, p.look, { ...q, dy: 0, dx: 0, hx: 0, hy: 0, low: fa > .18 && fa < .82 ? .45 : 0, l: 0, r: 0, al: fa < .3 || fa > .75 ? "up" : "half", ar: fa < .3 || fa > .75 ? "up" : "half", mouth: "open" }, [], this.t, this.beat);
        g.save(); g.translate(Math.round(x), Math.round(fy - ht / 2 - up)); g.rotate(turn); g.drawImage(c, -Math.round(size / 2), -Math.round(size / 2)); g.restore(); p.top = fy - ht - up;
      } else p.top = person(g, x, fy, ht, p.look, q, glow, this.t, this.beat); p.sx = x; p.sy = fy; p.sh = ht;
    }

    if (this.sign && this.sign.who.sh) { const { text, at, who: p } = this.sign, a = this.t - at; if (a > 11 || p.here < .9) this.sign = null; else { const W = wide(text, 1) + 7, lift = Math.round(Math.min(1, a * 3, (11 - a) * 3) * 11), X = Math.round(p.sx - W / 2 + Math.sin(this.beat * Math.PI / 2) * 1.5), Y = Math.round(p.top - 2 - lift); R(g, "#120c1e", X - 1, Y - 1, W + 2, 11); R(g, "#f4e9d8", X, Y, W, 9); letters(g, text, X + 4, Y + 2, "#b3203c", 1); } }
    while (todo.length) scene(V, todo.shift()!);
    // light: the room's own, then lamps on the crowd in time with the music
    const lg = this.light.getContext("2d")!, lw = this.light.width, lh = this.light.height, nightly = v.outside ? e.night : .75 + e.night * .25;
    lg.globalCompositeOperation = "source-over"; lg.globalAlpha = 1; const lift = clamp(.22 + this.energy * .1 + drop * .3);
    lg.fillStyle = blend(blend("#ffffff", v.dark, clamp(nightly)), "#ffffff", lift * .6); lg.fillRect(0, 0, lw, lh);
    if (v.outside) { lg.fillStyle = blend("#ffffff", v.dark, clamp(nightly) * .3); lg.fillRect(0, 0, lw, (y - 16) / 2); } // the sky keeps its own light
    if (e.cloud > .6 && v.outside) { lg.globalAlpha = .12; lg.fillStyle = "#30364a"; lg.fillRect(0, 0, lw, lh); }
    lg.globalCompositeOperation = "lighter";
    const pool = (c: string, x: number, yy: number, rx: number, ry: number, a: number) => { const [r1, g1, b1] = hex(c); for (let i = 0; i < 9; i++) { const s = 1 - i * .105; lg.globalAlpha = 1; lg.fillStyle = rgb([r1 * a * .135, g1 * a * .135, b1 * a * .135]); lg.beginPath(); lg.ellipse(x, yy, rx * s, ry * s, 0, 0, 7); lg.fill(); } };
    const beatOn = Math.pow(1 - (this.beat % 1), 1.6), on = this.now.ear.section === "silence" ? .5 : 1, amt = nightly * on;
    const spots = v.lamps.map((c, i) => { const [x, yy, a] = this.lamp(i, v.lamps.length); return { c, x, y: yy, a: a * (.45 + (this.calm ? .15 : beatOn * .4) * this.energy + drop * .5) }; });
    const e2 = n.ear; // the lights go down while it builds, so that the drop is bright
    for (const p of spots) pool(blend(p.c, "#ffffff", .32), lw * p.x, lh * p.y, lw * .17, lh * .24, amt * p.a * (1 - this.rig.hush * .6) * (e2.section === "build" ? 1 - .38 * e2.build : 1));
    this.rig.lights(pool, lw, lh, y / 2);
    if (this.t - this.flick.at < .5) pool(v.lamps[0], lw * this.flick.side, lh * .7, lw * .2, lh * .3, (1 - (this.t - this.flick.at) * 2) * .9);
    for (const s of this.scenes) { const f = follow(s, this.t); if (f) pool("#fff3d6", lw * f[0], lh * f[1], lw * .1, lh * .2, 1.05 * nightly); }
    for (const f of this.flips) if (this.t - f.at < 1.3 && f.p.sh) pool("#fff3d6", f.p.sx / 2, (f.p.sy - f.p.sh * .7) / 2, lw * .07, lh * .2, 1.1 * nightly);
    if (this.pit && !this.pit.shut) pool("#ffcfa0", lw * this.pit.x, (y + 9 + this.pit.z * (span + 6)) / 2, lw * .19, lh * .17, (.35 + this.bass * .35 + (n.ear.section === "build" ? n.ear.build * .5 : 0)) * nightly);
    if (this.pit?.shut) { const a = Math.max(0, 1 - Math.max(0, this.t - this.pit.shut - 20) / 5) * (this.calm ? .5 : .42 + .4 * beatOn); pool("#ffe6c4", lw * this.pit.x, (y + 9 + (this.pit.z - .12) * (span + 6)) / 2, lw * .18, lh * .2, a * nightly); } // the lights stay on the pit, with the kick
    if (this.yard) pool("#fff3d6", lw * .5, (y + 9 + .5 * (span + 6)) / 2, lw * .13, lh * .22, .9 * nightly);
    const gold = this.fx.find((f) => f.what === "gold"); if (gold) pool("#ffb13b", lw / 2, lh * .7, lw * .7, lh * .6, .5);
    pool("#fff0d8", lw / 2, lh * 1.08, lw * .62, lh * .42, amt * (.3 + this.bass * .22 + drop * .3)); // from the booth, on the front rows
    if (n.venue === "rave") [.07, .155, .44, .83, .93].forEach((x, i) => pool(["#ff4fa3", "#4fffd2", "#9d6bff", "#e6ff4f", "#4fd8ff"][i], lw * x, y / 2 - 8, 34, 26, nightly * (.65 + this.bass * .5)));
    if (n.venue === "club") { pool("#ff4fa3", lw * .5, y / 2 - 44, 60, 18, .7); pool("#ffd36b", lw * .5, y / 2 - 14, lw * .24, 26, .55); }
    if (n.venue === "desert") { pool("#ff9c4a", lw * .5, y / 2 - 20, 40, 34, nightly * (.7 + this.bass * .4)); for (let i = 0; i < 7; i++) pool("#ff9c4a", lw * (.03 + i * .157), y / 2, 17, 13, nightly * .6); }
    if (n.venue === "arcade") for (let i = 0; i < 6; i++) pool(["#4fffd2", "#ff4fa3", "#ffe14f"][i % 3], lw * (.08 + i * .168), y / 2 - 14, 34, 24, .6);
    if (n.venue === "space") pool("#8fb8ff", lw * .3, y / 2 - 6, 62, 46, .6);
    if (n.venue === "haunted") { pool("#ffb84a", lw * .5, 14, 46, 24, .8 + Math.sin(this.t * 9) * .05); pool("#7dff9b", lw * .5, lh, lw * .6, 26, .35); }
    if (n.venue === "nye") { pool("#ffe9a8", lw * .5, y / 2 - 33, 40, 34, .85); pool("#ffd84a", lw * .5, 4, lw * .6, 26, .5); }
    if (n.venue === "villa") { pool("#ffcf7a", lw * .76, y / 2 - 6, lw * .22, 24, nightly * .75); pool("#ffcf7a", lw * .26, y / 2 - 6, lw * .28, 13, nightly * .6); pool("#9fe0ea", lw * .36, y / 2 - 9, 26, 18, nightly * .5); }
    if (n.venue === "beach") pool("#ff9c4a", lw * .54, y / 2, 62, 34, nightly * (.7 + this.bass * .3));
    if (n.venue === "ski-lodge") pool("#ff9c4a", lw * .1 + 13, y / 2 - 6, 46, 36, .7 + this.bass * .3);
    if (n.venue === "pool") pool("#3be0d0", lw / 2, y / 2 + 6, lw * .34, 17, nightly * .9);
    if (n.venue === "house-party") { pool("#ffe2a0", lw * .53, y / 2 - 26, 34, 28, .7); pool("#ffe9b0", lw * .74 + 12, y / 2 - 18, 26, 36, .8); }
    if (n.venue === "basement") pool("#ffd98a", lw * .8 + 8, y / 2 - 20, 26, 30, .8);
    if (n.venue === "festival") for (const x of [.1, .21, .32, .62]) pool("#ffd98a", lw * x, y / 2 - 4, 16, 10, nightly * .7);
    if (this.point) pool("#fff6dc", this.point[0] / 2, this.point[1] / 2, 26, 24, .85); // your own spotlight
    g.globalCompositeOperation = "multiply"; g.drawImage(this.light, 0, 0, lw, lh, 0, 0, lw * 2, lh * 2);

    // beams through the haze, from the far wall towards you
    if (amt > .25 && !this.calm && RIGS[n.venue]?.rays) {
      g.globalCompositeOperation = "lighter";
      v.lamps.forEach((c, i) => { const x0 = w * (.18 + i * .64 / Math.max(1, v.lamps.length - 1)), x1 = w * spots[i].x, al = spots[i].a / .6 * amt * (.05 + this.energy * .05 + drop * .09); g.fillStyle = c; g.globalAlpha = al; for (let j = 14; j < h * .8; j += 2) { const f = j / (h * .8), half = 1 + f * 17; g.fillRect(Math.round(x0 + (x1 - x0) * f - half), j, Math.round(half * 2), 1); } });
      g.globalAlpha = 1;
    }
    g.globalCompositeOperation = "source-over"; v.glow(g, w, h, y, e, live);
    // the back wall's lights must not cover people standing in front of them
    for (const p of seen) if (p.top < y + 4 && p.here > .98) this.over(p, glow, e, v.dark, nightly);
    for (const s of glow) { g.globalAlpha = .22; R(g, s.c, s.x - 2, s.y - 2, s.w + 4, s.h + 4); g.globalAlpha = 1; R(g, s.c, s.x, s.y, s.w, s.h); }
    for (const p of seen) if (this.t - p.heart < 3) { const a = this.t - p.heart; for (let i = 0; i < 3; i++) { const X = p.sx - 8 + i * 8 + Math.sin(a * 4 + i) * 2, Y = p.top - 6 - a * 9 - i * 3; R(g, "#ff5d7a", X, Y, 2, 2); R(g, "#ff5d7a", X + 3, Y, 2, 2); R(g, "#ff5d7a", X, Y + 1, 5, 2); R(g, "#ff5d7a", X + 1, Y + 3, 3, 1); R(g, "#ff5d7a", X + 2, Y + 4, 1, 1); } }
    if (v.outside || n.venue === "warehouse") this.weather(e, v.outside ? w : 0);
    const odd = this.scenes.find((s) => s.what === "special"); if (odd) { const a = this.t - odd.at; surprise(n.venue, g, w, h, y, a, a / odd.secs, live); if (n.venue === "nye" && a > 10 && !this.rang) { this.rang = true; this.confetti(160); this.effect("fireworks"); this.effect("balloons"); this.roar = { kind: "cheer", at: this.t, part: 1 }; } } else this.rang = false;
    V.dim = (c) => blend(c, dimTo, dimBy);
    for (const s of this.scenes) if ((DEPTH[s.what] ?? 9) >= 1) scene(V, s);
    this.rig.fog(g, w, h, y); this.rig.shoot(g, w, h, y, true); this.rig.lasers(g, w, h, this.beat, { ...n.ear, genre: n.genre }, this.calm, v.lamps);
    effects(V, this.fx); floats(g, this.t, this.floats);
    for (const b of this.bits) R(g, b.c, b.x, b.y, Math.sin(b.life * 9) > 0 ? 3 : 1, 2);
    const o = this.view, [cx, cy] = this.corner(), z = this.cam.z, hit = this.calm ? 0 : Math.max(0, 1 - since * 2.2) * this.power, jolt = Math.round(Math.sin(since * 40) * hit * 2 + (n.venue === "boat" && !this.calm && z === 1 ? Math.sin(this.t * .55) * 1.6 : 0));
    o.imageSmoothingEnabled = false; if (jolt) { o.fillStyle = "#0f0a14"; o.fillRect(0, 0, w, h); } o.drawImage(this.buf, cx, cy, w / z, h / z, 0, jolt, w, h);
  }

  /** Draw a far dancer again, dimmed by hand, where a glowing thing was painted over them. */
  private over(p: Who, _glow: Glow, _e: Env, darkc: string, night: number) {
    const k = p.look, mix = (c: string) => blend(c, darkc, clamp(night) * .55);
    person(this.g, p.sx, p.sy, p.sh, { ...k, accent: k.accent && mix(k.accent), skin: mix(k.skin), hair: mix(k.hair), top: mix(k.top), legs: mix(k.legs), shoes: mix(k.shoes) }, p.q ?? this.pose(p), [], this.t, this.beat, mix);
  }
  private weather(e: Env, w: number) {
    if (!w) return; const g = this.g, h = this.h;
    if (e.rain) { const n = Math.round(w * .45 * e.rain); for (let i = 0; i < n; i++) { const f = (this.t * (1.5 + (i % 7) * .08) + i * .6180339) % 1; g.globalAlpha = .45; R(g, "#a9c7e8", (i * 97.3 + f * -18) % w, f * h, 1, 5); } }
    if (e.snow) { const n = Math.round(w * .4 * e.snow); for (let i = 0; i < n; i++) { const f = (this.t * (.1 + (i % 7) * .012) + i * .6180339) % 1; g.globalAlpha = .9; R(g, "#ffffff", (i * 97.3 + Math.sin(this.t + i) * 8) % w, f * h, 1 + (i % 3 === 0 ? 1 : 0), 1 + (i % 3 === 0 ? 1 : 0)); } }
    g.globalAlpha = 1;
  }
}
