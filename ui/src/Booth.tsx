import { useEffect, useRef, useState } from "react";
import { PART, fetchDetail } from "./Waves";
import { type Deck, type Fx, type Gear, type State, call, clock, picture } from "./api";

export function Art({ id, name }: { id: string; name: string }) {
  const [src, set] = useState("");
  useEffect(() => { let on = true; set(""); if (id) void picture(id).then((p) => on && set(p)); return () => { on = false; }; }, [id]);
  return <span className="art">{src ? <img src={src} alt="" /> : <b aria-hidden>{(name || "?").slice(0, 1)}</b>}</span>;
}

function Wave({ deck }: { deck: Deck }) {
  const ref = useRef<HTMLCanvasElement>(null), [w, setW] = useState<{ h: number[]; c: number[] } | null>(null), [map, setMap] = useState<{ parts: [number, string][]; drops?: [number, number][] } | null>(null);
  useEffect(() => { let on = true; setMap(null); if (deck.id) void fetchDetail(deck.id).then((d) => on && setMap(d)); return () => { on = false; }; }, [deck.id]);
  useEffect(() => { let on = true; setW(null); if (deck.id) void call<{ h: number[]; c: number[] }>("wave", deck.id).then((r) => on && r.ok && setW(r.data)); return () => { on = false; }; }, [deck.id]);
  const total = (deck.gone ?? 0) + (deck.left ?? 0) || deck.secs, at = total ? Math.min(1, (deck.gone ?? 0) / total) : 0;
  useEffect(() => {
    const c = ref.current; if (!c) return; const r = devicePixelRatio || 1, W = (c.width = c.clientWidth * r), H0 = (c.height = c.clientHeight * r), H = H0 - 7 * r, g = c.getContext("2d")!, step = 4 * r, n = Math.floor(W / step), main = getComputedStyle(c).color;
    for (let i = 0; i < n; i++) {
      const j = Math.floor((i / n) * (w?.h.length || 1)), v = w?.h.length ? w.h[j] : .1, hh = Math.max(2 * r, Math.round(v * H / (2 * r)) * 2 * r);
      g.globalAlpha = i / n < at ? .32 : 1; g.fillStyle = main; g.fillRect(i * step, H - hh, step - r, hh);
      if (w?.h.length) { const low = Math.round(hh * w.c[j] / (2 * r)) * 2 * r; g.globalAlpha *= .55; g.fillStyle = "#f4e9d8"; g.fillRect(i * step, H - low * .5, step - r, low * .5); }
    }
    if (map && total) { map.parts.forEach(([s, name], i) => { const a = (s / total) * W, b = ((map.parts[i + 1]?.[0] ?? total) / total) * W; g.globalAlpha = b / W < at ? .35 : 1; g.fillStyle = PART[name] ?? "#9a88c0"; g.fillRect(a, H0 - 4 * r, b - a - r, 4 * r); }); g.globalAlpha = 1; g.fillStyle = "#fff7d6"; for (const [s] of map.drops ?? []) g.fillRect((s / total) * W - r, 0, 2 * r, H0); }
    g.globalAlpha = 1; g.fillStyle = "#ffffff"; g.fillRect(Math.round(at * W) - 1.5 * r, 0, 3 * r, H0);
  }, [w, map, Math.round(at * 400)]);
  return <canvas ref={ref} className="wave" aria-hidden />;
}

const nice = (t: string) => t.split(" ").map((w, i) => (/^[LHBU]PF$/.test(w) ? w : i ? w.toLowerCase() : w[0] + w.slice(1).toLowerCase())).join(" ");
/** The settings a DDJ-FLX4 has no lights or screen for. What is on stands out, what is off stays quiet. */
function Chips({ g }: { g?: Gear }) {
  if (!g) return <p className="chips" />;
  const flag = (v: boolean | null | undefined, name: string) => v == null ? null : <span className={v ? "yes" : ""} key={name}>{name}<i className="sr">{v ? " on" : " off"}</i></span>;
  return (
    <p className="chips">
      {g.loop && <span className={g.looping ? "run" : ""}>{g.looping ? "Looping" : "Loop"} {g.loop}{g.loop === "1" ? " beat" : g.loop.includes("/") ? " beat" : " beats"}</span>}
      {flag(g.quantize, "Quantize")}{flag(g.lock, "Key lock")}{flag(g.slip, "Slip")}{g.master && <span className="yes">Master</span>}
      {g.range && <span>{g.range}{/\d/.test(g.range) ? "%" : ""}</span>}
      {(g.off ?? []).map((t) => <span className="run" key={t}>{nice(t)} muted</span>)}
      {(g.knobs ?? []).map(([t, v]) => <span className="turned" key={t}>{nice(t)} {v > 0 ? "+" : "−"}{Math.abs(v)}</span>)}
    </p>);
}
const Effect = ({ fx }: { fx?: Fx[] }) => { const f = fx?.find((x) => x.on) ?? fx?.[0]; if (!f) return null; const to = (f.to ?? []).map((t) => (t === "Master" ? "both decks" : `Deck ${t}`)); return <p className={"fx" + (f.on ? " run" : "")}>{f.on ? "Effect on: " : "Effect: "}<b>{nice(f.name)}</b>{f.beats && `, ${f.beats} beat${/^\d+$/.test(f.beats) && f.beats !== "1" ? "s" : ""}`}{to.length > 0 && `, ${to.join(" and ")}`}</p>; };

