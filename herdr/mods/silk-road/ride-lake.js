// The mountain lakes beside the road: Issyk-Kul's turquoise water and Qinghai Lake's blue, frozen in winter, with the
// mountains across them mirrored in the water, and herders, boats and geese about their shores.
import { div } from "gpui-kit";
import { hash } from "./encounters.js";
import { WALK } from "./ride-walk.js";
import { LIFE } from "./ride-life-art.js";
import { farm } from "./ride-cities.js";

// Roads along a lake, over the fractions of them (from a to b) in `at`.
export const LAKE_ROADS = { "bedel>karakol": { lake: "issyk", at: [[.3, .92]] }, "riyue>gyaring": { lake: "qinghai", at: [[.1, .29]] },
  "qinghai>dulan": { lake: "qinghai", at: [[.06, .21]] } };
// Rows of the 180-unit picture: the far shore where a ridge's flat ground meets the sky in a view no wider than its
// picture, and each lake's near shore as tools/ride_lake.py paints it. Ridges grow upward from row 112 in wider
// views, so the far shore rises with them.
export const TOP = 86;
const SHORE = { issyk: 125, qinghai: 117 };
// The water's pictures are this many pixels high, and are scaled evenly to reach from shore to shore.
const ROWS = 48;
const farShore = (scene) => 112 - (112 - TOP) * Math.max(1, scene.span / 768);
// Every ridge that can stand across a lake: those of the roads into its towns. tools/ride_lake.py mirrors the same.
const TOWNS = new Set(Object.keys(LAKE_ROADS).flatMap((k) => k.split(">")));
const mirrored = (e) => !e.sea && (TOWNS.has(e.a) || TOWNS.has(e.b));
const WASH = { issyk: "#3fb0bc", qinghai: "#2f6aa8", ice: "#dfe9f1" };
const clamp = (x) => Math.min(1, Math.max(0, x));

// The lake at x on the picture, as { lake, frozen }, or null for land. Edges between lands wind, so this is approximate.
const lakeAt = (scene, x) => {
  const km = (x - scene.mid) / scene.unitsPerKm, p = scene.pieces.find((q) => km < q.to) ?? scene.pieces.at(-1);
  return !p.step && p.land.valley.startsWith("lake-") ? { lake: p.land.valley.split("-")[1], frozen: p.land.terrain === "lake-ice" } : null;
};

export function prepare(scene) {
  scene.lakes = [];
  if (scene.sea) return;
  for (const p of scene.pieces) {
    if (p.step || !p.land.valley.startsWith("lake-")) continue;
    const lake = p.land.valley.split("-")[1], frozen = p.land.terrain === "lake-ice", last = scene.lakes.at(-1);
    if (last && last.lake === lake && last.frozen === frozen && last.to === p.from) last.to = p.to;
    else scene.lakes.push({ lake, frozen, from: p.from, to: p.to });
  }
}

// Within one lake, between the same winding edges as its ground, and always held to the given rows: the mirror and
// the water are pictures taller than the lake.
const ends = (scene, run) => [run.from > -Infinity && scene.edgeAt(run.from), run.to < Infinity && scene.edgeAt(run.to)];
const within = (scene, run, rows, draw, [lo, hi] = [-Infinity, Infinity]) => scene.stretch(...ends(scene, run), rows, draw,
  [Math.max(-1, lo), Math.min(scene.span + 1, hi)]);

// The open water, or the ice, from the far shore down to the near one.
function water(scene, run, top, bottom) {
  const name = run.frozen ? "lake-ice" : `lake-water-${run.lake}`;
  scene.paved(...ends(scene, run), [top, bottom], `ride/${name}`, scene.scroll, top, bottom - top, (bottom - top) / ROWS);
}

// The water mirrors each ridge behind it, upside down about the far shore, its rows swaying. A ridge drawn from row
// 112 - h mirrors to start at 2*top - 112 and keeps its height. Ice shows only a dull gloss of it.
function mirror(scene, run, top, bottom) {
  const f = scene.still ? 0 : Math.floor(scene.clock / 1.1) % 2;
  for (const r of scene.ridges) if (mirrored(r.edge))
    within(scene, run, [top, bottom], (box) => scene.tile(`ride/ridge-${r.edge.a}-${r.edge.b}-mirror-${f}`, r.left, 2*top - 112,
      r.w, r.h, run.frozen ? .35 : 1, box), [r.l, r.r]);
}

