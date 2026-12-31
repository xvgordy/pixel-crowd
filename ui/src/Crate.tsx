import { useEffect, useRef, useState } from "react";
import { type OpenList, type Row, type Song, type State, call, clock, useData } from "./api";
import type { Tell } from "./App";
import { Art } from "./Booth";

const WAYS = [["", "Best match"], ["up", "Lift it"], ["down", "Bring it down"]] as const;

export function Crate({ live, mode, close, tell }: { live: State | null; mode: string; close: () => void; tell: Tell }) {
  const [tab, setTab] = useState<"here" | "next" | "all">(mode === "all" ? "all" : mode === "next" ? "next" : "here"), [way, setWay] = useState(""), [text, setText] = useState(""), [find, setFind] = useState(""), [list, setList] = useState(""), [sort, setSort] = useState("");
  const [busy, setBusy] = useState(""), [sure, setSure] = useState<{ song: Song; deck: number; ask: string } | null>(null), box = useRef<HTMLInputElement>(null);
  useEffect(() => { if (mode === "all") setTab("all"); else if (mode === "here") setTab("here"); else if (mode === "next") setTab("next"); }, [mode]);
  useEffect(() => { const id = setTimeout(() => setFind(text), 160); return () => clearTimeout(id); }, [text]);
  useEffect(() => { if (tab === "all") box.current?.focus(); }, [tab]);
  const lib = useData<{ count: number; lists: { id: string; name: string; count: number }[]; problem: string }>("library"), on = live?.song.title ?? "";
  const songs = useData<Song[]>(tab === "here" ? null : tab === "next" ? "next_up" : "songs", ...(tab === "next" ? [way, on] : [find, list, sort]));
  const [here, setHere] = useState<OpenList | null>(null), pickRef = useRef<HTMLLIElement>(null);
  useEffect(() => { if (tab !== "here") return; let go = true, was = ""; const look = async () => { const r = await call<OpenList>("open_list"); if (!go) return; if (r.ok) { const t = JSON.stringify(r.data); if (t !== was) { was = t; setHere(r.data); } } setTimeout(look, 60); }; void look(); return () => { go = false; }; }, [tab]);
  useEffect(() => { pickRef.current?.scrollIntoView({ block: "center" }); }, [here?.pick, here?.name]);
  useEffect(() => { if (lib.data && !lib.data.count && !lib.data.problem) { const id = setTimeout(() => { void lib.reload(); void songs.reload(); }, 1500); return () => clearTimeout(id); } }, [lib.data]);

  const place = (s: Song) => ("no" in s ? "row" + (s as Row).no : s.id);
  const load = async (song: Song, deck: number, ok = false) => {
    setSure(null); setBusy(place(song) + deck);
    const r = await call<{ loaded: boolean; ask?: string }>("load", song.id, deck, ok, ..."no" in song ? [(song as Row).no] : []); setBusy("");
    if (!r.ok) tell(r.error, true); else if (r.data.ask) setSure({ song, deck, ask: r.data.ask }); else tell(deck ? `${song.title} is on Deck ${deck}.` : `${song.title} is highlighted. Press Load 1 or Load 2 on your FLX4.`);
  };
  const line = (s: Song, on = false) => (
    <li key={place(s)} className={on ? "pick" : ""} ref={on ? pickRef : undefined}>
      <button className="pickit" title="Highlight it in rekordbox for your FLX4" disabled={!!busy} onClick={() => void load(s, 0)}><Art id={s.id} name={s.title} /><span className="names"><h3 title={s.title}>{s.title}</h3><p>{[s.artist, s.genre].filter(Boolean).join(", ")}</p>{s.why?.length ? <p className="because">{s.why.join(", ")}</p> : null}</span></button>
      <p className="nums"><b>{s.bpm ? Math.round(s.bpm) : "?"}</b><span>{s.key}</span><span>{s.secs ? clock(s.secs) : ""}</span></p>
      <div className="to">{[1, 2].map((d) => <button key={d} className={"d" + d} disabled={!!busy} aria-label={`Load on Deck ${d}`} title={`Load on Deck ${d}`} onClick={() => void load(s, d)}>{busy === place(s) + d ? "…" : d}</button>)}</div>
      {sure && place(sure.song) === place(s) && <div className="sure"><p>{sure.ask} Replace it?</p><button onClick={() => void load(s, sure.deck, true)}>Replace</button><button className="quiet" onClick={() => setSure(null)}>Keep playing</button></div>}
    </li>);
  return (
    <aside className="crate" aria-label="Songs">
      <div className="top"><header><div className="tabs" role="tablist"><button role="tab" aria-selected={tab === "here"} onClick={() => setTab("here")}>In rekordbox</button><button role="tab" aria-selected={tab === "next"} onClick={() => setTab("next")}>What next</button><button role="tab" aria-selected={tab === "all"} onClick={() => setTab("all")}>All songs</button></div><button className="x" onClick={close} aria-label="Close">×</button></header>
      {tab === "here" ? (here && !here.problem ? <p className="note"><b>{here.name || "Open list"}</b>{here.count ? `, ${here.count.toLocaleString()} ${here.count === 1 ? "song" : "songs"}` : " is empty in rekordbox"}{here.pick != null ? `, on number ${here.pick + 1}` : ""}. {live?.flx4 ? "Turn the browse knob, then press Load." : "Plug in your FLX4 to use its browse knob and Load buttons."}</p> : null) : tab === "next" ? <div className="ways">{WAYS.map(([id, name]) => <button key={id} aria-pressed={way === id} onClick={() => setWay(id)}>{name}</button>)}</div>
        : <div className="find"><input ref={box} type="search" value={text} onChange={(e) => setText(e.target.value)} placeholder="Title, artist, genre or 124-128" aria-label="Search your songs" />
          <select value={list} onChange={(e) => setList(e.target.value)} aria-label="Playlist"><option value="">All {lib.data?.count || ""} songs</option>{lib.data?.lists.map((l) => <option key={l.id} value={l.id}>{l.name} ({l.count})</option>)}</select>
          <select value={sort} onChange={(e) => setSort(e.target.value)} aria-label="Order"><option value="">Most played</option><option value="new">Newest</option><option value="bpm">Slow to fast</option><option value="title">Title</option></select></div>}
      </div>
      {lib.data?.problem && <p className="note bad">{lib.data.problem}</p>}
      {tab === "here" ? (here?.problem ? <p className="note">{here.problem === "needs looking" ? "To show the playlist that is open in rekordbox, macOS has to let Pixel Crowd look at its window." : here.problem === "needs permission" ? "Turn on the permission to see rekordbox under Set up." : here.problem}{here.problem === "needs looking" && <button onClick={() => void call("look_allow")}>Ask macOS for permission</button>}</p>
        : <ol className="here">{here?.rows.map((r) => line(r, r.no === here.pick))}</ol>) : <ol>{songs.data?.map((s) => line(s))}</ol>}
      {tab !== "here" && !songs.loading && !songs.data?.length && !lib.data?.problem && <p className="note">{lib.data?.count ? (tab === "all" ? "No songs match. Try fewer words." : "Nothing in your library fits this well. Try another choice above.") : "Reading your rekordbox library."}</p>}
      {tab !== "here" && songs.error && <p className="note bad">{songs.error}</p>}
    </aside>
  );
}
