// A side view of the selected agent's actual road. Everything on the ground moves with the distance ridden, at a pace
// for its depth, and the animals' steps keep to the road under them.
import { div, image, svg, PathBuilder } from "gpui-kit";
import { h_flex } from "gpui-base";
import { EDGES, LANDMARKS, SPRITES } from "./scene.js";
import { LIT_SITES } from "./ride-sites.js";
import { WALK, FRAMES, CAMP } from "./ride-walk.js";
import { FAMOUS_ART } from "./ride-famous-art.js";
import { STRIPS, PAD } from "./ride-strips.js";
import { along, stopAt, CLASSIC_ROUTE } from "./routes.js";
import { NPCS, hash } from "./encounters.js";
import { routeFor, SPEED } from "./journey.js";
import { SHIFT } from "./party.js";
import * as LAKE from "./ride-lake.js";
import { SERIF, BRONZE, GOLD, PARCH, INK, button } from "./palette.js";
import * as SKY from "./ride-sky.js";
import * as TOWNS from "./ride-cities.js";
import * as LIFE from "./ride-life.js";
import * as SIGNALS from "./ride-signals.js";
import * as COAST from "./ride-coast.js";

const ART = "mods/silk-road/art";
// The modules that dress the scene, in the order they paint at each depth. See `paint` in rideAlong.
const SCENERY = [SKY, TOWNS, COAST, LAKE, SIGNALS, LIFE];
const marks = new Map(LANDMARKS.map((m) => [m.place, m]));
const seasons = ["spring", "summer", "autumn", "winter"];
const clamp = (x) => Math.min(1, Math.max(0, x));
const NIGHT = "#0a1039";
// svg() paints a drawing in one colour and is not one of the 128 pictures Herdr keeps; image() keeps all its colours.
const PLAIN = { "glow.svg": "#ffcf7a", "firefly.svg": "#eaff8a", "bird-a.svg": "#2a2630", "bird-b.svg": "#2a2630" };
const drawing = (src) => PLAIN[src] ? svg(`${ART}/${src}`).text_color(PLAIN[src]) : image(`${ART}/${src}`);
// Dust behind a wheel and a hoof, as tools/ride_party_art.py paints it: the size of a picture, the road each one covers
// and the road after which they begin again, all in units.
const DUST = { wheel: [96, 26.4], hoof: [48, 14.4], every: 3, span: 48 }, DRIEST = new Set(["dunes", "sand", "dust", "barren"]);
// The banner, as tools/ride_party_art.py paints it: how many pictures one ripple takes, their size, and where the pole
// stands in one that streams east, in units.
const FLAG = { waves: 8, w: 62.4, h: 55.2, pole: 3.6 };
// Pictures that let what is behind them show through.
const SHEER = /^(ride\/(wx-|sky-fx-|dust|party-(breath|ripple|tracks))|smoke|petals)/;
// The poses of a walker or an animal share one picture, since Herdr keeps only the 128 it drew last and shows a hole while it loads one
// again. poseIn finds a pose by the name it would have alone, and cut shows it, or in row 1 its silhouette.
const poseIn = (src) => {
  const m = /^ride\/(.+)-(\d+|still)(-l)?$/.exec(src), name = m && m[1] + (m[3] ?? ""), strip = STRIPS[name];
  return strip && (m[2] !== "still" || strip[3]) ? { name, n: m[2] === "still" ? strip[0] : Number(m[2]) } : null;
};
const cut = ({ name, n }, row, W, H) => {
  // One scale both ways: Herdr shrinks a picture into a box of another shape, which would shift the pose.
  const [count, w, h, still] = STRIPS[name], k = Math.max(W/w, H/h), tall = 2*(h + 2*PAD)*k, box = Math.ceil(tall);
  return div().overflow_hidden().child(image(`${ART}/ride/strip/${name}.png`).absolute()
    .left(-(PAD + n*(w + 2*PAD))*k).top(-(PAD + row*(h + 2*PAD))*k - (box - tall)/2).w((count + still)*(w + 2*PAD)*k).h(box));
};
// A colour (#rrggbb, or #rrggbbaa) a share of the way into the night.
const dusky = (hex, share) => share <= .01 ? hex : "#" + [1, 3, 5].map((i) => {
  const c = parseInt(hex.slice(i, i + 2), 16), n = parseInt(NIGHT.slice(i, i + 2), 16);
  return Math.round(c + (n - c)*share).toString(16).padStart(2, "0");
}).join("") + hex.slice(7);
const nearest = (items, distance) => items.reduce((best, item) =>
  !best || distance(item) < distance(best) ? item : best, null);
// Their land label follows who lived there, for the talk heard on the road. The ground is grass or mountain valley.
// Roads with the sea in sight, over the fractions of them (from a to b) in `sea`, or all the way; the Delta road
// passes lagoons over those in `lagoon`.
const COAST_ROADS = { "gaza>pelusium": {}, "tyre>acre": {}, "acre>gaza": { sea: [[0, .11], [.7, 1]] },
  "antioch>tyre": { sea: [[.11, 1]] }, "pelusium>alexandria": { lagoon: [[0, .72]] }, "nicaea>constantinople": { sea: [[.11, 1]] },
  "antioch>ayas": { sea: [[.25, 1]] }, "ayas>tarsus": { sea: [[0, .19]] }, "damascus>tyre": { sea: [[.88, 1]] },
  "erzurum>trebizond": { sea: [[.91, 1]] } };
const coastOf = (edge) => edge && !edge.sea ? COAST_ROADS[`${edge.a}>${edge.b}`] : undefined;
const within = (ranges, f) => ranges?.some(([a, b]) => f >= a && f <= b);
export const coastal = (edge) => !!coastOf(edge);
const allCoast = (edge) => coastal(edge) && !coastOf(edge).sea;
const lakeOf = (edge) => edge && !edge.sea ? LAKE.LAKE_ROADS[`${edge.a}>${edge.b}`] : undefined;
// Ground where water fills the far plain, so nothing stands on it.
export const WATERSIDE = new Set(["sea", "coast", "lagoon", "lake", "lake-ice"]);
// The row where the far ground meets the sky, or the sea meets it, on the 180-unit picture.
export const horizonOf = (ground) => ground === "dunes" ? 84 : ground.startsWith("persia-") ? 103
  : ground === "coast" || ground === "lagoon" ? COAST.HORIZON
  : ground.startsWith("lake") || ["steppe", "alpine", "snow", "dust", "barren", "sand"].includes(ground) ? 101 : 107;

// Open country wears its region: the herders' grass, the golden west, and the treeless heights of Tibet and the Pamir.
const HIGH = new Set(["tibet", "pamir"]);
const REGIONS = {
  steppe: (p) => ["anatolia", "syria", "rome", "mesopotamia"].includes(p.land) ? "-west"
    : TOWNS.pastoral(p) || ["gobi", "tarim", "pamir", "tibet"].includes(p.land) ? "-grass" : "",
  alpine: (p) => p.land === "tibet" ? "-tibet" : "",
  snow: (p) => HIGH.has(p.land) ? "-bare" : "",
};

// A crossing or a stop counts as near up to `wide` times its usual distance.
export function landscape(trip, season, wide = 1) {
  const route = routeFor(trip), d = trip.d ?? 0, km = d * route.km;
  const seg = route.segs.find((s) => km < s.k1) ?? route.segs.at(-1);
  const edge = seg && EDGES[seg.edge];
  const progress = seg ? clamp((km - seg.k0) / (seg.k1 - seg.k0)) : 0;
  const fraction = seg?.rev ? 1 - progress : progress;
  const { place, prev, next } = stopAt(route, d);
  const altitude = along(route, d).alt;
  const offset = (p) => p.d * route.km - km;
  const river = nearest(route.cross, (p) => Math.abs(offset(p)));
  const stop = nearest(route.stops, (p) => Math.abs(offset(p)));
  const tint = nearest(edge?.tint ?? [], (t) => Math.abs(t[0] - fraction * edge.km));
  const rgb = tint?.[seasons.indexOf(season) + 1]?.match(/[a-f0-9]{2}/gi)?.map((x) => parseInt(x, 16));
  const [red, green, blue] = rgb ?? [160, 130, 80];
  const snow = altitude > 4250 || (season === "winter" && altitude > 1900) || (blue > 155 && green > 165 && red > 165);
  const coast = coastOf(edge) && (!coastOf(edge).sea || within(coastOf(edge).sea, fraction));
  const lake = lakeOf(edge) && within(lakeOf(edge).at, fraction) ? lakeOf(edge).lake : null;
  // Qinghai Lake freezes over in winter; Issyk-Kul, the warm lake, never does.
  const frozen = lake === "qinghai" && season === "winter";
  const biome = edge?.sea ? "sea" : coast ? "coast" : lake ? "lake" : snow ? "snow" : altitude > 2650 ? "alpine"
    : green > red * 1.03 || place.land === "india" ? "fields"
    : ["gobi", "tarim"].includes(place.land) && !TOWNS.pastoral(place)
      || red > 185 && red > green*1.17 && place.land !== "anatolia" ? "dunes" : "steppe";
  // Include the approach from the Mesopotamian plain before Kermanshah
  // becomes the nearest stop. Keep the same landscape on the return journey.
  const persian = place.land === "persia" || (edge && [edge.a, edge.b].includes("kermanshah")
    && [edge.a, edge.b].includes("baghdad"));
  const persianGrass = persian && (biome === "steppe" || biome === "fields");
  const lagoon = coast && within(coastOf(edge).lagoon, fraction);
  const shore = lake && `${lake}${frozen ? "-ice" : lake === "qinghai" && season === "summer" ? "-summer" : ""}`;
  const terrain = lagoon ? "lagoon" : lake ? (frozen ? "lake-ice" : "lake") : persianGrass ? `persia-${season}` : biome;
  const valley = persianGrass ? `${terrain}-${altitude >= 650 ? "zagros" : "plain"}`
    : lake ? LAKE.LAND[shore].valley : terrain + (REGIONS[terrain]?.(place) ?? "");
  return { edge, rev: !!seg?.rev, fraction, prev, next, biome, terrain, valley, lake: shore, altitude, distance: (trip.start ?? 0) + km, remaining: Math.max(0, offset(next)),
    crossing: river && Math.abs(offset(river)) < 40*wide ? { ...river, delta: offset(river) } : null,
    site: stop && Math.abs(offset(stop)) < 55*wide ? { ...stop, delta: offset(stop), mark: marks.get(stop.id) } : null };
}

// Each kind of land holds a stretch of the road. Stretches are found on a fixed km grid with their ends refined by
// halving, so they hold still as the trip moves, CHUNK km at a time and kept, so each piece of road is worked out
// once. lands() gives those within REACH km either side, from and to in km from the traveller. REACH is wide enough
// that a short strip's far end, which sizes the drying steps, is found before they come into view.
const REACH = 90, GRID = 3, CHUNK = 60, ROADS = new Map();
const kindOf = (l) => `${l.edge?.a}>${l.edge?.b}|${l.biome}|${l.terrain}|${l.valley}`;
// A stretch of ground shorter than SHORT km, such as a few km of dunes in the steppe, is too brief to read as a land of
// its own, so it takes the look of the last long stretch before it, or of the road's first. Water and shore keep their
// own look, and open water lends none.
const SHORT = 40;
const look = (l) => `${l.biome}|${l.terrain}|${l.valley}`;

// The changes of land in one chunk: [{ from, land }], each where the land differs from the grid mark before it.
function chunkOf(road, i) {
  if (road.chunks.has(i)) return road.chunks.get(i);
  const { total, at } = road, out = [];
  let k = Math.max(GRID, i * CHUNK), was = kindOf(at(Math.max(0, k - GRID)));
  if (i === 0) out.push({ from: 0, land: at(0) });
  for (; k < (i + 1) * CHUNK && k < total + GRID; k += GRID) {
    const b0 = Math.min(k, total), land = at(b0);
    if (kindOf(land) === was) continue;
    let lo = k - GRID, hi = b0;
    for (let j = 0; j < 12; j++) { const m = (lo+hi)/2; if (kindOf(at(m)) === was) lo = m; else hi = m; }
    out.push({ from: hi, land });
    was = kindOf(land);
  }
  road.chunks.set(i, out);
  return out;
}

