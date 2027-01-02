import { useEffect, useRef, useState } from "react";
import { type Deck, type State, call } from "./api";

type Detail = { rate: number; top?: number; low: string; mid: string; high: string; bands?: Float32Array[]; beats: number[]; ones: number[]; parts: [number, string][]; drops?: [number, number][] };
type Run = { d: Detail | null; id: string; at: number; ms: number; on: boolean; speed: number; deck?: Deck; miss: boolean };
const store = new Map<string, Promise<Detail | null>>();
/** Heights from 0 to 1. Analysis makes middle and treble far louder than bass, so the bass is measured against the song's own kicks and the others step back. */
const unpack = (d: Detail) => {
  const raw = [d.low, d.mid, d.high].map((s) => Float32Array.from(s, (c) => (c.charCodeAt(0) - 48) / (d.top ?? 15))), top = Math.max(.3, Float32Array.from(raw[0]).sort()[Math.floor(raw[0].length * .993)] ?? 1);
  d.bands = [raw[0].map((v) => Math.min(1, v / top)), raw[1].map((v) => Math.pow(v, 1.25) * .56), raw[2].map((v) => Math.pow(v, 1.2) * .26)]; return d;
};
export const fetchDetail = (id: string) => { let p = store.get(id); if (!p) { if (store.size > 12) store.clear(); store.set(id, (p = call<Detail>("detail", id).then((r) => (r.ok && r.data.low ? unpack(r.data) : null)))); void p.then((x) => { if (!x) store.delete(id); }); } return p; };
const INK = "#120c17", CREAM = "#f4e9d8";
const TINT = ["#3bc9b0", "#ffb13b"], BAND = ["#2f7bff", "#ff9a3d", "#fff3dc"]; // bass at the back, treble in front
export const PART: Record<string, string> = { Intro: "#8f7dff", Outro: "#8f7dff", Up: "#4f9cf0", Down: "#9a88c0", Verse: "#4f9cf0", Bridge: "#9a88c0", Chorus: "#ff6b86" };
const ZOOM = [36, 60, 96, 150, 230]; // points across for one second
const seek = (list: number[], ms: number) => { let lo = 0, hi = list.length; while (lo < hi) { const m = (lo + hi) >> 1; if (list[m] <= ms) lo = m + 1; else hi = m; } return lo; };

/** Beats since the start of the song, as a number that runs on smoothly. */
function beatAt(d: Detail, t: number) { const ms = t * 1000, i = seek(d.beats, ms); if (!i || i >= d.beats.length) return null; return i - 1 + (ms - d.beats[i - 1]) / (d.beats[i] - d.beats[i - 1]); }

/** How the next drops of both songs lie on each other. With one deck waiting: how long until you press play. Only when the tempos fit. */
function drops(runs: Run[], at: number[]): { on: number; wait: number; beat: number; both: boolean; apart: number } | null {
  const bpm = runs.map((r) => r.deck?.bpm ?? 0); if (!bpm[0] || !bpm[1] || Math.abs(bpm[0] / bpm[1] - 1) > .03 || !(runs[0].on || runs[1].on)) return null;
  const left = runs.map((r, k) => { const d = r.d?.drops?.find(([s]) => s > at[k] + .05); return d ? (d[0] - at[k]) / r.speed : null; }); if (left[0] == null || left[1] == null) return null;
  const both = runs[0].on && runs[1].on, on = runs[0].on ? 0 : 1, beat = 60 / bpm[on], wait = left[on]! - left[1 - on]!;
  if (both) { const apart = (left[1]! - left[0]!) / beat / 4; return Math.abs(apart) < 33 ? { on, wait: 0, beat, both, apart } : null; }
  return wait > -.25 && wait < 256 * beat ? { on, wait, beat, both, apart: 0 } : null;
}

