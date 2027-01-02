/** What people wear where. Everyone keeps their own face; the place decides the rest. */
import { blend, dice } from "./px";
import type { Glow, Look, Pose } from "./person";

export type Extra = { hat?: string; eye?: string; body?: string; leg?: string; accent?: string; carry?: string };
type Bag = { tops: string[]; legs: string[]; hats: [string, number][]; eyes?: [string, number][]; bodies?: [string, number][]; leg?: [string, number][]; carry?: [string, number][]; accents?: string[]; skin?: [string, number][] };

const BRIGHT = ["#ff5d5d", "#ffb13b", "#ffe14f", "#3bc9b0", "#4fa8ff", "#b06aff", "#ff7ac0"], NEON = ["#ff4fa3", "#4fffd2", "#e6ff4f", "#ff8a3a", "#9d6bff", "#4fd8ff"], BLACK = ["#1a1820", "#23212e", "#2b2a36", "#15131c"];
export const TOTEMS = ["smile", "duck", "alien", "pizza", "jelly", "cloud", "disco", "sign"];

export const WARDROBE: Record<string, Bag> = {
  basement: { tops: ["#3b3a4a", "#5b4a6e", "#7a3b46", "#3d5a50", "#8a5a3a", "#4a5568", "#a8a29a"], legs: ["#2b3352", "#23212e", "#4b4038"], hats: [["beanie", .24], ["capback", .14], ["", .62]], bodies: [["hoodie", .55], ["", .45]] },
  warehouse: { tops: BLACK, legs: BLACK, hats: [["beanie", .1], ["cap", .08], ["", .82]], eyes: [["slim", .34], ["", .66]], bodies: [["harness", .3], ["tank", .3], ["hoodie", .12], ["", .28]], leg: [["boots", .4], ["", .6]], accents: ["#8d9196", "#ff4d6a", "#e8f0ff"] },
  beach: { tops: ["#f4e9d8", ...BRIGHT], legs: ["#ff7a5a", "#3bc9b0", "#4fa8ff", "#ffe14f", "#f4e9d8"], hats: [["straw", .2], ["cap", .1], ["flowers", .1], ["", .6]], eyes: [["shades", .3], ["", .7]], bodies: [["hawaii", .3], ["tank", .4], ["lei", .16], ["", .14]], leg: [["shorts", .85], ["dress", .15]], carry: [["", 1]], accents: BRIGHT },
  rooftop: { tops: ["#e9e2d0", "#8fb7d9", "#24344f", "#c9a07a", "#7a3b46", "#3d5a50", "#1f2333"], legs: ["#2b3352", "#c9b998", "#23212e"], hats: [["", .9], ["fedora", .1]], eyes: [["shades", .2], ["", .8]], bodies: [["shirt", .45], ["blazer", .25], ["", .3]], leg: [["dress", .24], ["", .76]], accents: ["#ffd36b", "#c8433f", "#6fd3ff"] },
  festival: { tops: [...BRIGHT, "#f4e9d8"], legs: ["#3d4668", "#6b6356", "#7fa8c9"], hats: [["bucket", .26], ["flowers", .2], ["cap", .1], ["", .44]], eyes: [["shades", .22], ["hearts", .1], ["", .68]], bodies: [["tank", .42], ["fanny", .2], ["tiedye", .2], ["", .18]], leg: [["shorts", .6], ["boots", .15], ["", .25]], carry: [["totem", .055], ["flag", .035], ["", .91]], accents: BRIGHT },
  "house-party": { tops: ["#c8433f", "#3c6fb0", "#e8b93f", "#5f9e52", "#e9e2d0", "#b34f8c", "#3b3a4a"], legs: ["#2b3352", "#3d4668", "#6b6356"], hats: [["capback", .2], ["party", .08], ["", .72]], bodies: [["varsity", .26], ["hoodie", .2], ["", .54]], leg: [["dress", .12], ["shorts", .15], ["", .73]], carry: [["cup", .16], ["", .84]], accents: ["#e9e2d0", "#ffd84a"] },
  "ski-lodge": { tops: ["#e05d6a", "#3bc9b0", "#ffb13b", "#4fa8ff", "#8f7dff", "#f4e9d8"], legs: ["#23212e", "#2b3352", "#5b4a6e"], hats: [["beanie", .5], ["earmuffs", .14], ["furhat", .1], ["", .26]], eyes: [["goggles", .26], ["", .74]], bodies: [["puffy", .5], ["knit", .3], ["scarf", .2]], leg: [["boots", .7], ["", .3]], accents: BRIGHT },
  pool: { tops: ["#f4e9d8", ...BRIGHT], legs: ["#ff7ac0", "#3be0d0", "#ffe14f", "#4fa8ff"], hats: [["straw", .1], ["cap", .12], ["swimcap", .1], ["", .68]], eyes: [["shades", .34], ["hearts", .08], ["", .58]], bodies: [["tank", .4], ["ring", .16], ["hawaii", .22], ["towel", .12], ["", .1]], leg: [["shorts", 1]], accents: ["#ff9fc4", "#ffe14f", "#3be0d0"] },
  rave: { tops: NEON, legs: ["#23212e", "#5b2a6e", "#1f4a4a", "#e9e2d0"], hats: [["bucket", .2], ["bunny", .12], ["cat", .1], ["flowers", .1], ["horns", .08], ["", .4]], eyes: [["led", .16], ["hearts", .1], ["round", .12], ["", .62]], bodies: [["kandi", .3], ["harness", .16], ["furvest", .16], ["tank", .2], ["pashmina", .18]], leg: [["furboots", .42], ["shorts", .28], ["", .3]], carry: [["totem", .085], ["glow", .2], ["", .715]], accents: NEON },
  club: { tops: ["#15131c", "#f4e9d8", "#7a1f3a", "#2a2f6b", "#c9a84a", "#c9c5d6", "#e86aa6"], legs: ["#15131c", "#23212e"], hats: [["", .95], ["fedora", .05]], eyes: [["shades", .14], ["", .86]], bodies: [["blazer", .26], ["shirt", .3], ["sequin", .28], ["", .16]], leg: [["dress", .36], ["", .64]], accents: ["#ffd36b", "#e8f0ff", "#ff4fa3"] },
  desert: { tops: ["#c9b08a", "#8a5a3a", "#e9dcc0", "#b0543a", "#5b4a3a", "#3f8f8a", "#d98a3a"], legs: ["#4b4038", "#6b5a45", "#23212e"], hats: [["cowboy", .16], ["top", .07], ["turban", .16], ["feathers", .08], ["", .53]], eyes: [["goggles", .42], ["", .58]], bodies: [["scarf", .34], ["harness", .16], ["furvest", .2], ["cape", .14], ["", .16]], leg: [["boots", .6], ["", .4]], carry: [["totem", .05], ["flag", .04], ["parasol", .05], ["", .86]], accents: ["#ff7a4a", "#3bc9b0", "#ffd36b"] },
  arcade: { tops: ["#5a3fd0", "#e0405a", "#2f8f6a", "#23212e", "#e8b93f", "#3c6fb0", "#ff7ac0"], legs: ["#2b3352", "#23212e", "#3d4668"], hats: [["cap", .2], ["capback", .14], ["phones", .16], ["", .5]], eyes: [["vr", .08], ["round", .14], ["", .78]], bodies: [["hoodie", .34], ["pixel", .32], ["varsity", .14], ["", .2]], accents: ["#4fffd2", "#ffe14f", "#ff4fa3"] },
  space: { tops: ["#e8ecf4", "#d9dde8", "#f4a43a", "#c9d4e8"], legs: ["#d9dde8", "#b8c0d0"], hats: [["dome", .56], ["antenna", .2], ["phones", .06], ["", .18]], eyes: [["", .9], ["led", .1]], bodies: [["suit", .8], ["", .2]], leg: [["moon", .8], ["", .2]], carry: [["glow", .1], ["", .9]], accents: ["#4fd8ff", "#ff5d5d", "#7dff9b"], skin: [["#7fd06a", .12], ["#8fa8ff", .08], ["#d08fe0", .06], ["", .74]] },
  boat: { tops: ["#f4e9d8", "#24344f", "#c8433f", "#8fb7d9", "#ffffff"], legs: ["#f4e9d8", "#24344f", "#c9b998"], hats: [["captain", .18], ["straw", .14], ["", .68]], eyes: [["shades", .42], ["", .58]], bodies: [["sailor", .4], ["shirt", .24], ["lifevest", .1], ["", .26]], leg: [["shorts", .5], ["dress", .16], ["", .34]], accents: ["#c8433f", "#ffd36b"] },
  villa: { tops: ["#f7f1e6", "#e8dcc4", "#c9d8d3", "#e9b8a0", "#8fa88c", "#ffffff", "#d9a066"], legs: ["#e8dcc4", "#c9b998", "#f4e9d8", "#5b6a72"], hats: [["straw", .2], ["flowers", .1], ["", .7]], eyes: [["shades", .34], ["round", .08], ["", .58]], bodies: [["shirt", .5], ["scarf", .12], ["hawaii", .08], ["", .3]], leg: [["dress", .34], ["shorts", .2], ["", .46]], carry: [["glass", .24], ["", .76]], accents: ["#e07a5f", "#d8b04a", "#7fa98f"] },
  haunted: { tops: ["#4a2a5a", "#23212e", "#7a1f2a", "#2f4a3a", "#e9e2d0", "#c9632a"], legs: BLACK, hats: [["witch", .2], ["top", .1], ["horns", .1], ["bolt", .06], ["pumpkin", .09], ["", .45]], eyes: [["mask", .16], ["", .84]], bodies: [["ghost", .12], ["skeleton", .2], ["cape", .28], ["mummy", .09], ["", .31]], accents: ["#ff8a3a", "#9d6bff", "#7dff9b"], skin: [["#a8c98a", .1], ["#c9c5d6", .12], ["", .78]] },
  nye: { tops: ["#15131c", "#c9a84a", "#e9e2d0", "#7a1f3a", "#1f2a5a", "#c9c5d6"], legs: ["#15131c", "#1f1d26"], hats: [["party", .34], ["top", .12], ["tiara", .12], ["", .42]], eyes: [["year", .14], ["", .86]], bodies: [["tux", .4], ["sequin", .36], ["", .24]], leg: [["dress", .4], ["", .6]], carry: [["sparkler", .13], ["glass", .16], ["balloon", .06], ["", .65]], accents: ["#ffd84a", "#f4e9d8", "#ff7ac0"] },
};
const own = new Set(["rail", "birthday", "bedroom", "raver", "shuffler"]), OWN_EYES = new Set(["raver", "critic", "dad"]), OWN_BODY = new Set(["birthday", "surfer", "crew", "shuffler"]);

