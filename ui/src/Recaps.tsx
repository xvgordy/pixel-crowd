import { useState } from "react";
import { type Photo, type Recap, call, clock, useData } from "./api";
import type { Tell } from "./App";
import { poster } from "./poster";

function Curve({ r }: { r: Recap }) {
  const c = r.curve; if (c.length < 2) return null;
  const t0 = c[0][0], t1 = Math.max(t0 + 1, c[c.length - 1][0]), X = (t: number) => ((t - t0) / (t1 - t0)) * 400, Y = (h: number) => 92 - h * .84;
  let d = `M0 ${Y(c[0][1])}`; for (const [t, h] of c) d += ` H${X(t).toFixed(1)} V${Y(h).toFixed(1)}`;
  return <svg className="curve" viewBox="0 0 400 96" preserveAspectRatio="none" role="img" aria-label={`Crowd mood over the set, average ${r.average}, peak ${r.peak}`}><path d={`${d} V96 H0 Z`} className="area" /><path d={d} className="line" vectorEffect="non-scaling-stroke" />{r.songs.slice(1).map((s) => <line key={s.at} x1={X(s.at)} x2={X(s.at)} y1="0" y2="96" vectorEffect="non-scaling-stroke" />)}</svg>;
}
function Photos({ id }: { id: string }) {
  const p = useData<Photo[]>("photos", id); if (!p.data?.length) return null;
  return <div className="photos">{p.data.map((x) => <figure key={x.title}><img src={x.src} alt={`The crowd at the drop of ${x.title}`} /><figcaption>{x.title}</figcaption></figure>)}</div>;
}
function One({ r }: { r: Recap }) {
  return <>
    {r.review && <blockquote>{r.review}<cite>Nadia Nods</cite></blockquote>}
    <p className="sum"><b>{r.average}</b> average mood<b>{r.peak}</b> peak<b>{r.minutes}</b> {r.minutes === 1 ? "minute" : "minutes"}</p><Curve r={r} /><Photos id={r.id ?? "now"} />
    {r.best && <p className="note">Best moment: {r.best.title}, {r.best.avg} average.{r.lost ? ` You lost them during ${r.lost.title}, down ${-r.lost.moved}.` : ""}</p>}
    <ol className="played">{r.songs.map((s, i) => <li key={i}><span>{clock(s.at - (r.songs[0]?.at ?? 0))}</span><div className="names"><h3>{s.title}</h3><p>{[s.artist, s.bpm ? Math.round(s.bpm) + " BPM" : "", s.key].filter(Boolean).join(", ")}</p></div><b className={s.moved >= 0 ? "up" : "dn"}>{s.avg == null ? "" : `${s.moved >= 0 ? "+" : "−"}${Math.abs(s.moved)}`}</b></li>)}</ol>
  </>;
}
async function copy(text: string) { try { await navigator.clipboard.writeText(text); return true; } catch { const t = document.createElement("textarea"); t.value = text; document.body.append(t); t.select(); const ok = document.execCommand("copy"); t.remove(); return ok; } }

export function Recaps({ close, tell }: { close: () => void; tell: Tell }) {
  const now = useData<Recap>("recap"), old = useData<Recap[]>("sets"), [open, setOpen] = useState(""), [busy, setBusy] = useState(false);
  const end = async () => { const r = await call<Recap>("end_set"); if (!r.ok) return tell(r.error, true); tell("Set saved. A fresh crowd is coming in."); setOpen(r.data.id!); void now.reload(); void old.reload(); };
  const notes = async (id: string) => { setBusy(true); const r = await call("set_notes", id); setBusy(false); if (!r.ok) tell(r.error, true); void old.reload(); };
  const chat = async (id: string) => { setBusy(true); const r = await call("set_chat", id); setBusy(false); if (!r.ok) tell(r.error, true); void old.reload(); };
  const picture = async (r: Recap) => { const shots = await call<Photo[]>("photos", r.id), c = await poster(r, shots.ok ? shots.data[0]?.src : undefined), got = await call<{ name: string }>("save_picture", `${r.venue} ${(r.when ?? "").slice(0, 10)}`, c.toDataURL("image/png")); tell(got.ok ? "Saved in Pictures, in the folder Pixel Crowd." : got.error, !got.ok); };
  return (
    <aside className="crate sets" aria-label="Your set">
      <header><h1>Your set</h1><button className="x" onClick={close} aria-label="Close">×</button></header>
      {now.data?.songs.length ? <section><One r={now.data} /><button className="wide" onClick={() => void end()}>End and save this set</button></section> : <p className="note">Songs you play appear here, with how the crowd took each one.</p>}
      {old.data?.length ? <><h2 className="head">Saved sets</h2>{old.data.map((r) => (
        <details key={r.id} open={open === r.id} onToggle={(e) => { if ((e.target as HTMLDetailsElement).open) setOpen(r.id!); }}><summary><b>{new Date(r.when!).toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" })}</b> {r.venue}{r.city ? `, ${r.city}` : ""}<span>{r.songs.length} {r.songs.length === 1 ? "song" : "songs"}, {r.average} average</span></summary>
          <One r={r} />{r.notes?.length ? <ul className="tips">{r.notes.map((n) => <li key={n}>{n}</li>)}</ul> : null}
          {r.chat?.length ? <ul className="chat" aria-label="Group chat">{r.chat.map((m, i) => <li key={i} className={i && r.chat![i - 1].who === m.who ? "same" : ""}><b>{m.name}</b>{m.text}</li>)}</ul> : null}
          <div className="row"><button onClick={() => void picture(r)}>Save a poster</button><button className="quiet" disabled={busy} onClick={() => void chat(r.id!)}>{busy ? "Thinking" : r.chat?.length ? "Ask them again" : "Read their group chat"}</button></div>
          <div className="row"><button onClick={async () => { const t = await call<string>("set_copy", r.id); if (t.ok && (await copy(t.data))) tell("Tracklist copied."); }}>Copy the tracklist</button><button className="quiet" disabled={busy} onClick={() => void notes(r.id!)}>{busy ? "Thinking" : "Ask the AI for notes"}</button><button className="quiet" onClick={async () => { await call("set_delete", r.id); void old.reload(); }}>Delete</button></div>
        </details>))}</> : null}
    </aside>
  );
}
