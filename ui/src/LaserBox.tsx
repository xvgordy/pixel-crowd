import { useEffect, useRef, useState } from "react";
import { type Made, call } from "./api";
import { fetchDetail } from "./Waves";
import { type Cue, HUE, signature } from "./stage/rig";
import type { Stage } from "./stage/stage";
import type { Tell } from "./App";

const NAMES: Record<string, string> = { own: "Its own shape", fan: "Fan", swap: "Switch", scissors: "Scissors", tunnel: "Tunnel", rain: "Rain", wave: "Wave", bunch: "Sweep", star: "Star", sheet: "Sheet" };
/** The kicks of the first four bars after a drop, laid over each other as sixteen steps. */
export function steps(d: { rate: number; bands?: Float32Array[]; beats: number[] }, at: number): number[] {
  const i = d.beats.findIndex((b) => b >= at * 1000 - 30), low = d.bands?.[0]; if (!low || i < 0 || i + 17 > d.beats.length) return [];
  const out = Array.from({ length: 16 }, (_, s) => { let sum = 0; for (let bar = 0; bar < 4; bar++) { const b = i + bar * 4 + Math.floor(s / 4), a = (d.beats[b] + (d.beats[b + 1] - d.beats[b]) * (s % 4) / 4) / 1000, x = Math.round(a * d.rate), before = low[Math.max(0, x - 3)] ?? 0; sum += Math.max(0, Math.max(low[x] ?? 0, low[x + 1] ?? 0, low[x + 2] ?? 0) - before * .7); } return sum / 4; }), top = Math.max(...out);
  return top < .08 ? [] : out.map((v) => Math.min(1, v / top));
}
export type Light = { title: string; genre?: string; idea?: { figs?: string[]; colours?: string[] } };
/** Every drop of a song with its show: yours where you made one, otherwise its own. */
export async function shows(id: string, song: Light, made: Record<string, Made>): Promise<Cue[]> {
  const d = await fetchDetail(id); return (d?.drops ?? []).map(([at], n) => ({ ...signature(id, n, song.genre, song.idea), ...(made[n] as Cue | undefined), hits: steps(d!, at) }));
}

export function LaserBox({ id, drop, song, stage, close, changed, tell }: { id: string; drop: number; song: Light; stage: Stage | null; close: () => void; changed: () => void; tell: Tell }) {
  const [no, setNo] = useState(drop), [all, setAll] = useState<Cue[] | null>(null), [made, setMade] = useState<Record<string, Made>>({}), wait = useRef(0), due = useRef<(() => Promise<void>) | null>(null);
  useEffect(() => setNo(drop), [drop, id]);
  useEffect(() => { let on = true; void (async () => { const r = await call<{ made: Record<string, Made> }>("laser_of", id), m = r.ok ? r.data.made : {}; const s = await shows(id, song, m); if (on) { setMade(m); setAll(s); if (s[drop]) stage?.rig.tryOut(s[drop]); } })(); return () => { on = false; clearTimeout(wait.current); void due.current?.(); due.current = null; }; }, [id]); // closing right after a change still keeps it
  const cue = all?.[no];
  const put = (c: Cue) => {
    setAll((a) => a!.map((x, i) => (i === no ? c : x))); stage?.rig.tryOut(c); clearTimeout(wait.current);
    due.current = async () => { const r = await call<Record<string, Made>>("laser_put", id, no, { figs: c.figs, colours: c.colours, speed: c.speed, beams: c.beams, seed: c.seed, text: c.text }); if (r.ok) { setMade(r.data); changed(); } else tell(r.error, true); };
    wait.current = window.setTimeout(() => { const f = due.current; due.current = null; void f?.(); }, 300);
  };
  const back = async () => { clearTimeout(wait.current); due.current = null; const r = await call<Record<string, Made>>("laser_put", id, no, false); if (!r.ok) return tell(r.error, true); setMade(r.data); const s = await shows(id, song, r.data); setAll(s); stage?.rig.tryOut(s[no]); changed(); };
  const toggle = (list: string[], x: string, most: number) => (list.includes(x) ? (list.length > 1 ? list.filter((y) => y !== x) : list) : [...list, x].slice(-most));
  return (
    <aside className="crate lasers" aria-label="Lasers for a drop">
      <header><h1>Lasers</h1><button className="x" onClick={close} aria-label="Close">×</button></header>
      <p className="note">{song.title}</p>
      {!all ? <p className="note">Reading the song.</p> : !cue ? <p className="note">No drop was found in this song.</p> : <>
        {all.length > 1 && <div className="row pick" role="group" aria-label="Which drop">{all.map((_, i) => <button key={i} aria-pressed={i === no} onClick={() => { setNo(i); stage?.rig.tryOut(all[i]); }}>Drop {i + 1}</button>)}</div>}
        {stage && !stage.rig.hasLasers && <p className="bad">This place has no lasers. What you make here shows in the warehouse, on the main stage, and wherever there are some.</p>}
        <section className="plain"><h2>Shapes</h2><p>They take turns, two bars each.</p><div className="row pick">{Object.entries(NAMES).map(([k, n]) => <button key={k} aria-pressed={cue.figs.includes(k as never)} onClick={() => put({ ...cue, figs: toggle(cue.figs, k, 4) as Cue["figs"] })}>{n}</button>)}</div></section>
        <section className="plain"><h2>Colors</h2><div className="hues">{Object.entries(HUE).map(([k, c]) => <button key={k} aria-label={k} title={k} aria-pressed={cue.colours.includes(k)} style={{ background: c }} onClick={() => put({ ...cue, colours: toggle(cue.colours, k, 3) })} />)}</div></section>
        <section className="plain"><h2>Speed</h2><input type="range" min={.25} max={2} step={.25} value={cue.speed} aria-label="Speed" onChange={(e) => put({ ...cue, speed: +e.target.value })} /><h2>Beams</h2><input type="range" min={2} max={12} step={1} value={cue.beams} aria-label="Beams" onChange={(e) => put({ ...cue, beams: +e.target.value })} /></section>
        <section className="plain"><h2>Write it in the air</h2><input value={cue.text} maxLength={12} placeholder="One word, or your name" aria-label="Words in lasers" onChange={(e) => put({ ...cue, text: e.target.value.toUpperCase().replace(/[^A-Z0-9 !?]/g, "") })} /></section>
        <div className="row"><button onClick={() => stage?.rig.tryOut(cue)}>Show me</button><button onClick={() => put({ ...signature(id + Math.random(), no, song.genre), text: cue.text, hits: cue.hits })}>Another idea</button>{made[no] && <button className="quiet" onClick={() => void back()}>Back to automatic</button>}</div>
        <p className="note">{made[no] ? "You made this one. It is kept for this song." : "This show belongs to this drop alone. Change anything to make it yours."} The beams always follow the song's own kicks.</p>
      </>}
    </aside>);
}