export function lands(trip, season) {
  const route = routeFor(trip), total = route.km, k0 = clamp(trip.d ?? 0) * total;
  if (!total) return [{ land: landscape({ ...trip, d: 0 }, season), from: -Infinity, to: Infinity }];
  const key = `${route.stops.map((x) => x.id).join(">")}|${season}`;
  let road = ROADS.get(key);
  if (!road) {
    road = { total, chunks: new Map(), at: (k) => landscape({ path: trip.path, home: trip.home, d: clamp(k / total) }, season) };
    ROADS.set(key, road);
    if (ROADS.size > 12) ROADS.delete(ROADS.keys().next().value);
  }
  const lo = k0 - REACH, hi = k0 + REACH, last = Math.floor(total / CHUNK);
  let ia = Math.max(0, Math.floor(lo / CHUNK)), ib = Math.min(last, Math.floor(hi / CHUNK));
  for (;;) {
    // The runs of land known from chunk ia to ib; the first begins earlier unless ia is the first chunk.
    const runs = [];
    if (ia > 0) runs.push({ from: ia * CHUNK - GRID, land: road.at(ia * CHUNK - GRID), open: true });
    for (let i = ia; i <= ib; i++) for (const c of chunkOf(road, i)) runs.push({ ...c });
    runs.forEach((r, i) => { r.to = i + 1 < runs.length ? runs[i+1].from : ib === last ? Infinity : (ib + 1) * CHUNK - GRID; });
    const groups = [];
    for (const r of runs) {
      const g = groups.at(-1);
      if (g && look(g.land) === look(r.land)) { g.to = r.to; g.runs.push(r); }
      else groups.push({ land: r.land, from: r.from, to: r.to, open: !!r.open, runs: [r] });
    }
    // Every short stretch in reach must be measured whole, and must find the long one before it.
    const long = (g) => g.to - g.from >= SHORT || ["sea", "coast", "lake"].includes(g.land.biome);
    const f = groups.findIndex((g) => g.to > lo), l = groups.findLastIndex((g) => g.from < hi);
    let j = f;
    while (j > 0 && !long(groups[j])) j--;
    if (j === 0 && groups[0].open && !long(groups[0])) { ia--; continue; }
    if (l === groups.length - 1 && ib < last && !long(groups[l])) { ib++; continue; }
    let donor = null;
    for (const g of groups) {
      if (long(g) || g === groups[0] && !g.open) donor = g.land.biome === "sea" ? null : g.land;
      else if (donor && !g.open) for (const r of g.runs) r.land = { ...r.land, biome: donor.biome, terrain: donor.terrain, valley: donor.valley };
    }
    const near = runs.filter((r) => r.to > lo && r.from < hi);
    return near.map((r, i) => ({ land: r.land, from: i ? r.from - k0 : -Infinity, to: i + 1 < near.length ? r.to - k0 : Infinity }));
  }
}

// Between green land and the dunes the ground dries in steps a few km wide, centred where the land changes.
// Steps take at most a third of the land either side, so a short strip between two changes keeps its own middle.
const DRY = ["fields", "steppe", "dust", "barren", "sand", "dunes"], STEP = 6;
const dryness = (l) => l.terrain.startsWith("persia-") ? 1 : DRY.indexOf(l.terrain);
export function drying(mix) {
  const extent = (i, dir) => {
    let j = i;
    while (mix[j + dir] && mix[j + dir].land.terrain === mix[i].land.terrain) j += dir;
    return dir < 0 ? mix[i].to - mix[j].from : mix[j].to - mix[i].from;
  };
  const steps = [];
  for (let i = 1; i < mix.length; i++) {
    const a = dryness(mix[i-1].land), b = dryness(mix[i].land);
    if (a < 0 || b < 0 || Math.abs(a - b) < 2) continue;
    const names = a < b ? DRY.slice(a + 1, b) : DRY.slice(b + 1, a).reverse();
    const at = mix[i].from, half = Math.min(names.length*STEP/2, extent(i-1, -1)/3, extent(i, 1)/3), w = 2*half/names.length;
    names.forEach((step, k) => steps.push({ step, from: at - half + k*w, to: at - half + (k+1)*w }));
  }
  const pieces = [...steps];
  for (const m of mix) {
    let { from, to } = m;
    for (const s of steps) if (s.from < to && s.to > from) {
      if (s.from <= from) from = Math.max(from, s.to); else to = Math.min(to, s.from);
    }
    if (to > from) pieces.push({ land: m.land, from, to });
  }
  pieces.sort((p, q) => p.from - q.from);
  return pieces.map((p, i) => ({ ...p, land: p.land ?? (mix.find((m) => p.from < m.to) ?? mix.at(-1)).land,
    from: i ? p.from : -Infinity, to: i + 1 < pieces.length ? p.to : Infinity }));
}

// A party's camp stages, in order, and how many of its scouts are drawn before the rest are counted.
const STAGES = ["halted", "fire", "tents", "settled"], SHOWN = 8;
const tally = (party, sea) => {
  const n = (role) => party.members.filter((m) => m.role === role).length, attention = n("waiting") + n("error");
  const where = sea ? (party.working ? "Under sail" : "At anchor")
    : party.working ? "" : { halted: "Halted", fire: "Fire lit", tents: "Tents pitched", settled: "Camped for the night" }[party.stage];
  return [where, ...[[party.working, sea ? "sailing" : "riding"], [n("resting"), "resting"], [attention, attention === 1 ? "needs you" : "need you"]]
    .filter(([k]) => k > 0).map(([k, word]) => `${k} ${word}`)].filter(Boolean).join("  ·  ");
};

// The map's sprite names for the side-view walkers drawn here.
const LOOKS = { camel: "camel-rider", horse: "horse-rider", packcamel: "camel-pack", packhorse: "horse-pack",
  "hero-camel": "camel-lead", "hero-horse": "horse-lead", monk: "monk" };

// Each agent keeps one look all journey: its robe, saddle cloth, baggage and the coat of its animal
// (LOOKS in tools/ride_blender.py). A monk keeps the monk's robe.
const LOOK_COUNT = 6;
export function riderOf(kind, address, first = "rider") {
  if (kind === "monk") return "monk";
  const animal = kind === "horse" ? "horse" : "camel", v = hash(`look:${address}`) % LOOK_COUNT;
  return v && WALK[`${animal}-rider-v${v}`] ? `${animal}-rider-v${v}` : `${animal}-${first}`;
}
// What goods look like when lashed on behind: [shape, colour] by what the trades named.
const WARES = [[/silk|brocade|cloth|textile|wool|felt|carpet/, "bale"], [/jade|porcelain|glass|lacquer|books|paper|knives|iron|copper/, "crate"],
  [/wine|oil|honey|perfume|ink/, "jar"]];
