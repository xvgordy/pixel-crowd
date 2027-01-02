import { useCallback, useEffect, useRef, useState } from "react";

export type Result<T> = { ok: true; data: T } | { ok: false; error: string };
declare global { interface Window { pywebview?: { api: Record<string, (...a: unknown[]) => Promise<Result<unknown>>> } } }

let ready: Promise<boolean> | null = null;
const engine = () => (ready ??= new Promise((done) => {
  const has = () => typeof window.pywebview?.api?.state === "function", t0 = Date.now();
  if (has()) return done(true);
  const id = window.setInterval(() => { if (has() || Date.now() - t0 > 10000) { clearInterval(id); done(has()); } }, 50);
}));
export async function call<T>(name: string, ...args: unknown[]): Promise<Result<T>> {
  if (!(await engine())) return { ok: false, error: "Open Pixel Crowd from your Applications folder." };
  try { return (await window.pywebview!.api[name](...args)) as Result<T>; } catch { return { ok: false, error: "Pixel Crowd could not do that. Try again." }; }
}
export function useData<T>(name: string | null, ...args: unknown[]) {
  const [s, set] = useState<{ data?: T; error?: string; loading: boolean }>({ loading: true }), key = JSON.stringify([name, args]), n = useRef(0);
  const load = useCallback(async () => {
    const [m, a] = JSON.parse(key) as [string | null, unknown[]]; if (!m) return;
    const i = ++n.current, r = await call<T>(m, ...a); if (i !== n.current) return;
    set((o) => (r.ok ? { data: r.data, loading: false } : { data: o.data, error: r.error, loading: false }));
  }, [key]);
  useEffect(() => { void load(); return () => { n.current++; }; }, [load]);
  return { ...s, reload: load };
}

export type Song = { id: string; title: string; artist: string; bpm: number; key: string; genre: string; secs: number; from?: string; plays?: number; why?: string[] };
export type Deck = { no: number; loaded: boolean; title: string; artist: string; bpm: number; key: string; gone: number | null; left: number | null; fader: number | null; id: string; genre: string; secs: number; playing: boolean; air: number; age: number; own: number; pos: number; speed: number; sync: boolean; eq?: { low: number; mid: number; high: number }; known?: string; cues: [number, string][]; gear?: Gear };
/** What rekordbox shows and a controller without a screen cannot. */
export type Gear = { loop?: string; looping?: boolean; slip?: boolean | null; quantize?: boolean | null; lock?: boolean | null; master?: boolean | null; range?: string; knobs?: [string, number][]; off?: string[] };
export type Fx = { name: string; beats: string; on?: boolean; to?: string[] };
export type Ev = { n: number; kind: string; who?: string; name?: string; text?: string; genre?: string; power?: number; what?: string; part?: number; deck?: number; secs?: number; fans?: number; first?: boolean; title?: string; moment?: string; x?: number; wall?: boolean };
export type Sky = { city: string; region: string; hour: number; clock: string; rain: number; snow: number; cloud: number; up: number; down: number; temp: number | null };
export type State = { step: number;
  fx?: Fx[];
  ear: { bass: number; mid: number; treble: number; energy: number; bpm: number; phase: number; build: number; section: string; sure: number; next_drop?: number | null };
  room: { hype: number; fill: number; holds: number; bored: number; pit?: boolean; mix: number; venue: string; place: string; feel: Record<string, number>; why: { t: number; by: number; text: string }[]; strict: number; t: number };
  night: { chapter: string; minutes: number; fans: number; won: number; goals: { id: string; text: string; fans: number; far: number }[]; done: number; next: { name: string; at: number } | null; things: Thing[] }; exact: boolean;
  events: Ev[]; decks: Deck[]; cross: number | null; song: Partial<Song> & { move?: string; light?: { figs?: string[]; colours?: string[] } }; heard: { genre?: string; mood?: string; sounds?: string; heard?: boolean }; sky: Sky;
  sound: { kind: string; detail: string; problem: string; live: boolean }; screen: string; flx4: string; ai: { on: boolean; problem: string; used: string };
};
export type Thing = { id: string; name: string; at: number; have: boolean };
export type Row = Song & { no: number; shown: string };
export type OpenList = { name: string; count: number; pick: number | null; from: number; to: number; rows: Row[]; problem: string };
export type Person = { id: string; name: string; about: string; likes: string[]; dislikes: string[] };
export type Photo = { title: string; at: number; src: string };
export type Made = { figs: string[]; colours: string[]; speed: number; beams: number; seed: number; text: string };
export type Setup = { version: string; rekordbox: boolean; allowed: boolean; screen: string; sound: { kind: string; detail: string; problem: string }; flx4: string; songs: number; library: string; key: boolean; keys: string | null; look: boolean; list: string; ai: boolean; ai_problem: string; settings: { calm: boolean; city: City | null; welcomed?: boolean; strict: number; noise: number; closeups: boolean; rig: number; late?: number; tall?: boolean } };
export type City = { name: string; region: string; lat: number; lon: number; zone: string };
export type Played = { title: string; artist: string; bpm: number; key: string; genre: string; at: number; secs: number; avg: number | null; moved: number };
export type Recap = { id?: string; when?: string; city?: string; notes?: string[]; chat?: { who: string; name: string; text: string }[]; review?: string; fans?: number; minutes: number; songs: Played[]; average: number; peak: number; best: Played | null; lost: Played | null; curve: [number, number][]; venue: string };

