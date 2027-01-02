/** A pit that behaves like one. People make room, a dozen run in a circle with a gap to whoever is in front, and on the drop they charge in, shove and bounce off each other. */
import type { Pose, Turn } from "./person";
import { mix } from "./habits";
import { clamp } from "./px";

type Body = { id: string; x: number; z: number; ox: number; oz: number; seed: number; here: number; look: { carry?: unknown } };
type Runner = { u: number; v: number; pu: number; pv: number; r: number; lane: number; hit: number; way: number; side: number; hv: number; turn: Turn; turned: number; sp: number };
const DEEP = .31, FAR = 2.6, GAP = .165; // how deep the hole is, and how far out people still move over
const TAU = Math.PI * 2;
/** How much floor somebody takes up, as part of their height: across, and towards you. */
export const ROOM = [.37, .2];

export class Mosh {
  shut = 0; done = false; hits: [number, number][] = [];
  private wide = .19; private size = 0; private runners = new Map<Body, Runner>(); private ending = 0; private beat = -1; private t = 0; private calmFor = 0; private taken = 0;
  private a = 118; private b = 45; private joined = -9; private down: { p: Body; at: number; by: Body[] } | null = null; private fell = 0;
  constructor(public x: number, public z: number, public wall: boolean, public at: number, private watch = false) {} // `watch`: nobody runs, they only make room for a dancer
  end(t: number) { if (!this.ending) this.ending = t; }
  has(p: Body) { return this.runners.has(p); }

  /** Where somebody stands who is not in it: everyone moves over a little, so nobody piles up at the edge. */
  private aside(p: Body): [number, number] {
    const R0 = this.size, WIDE = this.wide;
    if (this.wall) { const d = p.x - this.x, s = d < 0 || (!d && p.seed % 2) ? -1 : 1, half = s < 0 ? this.x + .05 : 1.05 - this.x, g = GAP * R0 * (1 + .1 * Math.sin(p.z * 19 + 1) + .07 * Math.sin(p.z * 47) + .34 * (mix(p.seed, 83) - .5)); return [this.x + s * (g + Math.abs(d) * Math.max(.2, 1 - g / half)), p.z]; }
    const u = (p.x - this.x) / WIDE, v = (p.z - this.z) / DEEP, a = Math.atan2(v, u || (p.seed % 2 ? .05 : -.05)), R = R0 * 1.1 * (1 + .05 * Math.sin(a * 3 + 1) + .04 * Math.sin(a * 7)), k0 = this.taken ? clamp((this.t - this.shut) * 2) * (this.ending ? 1 - clamp((this.t - this.ending) / 2.4) : 1) : 0;
    /** Those who jumped in left room behind, and the others close up around them. */
    const far = (d: number, side = 0) => { if (d >= FAR) return d; const open = Math.sqrt(R * R + d * d * (1 - R * R / (FAR * FAR))); if (!k0) return open; const left = Math.sqrt(Math.max(0, this.taken ** 2 - side * side)), rim = Math.sqrt(Math.max(0, 1.5 - side * side)), near = d < left ? rim + .1 * d : rim + (d - left) * (FAR - rim) / (FAR - left); return open + (near - open) * k0; };
    if (v > 0) { const s = u < 0 || (!u && p.seed % 2) ? -1 : 1; return [this.x + s * far(Math.abs(u), v) * WIDE, p.z]; } // towards the booth it stays open, so that you can look in
    const d = Math.hypot(u, v), k = d > .02 ? far(d) / d : 0; return k ? [this.x + u * k * WIDE, this.z + v * k * DEEP] : [this.x + Math.cos(a) * R * WIDE, this.z - Math.abs(Math.sin(a)) * R * DEEP];
  }
  private add(p: Body, lane = 0) { const u = (p.x + p.ox - this.x) / this.wide, v = (p.z + p.oz - this.z) / DEEP; this.runners.set(p, { u, v, pu: 0, pv: 0, r: Math.hypot(u, v), lane, hit: -9, way: 0, side: Math.sign(u) || 1, hv: v, turn: "", turned: -9, sp: 50 }); }
  private can(p: Body) { return p.here > .95 && !this.runners.has(p) && !p.look.carry && !["drinks", "critic", "dad"].includes(p.id); }
  private out(p: Body) { return Math.hypot((p.x + p.ox - this.x) / this.wide, (p.z + p.oz - this.z) / DEEP); }
  /** The length of a small piece of the circle as you see it. The near and far side are long, the sides are short. */
  private arc(th: number) { return .78 * Math.hypot(this.a * Math.sin(th), this.b * 1.35 * Math.cos(th)); }
  private between(from: number, to: number) { let d = (to - from) % TAU; if (d < 0) d += TAU; let s = 0; for (let i = 0; i < 8; i++) s += this.arc(from + d * (i + .5) / 8) * d / 8; return s; }