// A wash of the water's own colour over the mirror, then the sunset's warmth and, after dark, a deeper veil.
function tint(scene, run, top, bottom) {
  const { scale, span, glow, night } = scene;
  for (const [colour, a] of [[WASH[run.frozen ? "ice" : run.lake], .12], ["#c0606e", glow*.22], ["#0a1838", night*.45]]) if (a > .02)
    within(scene, run, [top, bottom], (box) => (box ? box.children : scene.layers).push(div().absolute().left(0)
      .top(Math.round((top - (box?.y0 ?? 0))*scale)).w(Math.ceil((box ? box.r - box.l : span)*scale))
      .h(Math.ceil((bottom - top)*scale)).bg(scene.dim(colour)).opacity(a)));
}

function ripples(scene, run, top, bottom) {
  const f = scene.still ? 0 : Math.floor(scene.clock / .9) % 2;
  scene.paved(...ends(scene, run), [top, bottom], `ride/lake-ripples-${run.lake}-${f}`, scene.scroll, top, bottom - top, (bottom - top) / ROWS);
}

// The sun's path on the water, as on the sea, softer on ice.
function glitter(scene, run, top, bottom) {
  const { sky, span, glow, night, weather, clock } = scene, sunX = span * (sky.hour < 12 ? .28 : .72);
  const dull = ["rain", "storm", "mist", "snow"].includes(weather.kind) ? weather.amount : weather.kind === "cloud" ? weather.amount*.7 : 0;
  const shine = (1 - night) * (1 - dull) * (run.frozen ? .5 : 1);
  if (shine < .03) return;
  const f = Math.floor(clock * 1.5) % 2, y = (top + 1 + bottom - 26)/2;
  within(scene, run, [top + 1, bottom], (box) => {
    scene.tile(`ride/coast-glitter-day-${f}`, sunX - 110, y, 220, 26, shine * (1 - glow), box);
    if (!run.frozen) scene.tile(`ride/coast-glitter-dusk-${f}`, sunX - 110, y, 220, 26, shine * glow, box);
  });
}

// Slots along the road, each holding one thing with the given odds; d is its km from the party.
function slots(scene, key, every, odds, reach, each) {
  const { km, route, lead, span, unitsPerKm } = scene, lo = km - (lead + reach) / unitsPerKm, hi = km + (span + reach) / unitsPerKm;
  for (let k = Math.floor(lo / every); k * every < hi; k++) {
    const roll = hash(`${key}:${route.key}:${k}`);
    if (roll % 100 < odds) each(k*every + (roll >>> 8) % every - km, roll);
  }
}

// Herders' boats out on the open water, rowing slowly.
function boats(scene) {
  const { unit, clock, still, groundX } = scene, k = WALK.skiff;
  slots(scene, "lakeboat", 30, 55, 120, (d, roll) => {
    const s = (.22 + (roll >>> 12) % 3 * .05) * unit, line = 106 + (roll >>> 12) % 3 * 3, west = !!((roll >>> 4) & 1);
    const x = groundX(d) + (still ? 0 : ((clock * 1.2 + roll % 300) % 300 - 150) * (west ? -1 : 1));
    const here = lakeAt(scene, x);
    if (!here || here.frozen || !lakeAt(scene, x - k.w*s) || !lakeAt(scene, x + k.w*s)) return;
    const f = still ? "still" : Math.floor(clock*2 + roll % 5) % 12;
    scene.tile(`ride/walk-skiff-${f}${west ? "-l" : ""}`, x - (west ? k.w - k.ox : k.ox)*s, line - k.oy*s, k.w*s, k.h*s);
  });
}