/** Everything needed to mix by eye: both songs meeting in the middle, where the beats are, what comes next, and how far apart they run. */
export function Waves({ live, tall, setTall, onDrop }: { live: State | null; tall: boolean; setTall: (v: boolean) => void; onDrop?: (id: string, drop: number) => void }) {
  const ref = useRef<HTMLCanvasElement>(null), runs = useRef<Run[]>([1, 2].map(() => ({ d: null, id: "", at: 0, ms: 0, on: false, speed: 1, miss: false }))), [zoom, setZoom] = useState(2), z = useRef(zoom); z.current = zoom;
  const beatsRef = [useRef<HTMLDivElement>(null), useRef<HTMLDivElement>(null)], nextRef = [useRef<HTMLParagraphElement>(null), useRef<HTMLParagraphElement>(null)], needle = useRef<HTMLSpanElement>(null), word = useRef<HTMLElement>(null), tempo = useRef<HTMLSpanElement>(null), matchRef = useRef<HTMLDivElement>(null);
  const flags = useRef<[number, number, number, string, number][]>([]); // where the drops are drawn, to click on
  useEffect(() => {
    for (const no of [1, 2]) {
      const r = runs.current[no - 1], d = live?.decks.find((x) => x.no === no), now = performance.now(); r.deck = d;
      if (!d?.loaded) { r.d = null; r.id = ""; r.on = false; r.at = 0; continue; }
      const id = d.id || "?" + d.title;
      if (r.id !== id || (!r.d && r.miss && Math.random() < .03)) { const same = r.id === id; r.id = id; r.d = null; r.miss = false; if (!same) { r.at = d.pos; r.ms = now; } if (d.id) void fetchDetail(d.id).then((x) => { if (r.id === id) { r.d = x; r.miss = !x; } }); else r.miss = true; }
      const here = r.at + (r.on ? ((now - r.ms) / 1000) * r.speed : 0), read = d.pos + (d.playing ? (Math.min(1.5, d.age) + .006) * d.speed : 0), off = read - here;
      r.at = !d.playing || Math.abs(off) > .12 ? read : here + off * .25; r.ms = now; r.on = d.playing; r.speed = d.speed;
    }
  }, [live]);
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if ((e.target as HTMLElement).closest?.("input,textarea,select") || e.metaKey) return; if (e.key === "+" || e.key === "=") setZoom((v) => Math.min(ZOOM.length - 1, v + 1)); if (e.key === "-") setZoom((v) => Math.max(0, v - 1)); };
    window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k);
  }, []);
  useEffect(() => {
    let raf = 0, slow = 0; const c = ref.current!;
    const draw = () => {
      raf = requestAnimationFrame(draw);
      const q = devicePixelRatio || 1, W = Math.round(c.clientWidth * q), H = Math.round(c.clientHeight * q); if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
      const g = c.getContext("2d")!, now = performance.now(), px = Math.max(2, Math.round(3 * q)), half = Math.round(H / 2), strip = Math.round(17 * q), room = half - strip - 4 * q, mid = Math.round(W * .4), font = (s: number, w = 650) => `${w} ${s * q}px "Atkinson Hyperlegible Next Variable", sans-serif`;
      g.fillStyle = INK; g.fillRect(0, 0, W, H);
      const at = runs.current.map((r) => r.at + (r.on ? ((now - r.ms) / 1000) * r.speed : 0));
      flags.current = [];
      runs.current.forEach((r, k) => {
        const up = k === 0, t = at[k], pps = (ZOOM[z.current] * q) / r.speed, X = (s: number) => mid + (s - t) * pps, d = r.d, from = t - mid / pps, to = t + (W - mid) / pps, tint = TINT[k];
        const box = (x: number, w: number, y: number, h: number) => g.fillRect(Math.round(x), Math.round(up ? half - y - h : half + y), Math.max(1, Math.round(w)), Math.round(h)); // y counts away from the seam
        if (!d) { g.fillStyle = "#2c2035"; for (let x = 0; x < W; x += px * 3) box(x, px, q, px); if (r.deck?.loaded) { g.font = font(14, 500); g.fillStyle = "#c9b8c4"; g.textBaseline = "middle"; g.fillText(r.miss ? "rekordbox has not analysed this song yet, so there is no waveform." : "Reading the waveform.", mid + 16 * q, up ? half * .5 : H - half * .5); } return; }
        // bars, as quiet panels, so that four beats read as one block
        const b0 = Math.max(0, seek(d.ones, from * 1000) - 1);
        for (let i = b0; i < d.ones.length && d.ones[i] < to * 1000; i++) { const a = X(d.ones[i] / 1000), b = i + 1 < d.ones.length ? X(d.ones[i + 1] / 1000) : a + pps * 2; if (i % 2 === 0) { g.fillStyle = "#1c1324"; box(a, b - a, 0, half - strip); } }
        // three solid shapes, one in front of the other. Columns sit on a fixed grid that slides as a whole, so nothing flickers
        const per = pps / d.rate, group = Math.max(1, Math.ceil(1.9 / per)), wide = per * group, slide = Math.round(t * pps), i0 = Math.max(0, Math.floor((from * d.rate) / group)), i1 = Math.min(Math.floor(d.low.length / group), Math.ceil((to * d.rate) / group)), eq = r.deck?.eq;
        d.bands!.forEach((v, band) => {
          const k2 = Math.min(1.12, eq ? [eq.low, eq.mid, eq.high][band] : 1); if (k2 < .03) return; g.fillStyle = BAND[band]; g.beginPath(); // a knob turned down takes its colour with it
          let x0 = mid + Math.round(i0 * wide) - slide;
          for (let i = i0; i < i1; i++) { const x1 = mid + Math.round((i + 1) * wide) - slide; let m = 0; for (let j = i * group; j < (i + 1) * group; j++) if (v[j] > m) m = v[j]; const hh = Math.round(m * k2 * room); if (hh > 0) g.rect(x0, up ? half - q - hh : half + q, x1 - x0, hh); x0 = x1; }
          g.fill();
        });
        // a line for every beat, a stronger one for every bar, and ticks where the two songs meet
        if (z.current > 0) { g.fillStyle = CREAM; for (let i = seek(d.beats, from * 1000); i < d.beats.length && d.beats[i] < to * 1000; i++) { const x = X(d.beats[i] / 1000); g.globalAlpha = .13; box(x - q / 2, q, 0, half - strip); g.globalAlpha = .95; box(x - q / 2, q, 0, 9 * q); } }
        for (let i = b0; i < d.ones.length && d.ones[i] < to * 1000; i++) { const x = X(d.ones[i] / 1000); g.globalAlpha = .42; g.fillStyle = CREAM; box(x - q / 2, q, 0, half - strip); g.globalAlpha = 1; g.fillStyle = tint; box(x - 1.5 * q, 3 * q, 0, 15 * q); box(x - 1.5 * q, 3 * q, half - strip - 7 * q, 7 * q); }
        g.globalAlpha = 1;
        // parts of the song along the outside
        d.parts.forEach(([s, name], i) => {
          const e = d.parts[i + 1]?.[0] ?? d.low.length / d.rate; if (e < from || s > to) return; const a = Math.max(0, X(s)), b = Math.min(W, X(e));
          g.fillStyle = PART[name] ?? "#9a88c0"; box(a, b - a - 2 * q, half - strip + 2 * q, strip - 2 * q); if (s > t) { box(X(s) - q, 2 * q, 0, half); }
          g.save(); g.beginPath(); g.rect(a, 0, b - a - 6 * q, H); g.clip(); g.fillStyle = INK; g.font = font(12.5, 700); g.textBaseline = "middle"; g.fillText(name, a + 7 * q, up ? strip / 2 : H - strip / 2 + q); g.restore();
        });
        for (const [n, [s]] of (d.drops ?? []).entries()) { if (s < from - 2 || s > to) continue; flags.current.push([X(s) / q - 4, X(s) / q + 50, k, r.id, n]); const x = X(s), tw = 44 * q; g.fillStyle = "#fff7d6"; box(x - q, 3 * q, 0, half - strip); box(x + 2 * q, tw, half - strip - 19 * q, 17 * q); g.fillStyle = INK; g.font = font(13, 800); g.textBaseline = "middle"; g.fillText("Drop", x + 8 * q, up ? strip + 10.5 * q : H - strip - 9.5 * q); }
        for (const [s, letter] of r.deck?.cues ?? []) { if (s < from || s > to) continue; const x = X(s), c2 = letter ? "#7dff9b" : "#ff6b6b"; g.fillStyle = c2; box(x - q, 2 * q, 0, half - strip); if (letter) { box(x, 15 * q, half - strip - 16 * q, 15 * q); g.fillStyle = INK; g.font = font(12, 800); g.textBaseline = "middle"; g.fillText(letter, x + 3.6 * q, up ? strip + 9 * q : H - strip - 8 * q); } else box(x - 3 * q, 7 * q, half - strip - 6 * q, 6 * q); }
      });
      const meet = drops(runs.current, at); // when to press play so that both drops land together
      if (meet && meet.wait > 0) { const k = meet.on, up = k === 0, x = Math.round(mid + meet.wait * ZOOM[z.current] * q); if (x < W + 4) { g.fillStyle = TINT[1 - k]; g.fillRect(x - q, up ? strip : half, 3 * q, half - strip); const s = `Play ${2 - k}`; g.font = font(13, 800); const tw = g.measureText(s).width + 14 * q; g.fillRect(x, up ? half - 34 * q : half + 16 * q, tw, 18 * q); g.fillStyle = INK; g.textBaseline = "middle"; g.fillText(s, x + 8 * q, up ? half - 24.5 * q : half + 25.5 * q); } }
      g.fillStyle = "rgba(18,12,23,.42)"; g.fillRect(0, strip, mid, H - strip * 2); // what has been played already steps back
      TINT.forEach((c, k) => { const y = k ? half + Math.round(q) : strip, hh = half - strip - Math.round(q); g.fillStyle = c; g.globalAlpha = .9; g.fillRect(0, y, 4 * q, hh); g.fillRect(0, y + hh / 2 - 12 * q, 20 * q, 24 * q); g.globalAlpha = 1; g.fillStyle = INK; g.font = font(16, 800); g.textBaseline = "middle"; g.fillText(String(k + 1), 6.5 * q, y + hh / 2 + q); });
      g.fillStyle = INK; g.fillRect(0, half - Math.round(q), W, Math.round(2 * q));
      g.fillStyle = "#ffffff"; g.fillRect(mid - Math.round(1.5 * q), 0, Math.round(3 * q), H); g.fillRect(mid - 6 * q, 0, 12 * q, 4 * q); g.fillRect(mid - 6 * q, H - 4 * q, 12 * q, 4 * q);

      // the match panel, quietly, without going through React
      const beat = runs.current.map((r, k) => (r.d ? beatAt(r.d, at[k]) : null));
      beat.forEach((b, k) => { const el = beatsRef[k].current; if (!el) return; const r = runs.current[k], d = r.d; let n = -1; if (b != null && d) { const i = seek(d.ones, at[k] * 1000), one = i ? beatAt(d, d.ones[i - 1] / 1000 + .001) : null; n = one != null ? Math.floor(b - one + .01) % 4 : Math.floor(b) % 4; } for (let i = 0; i < 4; i++) el.children[i].className = i === n ? "on" : ""; });
      if (now - slow > 120) {
        slow = now;
        runs.current.forEach((r, k) => { const el = nextRef[k].current; if (!el) return; const d = r.d; if (!d) { el.textContent = r.deck?.loaded ? "" : "Nothing loaded"; return; } const nz = d.parts.find(([s]) => s > at[k] + .02), nx: [number, string] | null = nz ? [nz[0], nz[1]] : null; if (!nx) { el.textContent = "Last part"; return; } const dr = d.drops?.find(([s]) => s > at[k] + .02); if (dr && dr[0] <= nx[0] + 1) { nx[0] = dr[0]; nx[1] = "Drop"; } const bars = seek(d.ones, nx[0] * 1000 + 40) - seek(d.ones, at[k] * 1000); el.innerHTML = ""; const b = document.createElement("b"); b.textContent = nx[1]; el.append(b, bars > 1 ? ` in ${bars} bars` : bars === 1 ? " next bar" : " now"); });
        if (meet && !meet.both) { const el = nextRef[1 - meet.on].current; if (el) { const beats = Math.ceil(meet.wait / meet.beat), b = document.createElement("b"); b.textContent = beats <= 0 ? "Play now" : beats > 4 ? `Play in ${Math.ceil(beats / 4)} bars` : `Play in ${beats}`; el.innerHTML = ""; el.append(b, " and the drops meet"); } }
        const [a, b] = runs.current, both = beat[0] != null && beat[1] != null && a.on && b.on, m = matchRef.current!, bpm = [a, b].map((r) => r.deck?.bpm ?? 0);
        let gap = 0, txt = "", kind = "";
        if (both) { let f = (beat[1]! % 1) - (beat[0]! % 1); f -= Math.round(f); gap = f; const beatMs = 60000 / (bpm[0] || 120), ms = Math.round(Math.abs(f) * beatMs); kind = ms <= 18 ? "good" : ms < 60 ? "near" : "off"; txt = kind === "good" ? "In time" : `Deck 2 is ${ms} ms ${f > 0 ? "ahead" : "behind"}`; }
        else txt = a.on || b.on ? "One deck playing" : "Both paused";
        m.dataset.kind = kind; word.current!.textContent = txt; needle.current!.style.left = `${50 + Math.max(-.5, Math.min(.5, gap)) * 100}%`;
        const dif = bpm[0] && bpm[1] ? bpm[1] - bpm[0] : 0; tempo.current!.textContent = !bpm[0] || !bpm[1] ? "" : Math.abs(dif) < .02 ? (meet?.both && Math.abs(meet.apart) < 17 ? (Math.abs(meet.apart) < .5 ? "Drops land together" : `Drops ${Math.max(1, Math.round(Math.abs(meet.apart)))} ${Math.round(Math.abs(meet.apart)) <= 1 ? "bar" : "bars"} apart`) : "Same tempo") : `Deck 2 is ${Math.abs(dif).toFixed(2)} BPM ${dif > 0 ? "faster" : "slower"}`;
      }
    };
    raf = requestAnimationFrame(draw); return () => cancelAnimationFrame(raf);
  }, []);
  const four = <><i /><i /><i /><i /></>;
  return (
    <div className="waves">
      <div className="match" ref={matchRef} aria-label="Beat match">
        <div className="d1"><div className="beats" ref={beatsRef[0]}>{four}</div><p ref={nextRef[0]} /></div>
        <div className="gap"><b ref={word} /><div className="scale"><span ref={needle} /></div><span ref={tempo} /></div>
        <div className="d2"><p ref={nextRef[1]} /><div className="beats" ref={beatsRef[1]}>{four}</div></div>
      </div>
      <canvas ref={ref} title="Click a drop to design its lasers" onClick={(e) => { const b = ref.current!.getBoundingClientRect(), x = e.clientX - b.left, k = e.clientY - b.top < b.height / 2 ? 0 : 1, f = flags.current.find(([a, z2, no]) => no === k && x >= a && x <= z2); if (f) onDrop?.(f[3], f[4]); }} role="img" aria-label="Both songs scrolling, Deck 1 above Deck 2" onWheel={(e) => { if (Math.abs(e.deltaY) > 24) setZoom((v) => Math.max(0, Math.min(ZOOM.length - 1, v + (e.deltaY < 0 ? 1 : -1)))); }} />
      <div className="zoom"><button aria-label={tall ? "Smaller waves" : "Bigger waves"} title="Press W" onClick={() => setTall(!tall)}>{tall ? "▾" : "▴"}</button><button aria-label="Look closer" title="Press +" disabled={zoom === ZOOM.length - 1} onClick={() => setZoom(zoom + 1)}>+</button><button aria-label="Show more time" title="Press −" disabled={zoom === 0} onClick={() => setZoom(zoom - 1)}>−</button></div>
    </div>);
}