export function dress(k: Look, venue: string, seed: number): Look & Extra {
  const b = WARDROBE[venue]; if (!b) return k;
  const r = dice(seed * 131 + venue.length * 977 + venue.charCodeAt(1)), one = <T,>(a: T[]) => a[Math.floor(r() * a.length) % a.length], pick = (a?: [string, number][]) => { if (!a) return ""; let v = r(); for (const [n, p] of a) if ((v -= p) <= 0) return n; return ""; };
  const known = !!k.id, id = k.id ?? "", top = one(b.tops), legs = one(b.legs), hat = pick(b.hats), eye = pick(b.eyes), body = pick(b.bodies), leg = pick(b.leg), carry = pick(b.carry), accent = one(b.accents ?? BRIGHT), skin = pick(b.skin);
  return { ...k, top: known ? k.top : top, legs: known && !leg ? k.legs : legs, shoes: leg === "shorts" && (venue === "beach" || venue === "pool") ? k.skin : k.shoes, skin: known || !skin ? k.skin : skin, kind: body && !known ? 0 : k.kind,
    hat: own.has(id) ? "" : hat, eye: OWN_EYES.has(id) ? "" : eye, body: OWN_BODY.has(id) || (known && body === "ghost") ? "" : body, leg, accent, carry: known ? "" : carry === "totem" ? "totem:" + TOTEMS[seed % TOTEMS.length] : carry };
}