function DeckStrip({ d, no, songs, problem, setup }: { d?: Deck; no: number; songs: () => void; problem: string; setup: () => void }) {
  return (
    <section className={`deck d${no}`} aria-label={`Deck ${no}`} style={{ ["--air" as string]: d?.air ?? 0 }}>
      <span className="air" aria-hidden />
      {d?.loaded ? <>
        <Art id={d.id} name={d.title} />
        <div className="names"><h2 title={d.title}>{d.title}</h2><p title={d.artist}>{d.artist || "Unknown artist"}{d.known === "favourite" && <b className="fav" title="It went off on another night"> ♥ they know this</b>}</p><p className="on">{d.playing ? (d.air > .12 ? "On air" : "Playing, fader down") : "Paused"}</p></div>
        <dl><div><dt>BPM</dt><dd>{d.bpm ? d.bpm.toFixed(2) : "?"}</dd><p className="pitch">{d.own && d.bpm && Math.abs(d.bpm / d.own - 1) > .0004 ? `${d.bpm > d.own ? "+" : "−"}${Math.abs((d.bpm / d.own - 1) * 100).toFixed(1)}%` : "0%"}{d.sync ? ", sync" : ""}</p></div><div><dt>Key</dt><dd>{d.key || "?"}</dd></div><div><dt>Left</dt><dd className={d.playing && d.left != null && d.left < 45 ? "soon" : ""}>{clock(d.left) || "?"}</dd><p className="pitch">{clock(d.gone)} in</p></div></dl>
        <Chips g={d.gear} />
        <Wave deck={d} />
      </> : <div className="none"><h2>Deck {no}</h2>{problem ? <><p>{/needs permission/.test(problem) ? "Pixel Crowd needs your permission to see rekordbox." : problem === "Not looked yet." ? "Looking for rekordbox." : problem}</p><button onClick={setup}>Set up</button></> : <><p>Nothing loaded.</p><button onClick={songs}>Find a song</button></>}</div>}
    </section>
  );
}

const CALLS = [["hands", "Hands up"], ["low", "Get low"], ["pit", "Open pit"], ["noise", "Noise"], ["clap", "Clap"]] as const;
export function Booth({ live, shout, songs, setup }: { live: State | null; shout: (w: string) => void; songs: () => void; setup: () => void }) {
  const hype = live?.room.hype ?? 0, why = [...(live?.room.why ?? [])].reverse().slice(0, 2), [hit, setHit] = useState("");
  const deck = (n: number) => live?.decks.find((d) => d.no === n);
  return (
    <div className="booth">
      <DeckStrip d={deck(1)} no={1} songs={songs} problem={live?.screen ?? ""} setup={setup} />
      <section className="mid" aria-label="The crowd">
        <div className="meter" role="meter" aria-valuenow={Math.round(hype)} aria-valuemin={0} aria-valuemax={100} aria-label="Crowd mood">
          {Array.from({ length: 12 }, (_, i) => <i key={i} className={hype > i * 8.34 + 3 ? (hype > 78 ? "wild" : hype < 28 ? "cold" : "in") : ""} style={{ animationDelay: `${(i % 3) * .1}s` }} />)}
          <b>{Math.round(hype)}</b>
        </div>
        <ul className="why">{why.length ? why.map((w) => <li key={w.t + w.text} className={w.by >= 0 ? "up" : "dn"}><b>{w.by >= 0 ? "+" : "−"}{Math.abs(w.by) < 1 ? Math.abs(w.by).toFixed(1) : Math.round(Math.abs(w.by))}</b>{w.text}</li>) : <li>Play something and see how they take it.</li>}</ul>
        <Effect fx={live?.fx} />
        <div className="calls">{CALLS.map(([id, name]) => <button key={id} className={hit === id || (id === "pit" && live?.room.pit) ? "hit" : ""} title={`Press ${{ hands: 1, low: 2, pit: "P", noise: 3, clap: 4 }[id]}`} onClick={() => { shout(id); setHit(id); setTimeout(() => setHit(""), 350); }}>{id === "pit" && live?.room.pit ? "Close pit" : name}</button>)}</div>
        <div className="cross" aria-hidden><span style={{ left: `${(live?.cross ?? .5) * 100}%` }} /></div>
      </section>
      <DeckStrip d={deck(2)} no={2} songs={songs} problem={live?.screen ?? ""} setup={setup} />
    </div>
  );
}