// On the shore: at Issyk-Kul yurts and horses come down to drink; at Qinghai Lake black tents, yaks and prayer flags.
function shore(scene) {
  const { unit, clock, groundX } = scene;
  slots(scene, "lakeshore", 14, 60, 120, (d, roll) => {
    const x = groundX(d), here = lakeAt(scene, x);
    if (!here || !lakeAt(scene, x - 60*unit) || !lakeAt(scene, x + 60*unit)) return;
    const foot = SHORE[here.lake] + 1, west = !!((roll >>> 5) & 1);
    if (here.lake === "issyk") {
      if ((roll >>> 10) % 2) {
        const s = (.8 + (roll >>> 12) % 3 * .1) * unit, base = SHORE.issyk + 2;
        farm(scene, "yurts", (roll >>> 14) % 3, d, x, base + 4*s, s);
      } else {
        const L = LIFE["life-drink-horse"], s = .5 * unit;
        for (let i = 0; i < 2 + roll % 3; i++)
          scene.tile(`ride/life-drink-horse${(i + roll) % 2 ? "-l" : ""}`, x + i*16*unit - L.ox*s, SHORE.issyk + 1 - L.h*s, L.w*s, L.h*s);
      }
      return;
    }
    const s = unit, kind = (roll >>> 10) % 3;
    if (kind === 0) {
      scene.tile("ride/lake-flags", x - 36*s, foot - 28*s, 72*s, 28*s);
    } else if (kind === 1) {
      scene.tile("ride/lake-tent", x - 10*s*1.3, foot - 8*s*1.3, 20*s*1.3, 8*s*1.3);
      if (roll % 2) scene.tile("ride/lake-tent", x + 22*s, foot + 1 - 8*s, 20*s, 8*s);
    }
    for (let i = 0; i < 2 + (roll >>> 16) % 4; i++) {
      const j = hash(`${roll}:${i}`), head = Math.floor(clock / 2.5 + i*.6) % 3 === 0 ? 1 : 0;
      scene.tile(`ride/lake-yak-${head}${(j & 1) ? "-l" : ""}`, x + 30*s + i*15*s + j % 6, foot + 2 + (j >>> 4) % 4 - 8*s, 14*s, 8*s);
    }
  });
}

// In winter, riders cross the frozen lake far off.
function riders(scene) {
  const { unit, clock, still, groundX } = scene, look = WALK["horse-rider-v4"] ? "horse-rider-v4" : "horse-rider", k = WALK[look];
  slots(scene, "lakeice", 40, 60, 160, (d, roll) => {
    const west = !!((roll >>> 4) & 1), s = .16 * unit, line = 108 + (roll >>> 12) % 3 * 2;
    for (let i = 0; i < 2 + roll % 3; i++) {
      const x = groundX(d) + (still ? 0 : ((clock * 2 + roll % 400) % 400 - 200) * (west ? -1 : 1)) + i * 14 * unit * (west ? 1 : -1);
      if (!lakeAt(scene, x)?.frozen) continue;
      const f = still ? "still" : Math.floor(clock*5 + i) % 12;
      scene.tile(`ride/walk-${look}-${f}${west ? "-l" : ""}`, x - (west ? k.w - k.ox : k.ox)*s, line - k.oy*s, k.w*s, k.h*s);
    }
  });
}

export function field(scene) {
  if (!scene.lakes.length) return;
  const top = farShore(scene);
  for (const run of scene.lakes) {
    const bottom = SHORE[run.lake];
    water(scene, run, top, bottom);
    mirror(scene, run, top, bottom);
    tint(scene, run, top, bottom);
    if (!run.frozen) ripples(scene, run, top, bottom);
    glitter(scene, run, top, bottom);
  }
  if (scene.lakes.some((r) => !r.frozen)) boats(scene);
  if (scene.lakes.some((r) => r.frozen)) riders(scene);
  if (scene.sky.night < .6) shore(scene);
}

// Bar-headed geese fly over the lakes in skeins, from spring to autumn.
export function air(scene) {
  if (!scene.lakes.length || scene.night > .5 || scene.season === "winter") return;
  const { unit, clock, span, km, route, still } = scene, roll = hash(`geese:${route.key}:${Math.floor(km / 25)}`);
  if (roll % 100 >= 50) return;
  const L = LIFE["life-cranes-fly"], west = !!((roll >>> 3) & 1), s = 1.1 * unit;
  const t = still ? .5 : clamp(((clock + roll % 90) % 90) / 90), x = west ? span + 60 - t*(span + 120) : t*(span + 120) - 60;
  if (lakeAt(scene, x)) scene.tile(`ride/life-cranes-fly-${Math.floor(clock*1.5) % 2}${west ? "-l" : ""}`, x - L.ox*s, 40 + (roll >>> 9) % 20, L.w*s, L.h*s);
}