  /** Round and round. Everyone watches the gap in front of them, so the circle stays a circle. */
  private circle(h: number, hold: boolean, power: number, who: Body[]) {
    const all = [...this.runners].map(([p, m]) => ({ p, m, th: Math.atan2(m.v, m.u) })).sort((x, y) => x.th - y.th), n = all.length, round = this.between(0, Math.PI) * 2, most = Math.max(5, Math.min(13, Math.floor(round / 34)));
    if (!hold && n < most && this.size > .7 && this.t - this.joined > .16) { // somebody steps in where there is room
      let best: Body | null = null, near = 9; const room = Math.min(26, (round / most) * .7);
      for (const p of who) { if (!this.can(p) || (p.id && p.id !== "raver" && p.id !== "shuffler")) continue; const d = this.out(p) + mix(p.seed, 93) * .5; if (d > near || d > 2.4) continue; const th = Math.atan2(p.z + p.oz - this.z, (p.x + p.ox - this.x) / this.wide * DEEP); if (all.some((o) => this.between(o.th, th) < room || this.between(th, o.th) < room)) continue; near = d; best = p; }
      if (best) { this.add(best, (n % 2 ? 1 : -1) * (.03 + mix(best.seed, 91) * .06)); this.joined = this.t; }
    }
    const fair = round / Math.max(n, 1), least = hold ? fair * .8 : Math.min(27, fair * .85);
    for (let go = 0; go < 3; go++) for (let i = 0; i < n && n > 1; i++) { const a = all[i], b = all[(i + 1) % n], gap = this.between(a.th, b.th); if (gap < least) { const k = (least - gap) * Math.min(.5, h * 9); a.th -= k / Math.max(20, this.arc(a.th)); b.th += k / Math.max(20, this.arc(b.th)); } } // never on each other's heels
    all.forEach(({ p, m, th }, i) => {
      const ahead = all[(i + 1) % n], gap = n > 1 ? this.between(th, ahead.th) : 99, want = (hold ? 0 : 92 + 20 * mix(p.seed, 95)) * power * clamp((gap - 12) / Math.max(18, Math.min(fair, 60) - 12), .1, 1.45), r = hold ? .99 + m.lane * .4 : .78 + m.lane + .025 * Math.sin(this.t * 2.3 + p.seed);
      const sp = (m.sp += (want - m.sp) * Math.min(1, h * 4)), th2 = th + sp / Math.max(20, this.arc(th)) * h; m.r += (r - m.r) * Math.min(1, h * 2.6);
      const u = m.r * Math.cos(th2), v = m.r * Math.sin(th2); m.pu = (u - m.u) / Math.max(h, .001); m.pv = (v - m.v) / Math.max(h, .001); m.u = u; m.v = v; m.way += Math.hypot(m.pu * this.a, m.pv * this.b * 1.35) * h / this.a;
      if (hold) this.look(m, this.inward(m.u, m.v)); else this.look(m, this.heading(m));
    });
  }
  private heading(m: Runner): Turn { const k = m.turn === "left" || m.turn === "right" ? .75 : 1.05; return Math.abs(m.pu) > Math.abs(m.pv) * k ? (m.pu > 0 ? "right" : "left") : m.pv < 0 ? "away" : ""; }
  /** Which way to stand to see the middle. */
  private inward(u: number, v: number): Turn { return Math.abs(u) > Math.abs(v) * .8 ? (u > 0 ? "left" : "right") : v > 0 ? "away" : ""; }
  private look(m: Runner, turn: Turn, every = .1) { if (turn !== m.turn && this.t - m.turned > every) { m.turn = turn; m.turned = this.t; } }

