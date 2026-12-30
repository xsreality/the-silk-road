// The sea beside the coast roads: surf on the beach, the sun's path on the water, ships far out, dolphins and gulls,
// and flamingos in the Delta's lagoons.
import { div } from "gpui-kit";
import { hash } from "./encounters.js";
import { LIFE } from "./ride-life-art.js";

// Rows of the 180-unit picture, as tools/ride_coast.py paints them: the sea's horizon and where the swash reaches.
export const HORIZON = 90, SHORE = 117;
const WATERS = new Set(["coast", "lagoon"]);
const SURF_FRAMES = 8, SURF_S = .55;
// Ships keep to their own lane PARALLAX times the ground's pace, sail LOOP units along it and fade in and out at its ends.
const PARALLAX = .3, LOOP = 900;
const clamp = (x) => Math.min(1, Math.max(0, x));

// What lies at x on the picture: "coast", "lagoon" or null for land. Edges between lands wind, so this is approximate.
const waterAt = (scene, x) => {
  const km = (x - scene.mid) / scene.unitsPerKm, p = scene.pieces.find((q) => km < q.to) ?? scene.pieces.at(-1);
  const t = p.step ?? p.land.terrain;
  return WATERS.has(t) ? t : null;
};
const over = (scene, x0, x1, kind) => waterAt(scene, x0) === kind && waterAt(scene, x1) === kind;

export function prepare(scene) {
  scene.shore = [];
  if (scene.sea) return;
  for (const p of scene.pieces) {
    const t = p.step ?? p.land.terrain;
    if (!WATERS.has(t)) continue;
    const last = scene.shore.at(-1);
    if (last && last.terrain === t && last.to === p.from) last.to = p.to;
    else scene.shore.push({ terrain: t, from: p.from, to: p.to });
  }
}

// Within one stretch of water, between the same winding edges as its ground.
const ends = (scene, run) => [run.from > -Infinity && scene.edgeAt(run.from), run.to < Infinity && scene.edgeAt(run.to)];
const within = (scene, run, rows, draw) => scene.stretch(...ends(scene, run), rows, draw);

function surf(scene, run) {
  const f = Math.floor(scene.clock / SURF_S) % SURF_FRAMES;
  scene.paved(...ends(scene, run), [SHORE - 10, SHORE + 8], `ride/coast-surf-${f}`, scene.scroll);
}

// The sun's path on the water, dulled by cloud and gone at night.
function glitter(scene, run) {
  const { sky, span, glow, night, weather, clock } = scene, sunX = span * (sky.hour < 12 ? .28 : .72);
  const dull = ["rain", "storm", "mist"].includes(weather.kind) ? weather.amount : weather.kind === "cloud" ? weather.amount*.7 : 0;
  const shine = (1 - night) * (1 - dull);
  if (shine < .03) return;
  const f = Math.floor(clock * 1.5) % 2;
  within(scene, run, [HORIZON + 1, SHORE], (box) => {
    scene.tile(`ride/coast-glitter-day-${f}`, sunX - 110, HORIZON + 1, 220, SHORE - HORIZON - 1, shine * (1 - glow), box);
    scene.tile(`ride/coast-glitter-dusk-${f}`, sunX - 110, HORIZON + 1, 220, SHORE - HORIZON - 1, shine * glow, box);
  });
}

// Ships far out, each on a lane of its own: sails crossing, and near a port ships riding at anchor.
function ships(scene) {
  const { km, route, partyAt: party, farX, mapPerKm, span, clock, still, towns } = scene, EVERY = 24;
  const port = towns?.some((t) => Math.abs(t.g) < 60);
  const lo = km - span / mapPerKm / PARALLAX, hi = km + span / mapPerKm / PARALLAX;
  for (let k = Math.floor(lo / EVERY); k * EVERY < hi; k++) {
    const roll = hash(`sail:${route.key}:${k}`);
    if (roll % 100 >= 60) continue;
    const depth = (roll >>> 8) % 3, anchored = port && (roll >>> 11) % 3 > 0, east = !!((roll >>> 4) & 1);
    const [w, line] = [[16, 95], [22, 99], [30, 104]][depth];
    const speed = anchored || still ? 0 : 3 + depth*1.5, t = ((clock * speed + (roll >>> 14) % LOOP) % LOOP + LOOP) % LOOP;
    const x = farX(k*EVERY + (roll >>> 20) % EVERY - km - party, PARALLAX) + (east ? 1 : -1) * (t - LOOP/2);
    if (x + w < 0 || x - w > span) continue;
    const kind = depth === 0 && waterAt(scene, x) === "lagoon" ? "lagoon" : "coast";
    if (!over(scene, x - w/2, x + w/2, kind)) continue;
    const name = anchored ? "ship-anchored" : "ship-sail", h = w * (anchored ? 55 : 61) / 80;
    const bob = still ? 0 : Math.sin(clock * 1.3 + roll % 7) * .4, alpha = speed ? clamp(Math.min(t, LOOP - t) / 60) : 1;
    scene.tile(`ride/coast-${name}${east ? "" : "-l"}`, x - w/2, (kind === "lagoon" ? 95 : line) - h*.93 + bob, w, h, alpha);
  }
}