const HUES = ["crimson", "indigo", "saffron", "jade", "undyed", "umber", "white", "black"];
export function wareOf(good) {
  const shape = WARES.find(([re]) => re.test(good))?.[1] ?? "sack", h = hash(`ware:${good}`);
  const hue = shape === "crate" ? ["umber", "undyed", "black"][h % 3] : shape === "jar" ? ["umber", "jade", "white", "indigo"][h % 4]
    : /jade/.test(good) ? "jade" : /silk/.test(good) ? ["crimson", "saffron", "indigo"][h % 3] : HUES[h % HUES.length];
  return `party-cargo-${shape}-${hue}`;
}
// A messenger goes on each helper's errand: out of sight as the helper starts, and back as it is done. t runs from 0 to
// 1 over the ride.
export const ERRAND = { out: 14000, back: 24000 };
export function errands(helpers, now) {
  const out = [];
  for (const h of helpers) {
    const gone = now - (h.since ?? -Infinity), back = now - (h.doneAt ?? -Infinity);
    if (gone >= 0 && gone < ERRAND.out) out.push({ h, way: "out", t: gone / ERRAND.out });
    else if (h.status === "done" && back >= 0 && back < ERRAND.back) out.push({ h, way: "back", t: back / ERRAND.back });
  }
  return out.slice(0, 2);
}
// How many helpers are drawn; the rest are counted on the train's name plate.
export const HELD = 4;
export function helperTally(helpers) {
  const n = helpers.length, w = helpers.filter((h) => h.status === "working").length, b = helpers.filter((h) => h.status === "blocked").length;
  return [`${n} helper${n === 1 ? "" : "s"}`, w && `${w} working`, b && `${b} need${b === 1 ? "s" : ""} you`].filter(Boolean).join("  ·  ");
}
// At most 18% more scheduled draws than the old 160 ms cadence, only while riding.
// The artwork plays at its own speed, independent of the redraw timer.
export const FRAME = 136, CAMP_FRAME = 200;
// How long each pose of a walk lasts, which also sets how fast the road passes: a camel takes 2.8 s for a stride.
export const POSE_MS = 200;
// The foreground passes this much faster than the road.
const NEARER = 1.55;
// The fields pass at no less and no more than these shares of the road's pace, whatever the trip's own.
const FIELDS = [.14, .45];
// The rows where the fields turn into the road's verge, and the verge into the bank in front, each drawn in thin
// steps that go from the pace of the one to that of the other. tools/ride_blend.py paints them.
const MEET = { rows: [115, 134], steps: 10 }, BANK = { rows: [158, 170], steps: 5 };
// Their picture holds only those rows, and is long so that one is mostly enough to cross the view.
const BLEND = { y: MEET.rows[0], w: 2304, h: BANK.rows[1] - MEET.rows[0] };
// The first row that has such ground: by the sea it begins under the last of the surf, and a dune's edge is its crest.
const meets = (look) => look === "sea" || look === "dunes" ? Infinity : ["coast", "lagoon"].includes(look) ? COAST.SHORE + 7 : MEET.rows[0];
// Where the dunes meet other land each plane is cut straight, `cut` units past the border, and the last of the sand
// covers the cut (dune_ends in tools/build_ride.py): the rows of its picture, whose column 320 stands on the cut.
const LAST = { w: 640, at: 320, valley: { rows: [50, 128], cut: 45 }, road: { rows: [116, 172], cut: 20 }, near: { rows: [146, 180], cut: 10 } };
// The columns of valley-dunes where the last dune covers the ones behind it. Elsewhere a crest nearly along its own
// would show over it as a second line. tools/build_ride.py prints them.
const CLEAR = [9, 27, 68, 88, 134, 149, 180, 202, 269, 295, 327, 349, 385, 409, 424, 455, 481, 522, 555, 574, 599, 609, 687, 693, 699, 734, 766];
const TICK = POSE_MS / 1000, STILL = -1;
// The party rides a little forward and back in the view, up to DRIFT units either way over each DRIFT_WAY of road.
const DRIFT = 20, DRIFT_WAY = 1500;
const framesOf = (look) => WALK[look]?.frames ?? FRAMES;
// `party`, in the Expedition style: the agent's whole company as { members: [{ address, name, kind, status, since,
// role }], stage, working }, roles and stage as party.js gives them. Without it the agent rides alone.
// `companion`: a traveller of history keeping the party company (companions.js), as { key, kind, name, since, parting },
// `parting` the moment they parted while they ride off.
// `helpers`: the terminals the party's agents started on their own computer, as { address, name, status, since, doneAt },
// status one of working, blocked, done or idle.
// `signals`: what to show of other machines and spaces (ride-signals.js). `towers` while the party has helpers on another
// machine, `ahead` if that lies ahead on the road, `fire` { since, urgent } the ms since its word was first heard, `smokes`
// [{ id, name, x, go }] the spaces that need you, x from 0 to 1 across the view, and `lost` if the party's machine is out
// of reach. `away` counts the helpers there, in words.
export function rideAlong({ trip, agent, name, kind, season, sky, width, height, elapsed, leave,
  now = 0, still = false, company = [], said = new Map(), talks = [], visits = [], party = null, banner = null,
  goods = { cargo: [], keepsakes: [] }, companion = null, helpers = [], signals = {} }) {
  const mix = lands(trip, season);
  const leadLook = kind === "monk" ? "monk" : WALK[`${kind}-lead`] ? `${kind}-lead` : "camel-lead", ticks = framesOf(leadLook);
  const scale = height / 180, span = width / scale, layers = [];
  const unit = Math.min(1, span/445), clock = still ? 0 : now / 1000;
  // The road, and all that stands on it, passes at the party's walking pace, or faster where the trip outruns it. The
  // fields behind pass at unitsPerKm, and what is far off at a share of mapPerKm. They meet where the
  // party is, so a gate or a ford is reached on time.
  const leader = WALK[leadLook], stride = leader.stride * unit, rate = (trip.rate ?? SPEED) * 1000;
  const mapPerKm = span*.017 + 2, roadPerKm = Math.max(mapPerKm, stride / (ticks*TICK) / rate);
  const unitsPerKm = Math.min(Math.max(mapPerKm, FIELDS[0]*roadPerKm), FIELDS[1]*roadPerKm);
  const rest = span*.46, partyAt = -span*.22 / Math.max(mapPerKm, unitsPerKm);
  // Things in the fields keep their distance from each other in the picture, however much of it a km takes there.
  const fieldKm = (km) => km * mapPerKm / unitsPerKm;
  const here = landscape(trip, season, Math.max(1, fieldKm(1)));
  const { edge, fraction, prev, next, biome, altitude, distance, remaining, crossing, site } = here;
  const sea = biome === "sea";
  const working = party ? party.working > 0 : agent.status === "working", blocked = !party && agent.status === "blocked";
  const phase = working ? elapsed / 1000 : 0;
  const gait = (look, t) => Math.round(t * framesOf(look) / ticks) % framesOf(look);
  const camped = !working && !blocked && !sea;
  // The step comes from the road ridden, so planted feet stay put. Only the sprite needs a discrete pose.
  const step = working && !still ? distance*roadPerKm / stride * ticks : 0;
  const drift = DRIFT * Math.sin(distance*roadPerKm / DRIFT_WAY * 2*Math.PI), sway = drift * unitsPerKm/roadPerKm;
  const lead = rest + drift, mid = rest + sway, snap = (x) => Math.round(x * scale) / scale;
  const scroll = snap(distance*unitsPerKm - sway), travel = snap(distance*roadPerKm - drift);
  const groundX = (delta) => rest + (distance + delta - partyAt)*unitsPerKm - scroll;
  const roadX = (delta) => rest + (distance + delta - partyAt)*roadPerKm - travel;
  // Something far off, km ahead of the party, passing at a share k of the map's own pace.
  const farX = (km, k) => rest + (drift*mapPerKm/roadPerKm + km*mapPerKm)*k;
  // Where one land meets the next, the next comes in from ahead and moves with the ground, as on a real road.
  // The meeting edge winds across the rows in small steps, the same at every redraw, and leans so that the
  // near ground changes first and the far ground after it.
  const BAND = 3;
  const wave = (id, y) => {
    const h = hash(String(id));
    const tongue = (k) => hash(`${id}:${k}`) % 1000/1000 - .5, band = Math.floor(y/BAND);
    return 16*Math.sin(y*.07 + h % 628/100) + 6*Math.sin(y*.23 + (h >> 10) % 628/100) + (180 - y)*.6
      + 9*tongue(band) + 12*tongue(band >> 2);
  };
  // Whole points: where a point is one pixel, two pictures that meet on half of one both leave it bare.
  const pt = (v) => Math.round(v*scale);
  const clipped = (l, r, y0, y1, draw) => {
    l = Math.max(0, l); r = Math.min(span, r);
    if (r <= l) return;
    const box = { l, y0, r, y1, children: [] };
    draw(box);
    const [L, T] = [pt(l), Math.round(y0*scale)], w = pt(r) - L;
    if (box.children.length && w > 0) layers.push(div().absolute().left(L).top(T).w(w).h(Math.round(y1*scale) - T)
      .overflow_hidden().children(box.children));
  };
  const stretch = (start, end, [top, bottom], draw, [lo, hi] = [-Infinity, Infinity]) => {
    // wave can displace an edge by at most 16 + 6 + 128*.6 + 4.5 + 6
    // units in these rows. Avoid dozens of full-width clips when the
    // transition is wholly off screen, especially on the way into town.
    const margin = 122;
    if (start && start.x >= span + margin || end && end.x <= -margin) return;
    if ((!start || start.x <= -margin) && (!end || end.x >= span + margin))
      return lo > -Infinity || hi < Infinity ? clipped(lo, hi, top, bottom, draw) : draw(null);
    const at = (edge, y) => edge.x + (edge.straight ? 0 : wave(edge.id, y));
    const band = [start, end].every((edge) => !edge || edge.straight) ? bottom - top : BAND;
    for (let y = top; y < bottom; y += band)
      clipped(Math.max(lo, start ? at(start, y) : 0), Math.min(hi, end ? at(end, y) : span), y, Math.min(bottom, y + band), draw);
  };
  // The night lies over the sky as one veil. Everything nearer carries its own share of the dark, its
  // silhouette in the night's colour, so a light drawn at its own depth is hidden by whatever stands before it.
  let shade = 0;
  const dim = (color) => dusky(color, shade);
  // Herdr blends the outermost pixels of a scaled picture with whatever is stored beside it, so an edge in view is cut:
  // a picture with a hem (tools/ride_hem.py), hem units wide, at its true edge, and any other at least half a unit in.
  const picture = (src, x, y, w, h, opacity, box, dark, hem = 0) => {
    x -= hem; y -= hem; w += 2*hem; h += 2*hem;
    if (opacity <= 0 || x >= span || x+w <= 0 || box && (x >= box.r || x+w <= box.l)) return;
    // Both edges are rounded, so tiles laid edge to edge meet without a doubled line between them.
    const L = Math.round(x*scale), T = Math.round(y*scale);
    let W = Math.max(1, Math.round((x + w)*scale) - L), H = Math.max(1, Math.round((y + h)*scale) - T);
    // Herdr shrinks a picture into a box of another shape, so the shorter side follows from the longer, rounded one.
    if (w >= h) H = Math.ceil(W*h/w - 1e-6); else W = Math.ceil(H*w/h - 1e-6);
    const vector = src.endsWith(".svg"), pose = poseIn(src);
    const [ox, oy] = box ? [pt(box.l), Math.round(box.y0*scale)] : [0, 0];
    const trim = hem || (vector || pose ? 0 : .5), [from, to] = box ? [box.l, box.r] : [0, span];
    const inset = Math.ceil(scale)/2, low = (v, o) => hem ? pt(v + trim) - o : inset, high = (v, o, size) => hem ? pt(v - trim) - o : size - inset;
    const l = trim && x + trim > from ? low(x, L) : 0, r = trim && x + w - trim < to ? high(x + w, L, W) : W;
    const t = trim && y + trim > (box?.y0 ?? 0) ? low(y, T) : 0, b = trim && y + h - trim < (box?.y1 ?? 180) ? high(y + h, T, H) : H;
    const whole = !l && !t && r === W && b === H || r <= l || b <= t;
    const put = (el, alpha) => (box ? box.children : layers).push((whole ? el.absolute().left(L - ox).top(T - oy).w(W).h(H)
      : div().absolute().left(L + l - ox).top(T + t - oy).w(r - l).h(b - t).overflow_hidden()
        .child(el.absolute().left(-l).top(-t).w(W).h(H))).opacity(alpha));
    const plain = (alpha) => put(pose ? cut(pose, 0, W, H) : vector ? drawing(src) : image(`${ART}/${src}.png`), alpha);
    const shadow = (alpha) => put(pose ? cut(pose, 1, W, H) : vector ? svg(`${ART}/${src}`).text_color(NIGHT)
      : image(`${ART}/ride/shade/${src.replace("ride/", "")}.png`), alpha);
    const sheer = SHEER.test(src), left = opacity*(1 - dark);
    if (dark <= .01) return plain(opacity);
    // A silhouette over a faint picture would hide too little of it, so there it goes underneath.
    if (opacity === 1 && !sheer) return plain(1), shadow(dark);
    shadow(sheer ? opacity*dark : opacity*dark / (1 - left));
    plain(left);
  };
  const tile = (src, x, y, w, h, opacity = 1, box = null, hem = 0) => picture(src, x, y, w, h, opacity, box, shade, hem);
  const light = (src, x, y, w, h, opacity = 1, box = null, hem = 0) => picture(src, x, y, w, h, opacity, box, 0, hem);
  // A stretch laid with one picture over and over, k units to its pixel.
  // `solid` is for a picture that has other rows too but no gap in these, so a plain colour darkens it.
  const paved = (start, end, rows, src, offset, y = 0, h = 180, k = 1, w = 768*k, solid = false) => {
    for (let x = -(offset % w); x < span; x += w) stretch(start, end, rows, (box) => {
      if (!solid) return tile(src, x, y, w, h, 1, box, k);
      picture(src, x, y, w, h, 1, box, 0, k);
      if (shade > .01) box.children.push(div().absolute().left(0).top(0).w(width).h(height).bg(NIGHT).opacity(shade));
    }, [x > 0 || solid ? x : -Infinity, x + w < span ? x + w : Infinity]);
  };
  // A plane of the ground in stretches of land; its edges move with the trees, at the distance the stretch begins.
  // rows is the band of the picture the plane draws in: the dune crests rise to row 53 and the dunes road to 116.
  const edgeAt = (km, x = mid + km*unitsPerKm) => ({ x, id: Math.round((distance + km)*100) });
  const roadEdge = (km) => edgeAt(km, lead + km*roadPerKm);
  const pieces = drying(mix), sandy = (p) => (p.step ?? p.land.terrain) === "dunes";
  const dunesEnd = pieces.filter((p, i) => i && sandy(p) !== sandy(pieces[i-1])).map((p) => p.from);
  const edges = { valley: edgeAt, road: roadEdge, near: (km) => edgeAt(km, rest + (drift + km*roadPerKm)*NEARER) };
  const edgeOf = (layer) => (km) => {
    const edge = edges[layer](km);
    if (!dunesEnd.includes(km)) return edge;
    const x = edge.x + LAST[layer].cut;
    if (layer !== "valley") return { x, straight: true };
    const column = (rest + (distance + km)*unitsPerKm + LAST.valley.cut) % 768, off = (c) => ((c - column + 1152) % 768) - 384;
    return { x: x + off(CLEAR.reduce((a, b) => Math.abs(off(b)) < Math.abs(off(a)) ? b : a)), straight: true };
  };
  const lastSand = (layer, gap = [span, span]) => {
    const [top, bottom] = LAST[layer].rows;
    for (const km of dunesEnd) for (const [l, r] of [[0, gap[0]], [gap[1], span]])
      clipped(l, r, top, bottom, (box) => tile(`ride/dune-end-${layer}`, snap(edgeOf(layer)(km).x) - LAST.at, top, LAST.w, bottom - top, 1, box));
  };
  // gap, from one x to another, is left clear.
  const plane = (layer, offset, rows, gap, edge = edgeOf(layer)) => {
    const valleyOf = (p) => p.step ?? p.land.valley;
    const look = (p) => p.step ?? (layer === "valley" || layer === "blend" ? p.land.valley : p.land.lake ? LAKE.LAND[p.land.lake].road : p.land.terrain), runs = [];
    for (const p of pieces) {
      if (runs.length && look(runs.at(-1)) === look(p) && meets(valleyOf(runs.at(-1))) === meets(valleyOf(p))) runs.at(-1).to = p.to;
      else runs.push({ ...p });
    }
    const sides = gap ? [[false, { x: gap[0], id: "bank-l" }], [{ x: gap[1], id: "bank-r" }, false]] : [[false, false]];
    for (const run of runs) for (const [l, r] of sides) {
      if (layer === "blend" && rows[0] < meets(look(run))) continue;
      const a = run.from > -Infinity && edge(run.from), b = run.to < Infinity && edge(run.to);
      const start = a && l ? (a.x > l.x ? a : l) : a || l, end = b && r ? (b.x < r.x ? b : r) : b || r;
      if (start && end && start.x >= end.x) continue;
      const src = `ride/${layer}-${look(run)}`;
      if (layer === "blend") paved(start, end, rows, src, offset, BLEND.y, BLEND.h, 1, BLEND.w, true);
      else paved(start, end, layer === "road" && meets(valleyOf(run)) < MEET.rows[1] ? [MEET.rows[1], rows[1]] : rows, src, offset);
    }
  };
  // The ground at row y passes at paceAt(y) units per km.
  const paceAt = (y) => {
    const share = ([top, bottom]) => clamp((y - top) / (bottom - top));
    return (unitsPerKm + (roadPerKm - unitsPerKm)*share(MEET.rows)) * (1 + (NEARER - 1)*share(BANK.rows));
  };
  const blend = ({ rows: [top, bottom], steps }, gap) => {
    const tall = (bottom - top) / steps;
    for (let y = top; y < bottom; y += tall) {
      const pace = paceAt(y + tall/2), swing = drift * pace/roadPerKm;
      plane("blend", snap(distance*pace - swing), [y, y + tall], gap, top === MEET.rows[0] ? (km) => edgeAt(km, rest + swing + km*pace) : roadEdge);
    }
  };
  const landAt = (km) => (mix.find((m) => km < m.to) ?? mix.at(-1)).land;
  const groundAt = (km) => { const p = pieces.find((p) => km < p.to) ?? pieces.at(-1); return p.step ?? p.land.terrain; };
  const veil = (color, opacity) => {
    if (opacity > .01) layers.push(div().absolute().left(0).top(0).w(width).h(height).bg(dim(color)).opacity(opacity));
  };
  const glow = Math.max(sky.dawn, sky.dusk), night = sky.night * (1 - glow*.76);
  const route = routeFor(trip), km = clamp(trip.d ?? 0) * route.km;
  // Hamlets and herds keep this many km from a site: a town has its own farms.
  const room = site && ["city", "town", "port"].includes(site.kind) ? Math.max(30, fieldKm(30)) : fieldKm(30);
  // What the scenery modules see and draw with. Each module paints at named depths, back to front: sky; moon,
  // behind the ridges; far, over them; field, over the valley; verge, on the road behind the party; front, before it;
  // near, over the foreground; air, the weather; night, over everything. prepare runs first and may hide parts. From
  // moon on, tile darkens what it draws with the night and light does not; dim does the same for a colour. What stands
  // in the fields is placed by groundX, unitsPerKm and mid, and what stands on the road by roadX, roadPerKm and lead.
  const scene = { width, height, span, scale, unit, lead, mid, unitsPerKm, distance, km, route, trip, here, mix, pieces, season,
    sky, glow, night, now, clock, still, working, blocked, camped, sea, party, agent, kind, layers, tile, light, dim, clipped, veil,
    groundX, roadX, roadPerKm, farX, mapPerKm, fieldKm, room, partyAt, groundAt, landAt, edgeAt, stretch, paved, scroll, travel,
    hide: new Set(), ridges: [],
    // The broad river the road crosses on a bridge, if one is near (ride-cities.js), and whether a point is over it.
    river: null, overRiver: (delta) => !!scene.river && delta > scene.river.from && delta < scene.river.to };
  // Each smoke's plate, kept within the view and clear of the others'. `at` is the smoke's place, in points.
  const smokes = [];
  for (const s of [...signals.smokes ?? []].sort((a, b) => a.x - b.x)) {
    const w = Math.min(210, 24 + (s.name.length + 10)*6.4), left = Math.max(12, smokes.length ? smokes.at(-1).left + smokes.at(-1).w + 8 : 0, clamp(s.x)*width - w/2);
    smokes.push({ ...s, w, left });
  }
  for (let i = smokes.length - 1, edge = width - 12; i >= 0; edge = smokes[i--].left - 8) smokes[i].left = Math.max(0, Math.min(smokes[i].left, edge - smokes[i].w));
  for (const s of smokes) s.at = s.left + s.w/2;
  scene.signals = { ...signals, smokes };
  scene.weather = SKY.weatherAt(scene);
  for (const m of SCENERY) m.prepare?.(scene);
  const paint = (depth) => { for (const m of SCENERY) m[depth]?.(scene); };
  // Images keep their proportions in their box, so wide views repeat the sky. They enlarge the ridges a little too, but
  // no more than keeps the highest peak, at row 14 of 112, in the view.
  const skies = Math.ceil(span / 768) + 1, grow = Math.min(1.1, Math.max(1, span / 768));
  for (const [light, alpha] of [["day", 1], ["dusk", glow], ["night", night]])
    for (let i = 0; i < skies; i++) tile(`ride/sky-${light}`, (span - skies*768)/2 + i*768, 0, 768, 180, alpha, null, 1);
  const sunX = span * (sky.hour < 12 ? .28 : .72);
  tile("ride/sun", sunX-48, 35+glow*32-48, 96, 96, 1-night);
  paint("sky");
  veil(NIGHT, night*.57);
  shade = night*.57;
  paint("moon");
  // Each road's mountains sink to the plain past its towns, where the next road's rise; the two overlap there,
  // so one range gives way to the next. TAPER matches tools/ride_ridges.py.
  if (!sea) {
    const TAPER = 150;
    route.segs.forEach((g, j) => {
      const e = EDGES[g.edge], travel = Math.min(1500, Math.max(120, Math.round(e.km))), progress = (km - g.k0) / (g.k1 - g.k0);
      const left = (span - 768*grow)/2 - progress*travel*grow, from = left + (384 - TAPER)*grow, to = left + (384 + travel + TAPER)*grow;
      if (e.sea || allCoast(e) || to < 0 || from > span) return;
      const ridge = { edge: e, left, w: (768+travel)*grow, h: 112*grow, l: j ? from : -Infinity, r: j < route.segs.length - 1 ? to : Infinity };
      scene.ridges.push(ridge);
      clipped(ridge.l, ridge.r, 0, 112, (box) => tile(`ride/ridge-${e.a}-${e.b}`, left, 112 - 112*grow, ridge.w, ridge.h, 1, box));
    });
  }
  paint("far");
  // The valley hides the foot of the site. Its lowest horizon is at row
  // 83 in dunes, 102 in Persia and 106 elsewhere (180-unit canvas).
  const landmark = site?.mark;
  if (landmark && !sea && !scene.hide.has("landmark")) {
    const file = `ride/site-${landmark.key}`;
    const cliff = landmark.key === "bisotun";
    const w = cliff ? 230 : 128, h = cliff ? 80 : 64;
    const ground = landAt(site.delta), shown = groundAt(site.delta);
    const base = horizonOf(shown);
    // It stands on the horizon, so it never passes faster than the map's pace.
    const pace = Math.min(mapPerKm, unitsPerKm), x = span*.68 + (site.delta + drift/roadPerKm)*pace - w/2;
    tile(ground.biome === "snow" ? file+"-snow" : file, x, base-h, w, h);
    if (LIT_SITES.has(landmark.key)) light(file+"-lit", x, base-h, w, h, night);
  }
  plane("valley", scroll, [52, 180]);
  lastSand("valley");
  blend(MEET);
  // The river lies on the ground, so each part of it passes at the pace of its row.
  if (crossing && !scene.river && !WATERSIDE.has(groundAt(crossing.delta))) {
    const back = groundX(crossing.delta) - 145, front = roadX(crossing.delta) - 145, bends = [98];
    for (let y = MEET.rows[0]; y <= MEET.rows[1]; y++) bends.push(y);
    bends.push(136);
    for (let i = 1; i < bends.length; i++) {
      const [y0, y1] = [bends[i-1], bends[i]], share = roadPerKm > unitsPerKm ? (paceAt((y0 + y1)/2) - unitsPerKm) / (roadPerKm - unitsPerKm) : 0;
      const x = back + (front - back)*share;
      clipped(x, x + 290.6, y0, y1, (box) => tile("ride/river", x, 98, 290.6, 38, 1, box));
    }
  }
  // Away from the towns a farm or hamlet stands back from the road every so often, a little farther or nearer.
  if (!sea && !scene.hide.has("hamlets")) {
    const EVERY = fieldKm(18), way = (trip.path ?? []).join(">");
    for (let k = Math.floor((km - fieldKm(30)) / EVERY); k * EVERY < km + fieldKm(30); k++) {
      const roll = hash(`hamlet:${way}:${k}`), delta = k*EVERY + fieldKm((roll >>> 4) % 10) - km;
      if (roll % 10 < 4 || site && Math.abs(delta - site.delta) < room || crossing && Math.abs(delta - crossing.delta) < fieldKm(8) || scene.overRiver(delta)) continue;
      const land = landAt(delta);
      if (["dunes", "sand"].includes(groundAt(delta)) || WATERSIDE.has(groundAt(delta))) continue;
      const far = (roll >>> 8) % 3, size = [.85, 1, 1.2][far], foot = [110, 113, 116][far];
      TOWNS.farm(scene, TOWNS.housing(land), (roll >>> 12) % 3, delta, groundX(delta), foot, size);
    }
  }
  if (site && !landmark && !sea && !scene.hide.has("village") && ["city", "town", "port"].includes(site.kind) && !WATERSIDE.has(groundAt(site.delta))) {
    TOWNS.farm(scene, TOWNS.housing({ prev: site, next: site }), 0, site.delta, groundX(site.delta), 116, 1, 200, 75, "village");
  }
  paint("field");
  plane("road", travel, [112, 180]);
  const gap = scene.river ? [scene.river.l - 14, scene.river.r + 14] : undefined;
  blend(BANK, gap);
  lastSand("road");
  // Rows of trees, orchards and garden walls stand at the road's edge in settled country, outside the towns.
  if (!sea && !scene.hide.has("hamlets")) {
    const every = 360/roadPerKm, KINDS = ["canal", "orchard", "garden", "orchard"];
    for (let k = Math.floor((distance - 700/roadPerKm) / every); k*every < distance + 700/roadPerKm; k++) {
      const roll = hash(`side:${k}`), ahead = k*every + (roll >>> 6) % 100/400*every - distance, ground = groundAt(ahead);
      if (roll % 10 < 3 || !ground.startsWith("persia-") && !["fields", "steppe"].includes(ground) || TOWNS.housing(landAt(ahead)) === "yurts") continue;
      const x = roadX(ahead + partyAt);
      if (scene.towns.some((t) => Math.abs(t.g + ahead) < t.wall + 250/roadPerKm) || crossing && Math.abs(roadX(crossing.delta) - x) < 320
        || scene.river && x > scene.river.l - 150 && x < scene.river.r + 150) continue;
      TOWNS.grove(scene, KINDS[(roll >>> 14) % 4], ahead, x, 133);
    }
  }
  paint("verge");
  const sprite = (id, x, size, index) => {
    const pose = Math.floor(phase*2.5+index*.5) % 2;
    const frame = pose ? "b" : "a";
    const h = size*unit, w = h * SPRITES[id].w/SPRITES[id].h;
    const ground = 148 + index%2*3;
    if (!sea) layers.push(div().absolute().left((x-w*.6)*scale).top((ground-3)*scale)
      .w(w*scale).h(4*scale).rounded(100).bg(dim("#42263575")));
    tile(`${id}-${frame}-r`, x-w/2, ground-h-pose, w, h);
  };
  // A walking animal or person from its frame of the stride, standing on the ground line; its rope and banner points.
  const beast = (look, x, ground, f, size = 1, east = true) => {
    const k = WALK[look], u = unit*size, w = k.w*u, h = k.h*u;
    const left = x - (east ? k.ox : k.w - k.ox)*u, top = ground - k.oy*u;
    if (size === 1) layers.push(div().absolute().left((x - w*.3)*scale).top((ground - 2)*scale)
      .w(w*.6*scale).h(4*scale).rounded(100).bg(dim("#42263555")));
    tile(`ride/walk-${look}-${f < 0 ? "still" : f}${east ? "" : "-l"}`, left, top, w, h);
    const at = (name) => [left + (east ? k[name][0] : k.w - k[name][0])*u, top + k[name][1]*u];
    return { head: at("head"), tail: at("tail"), pole: at("pole"), top: at("top") };
  };
  // A traveller of history in their own art (ride-famous-art.js), or a walker of their kind where it has none yet.
  // pose: "walk" (f strides on), "still", "greet" or "farewell" (frame f), "glance", "sit" (frame f) or "mount". Returns
  // the point over their head, and draws those who travel with them (a guide, a dog, an entourage) alongside.
  const figure = (key, kind, pose, f, x, ground, east, size = .7) => {
    const a = FAMOUS_ART[key], u = unit*size, back = east ? 1 : -1;
    if (!a) {
      if (pose === "sit") { piece(kind === "monk" ? "camp-sitter-monk" : `camp-sitter${east ? "-r" : ""}`, x - 14*u, ground); return [x, ground - 40*u]; }
      if (pose === "mount") return [x, ground];
      return walker(LOOKS[kind], x, east, pose === "walk", ground).top;
    }
    const box = pose === "sit" ? a.sit : pose === "mount" ? a.mount : a;
    const stride = (art) => Math.floor(f * (a.stride / art.stride) * (art.frames ?? FRAMES) + 1e-6) % (art.frames ?? FRAMES);
    const name = pose === "walk" ? stride(a) : ["still", "glance", "mount"].includes(pose) ? pose : `${pose}-${f}`;
    const left = x - (east ? box.ox : box.w - box.ox)*u, top = ground - box.oy*u;
    for (const c of pose === "mount" ? [] : a.companions ?? []) {
      const cb = pose === "sit" ? c.sit ?? c : c, cx = x - back*(pose === "sit" ? box.w/2 + cb.w/2 + 4 : c.offset)*u;
      const cf = pose === "walk" ? `${c.id}-${stride(c)}` : pose === "sit" && c.sit ? `${c.id}-sit-${f % 2}` : `${c.id}-still`;
      tile(`ride/famous-${key}-${cf}${east ? "" : "-l"}`, cx - (east ? cb.ox : cb.w - cb.ox)*u, ground + (pose === "sit" ? 1 : 0) - cb.oy*u, cb.w*u, cb.h*u);
    }
    tile(`ride/famous-${key}-${name}${east ? "" : "-l"}`, left, top, box.w*u, box.h*u);
    return box === a ? [left + (east ? a.top[0] : a.w - a.top[0])*u, top + a.top[1]*u] : [x, top];
  };
  // A traveller of history's name, on a gold plate.
  const plate = (text, x, y) => {
    const w = Math.min(150, 18 + text.length*5.6);
    y = Math.max(y, 18/scale);
    layers.push(div().absolute().left(Math.round(x*scale - w/2)).top(Math.round(y*scale) - 16).w(w).h(15).rounded(3).border(1).border_color(dim(GOLD))
      .bg(dim("#4a3d1cf0")).flex().items_center().justify_center().font_family(SERIF).font_weight(700).text_size(10).text_color(dim("#ffd76a"))
      .child(div().truncate().child(`★ ${text}`)));
  };
  // A lead rope hangs from the follower's head to the back of the animal it follows, whichever way they face.
  const rope = (a, b, braided, size = 1) => {
    const [[ax, ay], [bx, by]] = a[0] <= b[0] ? [a, b] : [b, a];
    if (bx - ax <= 3) return;
    const u = unit*size, sag = 5*u, left = ax - 2, top = Math.min(ay, by) - 2, w = bx - ax + 4, h = Math.abs(by - ay) + sag + 4;
    const pts = Array.from({ length: 9 }, (_, i) => {
      const t = i/8;
      return [(ax + (bx - ax)*t - left)*scale, (ay + (by - ay)*t + sag*4*t*(1 - t) - top)*scale];
    });
    for (const [width, color] of braided ? [[2.6, "#391e22"], [1.2, "#e7ac59"]] : [[1.6, "#583425"]])
      layers.push(globalThis.window.paint_path(PathBuilder.stroke(width*u*scale/2).add_polygon(pts, false).build(), dim(color))
        .absolute().left(left*scale).top(top*scale).w(w*scale).h(h*scale));
  };
  const wind = scene.weather.wind, lamps = [];
  const damp = ["rain", "storm", "snow"].includes(scene.weather.kind) && scene.weather.amount > .1;
  const dusty = working && !damp && biome !== "snow" && biome !== "fields" && here.terrain !== "lagoon" && !scene.overRiver(partyAt);
  const cold = season === "winter" || biome === "snow" || biome === "alpine" || night > .5 && altitude > 1500;
  // The banner, in the space's colour, streams away from the wind and ripples faster in a strong one; in still air it
  // trails behind. The rate goes in steps, as a rate that follows the wind jumps the ripple. (px, py) is the hand or
  // the foot of the pole; k scales it.
  const flag = (px, py, k) => {
    const east = wind > .4, wave = still ? 0 : Math.floor(clock * (Math.abs(wind) > .5 ? 7 : 4.5)) % FLAG.waves;
    tile(`ride/pennant-b${banner ?? 0}-${wave}${east ? "" : "-l"}`, px - (east ? FLAG.pole : FLAG.w - FLAG.pole)*k, py - (FLAG.h - .8)*k, FLAG.w*k, FLAG.h*k);
  };
  // Dust raised at x, on the road's row y. It stays over the road where it was raised, as they go on without it.
  const dust = (what, x, y, u) => {
    const [w, h] = DUST[what], colour = here.terrain === "dunes" || glow > .3 ? "gold" : biome === "alpine" ? "grey" : "pale";
    const gone = travel / u % DUST.span, f = Math.floor(gone / DUST.every);
    tile(`ride/dust-${what}-${colour}-${f}`, x - (w - 8 + gone - f*DUST.every)*u, y - (h - 1.8)*u, w*u, h*u, DRIEST.has(here.terrain) ? 1 : .8);
  };
  // In the cold, breath shows at the mouth now and then.
  const breath = (x, y, i, k = unit) => {
    if (!cold || still) return;
    const t = (clock + i*.9) % 3;
    if (t < 1.2) tile(`ride/party-breath-${t < .6 ? 0 : 1}`, x + (1 + t*3)*k, y - (3 + t*2)*k, (t < .6 ? 8 : 11)*k, (t < .6 ? 5 : 6.5)*k, .8 - t*.4);
  };
  // After dark the leader carries a torch; its light is drawn over the dark.
  const torch = (x, y, k = unit) => {
    if (night < .35) return;
    tile(`ride/party-torch-${still ? 0 : Math.floor(clock*2) % 2}`, x - 3.6*k, y - 17.6*k, 7.2*k, 17.6*k);
    lamps.push({ x, y: y - 14*k, r: 60*k });
  };
  // In sand and snow the road keeps the party's tracks up to its leader, fading behind it; they move with the road.
  const soft = () => ["sand", "dunes", "coast"].includes(groundAt(0)) ? "sand" : landAt(0).biome === "snow" || groundAt(0) === "lake-ice" ? "snow" : null;
  const tracks = (front) => {
    const ground = !sea && soft();
    if (!ground || front <= 0) return;
    const shift = travel % 383;
    [[0, .3, .3], [.3, .6, .55], [.6, 1, .8]].forEach(([a, b, o]) => clipped(front * a, front * b, 144, 156, (box) => {
      for (let x = -shift; x < span; x += 383) tile(`ride/party-tracks-${ground}`, x, 145, 384, 10, o, box);
    }));
  };
  // Where the road fords a river, the party wades through shallow water that catches the sky.
  const inTown = ["gate", "streets"].includes(scene.town?.stage);
  const ford = crossing && !sea && !inTown && !scene.river && Math.abs(roadX(crossing.delta) - lead) < 260*unit ? roadX(crossing.delta) : null;
  const ripples = () => {
    if (ford == null) return;
    const f = still ? 0 : Math.floor(clock) % 2;
    for (const dx of [-70, 10]) tile(`ride/party-ripple-${f}`, ford + dx*unit, 150, 60*unit, 7*unit, .7);
  };
  // Goods from the trades lashed on behind, two by two, and keepsakes from the travellers of history hung along the side.
  const SIZES = { bale: [16, 8], sack: [11, 10], crate: [12, 10], jar: [8, 11] };
  const lashed = (x, foot, k) => (goods.cargo ?? []).slice(0, 4).forEach((g, i) => {
    const name = wareOf(g), [w, h] = SIZES[name.split("-")[2]];
    tile(`ride/${name}`, x - (i % 2 ? w*.85 : 0)*k, foot - h*k - Math.floor(i/2)*8*k, w*k, h*k);
  });
  const charms = (x, y, k) => (goods.keepsakes ?? []).slice(0, 6).forEach((key, i) =>
    tile(`keepsake-${key}.svg`, x + i*8*k, y, 6.5*k, 6.5*k));
  // Now and then a scout rides back from ahead with a letter, hands it over beside the leader, and rides off again.
  const messenger = (front) => {
    if (still || !working || sea) return;
    const PERIOD = 300000, slot = Math.floor(now / PERIOD), t = (now - slot*PERIOD) / 1000;
    if (t > 80 || hash(`letter:${(trip.path ?? []).join(">")}:${slot}`) % 3) return;
    const look = WALK["horse-rider-v4"] ? "horse-rider-v4" : "horse-rider", trot = Math.floor(clock*5) % framesOf(look), near = front + 70*unit, enter = span + 60;
    const [x, east, f] = t < 40 ? [enter - (enter - near) * t/40, false, trot] : t < 46 ? [near, true, STILL] : [near + (t - 46)*18, true, trot];
    const b = beast(look, x, 141, f, .82, east);
    if (t < 43) tile("ride/party-letter", b.pole[0] - 4*unit, b.pole[1] - 3*unit, 8*unit, 4.5*unit);
  };
  // Two scouts riding side by side talk a while, taking turns.
  const chatting = (pair) => !still && working && (Math.floor(clock / 9) + pair*2) % 5 === 0;
  // Now and then a branch of a roadside tree reaches over the top of the picture, passing faster than the road.
  const branches = () => {
    if (sea || inTown || !(["fields", "steppe", "alpine"].includes(biome) || here.terrain.startsWith("persia-"))) return;
    const near = NEARER + .35, EVERY = 6*mapPerKm/roadPerKm;
    for (let k = Math.floor((distance - 30) / EVERY); k*EVERY < distance + 30; k++) {
      const roll = hash(`branch:${k}`);
      if (roll % 8) continue;
      const x = lead + (k*EVERY - distance) * roadPerKm * near, size = .9 + (roll >>> 4) % 4 * .1;
      const k3 = (roll >>> 8) % 3;
      if (scene.river && x + 170*size > scene.river.l && x < scene.river.r) continue;
      tile(`ride/party-branch-${k3}-${season}`, x, -[8, 5, 12][k3] - (roll >>> 12) % 5, 170*size, 64*size);
    }
  };
  // Others on this stretch walk the far lane. Agents stand at their real distance. The road's caravans and the
  // traveller of history move too fast for a walk at this scale, so they pass at walking pace when the map has them pass.
  const walker = (look, x, east, moving, ground = 137) => {
    const f = moving ? Math.floor(clock / TICK) % framesOf(look) : STILL;
    return beast(look, x, ground, f, .7, east);
  };
  // A caravan of animals roped head to tail, led on foot by a guide or a monk holding the first one's rope.
  const caravan = (who, x, east, count, moving) => {
    const back = east ? -1 : 1, horse = who.endsWith("horse"), gap = (horse ? 80 : 92)*.7*unit;
    const train = [];
    for (let i = count-1; i > 0; i--) train.push(walker(LOOKS[horse ? "packhorse" : "packcamel"], x + back*i*gap, east, moving));
    const head = walker(LOOKS[who], x, east, moving);
    [...train, head].forEach((b, i, all) => { if (i) rope(all[i-1].head, b.tail, horse, .7); });
    if (who === "monk") return head.top[1];
    const guide = walker("guide", head.head[0] - back*26*.7*unit, east, moving, 139);
    rope(head.head, guide.head, horse, .7);
    return head.top[1];
  };
  const passing = (since, east) => {
    // They walk at .7 of the party's size, so at .7 of its pace.
    const walk = .7 * stride / (ticks*TICK);
    return lead + ((east ? walk : -walk) - roadPerKm*rate) * since;
  };
  const roadfolk = () => {
    if (!edge) return;
    const x0 = fraction*edge.km, ahead = here.rev ? -1 : 1, seen = (x) => x > -120 && x < span+120;
    let behind = 0;
    for (const o of company) {
      const l = o.trip && landscape(o.trip, season);
      if (!l || l.edge !== edge) continue;
      const delta = (l.fraction*edge.km - x0) * ahead;
      const x = Math.abs(delta) < 1 ? lead - (250 + 130*behind++)*unit : roadX(delta);
      if (!seen(x)) continue;
      const moving = o.status === "working", top = caravan(o.kind === "monk" ? "monk" : `hero-${o.kind}`, x, l.rev === here.rev,
        o.kind === "monk" ? 1 : 2, moving && !still);
      if (!moving && o.status !== "blocked") tile("tent", x+30*unit, 137-34*unit, 46*unit, 34*unit);
      if (said.has(o.address)) talk.push({ id: `ride-say-${o.address}`, text: said.get(o.address), x, y: top - 3 });
    }
    // A camp redraws every few seconds, too seldom for anyone to walk past it.
    if (still || !working) return;
    // The seconds since the mover's line along its route crossed this point, nearest of three laps or rides.
    const onRoute = (route) => {
      const g = route.segs.find((q) => EDGES[q.edge] === edge);
      return g && { d: (g.k0 + (g.rev ? edge.km - x0 : x0)) / route.km, dir: ahead * (g.rev ? -1 : 1) };
    };
    const classic = onRoute(CLASSIC_ROUTE);
    if (classic) NPCS.forEach((n, i) => {
      const t = (n.dir > 0 ? classic.d - n.from : n.to - classic.d) / (n.to - n.from);
      if (t < 0 || t > 1) return;
      const lap = Math.floor(now / n.period + n.phase);
      const since = [lap-1, lap, lap+1].map((L) => (now - (L + t - n.phase) * n.period) / 1000)
        .reduce((a, b) => Math.abs(b) < Math.abs(a) ? b : a);
      const east = n.dir === classic.dir, x = passing(since, east);
      if (!seen(x)) return;
      const top = caravan(n.kind, x, east, n.train, true);
      if (said.has(`npc:${i}`)) talk.push({ id: `ride-say-npc-${i}`, text: said.get(`npc:${i}`), x, y: top - 3 });
    });
    for (const v of visits) {
      const famous = v.who.key !== companion?.key && onRoute(v.route);
      if (!famous) continue;
      const east = famous.dir > 0, x = passing((now - v.timeAt(famous.d)) / 1000, east), me = `famous:${v.who.key}`;
      if (!seen(x)) continue;
      const top = figure(v.who.key, v.who.kind, "walk", clock / TICK / FRAMES, x, 137, east)[1];
      if (said.has(me)) talk.push({ id: `ride-say-${me}`, text: said.get(me), x, y: top - 3, gold: true });
    }
    // Townsfolk, innkeepers, herders and ferrymen speaking with this traveller come to the roadside.
    for (const t of talks) {
      if (!t.lines.some(([who]) => who === agent.address)) continue;
      for (const [who] of t.lines) {
        if (!said.has(who) || !/^(stop|inn|herd|bridge):/.test(who)) continue;
        const spot = who.startsWith("bridge:") && crossing ? roadX(crossing.delta) : site ? roadX(site.delta) - 40 : lead + 170*unit;
        const x = Math.max(lead + 90*unit, Math.min(span - 20, spot)), town = here.site ?? here.next ?? here.prev;
        const top = TOWNS.local(scene, TOWNS.localOf(town ? TOWNS.lookOf(town) : "persia", hash(who)), x, 139, .7, false, FRAMES);
        talk.push({ id: `ride-say-${who}`, text: said.get(who), x, y: top - 3 });
      }
    }
  };
  // A small name over a member of the party, gold for the one being followed.
  const label = (m, x, y, text = m.name) => {
    const w = Math.min(130, 14 + text.length*5.6);
    layers.push(div().absolute().left(Math.round((x*scale) - w/2)).top(Math.round(y*scale) - 16).w(w).h(15).rounded(3).border(1)
      .border_color(dim(m.address === agent.address ? GOLD : m.role === "error" || m.role === "waiting" ? "#e8603f" : BRONZE))
      .bg(dim(m.address === agent.address ? PARCH : "#15192ed8")).flex().items_center().justify_center()
      .font_family(SERIF).font_weight(700).text_size(10).text_color(dim(m.address === agent.address ? INK : PARCH)).child(div().truncate().child(text)));
  };
  // One who needs you, on foot with a pennant raised: amber while it waits for your word, black where its work failed.
  const signal = (m, x, ground, f, size = 1) => {
    const body = beast("guide", x, ground, f, size), k = .9*unit*size, [px, py] = body.pole;
    tile(`ride/signal-${m.role === "error" ? "error" : "wait"}-${Math.floor(clock*1.5) % 2}`, px - 36*k, py - 40*k, 40*k, 58*k);
    label(m, px - 16*k, py - 42*k);
    if (said.has(m.address)) talk.push({ id: `ride-say-${m.address}`, text: said.get(m.address), x: px - 16*k, y: py - 60*k });
    return body;
  };
  // The helpers: a pack animal each, laden while it works and unladen once its work is delivered; at sea a boat each,
  // its rower pulling while it works. One that needs you raises a pennant.
  const crew = helpers.slice(0, HELD);
  const pennant = (h, [px, py], k) => {
    if (h.status === "blocked") tile(`ride/signal-wait-${still ? 0 : Math.floor(clock*1.5) % 2}`, px - 36*k, py - 40*k, 40*k, 58*k);
  };
  const plateOver = (tops) => {
    const seen = tops.filter(([x]) => x > 0 && x < span);
    if (!seen.length) return;
    const half = (Math.min(130, 14 + helperTally(helpers).length*5.6)/2 + 6)/scale;
    const x = Math.max(half, Math.min(span - half, seen.reduce((sum, t) => sum + t[0], 0) / seen.length));
    label({ address: "" }, x, Math.min(...seen.map((t) => t[1])) - 4, helperTally(helpers));
  };
  const looks = (h) => `${kind === "horse" ? "horse" : "camel"}-${h.status === "working" ? "pack" : "bare"}`;
  // On the road they keep to the far lane beside the wagon, roped head to tail and led by a drover on foot.
  const packTrain = (front, ground, f, shore = -Infinity) => {
    if (!crew.length) return;
    const size = .72, u = unit*size, tops = [];
    let x = front, ahead = null, first = null;
    for (const [j, h] of crew.entries()) {
      const look = looks(h), k = WALK[look];
      if (ahead) x = ahead[0] - (k.head[0] - k.ox)*u - 4*unit;
      if (x - k.ox*u < shore) break;
      const b = beast(look, x, ground + (j % 2)*1.5, f(j, look), size);
      if (ahead) rope(b.head, ahead, kind === "horse", size);
      pennant(h, b.pole, .6*unit);
      tops.push(b.top);
      first ??= b;
      ahead = b.tail;
    }
    if (!first) return;
    const drover = beast("guide", first.head[0] + 20*u, ground + 2, f(crew.length, "guide"), size);
    rope(first.head, drover.head, kind === "horse", size);
    plateOver(tops);
  };
  // At camp they stand tethered in a row behind the couched animals, facing the fire.
  const tethered = (x0, ground, size) => {
    const tops = [];
    crew.forEach((h, j) => {
      const b = beast(looks(h), x0 + j*48*unit*size, ground - (j % 2)*2, STILL, size);
      pennant(h, b.pole, .6*unit);
      tops.push(b.top);
    });
    plateOver(tops);
  };
  const towed = (tail, keel) => {
    const size = .9, u = unit*size, k = WALK.skiff, tops = [];
    crew.forEach((h, j) => {
      const rowing = h.status === "working" && !still, bob = still ? 0 : Math.sin(clock*1.3 + j*1.7)*1.2;
      const b = beast("skiff", tail[0] - (k.head[0] - k.ox)*u - 24*unit, keel + bob, rowing ? Math.floor(clock*4 + j*5) % framesOf("skiff") : STILL, size);
      rope(b.head, tail, false, size);
      pennant(h, b.pole, .6*unit);
      tops.push(b.top);
      tail = b.tail;
    });
    plateOver(tops);
  };
  // The messenger on a helper's errand rides off ahead of the party, or rides back to it and says the work is done;
  // at sea a boat rows. `front` is the head of the party, `keel` the waterline at sea.
  const errand = (front, keel = 166) => errands(helpers, now).forEach(({ h, way, t }, n) => {
    const near = front + (60 + n*80)*unit, gone = span + 80, back = way === "back";
    const there = still ? 0 : back ? 1 - Math.min(1, t / .7) : t, moving = !still && (!back || t < .7);
    const x = near + (gone - near)*there, east = !back;
    const look = sea ? "skiff" : WALK["horse-rider-v4"] ? "horse-rider-v4" : "horse-rider";
    const f = moving ? Math.floor(clock*(sea ? 4 : 5)) % framesOf(look) : STILL;
    const b = beast(look, x, sea ? keel - n*6 : 141 - n*4, f, .82, east);
    if (back ? t >= .55 || still : t < .45) talk.push({ id: `ride-say-errand-${h.address}`, x: b.top[0], y: b.top[1] - 4,
      text: back ? `${h.name} is done!` : `Off with ${h.name}!` });
  });
  // The party on the road. Scouts ride ahead in two lanes, the first under the banner; the wagon follows, drawn by
  // a pack animal, with those resting in it; those who need you walk beside it. Who starts work comes up from the
  // wagon, and who stops falls back to it, over SHIFT; a still view shows them where they end up.
  const riding = () => {
    const u = unit, draft = kind === "horse" ? "horse-pack" : "camel-pack", members = party.members;
    const frame = (i, look) => working ? gait(look, (step + i*ticks/4) * (leader.stride / WALK[look].stride)) : STILL;
    const eased = (since) => {
      const t = still || since == null ? 1 : Math.max(0, Math.min(1, (now - since) / SHIFT));
      return t * t * (3 - 2*t);
    };
    // Near a shore the party keeps to the land: riders ahead stop short of the water, and after a landing the wagon
    // waits clear of it behind them.
    const sea = pieces.filter((q) => !q.step && q.land.biome === "sea");
    const ahead = sea.find((q) => q.from > 0), astern = sea.filter((q) => q.to <= 0).at(-1);
    const front = ahead ? lead + ahead.from*roadPerKm - 70*u : Infinity, back = astern ? lead + astern.to*roadPerKm + 70*u : -Infinity;
    const W = WALK.wagon, D = WALK[draft];
    const wagonX = Math.max(lead - 175*u, back + W.ox*u), slot = (i) => lead + 40*u + Math.floor(i/2)*85*u + (i % 2)*42*u;
    const scouts = members.filter((m) => m.role === "scout"), shown = scouts.slice(0, SHOWN);
    const ashore = (x, rank) => Math.min(x, front - rank*30*u);
    const leaving = members.filter((m) => m.role === "resting" && now - (m.since ?? -Infinity) < SHIFT && !still)
      .map((m, k) => ({ m, x: ashore(slot(scouts.length + k) + (wagonX - slot(scouts.length + k)) * eased(m.since), 0), far: (scouts.length + k) % 2 }));
    const riders = shown.map((m, i) => ({ m, i, far: i % 2,
      x: ashore(wagonX + 60*u + (slot(i) - wagonX - 60*u) * eased(m.since), shown.length - 1 - i) }));
    const ride = ({ m, i = 9, far, x }, n) => {
      const look = riderOf(m.kind, m.address), k = far ? .82 : 1;
      const b = beast(look, x, far ? 141 : 150, frame(n, look), k);
      if (i === 0 && m.kind !== "monk") flag(b.pole[0], b.pole[1], u*k);
      if (i === (shown.length > 2 ? 2 : 0)) torch(b.top[0] + 10*u*k, b.top[1] + 14*u*k, 1.25*u*k);
      if (i < 3) breath(b.head[0], b.head[1], i, u*k);
      label(m, b.top[0], b.top[1] - 4);
      const pair = Math.floor(i/2);
      if (i < 8 && chatting(pair) && Math.floor(clock/3) % 2 === i % 2 && shown[i ^ 1]) {
        const w = Math.min(130, 14 + m.name.length*5.6)/scale;
        tile(`ride/party-talk-${Math.floor(clock*.8) % 2}`, b.top[0] + w/2 + 1, b.top[1] - 4 - 15/scale, 13*u, 10*u);
      }
      if (said.has(m.address)) talk.push({ id: `ride-say-${m.address}`, text: said.get(m.address), x: b.top[0], y: b.top[1] - 20 });
      return b;
    };
    tracks((riders.length ? Math.max(...riders.map((r) => r.x)) : wagonX) + 20*u);
    if (ford != null) tile("ride/party-ford", ford - 120*u, 141, 240*u, 16*u, .9);
    messenger(riders.length ? Math.max(...riders.map((r) => r.x)) : wagonX);
    errand(riders.length ? Math.max(...riders.map((r) => r.x)) : wagonX);
    [...riders, ...leaving].filter((r) => r.far).forEach((r, n) => ride(r, n + 4));
    packTrain(wagonX + 90*u, 139, (j, look) => frame(6 + j, look), back);
    const shafts = wagonX + (W.head[0] - W.ox)*u;
    const animal = beast(draft, shafts - (D.tail[0] - D.ox)*u - 4*u, 149, frame(1, draft));
    if (dusty) dust("hoof", animal.tail[0] + 4*u, 150, u), dust("hoof", wagonX + 18*u, 152, u);
    const wagon = beast("wagon", wagonX, 152, frame(2, "wagon"));
    if (dusty) dust("wheel", wagonX - 17*u, 153, u);
    const [bx, by] = [wagonX - W.ox*u, 152 - W.oy*u];
    lashed(bx + 2*u, by + 33*u, u);
    charms(bx + 24*u, by + 34*u, u);
    breath(animal.head[0], animal.head[1], 3);
    if (night > .35) lamps.push({ x: wagon.head[0] - 8*u, y: wagon.top[1] + 6*u, r: 45*u });
    const resting = members.filter((m) => m.role === "resting"), mine = resting.find((m) => m.address === agent.address);
    if (resting.length) label(mine ?? resting[0], wagon.top[0], wagon.top[1] - 4,
      mine ? `${mine.name}${resting.length > 1 ? ` and ${resting.length - 1} resting` : " resting"}` : `${resting.length} resting`);
    for (const m of resting) if (said.has(m.address)) talk.push({ id: `ride-say-${m.address}`, text: said.get(m.address), x: wagon.top[0], y: wagon.top[1] - 20 });
    members.filter((m) => m.role === "waiting" || m.role === "error").slice(0, 3)
      .forEach((m, j) => signal(m, Math.max(back, wagonX - (62 + j*36)*u), 156, frame(5 + j, "guide")));
    let top = wagon.top[1];
    if (companion) alongside(Math.min(span - 60*u, (riders.length ? Math.max(...riders.map((r) => r.x)) : lead) + 105*u), u);
    [...riders, ...leaving].filter((r) => !r.far).forEach((r, n) => { const b = ride(r, n); if (r.i === 0) top = b.top[1]; });
    if (scouts.length > SHOWN) label({ address: "" }, Math.min(span - 40, slot(SHOWN - 1) + 60*u), 112, `+${scouts.length - SHOWN} more`);
    ripples();
    return top;
  };
  // A traveller of history riding with the party, in the far lane beside it: a greeting as they fall in, and after they
  // part, a farewell as they ride on ahead.
  const alongside = (x0, u) => {
    const a = FAMOUS_ART[companion.key], gone = companion.parting != null ? (now - companion.parting) / 1000 : null;
    const greeting = gone == null && !still && now - companion.since < 4000;
    const pose = greeting ? "greet" : gone != null && gone < 3 ? "farewell" : working || gone != null ? "walk" : "still";
    const f = pose === "greet" ? Math.floor((now - companion.since) / 500) % 4 : pose === "farewell" ? Math.floor(gone*2) % 2
      : pose === "walk" ? step / ticks * (leader.stride / (a?.stride ?? leader.stride)) : 0;
    const x = x0 + (gone ?? 0)*30*u, [tx, ty] = figure(companion.key, companion.kind, pose, f, x, 150, true, 1);
    plate(companion.name, tx, ty - 4);
    const me = `famous:${companion.key}`;
    if (said.has(me)) talk.push({ id: `ride-say-${me}`, text: said.get(me), x: tx, y: ty - 20, gold: true });
  };
  // At sea the party is aboard one dhow, never camped: under sail while anyone works, at anchor with the sail furled
  // while nobody does. Those working stand on deck as its crew, those resting sit aft as passengers, and those
  // who need you stand at the bow under their pennants.
  const sailing = () => {
    const u = unit, set = working, members = party.members, [w, h] = CAMP[set ? "ship-sail" : "ship-anchored"];
    const mid = lead + 20*u, keel = 168 + Math.sin(clock*1.3)*(set ? 1.2 : .5), deck = keel - 40*u;
    towed([mid - w/2*u + 4*u, keel - 22*u], keel - 2);
    errand(mid + w/2*u, keel - 2);
    tile(`ride/${set ? "ship-sail" : "ship-anchored"}`, mid - w/2*u, keel - h*u, w*u, h*u);
    const at = (m) => mid + m*26.4*u;
    const crew = members.filter((m) => m.role === "scout"), aboard = members.filter((m) => m.role === "resting");
    const flagged = members.filter((m) => m.role === "waiting" || m.role === "error");
    aboard.slice(0, 3).forEach((m, i) => {
      const [sw] = CAMP["camp-sitter"], x = at(-2.7 + i*.55);
      tile(`ride/${m.kind === "monk" ? "camp-sitter-monk" : "camp-sitter"}-r`, x - sw*.3*u, deck - CAMP["camp-sitter"][1]*.6*u + 4*u, sw*.6*u, CAMP["camp-sitter"][1]*.6*u);
    });
    if (aboard.length) label(aboard.find((m) => m.address === agent.address) ?? aboard[0], at(-2.2), deck - 30*u,
      aboard.length > 1 ? `${aboard.length} resting` : aboard[0].name);
    for (const m of aboard) if (said.has(m.address)) talk.push({ id: `ride-say-${m.address}`, text: said.get(m.address), x: at(-2.2), y: deck - 46*u });
    // The crew pace the deck while the ship sails, each a step apart.
    const spots = [-.9, .3, 1.4, -1.6, 2.0];
    crew.slice(0, spots.length).forEach((m, i) => {
      const f = set ? gait("guide", step/2 + i*ticks/4) : STILL;
      const b = beast("guide", at(spots[i]), deck + 2*u, f, .78);
      label(m, b.top[0], b.top[1] - 4);
      if (said.has(m.address)) talk.push({ id: `ride-say-${m.address}`, text: said.get(m.address), x: b.top[0], y: b.top[1] - 20 });
    });
    if (crew.length > spots.length) label({ address: "" }, at(2.6), deck - 70*u, `+${crew.length - spots.length} crew`);
    flagged.slice(0, 2).forEach((m, j) => signal(m, at(2.55 - j*.5), deck + 2*u, STILL, .78));
    return deck - 60*u;
  };
  const talk = [];
  if (!sea && !scene.hide.has("roadfolk")) roadfolk();
  // A night's camp: the animals couched or grazing unsaddled, the goods off their backs, the traveller at the fire.
  // The camp spans about 560 units, so a narrow view draws it smaller rather than cutting it off.
  const cu = Math.min(unit, span/560), fireX = lead + 100*cu, seat = { x: lead + 50*cu, y: 148 - 30*cu };
  // A camp piece at its own size, its left edge at x and its foot on the ground; facing pieces end in -r when facing right.
  const piece = (name, x, foot = 148) => {
    const [w, h] = CAMP[name.replace(/-r$|-\d$/, "")];
    tile(`ride/${name}`, x, foot - h*cu, w*cu, h*cu);
    return w*cu;
  };
  // A party's camp goes up by stages after the halt: at first the animals stand where they stopped and everyone is
  // on foot, then the fire is lit and they sit round it, then the tents go up and the animals are unloaded, and
  // at last the camp is settled with its lantern and cooking pot. A traveller alone always has the settled camp.
  const at = STAGES.indexOf(party ? party.stage : "settled");
  const pitch = () => {
    const roll = hash(`${agent.address}:${Math.round(distance)}`), u = cu, g = 148, size = cu / unit;
    const felt = ["tarim", "gobi", "sogdiana", "pamir", "tibet"].includes(next.land);
    // The wagon stands where it stopped; once the camp is up it is drawn back out of the way, behind the fire.
    tethered(lead - 250*u, g - 16, .62*size);
    if (party) beast("wagon", lead + (at >= 2 ? 30 : 175)*u, at >= 2 ? g - 24 : g + 2, STILL, size * (at >= 2 ? .7 : 1));
    if (at >= 2) {
      const home = piece(felt ? "camp-yurt" : "camp-tent", lead + 140*u, g - 4);
      if (kind !== "monk" && at >= 3) flag(lead + 140*u + home + 80*u, g - 5.4*u, 1.29*u);
    }
    if (at >= 3) piece("camp-lantern", lead + 126*u);
    const couched = kind === "horse" ? "camp-horse" : "camp-camel", standing = kind === "horse" ? "horse-pack" : "camel-pack";
    if (at >= 2) {
      piece(`${couched}-r`, lead - 255*u);
      piece(`${couched}${roll % 2 ? "" : "-r"}`, lead - 170*u, g + 3);
      if (kind !== "monk") piece(`${couched}-lead`, lead - 90*u, g + 1);
      piece("camp-bags", lead - 8*u, g + 2);
    } else {
      beast(standing, lead - 230*u, g - 4, STILL, size*.9);
      beast(standing, lead - 140*u, g + 1, STILL, size);
    }
    if (at >= 1) piece("camp-rug", lead + 30*u, g + 5);
    // Who is in camp: those that need you stand under their pennants, the rest sit at the fire once it is lit.
    const members = party ? party.members : [{ address: agent.address, name, kind, role: "resting" }];
    const flagged = members.filter((m) => m.role === "waiting" || m.role === "error").slice(0, 3);
    const seated = members.filter((m) => !flagged.includes(m)).slice(0, at >= 1 ? 4 : 3);
    const friends = ["camp-sitter-lute", "camp-sitter-tea", ...(kind === "monk" ? [] : ["camp-sitter-monk"])];
    // A traveller of history keeping company takes the place across the fire.
    const seats = companion && companion.parting == null ? [72, 176, 202] : [124, 72, 168];
    if (at >= 1) seated.forEach((m, i) => {
      if (i === 0) piece(m.kind === "monk" ? "camp-sitter-monk-r" : "camp-sitter-r", seat.x - 14*u, g + 2);
      else piece(friends[(roll + i) % friends.length], lead + seats[i - 1]*u, g + 2 + (i === 2 ? 3 : 0));
      if (party) label(m, i ? lead + seats[i - 1]*u + 14*u : seat.x, g + 22*u);
    });
    if (companion) guest(u, g, size, at);
    // Standing about at the halt, before the fire is lit, each now and then waves, stretches or looks round.
    if (at === 0) seated.forEach((m, i) => {
      const gesture = ["idle", "wave", "idle", "reach"][(Math.floor(clock / 8) + i*3) % 4], [w, h] = CAMP[`stand-${gesture}`] ?? CAMP["camp-sitter"];
      const x = lead - 70*u + i*34*u;
      if (CAMP[`stand-${gesture}`]) piece(`stand-${gesture}-r`, x - w*cu/2, g + 3);
      else beast("guide", x, g + 3, STILL, size);
      if (party) label(m, x, g + 3 - h*cu - 4);
    });
    flagged.forEach((m, i) => signal(m, lead - (at >= 1 ? 40 : 170)*u - i*34*u, g + 4, STILL, size));
    errand(lead + 150*u);
    if (at >= 3) piece("camp-pot", fireX - 13.5*u, g + 2);
    if (at >= 1 && sky.night < .5 && biome !== "snow") for (let i = 0; i < 3; i++) {
      const drift = (clock*3 + i*9) % 27;
      tile("smoke.svg", fireX - 4*u + drift*(wind < -.15 ? -.6 : .6 + wind*.6)*u, g - (34 + drift*1.6)*u,
        (7 + drift*.3)*u, (7 + drift*.3)*u, .55 - drift/60);
    }
    if (at >= 2 && sky.night < .5) for (let i = 0; i < 3; i++) {
      const x = span*(.15 + ((roll >>> (i*4)) % 60)/100), y = 26 + ((roll >>> (i*5)) % 30);
      tile(`${biome === "dunes" ? "vulture" : "bird"}-${(Math.floor(clock*2) + i) % 2 ? "a" : "b"}.svg`, x, y, 9*u, 6*u);
    }
  };
  // A traveller of history at the party's camp: across the fire once it is lit, their mount standing behind; at a halt,
  // standing by, looking round now and then. After they part, they ride on ahead, waving.
  const guest = (u, g, size, at) => {
    const a = FAMOUS_ART[companion.key], gone = companion.parting != null ? (now - companion.parting) / 1000 : null;
    let top;
    if (gone != null) top = figure(companion.key, companion.kind, gone < 3 ? "farewell" : "walk", gone < 3 ? Math.floor(gone*2) % 2
      : clock / TICK / FRAMES, lead + 210*u + gone*30*u, g + 2, true, size);
    else if (at >= 1) {
      if (a?.mounted) figure(companion.key, companion.kind, "mount", 0, lead + 272*u, g + 6, false, size*.85);
      top = figure(companion.key, companion.kind, "sit", Math.floor(clock / 5) % 2, fireX + 40*u, g + 2, false, size);
    } else {
      const t = now - companion.since, pose = !still && t < 4000 ? "greet" : !still && Math.floor(clock) % 30 < 2 ? "glance" : "still";
      top = figure(companion.key, companion.kind, pose, Math.floor(t / 500) % 4, lead + 60*u, g + 2, false, size);
    }
    plate(companion.name, top[0], top[1] - 4);
    const me = `famous:${companion.key}`;
    if (said.has(me)) talk.push({ id: `ride-say-${me}`, text: said.get(me), x: top[0], y: top[1] - 20, gold: true });
  };
  // Firelight, the lantern and fireflies are drawn over the dark.
  const lights = () => {
    if (at < 1) return;
    const u = cu, g = 148, warm = Math.max(night, glow*.5);
    if (warm > .05) {
      for (const [size, alpha] of [[300, .7], [150, 1]])
        layers.push(drawing("glow.svg").absolute().left((fireX - size/2*u)*scale).top((g - 12 - size/2*u)*scale)
          .w(size*u*scale).h(size*u*scale).opacity(warm*alpha));
      if (at >= 3) layers.push(drawing("glow.svg").absolute().left((lead + 110*u)*scale).top((g - 85*u)*scale).w(64*u*scale).h(64*u*scale).opacity(warm));
    }
    piece(`camp-fire-${Math.floor(clock*3) % 2}`, fireX - 14*u, g + 3);
    if (night > .5 && ["fields", "steppe"].includes(biome) && season !== "winter") for (let i = 0; i < 7; i++) {
      const roll = hash(`fly${i}:${Math.floor(clock/3)}`);
      layers.push(drawing("firefly.svg").absolute().left((lead - 300*u + (roll % 560)*u)*scale)
        .top((96 + (roll >>> 10) % 44)*scale).w(10*scale).h(10*scale).opacity(.5 + (roll % 5)/10));
    }
  };
  let leadTop = 144 - 84*unit;
  if (sea && party) leadTop = sailing();
  else if (sea) {
    const w = 84*unit*SPRITES.felucca.w/SPRITES.felucca.h;
    towed([lead - w/2 + 6*unit, 132], 150);
    errand(lead + w/2, 150);
    sprite("felucca", lead, 84, 0);
  }
  else if (camped) pitch();
  else if (party) leadTop = riding();
  else {
    const horse = kind === "horse", pack = horse ? "horse-pack" : "camel-pack", gap = (horse ? 80 : 92)*unit;
    // Walkers with a shorter or longer stride than the lead step faster or slower to keep its pace.
    const frame = (i, look) => working ? gait(look, (step + i*ticks/4) * (leader.stride / WALK[look].stride)) : STILL;
    const train = [];
    tracks(lead + 20*unit);
    if (ford != null) tile("ride/party-ford", ford - 120*unit, 141, 240*unit, 16*unit, .9);
    messenger(lead + 30*unit);
    packTrain(lead + 10*unit, 139, (j, look) => frame(4 + j, look));
    for (let i = 2; i >= 1; i--) train.push(beast(pack, lead - (kind === "monk" ? 30*unit : 0) - gap*i, 148 + i%2*2, frame(i, pack)));
    lashed(train[0].tail[0] + 8*unit, train[0].top[1] + 10*unit, unit);
    charms(train[1].tail[0] + 4*unit, train[1].top[1] + 12*unit, unit);
    const look = riderOf(kind, agent.address, "lead");
    const head = beast(look, lead, 148, frame(0, look));
    breath(head.head[0], head.head[1], 0);
    if (kind !== "monk") flag(head.pole[0], head.pole[1], unit);
    rope(train[0].head, train[1].tail, horse);
    rope(train[1].head, head.tail, horse);
    errand(lead + 30*unit);
    if (dusty) for (const b of [...train, head]) dust("hoof", b.tail[0] + 4*unit, 150, unit);
    if (kind !== "monk") {
      const guide = beast("guide", head.head[0] + 26*unit, 151, frame(3, "guide"));
      rope(head.head, guide.head, horse);
      torch(guide.pole[0] + 2*unit, guide.pole[1]);
      breath(guide.top[0] + 4*unit, guide.top[1] + 6*unit, 1);
    } else torch(head.pole[0] + 2*unit, head.pole[1]);
    ripples();
    leadTop = head.top[1];
  }
  paint("front");
  plane("near", snap(travel * NEARER), [130, 180], gap);
  lastSand("near", gap);
  branches();
  paint("near");
  if (!party && said.has(agent.address)) talk.unshift({ id: "ride-say", text: said.get(agent.address),
    ...(camped ? { x: seat.x, y: seat.y - 3 } : { x: lead, y: leadTop - 3 }) });
  paint("air");
  veil("#e87931", glow*.12);
  shade = 0;
  if (camped) lights();
  for (const { x, y, r } of lamps) layers.push(drawing("glow.svg").absolute().left((x - r)*scale).top((y - r)*scale)
    .w(2*r*scale).h(2*r*scale).opacity(Math.min(1, night*1.2)));
  paint("night");
  if (blocked && !sea) layers.push(image(`${ART}/brokenwheel.svg`).absolute().left((lead+32*unit)*scale).top((151-23*unit)*scale)
    .w(23*unit*scale).h(23*unit*scale));
  const detail = sea ? "At sea" : crossing ? crossing.river : landmark ? landmark.what : `${Math.round(altitude)} m`;
  const status = party ? tally(party, sea) : blocked ? "Needs you" : working ? "On the road" : sea ? "At anchor" : "At camp";
  // Bubbles stay out of the dark and below the title plate.
  // A bubble that would cover another rises above it, and is left out when that would reach the title plate.
  const under = Math.round(SIGNALS.smokeFoot(scene)*scale) + 2, placed = smokes.map(({ left, w }) => ({ left, w, h: 20, foot: under + 20 }));
  const bubbles = talk.flatMap(({ id, text, x, y, gold }) => {
    const w = Math.min(200, 20 + text.length*6), h = Math.ceil(text.length*6 / (w-20))*15 + 22;
    const tip = x*scale, fill = gold ? "#fff0c4" : PARCH, fit = (l) => Math.max(8, Math.min(width-w-8, l));
    const clear = (l, f) => placed.every((p) => l >= p.left + p.w + 6 || p.left >= l + w + 6 || f <= p.foot - p.h || f - h >= p.foot);
    let left = fit(tip-w/2), foot = Math.max(54 + h, y*scale);
    const beside = placed.flatMap((p) => [p.left - w - 8, p.left + p.w + 8]).map(fit)
      .filter((l) => clear(l, foot) && Math.abs(l + w/2 - tip) < w*1.3).sort((a, b) => Math.abs(a + w/2 - tip) - Math.abs(b + w/2 - tip))[0];
    if (!clear(left, foot) && beside != null) left = beside;
    for (const p of [...placed].sort((a, b) => b.foot - a.foot))
      if (!clear(left, foot)) foot = Math.min(foot, p.foot - p.h - 4);
    if (foot - h < 54 || !clear(left, foot)) return [];
    placed.push({ left, w, h, foot });
    return [div().id(id).absolute().left(left).bottom(height - foot).w(w)
      .child(div().px(10).py(6).rounded(10).border(1).border_color(gold ? GOLD : BRONZE).bg(fill)
        .font_family(SERIF).italic().text_size(11.5).text_color(INK).text_center().child(text))
      .child(svg(`${ART}/tail-down.svg`).ml(Math.max(10, Math.min(w-22, tip-left-6))).mt(-1).w(12).h(10).text_color(fill))];
  });
  return div().id("ride-along").relative().w(width).h(height).overflow_hidden().bg("#202a46")
    .children(layers)
    .children(bubbles)
    .children(smokes.map((s) => div().id(`smoke-${s.id}`).absolute().left(s.left).top(52).w(s.w).h(under - 32).flex().items_end().cursor_pointer()
      .tooltip(`Go to ${s.name}`).on_mouse_down("left", (_e, cx) => cx.stop_propagation()).on_click(s.go)
      .child(div().w(s.w).h(20).flex().items_center().justify_center().rounded(3).border(1).border_color("#e8603f").bg("#3a1418ee")
        .font_family(SERIF).font_weight(700).text_size(11.5).text_color("#ffc9b0").child(div().truncate().px(6).child(`${s.name} needs you`)))))
    .child(div().absolute().left(12).top(10).max_w(Math.max(80, width-158)).px(12).py(6).rounded(3)
      .border(1).border_color(BRONZE).bg("#15192ee8").font_family(SERIF)
      .child(div().truncate().font_weight(700).text_color(GOLD).text_size(15).child(prev === next ? next.name : `${prev.name}  →  ${next.name}`))
      .child(div().truncate().text_color(PARCH).text_size(12).child(`${Math.ceil(remaining)} km to ${next.name}  ·  ${detail}`)))
    .child(h_flex().absolute().right(12).top(10).child(button("ride-return", "Return to map", leave)))
    .child(div().absolute().left(12).top(height-31).max_w(width-24).truncate().px(9).py(3).rounded(3).bg("#171929dd")
      .font_family(SERIF).text_size(12).text_color(blocked || party?.members.some((m) => m.role === "waiting" || m.role === "error") ? "#ffae85" : PARCH)
      .child([party ? party.name : name, status, signals.away].filter(Boolean).join("  ·  ")));
}