  step(t: number, dt: number, beat: number, build: number, section: string, who: Body[], calm: boolean, W = 620, span = 146) {
    this.t = t; this.hits = []; this.wide = clamp(118 / W, .13, .23); this.a = this.wide * W; this.b = DEEP * span; const ago = this.shut ? t - this.shut : 0, h = Math.min(.03, dt), power = calm ? .45 : 1;
    if (this.shut && !this.ending) { this.calmFor = section === "drop" ? 0 : this.calmFor + dt; if (ago > 26 || ago > 5 && this.calmFor > 2.5) this.ending = t; }
    const leaving = this.ending ? clamp((t - this.ending) / 2.4) : 0, want = this.ending ? 0 : this.watch ? .74 : !this.shut ? 1 + .06 * build : this.wall ? clamp(1 - ago * 1.5) : .8;
    this.size += (want - this.size) * Math.min(1, dt * (this.ending ? 1.6 : this.shut ? 6 : 1.5));
    if (this.ending && t - this.ending > 3.6) { this.done = true; this.runners.clear(); return; }
    if (this.watch) return;
    if (!this.wall && !this.shut && !this.ending) { this.circle(h, build > .86, power, who); return; }
    if (this.shut && !this.ending && ago < .5) { // everybody in
      const most = this.wall ? 44 : 25, near = (p: Body) => (this.wall ? Math.abs(p.x + p.ox - this.x) / (GAP + .15) : this.out(p) / 1.75);
      const come = who.filter((p) => this.can(p) && near(p) < 1).sort((p, q) => near(p) - near(q)).slice(0, Math.max(0, most - this.runners.size)); for (const p of come) { if (!this.wall) this.taken = Math.max(this.taken, this.out(p)); this.add(p); }
    }
    const all = [...this.runners.entries()], b = Math.floor(beat * 2), knock = b !== this.beat; this.beat = b; const swirl = !this.wall && Math.floor(ago / 7) % 2 === 1 ? 1.5 : 0;
    this.help(t, ago, all, leaving > 0 || calm);
    for (const [p, m] of all) {
      let fu = 0, fv = 0; const d = Math.hypot(m.u, m.v) || .01, hurt = this.down?.p === p;
      if (leaving) { const [hx, hz] = this.aside(p), k = 2 + leaving * 7; fu = ((hx - this.x) / this.wide - m.u) * k; fv = ((hz - this.z) / DEEP - m.v) * k; m.pu *= 1 - Math.min(1, h * 4); m.pv *= 1 - Math.min(1, h * 4); }
      else if (hurt) { m.pu *= 1 - Math.min(1, h * 9); m.pv *= 1 - Math.min(1, h * 9); }
      else if (this.wall && ago < .85) { fu = (-m.side * (1.9 + mix(p.seed, 97) * 1.4) * power - m.pu) * 9; if (m.u * m.side < .1) fu *= .2; fv = (m.hv - m.v) * 3; } // both walls run
      else {
        fu = -m.u * (this.wall ? 1.4 : 2) - m.pu * 3.1 - m.v / d * swirl; fv = (this.wall ? (m.hv - m.v) * 2.2 : -m.v * 2) - m.pv * 3.1 + m.u / d * swirl;
        if (this.down) { const q = this.runners.get(this.down.p)!, du = m.u - q.u, dv = m.v - q.v, k = Math.hypot(du, dv) || 1; const i = this.down.by.indexOf(p); if (i >= 0) { fu += (q.u + (i ? .24 : -.24) - m.u) * 34 - m.pu * 6; fv += (q.v - .03 - m.v) * 34 - m.pv * 6; } else if (k < .62) { fu += du / k * 13; fv += (dv / k - .4) * 9; } } // room for the one on the floor
        if (knock && Math.random() < .42) { const o = all[Math.floor(Math.random() * all.length)][1], q = Math.hypot(o.u - m.u, o.v - m.v) || 1, j = (1.9 + Math.random() * 2.2) * power; m.pu += (o.u - m.u) / q * j + (Math.random() - .5); m.pv += ((o.v - m.v) / q * j + (Math.random() - .5)) * (this.wall ? .5 : 1); this.look(m, o.u > m.u ? "right" : "left", .5); }
      }
      m.pu += fu * h; m.pv += fv * h; const s = Math.hypot(m.pu, m.pv); if (s > 4) { m.pu *= 4 / s; m.pv *= 4 / s; }
      m.u += m.pu * h; m.v += m.pv * h; m.way += s * h;
      if (!leaving && !this.wall) { const e = Math.hypot(m.u, m.v), rim = 1.04; if (e > rim && ago > .6) { m.u *= rim / e; m.v *= rim / e; const n = (m.pu * m.u + m.pv * m.v) / (rim * rim); if (n > 0) { m.pu -= 1.7 * n * m.u; m.pv -= 1.7 * n * m.v; m.hit = t; } } } // thrown back in by those around
      if (leaving || ago < .9) this.look(m, leaving > .8 ? "" : this.heading(m), .2); else if (t - m.turned > 1.1 + mix(p.seed, 77)) this.look(m, (["", "left", "right", "", "away"] as Turn[])[Math.floor(Math.random() * 5)]);
    }
    for (let go = 0; go < 3; go++) for (let i = 0; i < all.length; i++) for (let j = i + 1; j < all.length; j++) { // nobody walks through anybody
      const a = all[i][1], c = all[j][1], ht = 22 + (this.z + (a.v + c.v) / 2 * DEEP) * 47, ru = ht * ROOM[0] / this.a, rv = ht * ROOM[1] / this.b, du = (c.u - a.u) / ru, dv = (c.v - a.v) / rv; if (Math.abs(du) > 1 || Math.abs(dv) > 1) continue; const q = Math.hypot(du, dv) || .01; if (q >= 1) continue;
      const nu = du / q, nv = dv / q, push = (1 - q) * .5 * (leaving ? .3 : .8); a.u -= nu * push * ru; a.v -= nv * push * rv; c.u += nu * push * ru; c.v += nv * push * rv; if (go) continue;
      const into = (a.pu - c.pu) * nu + (a.pv - c.pv) * nv; if (into > 0) { const k = into * .86; a.pu -= nu * k; a.pv -= nv * k; c.pu += nu * k; c.pv += nv * k; if (into > 1.5) { a.hit = c.hit = t; if (into > 3 && Math.random() < .35) this.hits.push([this.x + a.u * this.wide, this.z + a.v * DEEP]); } }
    }
  }
  /** The one rule of every pit: somebody falls, you pick them up. */
  private help(t: number, ago: number, all: [Body, Runner][], no: boolean) {
    if (this.down && (t - this.down.at > 2 || no)) { this.down = null; this.fell = t; }
    if (no || this.down || this.ending || ago < 3.2 || t - Math.max(this.fell, this.shut) < 5) return;
    const hit = all.filter(([p, m]) => t - m.hit < .1 && !p.id && Math.abs(m.u) < .7 && m.v > .4); if (!hit.length) return; const [p, m] = hit[0];
    this.down = { p, at: t, by: all.filter(([o]) => o !== p).sort((x, y) => Math.hypot(x[1].u - m.u, x[1].v - m.v) - Math.hypot(y[1].u - m.u, y[1].v - m.v)).slice(0, 2).map(([o]) => o) };
  }
  /** How far from their own place somebody is, and whether that is exact or only where they are heading. */
  place(p: Body): { ox: number; oz: number; exact: boolean } { const m = this.runners.get(p); if (m) return { ox: this.x + m.u * this.wide - p.x, oz: clamp(this.z + m.v * DEEP, .01, .97) - p.z, exact: true }; const [x, z] = this.aside(p); return { ox: x - p.x, oz: z - p.z, exact: false }; }