type D = (c: string, x: number, y: number, w: number, h: number) => void;
type S = (x: number, y: number, w: number, h: number, c: string) => void;
const dk = (c: string, t = .3) => blend(c, "#120c1e", t), lt = (c: string, t = .3) => blend(c, "#ffffff", t);

/** Things behind the body: capes and wings of cloth. */
export function behind(k: Look & Extra, F: D) { if (k.body === "cape") { F(dk(k.accent!, .35), -7, -21.5, 14, 17); F(dk(k.accent!, .55), -7, -6, 14, 2); } }

export function legsOf(k: Look & Extra, F: D) {
  if (k.leg === "dress") { F(k.top, -5, -13, 10, 3); F(k.top, -5.8, -10.4, 11.6, 3.6); F(dk(k.top), 2.4, -13, 3, 6); }
}
export function bodyOf(k: Look & Extra, F: D, shine: S, t: number, seed: number) {
  const a = k.accent!, c = k.top;
  switch (k.body) {
    case "hoodie": F(dk(c, .2), -5, -22.6, 10, 2.4); F(dk(c, .24), -3, -14.6, 6, 3); F("#e9e2d0", -1.4, -20.4, .7, 3); F("#e9e2d0", .8, -20.4, .7, 3); break;
    case "harness": F(a, -3.4, -21, 1.3, 7); F(a, 2.1, -21, 1.3, 7); F(a, -4.4, -15.2, 8.8, 1.3); F(lt(a, .5), -.7, -15.6, 1.6, 2); break;
    case "tank": F(k.skin, -4.6, -21, 1.8, 3.4); F(k.skin, 2.8, -21, 1.8, 3.4); F(k.skin, -1.6, -21, 3.2, 1.8); break;
    case "hawaii": for (const [x, y] of [[-3.8, -19.6], [-.8, -17.4], [2.4, -19], [-3.2, -14.2], [1.6, -13.6]]) { F(a, x, y, 1.7, 1.7); F("#ffffff", x + .5, y + .5, .7, .7); } F(k.skin, -1, -21, 2, 2.6); break;
    case "lei": F("#ff7ac0", -4, -21.6, 1.8, 2.4); F("#ffe14f", -2.8, -19.8, 1.8, 1.8); F("#ff7ac0", -1, -18.8, 1.9, 1.8); F("#ffe14f", .9, -19.8, 1.8, 1.8); F("#ff7ac0", 2.3, -21.6, 1.8, 2.4); break;
    case "shirt": F(lt(c, .4), -1.8, -21.4, 3.6, 1.8); F(dk(c, .3), -.4, -19.6, .8, 8.6); for (const y of [-18, -15.4, -12.8]) F(lt(c, .6), -.3, y, .7, .7); break;
    case "blazer": F("#f4e9d8", -1.7, -21, 3.4, 6); F(dk(c, .35), -2.6, -21, 1.2, 7); F(dk(c, .35), 1.4, -21, 1.2, 7); F(a, 2.8, -18.6, 1.2, 1.2); break;
    case "tux": F("#ffffff", -1.8, -21, 3.6, 7.6); F("#15131c", -2.7, -21, 1.3, 8); F("#15131c", 1.5, -21, 1.3, 8); F(a, -1.7, -21.2, 3.4, 1.5); break;
    case "sequin": for (let i = 0; i < 9; i++) { const on = Math.sin(t * 5 + i * 2.3 + seed) > .2; F(on ? lt(a, .5) : dk(c, .1), -4 + (i % 3) * 3 + (i / 3 | 0) % 2, -20 + (i / 3 | 0) * 3, 1.3, 1.3); } break;
    case "fanny": F(a, -4.8, -13.4, 9.6, 1.1); F(lt(a, .15), -2.2, -14, 4.6, 2.8); break;
    case "tiedye": F("#ff7ac0", -4.6, -21, 9.2, 10.2); F("#ffe14f", -3.2, -19.6, 6.4, 7.4); F("#3bc9b0", -1.9, -18.2, 3.8, 4.6); F("#8f7dff", -.8, -17, 1.6, 2.2); break;
    case "varsity": F(a, -4.6, -21, 1.2, 10.2); F(a, 3.4, -21, 1.2, 10.2); F(a, -3, -18.4, 2.2, 2.6); F(lt(c, .2), -4.6, -12, 9.2, 1); break;
    case "puffy": F(lt(c, .06), -5.4, -21, 10.8, 10.6); for (const y of [-18.6, -15.8, -13]) F(dk(c, .25), -5.4, y, 10.8, .8); F(dk(c, .4), -.4, -21, .8, 10.4); break;
    case "knit": for (let i = 0; i < 5; i++) F(i % 2 ? a : "#f4e9d8", -4.2 + i * 1.8, -17.6 + (i % 2), 1.2, 1.4); F(lt(c, .3), -4.6, -14.6, 9.2, .9); break;
    case "scarf": F(a, -4.2, -22.8, 8.4, 2.6); F(dk(a, .2), 1.4, -20.4, 2.4, 6.6); F(lt(a, .3), 1.4, -15, 2.4, 1.1); break;
    case "ring": F(a, -7.6, -13.6, 15.2, 4); for (let i = 0; i < 5; i++) F("#ffffff", -7.2 + i * 3.2, -13.6, 1.4, 4); break;
    case "towel": F("#ffffff", -5.4, -22, 3, 9); F("#ffffff", 2.4, -22, 3, 9); F(a, -5.4, -15.4, 3, 1); F(a, 2.4, -15.4, 3, 1); break;
    case "kandi": for (let i = 0; i < 6; i++) F(["#ff4fa3", "#ffe14f", "#4fffd2", "#9d6bff"][i % 4], -3 + i, -20.8 + (i < 3 ? i : 5 - i) * .7, 1, 1); F("#ff4fa3", -7, -12.4, 2.4, .9); F("#4fffd2", -7, -11.3, 2.4, .9); F("#ffe14f", 4.7, -12.4, 2.4, .9); break;
    case "furvest": F(dk(a, .1), -5.6, -21.4, 3.6, 11); F(dk(a, .1), 2, -21.4, 3.6, 11); for (let i = 0; i < 4; i++) { F(lt(a, .3), -5.9, -20.6 + i * 2.6, 1.2, 1.2); F(lt(a, .3), 4.8, -19.4 + i * 2.6, 1.2, 1.2); } break;
    case "pashmina": F(a, -5.2, -22.6, 10.4, 3.4); F(dk(a, .2), -5.2, -19.4, 3.4, 8.6); F(lt(a, .3), -4.4, -21.6, 1, 1); F(lt(a, .3), -1.4, -21, 1, 1); F(lt(a, .3), 1.8, -21.6, 1, 1); break;
    case "pixel": F(a, -2.6, -19, 1.7, 1.7); F(a, .9, -19, 1.7, 1.7); F(a, -2.6, -15.6, 5.2, 1.4); F(a, -3.6, -16.8, 1.2, 1.4); F(a, 2.4, -16.8, 1.2, 1.4); break;
    case "suit": F("#eef2fa", -5, -21.6, 10, 11.4); F("#b8c0d0", 2.6, -21.6, 2.4, 11.4); F("#3a4058", -2.8, -18.6, 5.6, 4); F(a, -2.2, -18, 1.4, 1.2); shine(.2, -18, 1.2, 1.2, Math.sin(t * 4 + seed) > 0 ? "#7dff9b" : "#ff5d5d"); F(a, -5, -12.2, 10, 1.1); break;
    case "sailor": for (const y of [-18.4, -16, -13.6]) F("#24344f", -4.6, y, 9.2, 1); F("#24344f", -3, -21.4, 6, 2.2); F("#c8433f", -.8, -19.4, 1.8, 2); break;
    case "lifevest": F("#ff7a2a", -5.2, -21, 3.8, 9); F("#ff7a2a", 1.4, -21, 3.8, 9); F("#ffe9a8", -5.2, -16.4, 3.8, 1); F("#ffe9a8", 1.4, -16.4, 3.8, 1); break;
    case "skeleton": F("#15131c", -4.6, -21, 9.2, 10.4); F("#f4f0e4", -.5, -20.6, 1, 9.4); for (const y of [-19.4, -17.2, -15]) { F("#f4f0e4", -3.4, y, 2.6, .9); F("#f4f0e4", .8, y, 2.6, .9); } F("#f4f0e4", -2.6, -12.4, 5.2, 1.3); break;
    case "mummy": for (let i = 0; i < 6; i++) F(i % 2 ? "#e9e2d0" : "#cfc5ae", -4.8, -21 + i * 1.75, 9.6, 1.8); break;
    case "cape": F(k.accent!, -5.4, -22.4, 10.8, 1.9); F("#ffd84a", -.8, -22, 1.6, 1.4); break;
  }
}
/** A bed sheet with two holes. It hides everything. */
export function sheet(H: D) { H("#f1ecf7", -5, -32, 10, 27); H("#f1ecf7", -6, -24, 12, 18); H("#cfc6de", 3, -30, 3, 24); for (const x of [-6, -2, 2]) H("#f1ecf7", x, -6, 2.4, 3); H("#1a1018", -2.8, -27.4, 1.9, 2.8); H("#1a1018", .9, -27.4, 1.9, 2.8); H("#1a1018", -.8, -23, 1.6, 1.8); }

