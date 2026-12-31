import { type FormEvent, useEffect, useRef, useState } from "react";
import { type City, type State, call, useData } from "./api";
import { RIGS } from "./stage/rig";
import { VENUES } from "./stage/venues";

function Small({ id }: { id: string }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => { const c = ref.current!, g = c.getContext("2d")!, v = VENUES[id], y = Math.round(150 * v.wall), e = { hour: v.party, up: 6.5, down: 19, rain: 0, snow: 0, cloud: .15, night: 1 }; v.back(g, 300, 150, y + 30, e); g.globalCompositeOperation = "multiply"; g.fillStyle = v.outside ? "#d9d0ee" : "#c9b4d6"; g.fillRect(0, 0, 300, 150); g.globalCompositeOperation = "source-over"; v.glow(g, 300, 150, y + 30, e, { t: 2, beat: 0, bass: .4, energy: .5, drop: 0, calm: false }); }, [id]);
  return <canvas ref={ref} width={300} height={150} aria-hidden />;
}
export function Place({ live, close }: { live: State | null; close: () => void }) {
  const venues = useData<{ id: string; name: string; likes: string[]; holds: number }[]>("venues"), [text, setText] = useState(""), [found, setFound] = useState<City[]>([]), [bad, setBad] = useState(""), [busy, setBusy] = useState(false);
  const look = async (e: FormEvent) => { e.preventDefault(); setBusy(true); const r = await call<City[]>("city_find", text); setBusy(false); setBad(r.ok ? "" : r.error); setFound(r.ok ? r.data : []); };
  const pick = async (c: City | null) => { setBusy(true); const r = await call("city_set", c); setBusy(false); setBad(r.ok ? "" : r.error); if (r.ok) { setFound([]); setText(""); } };
  return (
    <aside className="crate place" aria-label="Place">
      <header><h1>Where is the party?</h1><button className="x" onClick={close} aria-label="Close">×</button></header>
      <form className="find" onSubmit={look}><input value={text} onChange={(e) => setText(e.target.value)} placeholder={live?.sky.city ? `${live.sky.city} now. Type another city` : "Type a city, like Lisbon"} aria-label="City" /><button disabled={busy || text.trim().length < 2}>{busy ? "Looking" : "Find"}</button>{live?.sky.city && <button type="button" className="quiet" onClick={() => void pick(null)}>No city</button>}</form>
      {bad && <p className="note bad">{bad}</p>}
      {found.length > 0 ? <ul className="cities">{found.map((c, i) => <li key={i}><button onClick={() => void pick(c)}><b>{c.name}</b> {c.region}</button></li>)}</ul> : <p className="note">{live?.sky.city ? `The sky outside follows ${live.sky.city}: its time of day, rain and snow.` : "Pick a city and the sky follows its real time and weather."}</p>}
      <ul className="venues">{venues.data?.map((v) => <li key={v.id}><button aria-pressed={live?.room.venue === v.id} onClick={() => void call("venue_set", v.id)}><Small id={v.id} /><b>{v.name}</b><span>Likes {v.likes.join(", ")}</span><span className="gear">{RIGS[v.id]?.gear}</span></button></li>)}</ul>
    </aside>
  );
}
