/** What makes people in a crowd differ: how fast they react, who they came with, when they need a break, and what they look at. */
import { clamp } from "./px";

export type Habit = { lag: number; group: number; mate: number; gas: number; tired: boolean; trip: Trip | null; cup: number; blink: number; look: number; lookTo: number; arms: [number, number]; walk: number; face: number };
type Trip = { at: number; x: number; z: number; stay: number };
type Body = { id: string; x: number; z: number; seed: number; here: number; pep: number; ox: number; oz: number; look: { carry?: unknown } };
export type Mood = { t: number; dt: number; beat: number; section: string; drive: number; soon: number | null; calm: boolean; focus: [number, number, number] | null };

/** The same number between 0 and 1 for the same two numbers. */
export const mix = (a: number, b: number) => { let h = (a * 374761393 + b * 668265263) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const STEP = .055; // how long an arm takes from one height to the next

export class Habits {
  list: Habit[] = [];
  private nextTrip = 20;
  constructor(private who: Body[]) {
    const left = new Set(who.map((_, i) => i)); let g = 0;
    this.list = who.map((p) => ({ lag: .03 + mix(p.seed, 5) * .17 + (1 - clamp(p.z)) * .14, group: -1, mate: -1, gas: .55 + mix(p.seed, 9) * .45, tired: false, trip: null, cup: -99, blink: mix(p.seed, 3) * 5, look: 0, lookTo: 0, arms: [0, 0], walk: 0, face: 0 }));
    for (let i = 0; i < who.length; i++) { // friends stand next to each other, in twos, threes and fours
      if (!left.delete(i)) continue;
      const many = 1 + Math.floor(mix(i, 21) * 3.4), near = [...left].filter((j) => Math.abs(who[j].x - who[i].x) < .09 && Math.abs(who[j].z - who[i].z) < .16).sort((a, b) => Math.hypot(who[a].x - who[i].x, who[a].z - who[i].z) - Math.hypot(who[b].x - who[i].x, who[b].z - who[i].z)).slice(0, many);
      const all = [i, ...near]; for (const j of all) { left.delete(j); this.list[j].group = g; this.list[j].mate = all.length > 1 ? all[(all.indexOf(j) + 1) % all.length] : -1; } g++;
    }
  }

  step(m: Mood) {
    const { t, dt } = m, hot = m.section === "build" || m.section === "drop" || (m.soon != null && m.soon < 12);
    if (t > this.nextTrip) { // somebody goes for a drink, never right before a drop
      this.nextTrip = t + 3 + Math.random() * 7;
      if (!hot && m.section !== "silence" && this.list.filter((h) => h.trip).length < 7) {
        const can = this.who.map((_, i) => i).filter((i) => { const p = this.who[i], h = this.list[i]; return !p.id && p.here > .98 && !h.trip && t - h.cup > 150 && p.z < .62 && !p.look.carry && (h.tired || Math.random() < .12); }), i = can[Math.floor(Math.random() * can.length)];
        if (i != null) { const side = this.who[i].x < .5 ? -.07 : 1.07; this.list[i].trip = { at: t, x: side, z: Math.max(.02, this.who[i].z - .12), stay: 7 + Math.random() * 14 }; if (this.list[i].mate >= 0 && Math.random() < .35) { const j = this.list[i].mate; if (!this.who[j].id && this.who[j].here > .98 && !this.list[j].trip) this.list[j].trip = { at: t + .8, x: side, z: Math.max(.02, this.who[j].z - .1), stay: 8 + Math.random() * 12 }; } }
      }
    }
    for (let i = 0; i < this.list.length; i++) {
      const h = this.list[i], p = this.who[i]; if (p.here < .5) { h.trip = null; continue; }
      const work = m.drive * (.5 + p.pep * .5); // dancing hard costs breath, and a quiet stretch gives it back
      h.gas = clamp(h.gas + dt * (work > .6 && !h.tired ? -(work - .5) * .03 : h.tired ? .035 : .016)); if (h.gas < .08) h.tired = true; else if (h.gas > .62) h.tired = false;
      if (t > h.blink) h.blink = t + 2 + Math.random() * 5;
      if (Math.random() < dt * (m.section === "groove" || m.section === "breakdown" ? .16 : .05)) { const mate = h.mate >= 0 ? this.who[h.mate] : null; h.lookTo = mate && mate.here > .9 && Math.random() < .7 ? Math.sign(mate.x - p.x) * 1.5 : Math.random() < .5 ? 0 : (Math.random() - .5) * 2.2; }
      else if (Math.random() < dt * .5) h.lookTo = 0; // back to the booth
      if (m.focus && Math.abs(p.x - m.focus[0]) < m.focus[2]) h.lookTo = clamp((m.focus[0] - p.x) * 16, -1.6, 1.6); // something is going on over there
      if (hot && !m.focus && m.section !== "groove") h.lookTo *= 1 - Math.min(1, dt * 4);
      h.look += (h.lookTo - h.look) * Math.min(1, dt * 7);
    }
  }

  /** Where a walk has taken someone, as a distance from their own place. Empty when they are dancing. */
  away(i: number, t: number, hurry: boolean): [number, number] | null {
    const h = this.list[i], r = h.trip, p = this.who[i]; if (!r || t < r.at) return null;
    const dx = r.x - p.x, dz = r.z - p.z, way = Math.hypot(dx, dz * .6) / (hurry ? .17 : .085), a = t - r.at, back = a - way - r.stay;
    if (hurry && back < 0 && a > way) r.stay = a - way; // they heard it building and come back
    if (a < way) { const f = a / way; h.walk = 1; h.face = Math.sign(dx); return [dx * f, dz * f]; }
    if (back < 0) { h.walk = 0; return [dx, dz]; }
    if (back < way) { const f = 1 - back / way; h.walk = 1; h.face = -Math.sign(dx); h.cup = t; return [dx * f, dz * f]; }
    h.trip = null; h.walk = 0; h.cup = t; return null;
  }

  /** An arm passes its elbow on the way up and down instead of jumping there. 0 is down, 1 half, 2 up. */
  arm(i: number, side: 0 | 1, want: number, dt: number): number { const a = this.list[i].arms, d = want - a[side], s = dt / STEP; a[side] += Math.abs(d) <= s ? d : Math.sign(d) * s; return Math.round(a[side]); }
}