/** Glasses and masks. */
function eyesOf(k: Look & Extra, H: D, S: (x: number, y: number, w: number, h: number, c: string) => void, t: number, seed: number) {
  const a = k.accent!;
  switch (k.eye) {
    case "shades": H("#15131c", -4, -28, 8, 1); H("#15131c", -3.4, -28, 2.9, 2.5); H("#15131c", .5, -28, 2.9, 2.5); H("#5b6a8a", -2.9, -27.6, .8, .7); break;
    case "slim": H("#15131c", -3.6, -27.6, 7.2, 1.4); break;
    case "round": H(a, -3.4, -28, 2.8, 2.8); H(a, .6, -28, 2.8, 2.8); H("#2a2036", -2.8, -27.4, 1.6, 1.6); H("#2a2036", 1.2, -27.4, 1.6, 1.6); break;
    case "hearts": for (const x of [-3.5, .5]) { H("#ff4f7a", x, -28.2, 1.3, 1.6); H("#ff4f7a", x + 1.7, -28.2, 1.3, 1.6); H("#ff4f7a", x, -27.4, 3, 1.2); H("#ff4f7a", x + .8, -26.4, 1.4, .9); } break;
    case "goggles": H("#23212e", -4.4, -29, 8.8, 1); H(a, -3.8, -28.6, 7.6, 3); H(lt(a, .5), -3, -28.1, 2.6, 1); break;
    case "vr": H("#23212e", -4.2, -29, 8.4, 4.4); S(-3, -27.6, 6, 1, "#4fffd2"); break;
    case "led": H("#15131c", -3.8, -28.2, 7.6, 2.6); S(-3.2, -27.6, 6.4, 1.2, ["#ff4fa3", "#4fffd2", "#e6ff4f"][Math.floor(t * 2 + seed) % 3]); break;
    case "mask": H(a, -4, -28.6, 8, 3); H("#15131c", -2.5, -27.6, 1.5, 1.3); H("#15131c", 1, -27.6, 1.5, 1.3); H(a, -5, -30, 1.4, 1.8); H(a, 3.6, -30, 1.4, 1.8); break;
    case "year": H("#ffd84a", -4.2, -28.6, 3.6, 3.2); H("#ffd84a", .6, -28.6, 3.6, 3.2); H("#1a1018", -3.2, -27.8, 1.6, 1.6); H("#1a1018", 1.6, -27.8, 1.6, 1.6); break;
  }
}
export function headOf(k: Look & Extra, H: D, shine: S, hx: number, hy: number, t: number, seed: number, E: D | null = H) {
  const a = k.accent!, S = (x: number, y: number, w: number, h: number, c: string) => shine(x + hx, y + hy, w, h, c);
  if (E) eyesOf(k, E, S, t, seed);
  switch (k.hat) {
    case "beanie": H(a, -4.4, -33, 8.8, 3.6); H(dk(a, .2), -4.6, -30.4, 9.2, 1.7); H(lt(a, .4), -1.1, -34.4, 2.2, 1.7); break;
    case "cap": H(a, -4.4, -33, 8.8, 3.2); H(dk(a, .3), -5, -30.2, 7, 1.2); break;
    case "capback": H(a, -4.4, -33, 8.8, 3.6); H(dk(a, .3), -1.4, -30.8, 2.8, 1.1); break;
    case "bucket": H(a, -4, -33.4, 8, 3.4); H(dk(a, .16), -5.6, -30.4, 11.2, 1.8); H(lt(a, .5), -2.4, -32.4, 1.2, 1.2); H(lt(a, .5), 1.2, -32, 1.2, 1.2); break;
    case "straw": H("#e8cf86", -3.6, -33.6, 7.2, 3.4); H("#c8433f", -3.6, -31.2, 7.2, 1); H("#d9b96a", -6.6, -30.4, 13.2, 1.3); break;
    case "fedora": H(dk(a, .5), -3.6, -33.4, 7.2, 3); H(a, -3.6, -31, 7.2, .8); H(dk(a, .6), -5.8, -30.3, 11.6, 1.2); break;
    case "cowboy": H("#8a5a3a", -3.2, -34.2, 2.6, 4); H("#8a5a3a", .6, -34.2, 2.6, 4); H("#8a5a3a", -3.2, -33, 6.4, 3); H("#6b432b", -7, -31, 14, 1.4); H("#6b432b", -7.4, -32, 1.6, 1.4); H("#6b432b", 5.8, -32, 1.6, 1.4); break;
    case "turban": H(a, -4.6, -33.6, 9.2, 4.6); H(dk(a, .2), -4.6, -32, 6, 1); H(dk(a, .2), -1.6, -30.4, 6.2, 1); H(a, -5.4, -27, 1.6, 6); break;
    case "feathers": for (let i = 0; i < 5; i++) H(i % 2 ? a : lt(a, .4), -4.6 + i * 2, -36 - (2 - Math.abs(i - 2)) * 1.4, 1.4, 6); H("#8a5a3a", -4.4, -30.8, 8.8, 1.3); break;
    case "flowers": for (let i = 0; i < 5; i++) { const c = ["#ff7ac0", "#ffe14f", "#ffffff", "#ff8a5a", "#b06aff"][(i + seed) % 5]; H(c, -4.8 + i * 1.95, -32.4, 1.9, 1.9); } break;
    case "earmuffs": H(a, -4, -33, 8, 1); H(a, -5.6, -28.6, 2, 3.4); H(a, 3.6, -28.6, 2, 3.4); break;
    case "furhat": H("#7a5a45", -5, -33.6, 10, 4); H("#8f6c54", -5.4, -31.4, 10.8, 1.8); H("#7a5a45", -5.6, -30, 1.8, 5); H("#7a5a45", 3.8, -30, 1.8, 5); break;
    case "swimcap": H(a, -4.3, -32, 8.6, 3.6); H(lt(a, .4), -4.3, -29.2, 8.6, .8); break;
    case "bunny": H("#ffffff", -3.4, -38, 2, 6.6); H("#ff9fc4", -2.8, -37, .9, 4.8); H("#ffffff", 1.4, -38, 2, 6.6); H("#ff9fc4", 2, -37, .9, 4.8); break;
    case "cat": H(a, -4.4, -34, 2.2, 2.8); H(a, 2.2, -34, 2.2, 2.8); H(a, -4, -32.2, 8, .8); break;
    case "horns": H("#c8433f", -4, -34.4, 1.6, 3.2); H("#c8433f", 2.4, -34.4, 1.6, 3.2); S(-4, -35, 1.2, 1, "#ff5d5d"); S(2.8, -35, 1.2, 1, "#ff5d5d"); break;
    case "phones": H("#15131c", -4.2, -33.2, 8.4, 1.3); H("#15131c", -5.4, -29, 1.8, 4); H("#15131c", 3.6, -29, 1.8, 4); S(-5.2, -27.6, .8, 1.3, a); S(4.4, -27.6, .8, 1.3, a); break;
    case "dome": H("#dfe8f7", -5.6, -21.8, 11.2, 1.5); H("#dfe8f7", -5.8, -32, 1, 10); H("#b8c0d0", 4.8, -32, 1, 10); H("#dfe8f7", -4.6, -33.4, 9.2, 1); H("#ffffff", -3.6, -31.4, 1.2, 3); break;
    case "antenna": H("#7fd06a", -2.6, -35, .8, 4); H("#7fd06a", 1.8, -35, .8, 4); S(-3, -36.4, 1.6, 1.6, "#e6ff4f"); S(1.4, -36.4, 1.6, 1.6, "#e6ff4f"); break;
    case "captain": H("#ffffff", -4.6, -33.6, 9.2, 2.8); H("#24344f", -4.4, -31, 8.8, 1.2); H("#15131c", -4, -30, 8, .9); H("#ffd84a", -.8, -32, 1.6, 1.5); break;
    case "witch": H("#3a2450", -1, -40, 2, 3); H("#3a2450", -2, -37.4, 4, 3.4); H("#3a2450", -3.4, -34.4, 6.8, 3.6); H(a, -3.6, -32, 7.2, 1.2); H("#2a1a3a", -6.8, -31, 13.6, 1.3); break;
    case "top": H("#1a1820", -3.6, -38, 7.2, 7); H(a, -3.6, -32.8, 7.2, 1.3); H("#1a1820", -5.6, -31.2, 11.2, 1.3); break;
    case "party": H(a, -.7, -38, 1.4, 2); H(a, -1.8, -36, 3.6, 2.2); H(a, -2.8, -33.8, 5.6, 2.4); H("#ffffff", -1.8, -34.4, 3.6, .9); H("#ffffff", -1, -39.2, 2, 1.6); break;
    case "tiara": H("#ffd84a", -3.6, -32.6, 7.2, 1.2); H("#ffd84a", -.6, -35, 1.3, 2.6); H("#ffd84a", -3, -33.8, 1.1, 1.4); H("#ffd84a", 2, -33.8, 1.1, 1.4); S(-.4, -34.6, .9, .9, "#ffffff"); break;
    case "bolt": H("#3a3a3a", -4.6, -33, 9.2, 2.6); H("#8d9196", -6, -26, 1.6, 1.4); H("#8d9196", 4.4, -26, 1.6, 1.4); break;
    case "pumpkin": H("#ff8a2a", -5.4, -32.4, 10.8, 10.4); H("#d96a1a", -2, -32.4, 1, 10.4); H("#d96a1a", 1.6, -32.4, 1, 10.4); H("#4a7a3a", -.8, -34.4, 1.8, 2.2); S(-3.4, -28.8, 2, 2, "#ffe14f"); S(1.4, -28.8, 2, 2, "#ffe14f"); S(-2.8, -25.2, 5.6, 1.3, "#ffe14f"); break;
  }
}
export function feet(k: Look & Extra, F: (side: number, c: string, up: number, h: number, wide: number) => void) {
  for (const s of [-1, 1]) {
    if (k.leg === "shorts") F(s, k.skin, 1.7, 4.6, 0); if (k.leg === "dress") F(s, k.skin, 1.7, 6, 0);
    if (k.leg === "boots") { F(s, "#2a2028", 0, 4.6, .3); } if (k.leg === "moon") { F(s, "#c9d0de", 0, 3.4, .8); F(s, "#7a8298", 0, .9, .8); }
    if (k.leg === "furboots") { F(s, k.accent!, 0, 5.4, 1.1); F(s, lt(k.accent!, .35), 3.6, 1, 1.4); F(s, lt(k.accent!, .35), 1.4, .9, 1.4); }
  }
}
export const over = (_k: Look, _p: Pose, _g: Glow) => {};

