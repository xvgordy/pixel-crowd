import { useCallback, useEffect, useRef, useState } from "react";
import { type Person, type Setup, type State, call, clock, colours, useData } from "./api";
import { Booth } from "./Booth";
import { Crate } from "./Crate";
import { Place } from "./Place";
import { Recaps } from "./Recaps";
import { SetUp } from "./SetUp";
import { Noise } from "./noise";
import { LaserBox, shows } from "./LaserBox";
import type { Cue } from "./stage/rig";
import { Waves, fetchDetail } from "./Waves";
import { Stage } from "./stage/stage";

type Say = { key: number; who: string; text: string; until: number };
export type Tell = (text: string, bad?: boolean) => void;
const mood = (f: number) => (f > 78 ? "Having the time of their life" : f > 60 ? "Loving it" : f > 42 ? "Doing fine" : f > 25 ? "Not convinced" : "About to leave");

export function App() {
  const canvas = useRef<HTMLCanvasElement>(null), box = useRef<HTMLDivElement>(null), stage = useRef<Stage | null>(null), bubbles = useRef(new Map<number, HTMLDivElement>());
  const [live, setLive] = useState<State | null>(null), [lost, setLost] = useState(""), [says, setSays] = useState<Say[]>([]), [open, setOpen] = useState<"" | "songs" | "place" | "setup" | "set" | "lasers">("");
  const cues = useRef<{ id: string; list: Cue[]; drops: number[] }>({ id: "", list: [], drops: [] }), [laser, setLaser] = useState<{ id: string; drop: number } | null>(null), shot = useRef(-99), liveRef = useRef<State | null>(null); liveRef.current = live;
  /** Gets the laser shows of the song people hear ready, long before its first drop. */
  const light = useCallback(async (id: string) => { const s = liveRef.current?.song, r = await call<{ made: Record<string, never> }>("laser_of", id); const [d, list] = [await fetchDetail(id), await shows(id, { title: "", genre: s?.genre, idea: s?.light }, r.ok ? r.data.made : {})]; cues.current = { id, list, drops: (d?.drops ?? []).map(([a]) => a) }; }, []);
  const tip = useRef<HTMLSpanElement>(null), names = useRef<Record<string, string>>({});
  const [mode, setMode] = useState(""), [show, setShow] = useState(false), [who, setWho] = useState(""), [toast, setToast] = useState<{ text: string; bad: boolean; n: number } | null>(null);
  const auto = useRef(0), shut = useRef(0), openRef = useRef(open); openRef.current = open; // the song tab opens by itself when you turn the browse knob
  useEffect(() => { if (open !== "songs") auto.current = 0; }, [open]);
  const noise = useRef(new Noise()), lit = useRef("-"), [banner, setBanner] = useState<{ a: string; b: string; n: number }[]>([]);
  const big = useCallback((a: string, b: string) => setBanner((q) => [...q, { a, b, n: Date.now() + Math.random() }].slice(-4)), []);
  useEffect(() => { if (!banner.length) return; const id = setTimeout(() => setBanner((q) => q.slice(1)), 4200); return () => clearTimeout(id); }, [banner]);
  const [year, setYear] = useState("");
  useEffect(() => { const id = setInterval(() => { const t = new Date(), end = t.getMonth() === 11 && t.getDate() === 31 && t.getHours() === 23 && t.getMinutes() === 59, start = t.getMonth() === 0 && t.getDate() === 1 && t.getHours() === 0 && t.getMinutes() < 2; setYear((o) => { const n = end ? String(60 - t.getSeconds()) : start ? "Happy New Year" : ""; if (start && o !== n && n) { stage.current?.effect("fireworks"); stage.current?.confetti(200); noise.current.cheer(1); } if (start && t.getSeconds() % 10 === 0) stage.current?.effect("fireworks"); return n; }); }, 500); return () => clearInterval(id); }, []);
  const things = useRef<State["night"]["things"]>([]); things.current = live?.night.things ?? [];
  const fire = useCallback(async (what: string) => { const r = await call("effect", what); if (!r.ok) tell(r.error, true); }, []);
  const people = useData<Person[]>("people"), setup = useData<Setup>("setup"), sayRef = useRef<Say[]>([]);
  useEffect(() => { for (const x of people.data ?? []) names.current[x.id] = x.name; }, [people.data]);
  const move = (x: number, y: number, over: boolean) => { stage.current?.pointer(x, y); const n = over ? names.current[stage.current?.at(x, y, false) ?? ""] : "", t = tip.current!; t.hidden = !n; if (n) { t.textContent = n; t.style.transform = `translate(${Math.min(x + 14, box.current!.clientWidth - t.offsetWidth - 8)}px,${y + 18}px)`; } };
  const tell: Tell = useCallback((text, bad = false) => setToast({ text, bad, n: Date.now() }), []);
  useEffect(() => { if (!toast) return; const id = setTimeout(() => setToast(null), toast.bad ? 7000 : 3200); return () => clearTimeout(id); }, [toast]);
  const welcomed = useRef(false), wantCue = useRef("");
  useEffect(() => { if (setup.data && !welcomed.current) { welcomed.current = true; if (!setup.data.settings.welcomed) setOpen("setup"); } if (setup.data && stage.current) stage.current.calm = setup.data.settings.calm || matchMedia("(prefers-reduced-motion: reduce)").matches; if (setup.data && stage.current) { stage.current.camera = setup.data.settings.closeups; stage.current.rig.amount = setup.data.settings.rig; stage.current.late = (setup.data.settings.late ?? 0) / 1000; } if (setup.data) noise.current.set(setup.data.settings.noise); }, [setup.data]);

  useEffect(() => { // the picture
    const s = (stage.current = new Stage(canvas.current!)), fit = () => { const r = box.current!.getBoundingClientRect(); s.size(r.width, r.height); };
    fit(); const ro = new ResizeObserver(fit); ro.observe(box.current!);
    s.onFrame = () => {
      const w = box.current?.clientWidth ?? 0, put: [number, number, number, number][] = [];
      let right = w;
      if (sayRef.current.length && box.current) { // keep what people say clear of everything that lies on the picture
        const o = box.current.getBoundingClientRect();
        for (const el of box.current.parentElement!.querySelectorAll(".sign,.goals,.tools,.crate,.panel,aside")) { const r = el.getBoundingClientRect(); if (!r.width || r.top >= o.bottom) continue; if (r.right >= o.right - 4 && r.height > o.height * .6) right = Math.min(right, r.left - o.left); else put.push([r.left - o.left, r.top - o.top, r.width, r.height]); }
      }
      for (const b of sayRef.current) {
        const el = bubbles.current.get(b.key), at = s.head(b.who); if (!el || !at) continue;
        const bw = el.offsetWidth, bh = el.offsetHeight, x = Math.max(10, Math.min(right - bw - 20, at[0] - bw / 2)); let y = Math.max(74, at[1] - bh - 14);
        for (const [px, py, pw, ph] of put) if (x < px + pw + 6 && x + bw + 6 > px && y < py + ph + 6 && y + bh + 6 > py) y = py - bh - 8 > 60 ? py - bh - 8 : py + ph + 8;
        put.push([x, y, bw, bh]); el.style.transform = `translate(${Math.round(x)}px,${Math.round(y)}px)`; el.style.setProperty("--tail", `${Math.round(Math.max(10, Math.min(bw - 18, at[0] - x - 4)))}px`); el.style.opacity = "1";
      }
    };
    s.start(); return () => { s.stop(); ro.disconnect(); };
  }, []);

  useEffect(() => { // what is really happening
    const trips: number[] = []; let on = true, last = 0, step = 0, key = 0, drawn = 0, fails = 0, was = "";
    const tick = async () => {
      if (!on) return;
      const asked = performance.now(), r = await call<State>("state", last, step); if (!on) return; trips.push(performance.now() - asked); if (trips.length > 60) { const m = [...trips].sort((a, b) => a - b)[30]; trips.length = 0; void call("pace", m, stage.current?.slow ?? 0); }
      if (!r.ok) { if (++fails > 3) setLost(r.error); setTimeout(tick, 600); return; }
      if (fails) { fails = 0; setLost(""); }
      step = r.data.step; const d = r.data, s = stage.current, now = Date.now(), fresh = last > 0 || d.events.length < 3;
      if (s) s.style = d.song.move ?? ""; if (s) s.now = { ear: d.ear, hype: d.room.hype, fill: d.room.fill, holds: d.room.holds, bored: d.room.bored, feel: d.room.feel, venue: d.room.venue, sky: d.sky, minutes: d.night.minutes, song: d.song.title ?? "", genre: d.song.genre ?? "" }; s?.told();
      let list = sayRef.current.filter((b) => b.until > now);
      for (const e of d.events) {
        last = Math.max(last, e.n); if (!fresh) continue;
        s?.event(e);
        if (e.kind === "drop" && (e.power ?? 0) > .45 && d.room.hype > 45 && now - shot.current > 20000) { shot.current = now; const title = d.song.title ?? "", score = d.room.hype * (.5 + (e.power ?? .5) / 2); setTimeout(() => { if (stage.current && title) void call("photo", stage.current.photo(), title, score); }, 420); } // for the album
        if (e.kind === "move" && e.what === "browse") { if (!auto.current && openRef.current === "") auto.current = 1; if (auto.current) { setMode("here"); setOpen("songs"); clearTimeout(shut.current); shut.current = window.setTimeout(() => { if (auto.current) { auto.current = 0; setOpen(""); } }, 9000); } }
        if (e.kind === "move" && e.what === "load" && auto.current) { clearTimeout(shut.current); shut.current = window.setTimeout(() => { auto.current = 0; setOpen(""); }, 1600); }
        if (e.kind === "say") { list = [...list.filter((b) => b.who !== e.who), { key: ++key, who: e.who!, text: e.text!, until: now + 2600 + e.text!.length * 55 }].slice(-4); }
        if (e.kind === "cheer" || e.kind === "drop") noise.current.cheer(e.part ?? (e.power ?? .5) * .8);
        if (e.kind === "boo") noise.current.boo(e.part ?? .5);
        if (e.kind === "anthem") big("They know this one", e.title ?? "");
        if (e.kind === "goal") big(`${e.text}`, `Done. ${e.fans} new fans`);
        if (e.kind === "unlocked") big(`${e.name} unlocked`, "It joins your show");
        if (e.kind === "chapter") big(e.name!, e.first ? "The first people are coming in" : `${clock(d.night.minutes * 60)} into the night`);
      }
      if (s) { // which drop is next, so that its lasers are ready
        const c = cues.current, id = d.song.id ?? "", key2 = id + (d.song.light?.colours ?? []).join(); if (id && c.id !== id && wantCue.current !== key2) { wantCue.current = key2; void light(id); } else if (id && c.id === id && wantCue.current !== key2) { wantCue.current = key2; void light(id); }
        const deck = d.decks.find((x) => x.id === id && id); if (c.id === id && deck) { const i = c.drops.findIndex((a) => a > deck.pos - .4); s.rig.cue = i < 0 ? null : c.list[i]; } else s.rig.cue = null;
      }
      noise.current.room(d.room.hype, d.room.fill, d.ear.section === "silence"); if (s) for (const t of d.night.things) if (t.have) s.have.add(t.id);
      if ((d.song.id ?? "") !== lit.current) { lit.current = d.song.id ?? ""; if (lit.current) void colours(lit.current).then((c) => { if (stage.current && lit.current === d.song.id) stage.current.lamps = c; }); else if (s) s.lamps = []; }
      if (list.length !== sayRef.current.length || list.some((b, i) => b !== sayRef.current[i])) { sayRef.current = list; setSays(list); }
      const sig = JSON.stringify([d.cross, d.fx, d.room.pit, d.song.id, d.screen, d.decks.map((x) => [x.id, x.title, x.fader, x.air, x.playing, x.bpm, x.sync, x.eq, x.gear])]);
      if (sig !== was || now - drawn > 120) { was = sig; drawn = now; setLive(d); } // your hands show at once, the slow numbers eight times a second
      void tick(); // the engine answers as soon as it has something new
    };
    void tick(); return () => { on = false; };
  }, []);

  const shout = useCallback(async (what: string) => { const r = await call<{ part: number }>("call", what); if (!r.ok) tell(r.error, true); }, [tell]);
  const [tallNow, setTall] = useState<boolean | null>(null), tall = tallNow ?? setup.data?.settings.tall ?? false, grow = useCallback((v: boolean) => { setTall(v); void call("keep", "tall", v); }, []);
  const app = useRef<HTMLDivElement>(null);
  useEffect(() => { // while your hands are on the controller, the buttons step aside
    let id = 0; const wake = () => { delete app.current?.dataset.still; clearTimeout(id); id = window.setTimeout(() => { if (app.current) app.current.dataset.still = "1"; }, 6000); };
    wake(); for (const e of ["pointermove", "pointerdown", "keydown", "focusin"]) window.addEventListener(e, wake); return () => { clearTimeout(id); for (const e of ["pointermove", "pointerdown", "keydown", "focusin"]) window.removeEventListener(e, wake); };
  }, []);
  const [wideOn, setWide] = useState(false); const full = useCallback((on: boolean) => { setWide(on); void call("big", on); }, []), bare = useCallback((on: boolean) => { setShow(on); setOpen(""); }, []);
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      const typing = (e.target as HTMLElement).closest?.("input,textarea,select");
      if (e.key === "Escape") { if (open) setOpen(""); else if (who) setWho(""); else if (show) bare(false); else if (wideOn) full(false); return; }
      if (typing || e.metaKey || e.ctrlKey || e.altKey) return;
      const c = { "1": "hands", "2": "low", "3": "noise", "4": "clap", p: "pit" }[e.key]; if (c) void shout(c); const have = things.current.filter((t) => t.have), k5 = "567890".indexOf(e.key); if (k5 >= 0 && have[k5]) void fire(have[k5].id);
      if (e.key === "s") setMode("here"); if (e.key === "s") setOpen((o) => (o === "songs" ? "" : "songs")); if (e.key === "f") full(!wideOn); if (e.key === "d") bare(!show); if (e.key === "w") grow(!tall);
      if (e.key === "/") { e.preventDefault(); setOpen("songs"); setMode("all"); }
    };
    window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k);
  }, [open, show, wideOn, who, shout, full, bare]);

  useEffect(() => { if (stage.current) stage.current.busy = open !== "" || who !== ""; }, [open, who]);
  useEffect(() => { let raf = 0; const t = () => { raf = requestAnimationFrame(t); if (stage.current?.clapping) noise.current.clap(stage.current.beatNow); }; raf = requestAnimationFrame(t); return () => cancelAnimationFrame(raf); }, []);
  const p = people.data?.find((x) => x.id === who), sky = live?.sky, warm = sky?.region.includes("United States") ? `${Math.round((sky.temp ?? 0) * 1.8 + 32)}°F` : `${Math.round(sky?.temp ?? 0)}°C`;
  const needs = live && (!!live.screen || !live.sound.kind), heard = live?.heard;
  return (
    <div ref={app} className={"app" + (show ? " show" : "") + (tall ? " tall" : "")}>
      <div className="stage" ref={box} onPointerMove={(e) => { const r = box.current!.getBoundingClientRect(); move(e.clientX - r.left, e.clientY - r.top, e.target === canvas.current); }} onPointerLeave={() => { stage.current?.pointer(null); tip.current!.hidden = true; }}>
        <canvas ref={canvas} role="img" aria-label={`The crowd at the ${live?.room.place ?? "party"}`} onClick={(e) => { const r = box.current!.getBoundingClientRect(), id = stage.current?.at(e.clientX - r.left, e.clientY - r.top) ?? ""; setWho(id === "someone" ? "" : id); }} />
        <div className="says" aria-live="polite">{says.map((b) => (
          <div key={b.key} className="say" ref={(el) => { if (el) bubbles.current.set(b.key, el); else bubbles.current.delete(b.key); }}>
            <span>{b.text}</span>
          </div>))}</div>

        <span className="tip" ref={tip} hidden />
        <button className="sign" onClick={() => setOpen(open === "place" ? "" : "place")} title="Change the place">
          <b>{live?.room.place ?? "Pixel Crowd"}</b>
          <span>{sky?.city ? `${sky.city}, ${sky.clock}${sky.temp != null ? ", " + warm : ""}${sky.snow ? ", snowing" : sky.rain ? ", raining" : ""}` : "Choose a city"}</span>
          {live && live.night.minutes > 0 && <span>{live.night.chapter}, {live.night.minutes < 60 ? `${Math.floor(live.night.minutes)} min` : `${Math.floor(live.night.minutes / 60)} h ${Math.floor(live.night.minutes % 60)} min`}, {live.night.fans.toLocaleString()} {live.night.fans === 1 ? "fan" : "fans"}</span>}
        </button>
        {live && !show && !p && live.night.goals.length > 0 && <ul className="goals" aria-label="Tonight">{live.night.goals.map((g) => <li key={g.id} title={`${g.fans} fans`}><i style={{ ["--far" as string]: g.far }} />{g.text}</li>)}</ul>}
        {banner[0] && <div className="banner" key={banner[0].n} role="status"><b>{banner[0].a}</b><span>{banner[0].b}</span></div>}
        {year && <p className={"year" + (/^\d/.test(year) ? "" : " words")}>{year}</p>}
        {live && live.night.minutes > 0 && open === "" && <div className="table" aria-label="Show">{live.night.things.filter((t) => t.have).map((t, i) => <button key={t.id} title={i < 6 ? `Press ${"567890"[i]}` : undefined} onClick={() => void fire(t.id)}>{t.name}</button>)}{live.night.next && <span>{live.night.next.name} at {live.night.next.at.toLocaleString()} fans</span>}</div>}
        <nav className="tools" hidden={open !== ""}>
          <button className={open === "songs" ? "on" : ""} onClick={() => { auto.current = 0; setMode("here"); setOpen(open === "songs" ? "" : "songs"); }}>Songs</button>
          <button className={open === "set" ? "on" : ""} onClick={() => setOpen(open === "set" ? "" : "set")}>Your set</button>
          <button className={open === "setup" ? "on" : ""} onClick={() => setOpen(open === "setup" ? "" : "setup")}>Set up{needs ? <i className="dot" aria-label="needs attention" /> : null}</button>
          <button onClick={() => bare(!show)} title="Press D">{show ? "Show decks" : "Hide decks"}</button>
          <button onClick={() => full(!wideOn)} title="Press F">{wideOn ? "Leave full screen" : "Full screen"}</button>
        </nav>
        {live?.sound.kind === "practice" && <button className="tag" onClick={async () => { await call("listen", "off"); }}>Practice song playing. Stop</button>}
        {heard?.sounds && !show && <p className="heard">Heard by the AI: {[heard.genre, heard.mood, heard.sounds].filter(Boolean).join(", ")}</p>}

        {p && live && <aside className="who">
          <button className="x" onClick={() => setWho("")} aria-label="Close">×</button>
          <h2>{p.name}</h2><p>{p.about}</p>
          <p className="feel"><span style={{ width: `${live.room.feel[p.id]}%` }} /></p><p>{mood(live.room.feel[p.id])}</p>
          <dl><dt>Dances to</dt><dd>{p.likes.join(", ")}</dd>{p.dislikes.length > 0 && <><dt>Walks off for</dt><dd>{p.dislikes.join(", ")}</dd></>}</dl>
        </aside>}
        {show && live?.song.title && <p className="now"><b>{live.song.title}</b>{live.song.artist}</p>}
        {(lost || toast) && <p className={"toast" + (lost || toast?.bad ? " bad" : "")} role="status">{lost || toast?.text}</p>}
      </div>
      {!show && <Waves live={live} tall={tall} setTall={grow} onDrop={(id, drop) => { if (id.startsWith("?")) return; setLaser({ id, drop }); setOpen("lasers"); }} />}
      {!show && <Booth live={live} shout={shout} songs={() => { setMode("next"); setOpen("songs"); }} setup={() => setOpen("setup")} />}
      {open === "songs" && <Crate live={live} mode={mode} close={() => setOpen("")} tell={tell} />}
      {open === "lasers" && laser && <LaserBox key={laser.id} id={laser.id} drop={laser.drop} stage={stage.current} song={{ title: live?.decks.find((x) => x.id === laser.id)?.title ?? "", genre: live?.decks.find((x) => x.id === laser.id)?.genre, idea: live?.song.id === laser.id ? live?.song.light : undefined }} close={() => setOpen("")} changed={() => { if (cues.current.id === laser.id) void light(laser.id); }} tell={tell} />}
      {open === "place" && <Place live={live} close={() => setOpen("")} />}
      {open === "setup" && <SetUp live={live} data={setup.data} reload={setup.reload} close={() => { setOpen(""); void call("keep", "welcomed", true); }} tell={tell} />}
      {open === "set" && <Recaps close={() => setOpen("")} tell={tell} />}
    </div>
  );
}
