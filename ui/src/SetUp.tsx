import { type FormEvent, useEffect, useRef, useState } from "react";
import { type Setup, type State, call } from "./api";
import type { Tell } from "./App";

export function SetUp({ live, data, reload, close, tell }: { live: State | null; data?: Setup; reload: () => void; close: () => void; tell: Tell }) {
  const [cam, setCam] = useState<boolean | null>(null), [calm, setCalm] = useState<boolean | null>(null), [key, setKey] = useState(""), [busy, setBusy] = useState("");
  useEffect(() => { const id = setInterval(reload, 1500); return () => clearInterval(id); }, [reload]);
  const go = async (what: string, name: string, ...a: unknown[]) => { setBusy(what); const r = await call<{ note?: string }>(name, ...a); setBusy(""); reload(); if (!r.ok) tell(r.error, true); return r.ok; };
  const save = async (e: FormEvent) => { e.preventDefault(); if (await go("key", "key_set", key)) { setKey(""); tell("Key saved in your Mac's Keychain. The crowd can hear now."); } };
  const [strict, setStrict] = useState<number | null>(null), [loud, setLoud] = useState<number | null>(null), wait = useRef(0), [rig, setRig] = useState<number | null>(null), waitRig = useRef(0), k = strict ?? data?.settings.strict ?? .4;
  const mean = k < .03 ? ["Just here to dance.", "They never boo. Their energy simply follows the song."] : k < .3 ? ["Easygoing.", "They cheer what they love and shrug at the rest."] : k < .6 ? ["Honest.", "Good blends and song choices get cheers. Bad ones get a few boos."] : k < .85 ? ["Picky.", "Loose tempos, odd choices and long loops cost you."] : ["Brutal.", "They paid a lot to get in. Every slip is heard."];
  if (!data) return <aside className="crate setup"><header><h1>Set up</h1><button className="x" onClick={close} aria-label="Close">×</button></header><p className="note">Looking around.</p></aside>;
  const kind = live?.sound.kind ?? "", level = live ? Math.round(live.ear.energy * 100) : 0, seen = data.allowed && data.rekordbox && !data.screen;
  return (
    <aside className="crate setup" aria-label="Set up">
      <header><h1>Set up</h1><button className="x" onClick={close} aria-label="Close">×</button></header>
      <section className="plain"><h2>How critical is the crowd?</h2>
        <input type="range" min={0} max={100} step={5} value={Math.round((strict ?? data.settings.strict) * 100)} onChange={(e) => { const v = +e.target.value / 100; setStrict(v); clearTimeout(wait.current); wait.current = window.setTimeout(() => void go("strict", "keep", "strict", v), 200); }} aria-label="How critical is the crowd" />
        <p><b>{mean[0]}</b> {mean[1]}</p>
      </section>
      <section className={seen ? "done" : ""}><h2>See and control rekordbox</h2>
        {!data.allowed ? <><p>macOS calls this Accessibility. It lets Pixel Crowd read your two decks and load the songs you pick. It never presses play or changes your library.</p><button onClick={() => void go("allow", "allow")}>Ask macOS for permission</button></>
          : !data.rekordbox ? <p>Allowed. Open rekordbox and your decks appear here.</p> : data.screen ? <p className="bad">{/needs permission/.test(data.screen) ? "Looking for your decks." : data.screen}</p> : <p>Both decks are in view and the crowd follows each song's own beats and drops, with {data.songs.toLocaleString()} songs in your library.</p>}
        {data.allowed && data.rekordbox && <button className="quiet" onClick={async () => { const r = await call<{ parts: number }>("report"); tell(r.ok ? `Saved ${r.data.parts} parts of rekordbox's window to a file.` : r.error, !r.ok); }}>Wrong title or time? Save what the app sees</button>}
      </section>
      <section className={data.look && !data.list ? "done" : ""}><h2>Show your open playlist</h2>
        {data.look ? <p>{data.list && data.list !== "Not looked yet." ? data.list : "The list open in rekordbox shows under Songs, SoundCloud included."}</p>
          : <><p>macOS calls this Screen Recording. Pixel Crowd reads the song names off rekordbox's window only, on this Mac, and keeps no pictures. macOS will ask you to reopen the app.</p><button onClick={() => void go("look", "look_allow")}>Ask macOS for permission</button></>}
      </section>
      <section className={live?.sound.live ? "done" : ""}><h2>Let the crowd hear</h2>
        {live?.sound.live ? <><p>Listening to {kind === "practice" ? "a practice song" : live.sound.detail}{live.ear.bpm ? `, about ${Math.round(live.ear.bpm)} BPM` : ""}.</p><p className="level"><span style={{ width: `${level}%` }} /></p></>
          : <p>The crowd listens to what rekordbox sends to your speakers, not to what you cue in your headphones. macOS asks once if that is allowed.</p>}
        {live?.sound.problem && <p className="bad">{live.sound.problem}</p>}
        <div className="row"><button disabled={!!busy} aria-pressed={kind === "rekordbox"} onClick={() => void go("listen", "listen", "rekordbox")}>{busy === "listen" ? "Listening" : "Listen to rekordbox"}</button><button className="quiet" disabled={!!busy} aria-pressed={kind === "mic"} onClick={() => void go("mic", "listen", "mic")}>Use the microphone</button><button className="quiet" disabled={!!busy} aria-pressed={kind === "practice"} onClick={() => void go("practice", "listen", kind === "practice" ? "off" : "practice")}>{kind === "practice" ? "Stop the practice song" : "Play a practice song"}</button></div>
      </section>
      <section className={data.key && !data.ai_problem ? "done" : ""}><h2>Give them opinions</h2>
        {data.keys ? <p className="bad">{data.keys === "waiting" ? "macOS is asking about your saved key. Type your Mac password and choose Always Allow." : "macOS did not hand over the saved key. Open Pixel Crowd again and choose Always Allow."}</p> : null}
        {data.key ? <><p>About twice a minute, ten seconds of the music go to NVIDIA, and the crowd comments on what it really hears.{data.ai_problem ? "" : live?.ai.used ? ` Now using ${live.ai.used.split("/").pop()}.` : ""}</p>{data.ai_problem && <p className="bad">{data.ai_problem}</p>}<div className="row"><button className="quiet" onClick={() => void go("ai", "ai_set", !data.ai)}>{data.ai ? "Pause this" : "Turn this on"}</button><button className="quiet" onClick={() => void go("rm", "key_remove")}>Remove the key</button></div></>
          : <><p>With an NVIDIA key, the AI listens to ten seconds of your set about twice a minute and the crowd talks about what it really hears. Without one they still react to every drop, build and blend. Keys are free at <a href="https://build.nvidia.com" target="_blank" rel="noreferrer">build.nvidia.com</a>.</p>
            <form onSubmit={save}><input type="password" value={key} onChange={(e) => setKey(e.target.value)} placeholder="Paste your NVIDIA key" aria-label="NVIDIA key" autoComplete="off" /><button disabled={!key.trim() || busy === "key"}>{busy === "key" ? "Checking" : "Save key"}</button></form></>}
      </section>
      <section className={data.flx4 ? "done" : ""}><h2>DDJ-FLX4</h2><p>{data.flx4 ? `${data.flx4} is connected. The crowd notices your scratches and effects.` : "Plug it in by USB. This part is optional and only listens to the controller."}</p></section>
      <section className="plain"><h2>Sound of the crowd</h2><input type="range" min={0} max={100} step={5} value={Math.round((loud ?? data.settings.noise) * 100)} onChange={(e) => { const v = +e.target.value / 100; setLoud(v); clearTimeout(wait.current); wait.current = window.setTimeout(() => void go("noise", "keep", "noise", v), 120); }} aria-label="Sound of the crowd" /><p>{(loud ?? data.settings.noise) ? "Murmur, cheers, boos and claps come out of your Mac's own output, next to rekordbox." : "Off. Turn it up to hear them murmur, cheer, boo and clap."}</p></section>
      <section className="plain"><h2>Lasers, smoke and fire</h2><input type="range" min={0} max={100} step={5} value={Math.round((rig ?? data.settings.rig) * 100)} onChange={(e) => { const v = +e.target.value / 100; setRig(v); clearTimeout(waitRig.current); waitRig.current = window.setTimeout(() => void go("rig", "keep", "rig", v), 120); }} aria-label="Lasers, smoke and fire" /><p>{(rig ?? data.settings.rig) ? "Every place has its own: a warehouse has it all, a villa has no lasers. Lasers and smoke grow with the build, go dark for a breath, and everything fires on the drop. Each drop in a song is bigger, and the lasers move to suit the genre." : "Off."}</p></section>
      <section className="plain"><h2>Movement</h2><label className="tick"><input type="checkbox" checked={cam ?? data.settings.closeups} onChange={(e) => { setCam(e.target.checked); void go("camera", "keep", "closeups", e.target.checked); }} />Close-ups of people now and then, never on a drop</label><label className="tick"><input type="checkbox" checked={calm ?? data.settings.calm} onChange={(e) => { setCalm(e.target.checked); void go("calm", "keep", "calm", e.target.checked); }} />Calmer lights and dancing</label></section>
      <p className="note">Keys: S songs, / search, F full screen, D hide the decks, W bigger waves, + and − zoom the waves, 1 to 4 talk to the crowd, P opens the pit, 5 to 0 set off your show. Click anyone to meet them. Version {data.version}.</p>
      <button className="wide" onClick={close}>Open the doors</button>
    </aside>
  );
}