/** What is held up above the heads. x, y is the top of the hand; u the size of one step of the grid. */
export function held(g: CanvasRenderingContext2D, what: string, x: number, y: number, u: number, t: number, beat: number, glow: Glow, dim: (c: string) => string) {
  const s = Math.max(1, Math.round(u * 1.3)), sway = Math.round(Math.sin(t * 1.7 + x) * 2), R = (c: string, a: number, b: number, w: number, h: number) => { g.fillStyle = dim(c); g.fillRect(Math.round(x + a * s), Math.round(y + b * s), Math.max(1, Math.round(w * s)), Math.max(1, Math.round(h * s))); }, G = (c: string, a: number, b: number, w: number, h: number) => glow.push({ x: Math.round(x + a * s), y: Math.round(y + b * s), w: Math.max(1, Math.round(w * s)), h: Math.max(1, Math.round(h * s)), c });
  const [kind, which] = what.split(":");
  if (kind === "cup") { R("#d9423c", -1, -3, 2.6, 3); R("#ffffff", -1, -3.4, 2.6, .8); }
  else if (kind === "glass") { R("#dfe8f7", -.8, -4, 1.9, 2.4); R("#ffd84a", -.6, -3.2, 1.5, 1.4); R("#dfe8f7", 0, -1.6, .5, 1.8); }
  else if (kind === "glow") { const c = ["#7dff9b", "#ff7de9", "#4fd8ff", "#ffe14f"][Math.abs(Math.round(x)) % 4]; G(c, -.4 + Math.sin(beat * Math.PI) * 1.4, -7, .9, 6.6); }
  else if (kind === "sparkler") { R("#8d9196", 0, -5, .4, 5); for (let i = 0; i < 9; i++) { const a = i * 2.4 + t * 9, d = 1 + ((i * 7 + Math.floor(t * 14)) % 5) * .7; G(i % 3 ? "#ffd84a" : "#ffffff", Math.cos(a) * d, -6 + Math.sin(a) * d, .7, .7); } }
  else if (kind === "balloon") { R("#d9cfe0", 0, -9, .35, 9); const c = Math.round(x) % 2 ? "#ffd84a" : "#c9c5d6"; R(c, -2.4 + sway * .3, -15, 5.4, 5); R(c, -1.6 + sway * .3, -16, 3.8, 7); R("#ffffff", -1.2 + sway * .3, -14.6, 1, 1.4); }
  else if (kind === "parasol") { R("#8d8378", 0, -9, .5, 9); for (let i = 0; i < 4; i++) R(i % 2 ? "#f4e9d8" : "#d9577a", -(i + 1) * 1.6, -13 + i, (i + 1) * 3.2 + .5, 1.1); }
  else if (kind === "flag") { R("#c9bfd6", 0, -19, .5, 19); const c = ["#ff5d5d", "#3bc9b0", "#ffb13b", "#8f7dff"][Math.abs(Math.round(x)) % 4]; for (let i = 0; i < 9; i++) R(i % 6 < 3 ? c : "#f4e9d8", .5 + i, -19 + Math.sin(t * 5 + i * .8) * .6, 1.1, 6); }
  else if (kind === "totem") {
    R("#c9bfd6", 0, -15, .7, 15); const b = -22 + (Math.sin(beat * Math.PI) > .6 ? -.6 : 0), o = sway * .25;
    if (which === "smile") { R("#ffe14f", -3.6 + o, b, 7.8, 7); R("#ffe14f", -2.8 + o, b - .8, 6.2, 8.6); R("#1a1018", -1.6 + o, b + 1.4, 1, 1.8); R("#1a1018", 1.4 + o, b + 1.4, 1, 1.8); R("#1a1018", -1.8 + o, b + 4.4, 4.4, .8); R("#1a1018", -2.4 + o, b + 3.8, .8, .8); R("#1a1018", 2.4 + o, b + 3.8, .8, .8); }
    if (which === "duck") { R("#ffd84a", -4 + o, b + 2.6, 8.4, 4.6); R("#ffd84a", .4 + o, b - 1.6, 4.4, 4.6); R("#ff8a3a", 4.6 + o, b + .4, 2, 1.2); R("#1a1018", 2.8 + o, b - .4, .9, .9); R("#e8b93f", -3 + o, b + 3.8, 3.8, 1.8); }
    if (which === "alien") { R("#7dff9b", -3.4 + o, b - 1, 7.2, 5); R("#7dff9b", -2 + o, b + 3.6, 4.4, 2.6); R("#15131c", -2.6 + o, b + 1, 2.2, 2.2); R("#15131c", .9 + o, b + 1, 2.2, 2.2); }
    if (which === "pizza") { for (let i = 0; i < 6; i++) R("#ffd36b", -3.8 + i * .62 + o, b + i * 1.25, 8 - i * 1.25, 1.35); R("#c98a4a", -4.2 + o, b - .9, 8.8, 1.4); R("#c8433f", -2 + o, b + 1, 1.5, 1.5); R("#c8433f", 1.2 + o, b + 1.4, 1.5, 1.5); R("#c8433f", -.2 + o, b + 3.8, 1.3, 1.3); }
    if (which === "jelly") { const c = ["#ff4fa3", "#4fd8ff", "#9d6bff"][Math.floor(t) % 3]; G(c, -3.4 + o, b, 7.2, 3); G(c, -2.4 + o, b - 1.2, 5.2, 1.4); for (let i = 0; i < 5; i++) for (let j = 0; j < 5; j++) G(j % 2 ? c : "#ffffff", -3 + i * 1.5 + o + Math.sin(t * 3 + j * .8 + i) * .7, b + 3.4 + j * 1.5, .6, 1); }
    if (which === "cloud") { R("#ffffff", -4.4 + o, b + 1.6, 9.4, 3.8); R("#ffffff", -2.6 + o, b - .4, 4, 3); R("#ffffff", .8 + o, b + .4, 3, 3); for (let i = 0; i < 4; i++) G(BRIGHT[(i + Math.floor(t * 2)) % 7], -3.4 + i * 2.1 + o, b + 6 + ((t * 5 + i * 1.7) % 4), .7, 1.3); }
    if (which === "disco") { for (let i = 0; i < 6; i++) for (let j = 0; j < 6; j++) if (Math.hypot(i - 2.5, j - 2.5) < 3.2) R(Math.sin(i * 2 + j * 3 + t * 4) > .3 ? "#ffffff" : "#8d93ad", -3.4 + i * 1.2 + o, b + j * 1.2, 1.1, 1.1); }
    if (which === "sign") { R("#f4e9d8", -5.4 + o, b, 11.4, 7); R("#8a5a3a", -5.4 + o, b, 11.4, .8); R("#c8433f", -4 + o, b + 2, 8.6, 1); R("#c8433f", -4 + o, b + 4.2, 5.6, 1); }
  }
}
