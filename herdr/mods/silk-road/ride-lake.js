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
// The land each lake lies in: the pictures of its valley and of its road, as SHORES in tools/ride_lake.py.
export const LAND = { issyk: { valley: "alpine", road: "alpine" }, qinghai: { valley: "alpine-tibet", road: "alpine" },
  "qinghai-summer": { valley: "alpine-tibet", road: "alpine" }, "qinghai-ice": { valley: "snow-bare", road: "snow" } };
// Rows of the 180-unit picture, as tools/ride_lake.py paints them: the far shore, the near one, and the end of its grass.
const TOP = 98, NEAR = 123, END = 129;
// How far the shores bend in towards each other at a lake's ends: along the far one, and along the near one.
const BEND = [170, 100];
// Every ridge that can stand across a lake: those of the roads into its towns. tools/ride_lake.py mirrors the same.
const TOWNS = new Set(Object.keys(LAKE_ROADS).flatMap((k) => k.split(">")));
const mirrored = (e) => !e.sea && (TOWNS.has(e.a) || TOWNS.has(e.b));
const RIM = { issyk: "#a4a28c", qinghai: "#a8a084", "qinghai-summer": "#a8a084", "qinghai-ice": "#eef4fb" };
const clamp = (x) => Math.min(1, Math.max(0, x));

const nameOf = (land) => land.lake.split("-")[0], frozen = (land) => land.lake.endsWith("-ice");

// The lake at x on the picture, clear of its bending ends, as { lake, frozen }, or null for land.
const lakeAt = (scene, x) => {
  const run = scene.lakes.find((r) => x > shoreAt(scene, r, 0, 112) && x < shoreAt(scene, r, 1, 112));
  return run ? { lake: run.lake, frozen: run.frozen } : null;
};

export function prepare(scene) {
  scene.lakes = [];
  if (scene.sea) return;
  for (const p of scene.pieces) {
    if (p.step || !p.land.lake) continue;
    const last = scene.lakes.at(-1);
    if (last && last.look === p.land.lake && last.to === p.from) last.to = p.to;
    else scene.lakes.push({ look: p.land.lake, lake: nameOf(p.land), frozen: frozen(p.land), from: p.from, to: p.to });
  }
}

// Where the water of a lake begins (side 0) or ends (side 1) in row y: its shores close in a curve, flat along the far
// one, a little ragged, and the same at every redraw.
function shoreAt(scene, run, side, y) {
  const km = side ? run.to : run.from;
  if (!Number.isFinite(km)) return side ? Infinity : -Infinity;
  const { x, id } = scene.edgeAt(km), row = Math.floor(y), t = Math.min(1, (row + .5 - TOP) / (NEAR - TOP)), half = t < .6 ? (.6 - t)/.6 : (t - .6)/.4;
  const bend = BEND[t < .6 ? 0 : 1] * (1 - Math.sqrt(1 - half*half)) + Math.max(0, row - NEAR)*9;
  const ragged = hash(`${id}:${side}:${row}`) % 7 + 9*Math.sin(row*.6 + id % 7);
  return x + (side ? -1 : 1)*(24 + bend + ragged);
}

// Draws the lake through its outline: the open middle at once, and its ends row by row, each with a rim of shore.
function outlined(scene, run, draw) {
  const rows = Array.from({ length: END - TOP }, (_, i) => TOP + i), at = (side) => rows.map((y) => shoreAt(scene, run, side, y));
  const left = at(0), right = at(1), l = Math.max(-1, ...left), r = Math.min(scene.span + 1, ...right);
  if (l < r) scene.clipped(l, r, TOP, END, draw);
  if (l <= 0 && r >= scene.span) return;
  rows.forEach((y, i) => {
    const parts = l < r ? [[left[i], l], [r, right[i]]] : [[left[i], right[i]]];
    for (const [a, b] of parts) scene.clipped(a, b, y, y + 1, draw);
    if (left[i] >= right[i]) return;
    // The rim runs on to where the row beside it begins, so the shore is one line.
    for (const [side, edge, way] of [[0, left, 1], [1, right, -1]]) {
      const reach = Math.max(2, ...[edge[i - 1], edge[i + 1]].filter(Number.isFinite).map((e) => (e - edge[i])*way));
      const from = edge[i], to = from + way*Math.min(reach, 60);
      if (Number.isFinite(from) && y < NEAR) scene.clipped(Math.min(from, to), Math.max(from, to), y, y + 1, (box) =>
        box.children.push(div().absolute().left(0).top(0).w(scene.width).h(scene.scale + 1).bg(scene.dim(RIM[run.look]))));
    }
  });
}