  /** What their bodies do. Nothing when they are too far away to care. */
  pose(p: Body, q: Pose, beat: number, build: number, calm: boolean): boolean {
    const m = this.runners.get(p), t = this.t, r = mix(p.seed, 99);
    if (m) {
      const s = Math.hypot(m.pu, m.pv), ph = m.way * 11 + p.seed, go = clamp(s / .55), hurt = t - m.hit, leave = this.ending && t - this.ending > .8, side = m.turn === "left" || m.turn === "right";
      q.turn = m.turn; q.stride = side ? Math.sin(ph) * go : 0; q.l = Math.max(0, side ? Math.cos(ph) : Math.sin(ph)) * 4 * go; q.r = Math.max(0, side ? -Math.cos(ph) : -Math.sin(ph)) * 4 * go; q.dy = Math.abs(Math.sin(ph)) * 1.4 * go; q.dx = clamp(m.pu * .6, -1.6, 1.6); q.hx = clamp(m.pu * .8, -1.4, 1.4); q.hy = 0; q.low = 0; q.eyes = "wide"; q.mouth = "open";
      if (leave) { q.al = q.ar = "down"; q.mouth = "smile"; return true; }
      if (!this.shut) { if (build > .86) { q.low = .4; q.dy = 0; q.al = q.ar = "half"; q.stride = 0; q.l = q.r = 0; q.dx = Math.sin(t * 9 + p.seed) * .5; } else { q.al = Math.sin(ph) > 0 ? "half" : "down"; q.ar = Math.sin(ph) > 0 ? "down" : "half"; q.low = .1; if (r > .8 && Math.floor(beat / 4) % 2) q.al = q.ar = "up"; } return true; }
      if (this.down) { const a = t - this.down.at; if (this.down.p === p) { const up = clamp((a - 1.35) / .5); q.low = 1.45 * (1 - up); q.turn = ""; q.al = a > .7 ? "up" : "out"; q.ar = a > .7 ? "up" : "out"; q.dy = 0; q.l = q.r = 0; q.stride = 0; q.eyes = a < .5 ? "shut" : "wide"; q.mouth = a > 1.3 ? "smile" : "open"; return true; }
        if (this.down.by.includes(p)) { const o = this.runners.get(this.down.p)!; q.turn = o.u > m.u ? "right" : "left"; q.al = q.ar = "out"; q.low = .45 * (1 - clamp((a - 1.35) / .5)); q.stride = .3; q.l = q.r = q.dy = 0; return true; } }
      if (hurt < .26) { q.al = q.ar = "out"; q.low = .3; q.eyes = "shut"; q.hx = -q.hx; } // that was an elbow
      else { const jump = !calm && mix(p.seed, Math.floor(beat / 2)) < .45, f = beat % 1; if (jump && s < 1.8) { q.dy = 4 * f * (1 - f) * 7.5; q.l = q.r = 0; q.stride = 0; } const w = mix(p.seed, Math.floor(beat / 4) + 5); q.al = w < .45 ? "up" : w < .7 ? "out" : "half"; q.ar = w > .6 ? "up" : w > .3 ? "out" : "half"; q.eyes = r > .6 ? "shut" : "wide"; }
      return true;
    }
    if (this.size < .3 || this.ending) return false;
    const u = (p.x + p.ox - this.x) / (this.wall ? GAP : this.wide), v = this.wall ? 0 : (p.z + p.oz - this.z) / DEEP, d = Math.hypot(u, v), edge = d - this.size; if (edge > (this.wall ? .75 : .7)) return false;
    const inward = u < 0 ? 1 : -1, sway = Math.sin(t * (3.5 + 5 * build) + p.seed), turn = this.wall ? (u < 0 ? "right" : "left") as Turn : this.inward(u, v);
    if (r < .88) q.turn = turn; q.stride = 0; q.hx = 0;
    if (this.wall && !this.shut) { q.dx = sway * (.5 + build); q.low = .1 + .25 * build; q.dy = build > .5 ? Math.abs(Math.sin(beat * Math.PI)) * 3 * build : 0; q.al = q.ar = r < .3 + build * .5 ? "up" : "half"; q.eyes = "wide"; q.mouth = "open"; return true; }
    q.eyes = r < .5 ? "wide" : q.eyes; q.mouth = r < .6 ? "open" : "smile";
    if (this.watch) { q.al = q.ar = r < .6 ? (beat % 1 < .45 ? "clap" : "half") : r < .8 ? "up" : "down"; q.dy = Math.abs(Math.sin(beat * Math.PI)) * 1.6; return true; } // clapping along
    if (edge < .34 && !this.shut) { q.al = q.ar = r < .5 ? "out" : r < .75 ? "half" : "clap"; q.dx = sway * .6 - inward * .5; q.dy = 0; q.low = .1; } // arms out, keeping it open
    else if (this.shut) { q.al = r < .6 ? "up" : "half"; q.ar = r > .3 ? "up" : "half"; q.dx = sway * 1.3; }
    return true;
  }
}
