import type { Recap } from "./api";

const W = 1080, H = 1920, P = 6, SIDE = 72, TOP = 156, INK = "#1b1320", TEXT = "#f4e9d8", SOFT = "#c9b8c4", TEAL = "#3bc9b0", AMBER = "#ffb13b";
const PIXEL = '"Pixelify Sans Variable", monospace', BODY = '"Atkinson Hyperlegible Next Variable", system-ui, sans-serif';

/** The night as one tall picture, with room at the edges for what TikTok lays over it. */
export async function poster(r: Recap, shot?: string): Promise<HTMLCanvasElement> {
  const c = document.createElement("canvas"); c.width = W; c.height = H; const g = c.getContext("2d")!, full = W - SIDE * 2;
  await Promise.all([document.fonts.load(`500 80px ${PIXEL}`, "Aa1"), document.fonts.load(`700 40px ${BODY}`, "Aa1"), document.fonts.load(`450 30px ${BODY}`, "Aa1")]).catch(() => 0);
  const font = (w: number, size: number, f = BODY) => { g.font = `${w} ${size}px ${f}`; }, box = (col: string, x: number, y: number, w: number, h: number) => { g.fillStyle = col; g.fillRect(Math.round(x / P) * P, Math.round(y / P) * P, Math.max(P, Math.round(w / P) * P), Math.max(P, Math.round(h / P) * P)); };
  const fit = (t: string, room: number) => { if (g.measureText(t).width <= room) return t; const all = [...t]; while (all.length > 1 && g.measureText(all.join("").trimEnd() + "...").width > room) all.pop(); return all.join("").trimEnd() + "..."; };
  const write = (t: string, x: number, y: number, col: string, room = full) => { g.fillStyle = col; g.fillText(fit(t, room), x, y); };
  g.fillStyle = INK; g.fillRect(0, 0, W, H); g.textBaseline = "alphabetic";

  let size = 138; do { size -= 6; font(500, size, PIXEL); } while (size > 66 && g.measureText(r.venue).width > full);
  write(r.venue, SIDE, TOP + 96, TEXT);
  const when = r.when ? new Date(r.when) : new Date(); font(450, 36);
  write([when.toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" }), r.city].filter(Boolean).join(", "), SIDE, TOP + 156, SOFT);

  [[r.peak, "peak mood"], [r.average, "average"], [r.minutes, r.minutes === 1 ? "minute" : "minutes"]].forEach(([n, name], i) => { const x = SIDE + i * (full / 3); font(500, 108, PIXEL); write(String(n), x, TOP + 288, i ? TEXT : AMBER, full / 3 - 20); font(450, 32); write(String(name), x, TOP + 332, SOFT); });

  // how they felt, as a skyline, with the crowd standing in front of it
  let pic: HTMLImageElement | null = null; if (shot) { pic = new Image(); pic.src = shot; try { await pic.decode(); } catch { pic = null; } }
  const PH = 432, y0 = TOP + 384 + (pic ? PH + 18 : 0), tall = pic ? 150 : 420, foot = y0 + tall, pts = r.curve.length ? r.curve : [[0, 0]], t0 = pts[0][0], span = Math.max(1, pts[pts.length - 1][0] - t0), n = Math.floor(full / P / 2); let j = 0;
  for (let i = 0; i < n; i++) { const t = t0 + (i / n) * span; while (j < pts.length - 1 && pts[j + 1][0] <= t) j++; const v = Math.max(2, Math.min(100, pts[j][1])); box(v > 75 ? AMBER : TEAL, SIDE + i * P * 2, foot - (v / 100) * tall, P * 2, (v / 100) * tall); }
  for (let x = SIDE + 6, i = 0; x < W - SIDE; x += 48, i++) { const up = (i * 7) % 5, h = 54 + ((i * 11) % 4) * 6; if (x < SIDE || x + 42 > W - SIDE) continue; const q = i % 2 ? "#4b3757" : "#5d4569"; box(q, x, foot - h + 24, 36, h - 24); box(q, x + 6, foot - h - 6, 24, 24); if (up < 3) box(q, x - 6, foot - h - 24, 12, 54); if (up !== 1) box(q, x + 30, foot - h - 24, 12, 54); }

  if (pic) { const s = Math.min(pic.width, pic.height * full / PH), sh = s * PH / full; g.imageSmoothingEnabled = false; g.drawImage(pic, (pic.width - s) / 2, pic.height - sh, s, sh, SIDE, TOP + 384, full, PH); }

  const first = r.songs[0]?.at ?? 0, most = pic ? 7 : 9, keep = r.songs.length > most ? new Set([...r.songs].sort((a, b) => (b.avg ?? 0) - (a.avg ?? 0)).slice(0, most)) : null, songs = keep ? r.songs.filter((s) => keep.has(s)) : r.songs; let y = foot + 66;
  for (const s of songs) {
    const at = Math.max(0, Math.round(s.at - first)), mark = at >= 3600 ? `${Math.floor(at / 3600)}:${String(Math.floor(at / 60) % 60).padStart(2, "0")}:${String(at % 60).padStart(2, "0")}` : `${Math.floor(at / 60)}:${String(at % 60).padStart(2, "0")}`;
    font(450, 28); write(mark, SIDE, y, SOFT, 110); font(700, 34); write(s.title, SIDE + 126, y, s === r.best || (r.best && s.title === r.best.title) ? AMBER : TEXT, full - 126); if (s.artist) { font(450, 26); write(s.artist, SIDE + 126, y + 31, SOFT, full - 126); } y += 72;
  }
  if (keep) { font(450, 30); write(`and ${r.songs.length - most} more`, SIDE + 126, y, SOFT); }
  font(500, 30, PIXEL); write("Pixel Crowd", SIDE, H - 156, TEAL);
  return c;
}