const pics = new Map<string, Promise<string>>();
export const picture = (id: string) => { let p = pics.get(id); if (!p) { if (pics.size > 500) pics.clear(); pics.set(id, (p = call<string>("art", id).then((r) => (r.ok ? r.data : "")))); } return p; };
export const clock = (s: number | null | undefined) => (s == null ? "" : `${Math.floor(Math.max(0, s) / 60)}:${String(Math.floor(Math.max(0, s) % 60)).padStart(2, "0")}`);

/** Three colours that stand out in a cover, for the lamps. */
export async function colours(id: string): Promise<string[]> {
  const src = await picture(id); if (!src) return [];
  const im = new Image(); im.src = src; try { await im.decode(); } catch { return []; }
  const c = document.createElement("canvas"); c.width = c.height = 24; const g = c.getContext("2d", { willReadFrequently: true })!; g.drawImage(im, 0, 0, 24, 24); const d = g.getImageData(0, 0, 24, 24).data, bins = Array.from({ length: 24 }, () => 0);
  for (let i = 0; i < d.length; i += 4) { const [r, gr, b] = [d[i] / 255, d[i + 1] / 255, d[i + 2] / 255], hi = Math.max(r, gr, b), lo = Math.min(r, gr, b), s = hi ? (hi - lo) / hi : 0; if (s < .28 || hi < .2) continue; const h = hi === r ? ((gr - b) / (hi - lo) + 6) % 6 : hi === gr ? (b - r) / (hi - lo) + 2 : (r - gr) / (hi - lo) + 4; bins[Math.floor(h * 4) % 24] += s * hi; }
  const out: number[] = []; for (const [h, v] of bins.map((v, h) => [h, v] as const).sort((a, b) => b[1] - a[1])) { if (v < 3 || out.length === 3) break; if (out.every((o) => Math.min(Math.abs(o - h), 24 - Math.abs(o - h)) > 2)) out.push(h); }
  if (!out.length) return ["#e8f0ff", "#ffd9a0", "#c9d4ff"]; // a black and white cover
  while (out.length < 3) out.push((out[0] + (out.length === 1 ? 4 : 20)) % 24);
  const hue = (h: number) => { const f = (n: number) => { const k = (n + h * 1.25) % 12; return Math.round(255 * (.62 - .38 * Math.max(-1, Math.min(k - 3, 9 - k, 1)))).toString(16).padStart(2, "0"); }; return `#${f(0)}${f(8)}${f(4)}`; };
  return out.map(hue);
}