// Dolphins out in the bay, leaping now and then, farther ones smaller.
function dolphins(scene) {
  const { km, route, unit, clock, groundX, span, unitsPerKm } = scene, L = LIFE["life-dolphin"], S = LIFE["life-splash"], EVERY = scene.fieldKm(26);
  const lo = km - (scene.lead + 200) / unitsPerKm, hi = km + (span + 200) / unitsPerKm;
  for (let k = Math.floor(lo / EVERY); k * EVERY < hi; k++) {
    const roll = hash(`dolphins:${route.key}:${k}`);
    if (roll % 100 >= 45) continue;
    const d = k*EVERY + (roll >>> 8) % 26 / 26 * EVERY - km, west = !!((roll >>> 3) & 1);
    for (let i = 0; i < 2 + roll % 3; i++) {
      const water = 104 + (roll >>> (12 + i)) % 3 * 4, size = .45 + (water - 104) / 30, s = size*unit;
      const x = groundX(d) + i*26*s, period = 5 + i*1.3, leap = 1.8, t = (clock + (roll >>> (i*4)) % 16 * .4) % period;
      if (t >= leap || !over(scene, x - 30*s, x + 30*s, "coast")) continue;
      const p = t / leap, frame = p < .38 ? 0 : p < .62 ? 1 : 2, lx = x + (p - .5)*44*s*(west ? -1 : 1);
      // The dolphin level at the top of its leap is a smaller picture, set in the middle of the others' place.
      const [w, h] = frame === 1 ? [32, 14] : [L.w, L.h];
      scene.tile(`ride/life-dolphin-${frame}${west ? "-l" : ""}`, lx - (west ? L.w - L.ox : L.ox)*s + (L.w - w)/2*s,
        water - Math.sin(Math.PI*p)*18*s + 8*s - (L.h + h)/2*s, w*s, h*s);
      if (p < .2 || p > .8) scene.tile(`ride/life-splash-${Math.floor(clock*4) % 2}`, lx - S.ox*s, water + 2*s - S.h*s, S.w*s, S.h*s);
    }
  }
}

// Flamingos wading in the lagoon, now and then dipping their heads to feed.
function flamingos(scene) {
  const { km, route, unit, clock, groundX, span, unitsPerKm } = scene, EVERY = scene.fieldKm(9);
  const lo = km - (scene.lead + 100) / unitsPerKm, hi = km + (span + 100) / unitsPerKm;
  for (let k = Math.floor(lo / EVERY); k * EVERY < hi; k++) {
    const roll = hash(`flamingos:${route.key}:${k}`);
    if (roll % 100 >= 55) continue;
    const d = k*EVERY + (roll >>> 8) % 9 / 9 * EVERY - km, foot = 106 + (roll >>> 13) % 11, s = (.5 + (foot - 106) / 22) * unit;
    for (let i = 0; i < 3 + roll % 4; i++) {
      const j = hash(`${roll}:${i}`), x = groundX(d) + i*7*s + j % 5, y = foot + (j >>> 4) % 3;
      if (waterAt(scene, x) !== "lagoon") continue;
      const feed = Math.floor(clock / 3 + i*.7) % 3 === 0 ? 1 : 0, west = !!((j >>> 8) & 1);
      scene.tile(`ride/coast-flamingo-${feed}${west ? "-l" : ""}`, x - 4*s, y - 14*s, 8*s, 14*s);
    }
  }
}

// The open water keeps the colours of day, so it takes the sunset's warmth and, after dark, a deeper veil than the land.
function tint(scene, run) {
  const { scale, span, glow, night } = scene;
  for (const [colour, a] of [["#c0606e", glow*.22], ["#0a1838", night*.5]]) if (a > .02)
    within(scene, run, [HORIZON, SHORE + 4], (box) => (box ? box.children : scene.layers).push(div().absolute().left(0)
      .top(Math.round((HORIZON - (box?.y0 ?? 0))*scale)).w(Math.ceil((box ? box.r - box.l : span)*scale))
      .h(Math.ceil((SHORE + 4 - HORIZON)*scale)).bg(scene.dim(colour)).opacity(a)));
}

export function field(scene) {
  if (!scene.shore.length) return;
  for (const run of scene.shore) if (run.terrain === "coast") { tint(scene, run); glitter(scene, run); surf(scene, run); }
  ships(scene);
  if (scene.shore.some((r) => r.terrain === "coast")) dolphins(scene);
  if (scene.shore.some((r) => r.terrain === "lagoon")) flamingos(scene);
}

// Gulls wheel over the shore by day, a few at a time, gliding more than they beat their wings.
export function air(scene) {
  if (!scene.shore.length || scene.sky.night > .5) return;
  const { span, unit, clock, km, route } = scene, roll = hash(`gulls:${route.key}:${Math.floor(km / 20)}`);
  for (let i = 0; i < 2 + roll % 4; i++) {
    const j = hash(`${roll}:${i}`), cx = span * (.1 + (j % 800) / 1000), cy = 44 + (j >>> 10) % 36;
    const a = clock * (.25 + (j >>> 16) % 5 * .04) + j % 628 / 100, x = cx + Math.cos(a) * (30 + (j >>> 6) % 40), y = cy + Math.sin(a) * 7;
    if (!waterAt(scene, x)) continue;
    const beat = Math.floor(clock * 3 + i) % 5 < 2 ? 0 : 1, s = (.8 + (j >>> 20) % 3 * .15) * unit;
    scene.tile(`ride/coast-gull-${beat}`, x - 5.5*s, y - 3*s, 11*s, 6*s);
  }
}