// A picture of the lake, laid over and over along it from row TOP down.
const laid = (scene, box, name, h) => {
  for (let x = -(scene.scroll % 768); x < scene.span; x += 768) scene.tile(`ride/${name}`, x, TOP, 768, h, 1, box, 1);
};

function surface(scene, run, box) {
  const { scale, span, glow, night, clock, still, sky, weather } = scene, tall = NEAR - TOP, beat = (s) => still ? 0 : Math.floor(clock / s) % 2;
  if (box.y0 >= NEAR) return laid(scene, box, `lake-shore-${run.look}`, END - TOP);
  laid(scene, box, run.frozen ? "lake-ice" : `lake-water-${run.lake}`, tall);
  // Each ridge behind the lake, upside down about the far shore, its rows swaying; ice shows only a dull gloss of it.
  for (const r of scene.ridges) if (mirrored(r.edge)) {
    const from = Math.max(box.l, r.l), to = Math.min(box.r, r.r);
    if (from < to) scene.tile(`ride/ridge-${r.edge.a}-${r.edge.b}-mirror-${beat(1.1)}`, r.left, 2*TOP - 112, r.w, r.h, run.frozen ? .3 : .85, box);
  }
  laid(scene, box, `lake-hills-${run.look}`, tall);
  // The sunset's warmth and, after dark, a deeper veil.
  for (const [colour, a] of [["#c0606e", glow*.22], ["#0a1838", night*.45]]) if (a > .02)
    box.children.push(div().absolute().left(0).top(0).w(Math.ceil((box.r - box.l)*scale)).h(Math.ceil((NEAR - box.y0)*scale)).bg(scene.dim(colour)).opacity(a));
  if (!run.frozen) laid(scene, box, `lake-ripples-${run.lake}-${beat(.9)}`, tall);
  // The sun's path on the water, as on the sea, softer on ice.
  const sunX = span * (sky.hour < 12 ? .28 : .72), f = Math.floor(clock * 1.5) % 2;
  const dull = ["rain", "storm", "mist", "snow"].includes(weather.kind) ? weather.amount : weather.kind === "cloud" ? weather.amount*.7 : 0;
  const shine = (1 - night) * (1 - dull) * (run.frozen ? .4 : 1);
  if (shine > .03) {
    scene.tile(`ride/coast-glitter-day-${f}`, sunX - 110, TOP, 220, 26, shine * (1 - glow), box);
    if (!run.frozen) scene.tile(`ride/coast-glitter-dusk-${f}`, sunX - 110, TOP, 220, 26, shine * glow, box);
  }
  laid(scene, box, `lake-shore-${run.look}`, END - TOP);
}

// Slots along the road, each holding one thing with the given odds; d is its km from the party.
function slots(scene, key, gap, odds, reach, each) {
  const every = scene.fieldKm(gap);
  const { km, route, lead, span, unitsPerKm } = scene, lo = km - (lead + reach) / unitsPerKm, hi = km + (span + reach) / unitsPerKm;
  for (let k = Math.floor(lo / every); k * every < hi; k++) {
    const roll = hash(`${key}:${route.key}:${k}`);
    if (roll % 100 < odds) each(k*every + (roll >>> 8) % gap / gap * every - km, roll);
  }
}

// Herders' boats out on the open water, rowing slowly.
function boats(scene) {
  const { unit, clock, still, groundX } = scene, k = WALK.skiff;
  slots(scene, "lakeboat", 30, 55, 120, (d, roll) => {
    const s = (.22 + (roll >>> 12) % 3 * .05) * unit, line = 107 + (roll >>> 12) % 3 * 3, west = !!((roll >>> 4) & 1);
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
    const foot = NEAR + 1, west = !!((roll >>> 5) & 1);
    if (here.lake === "issyk") {
      if ((roll >>> 10) % 2) {
        const s = (.8 + (roll >>> 12) % 3 * .1) * unit, base = NEAR + 2;
        farm(scene, "yurts", (roll >>> 14) % 3, d, x, base + 4*s, s);
      } else {
        const L = LIFE["life-drink-horse"], s = .5 * unit;
        for (let i = 0; i < 2 + roll % 3; i++)
          scene.tile(`ride/life-drink-horse${(i + roll) % 2 ? "-l" : ""}`, x + i*16*unit - L.ox*s, NEAR - L.h*s, L.w*s, L.h*s);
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
  for (const run of scene.lakes) outlined(scene, run, (box) => surface(scene, run, box));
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
