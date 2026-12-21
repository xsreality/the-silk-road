// Arriving at a city, passing through it and leaving it, and the festivals of the towns on the way.
import { hash } from "./encounters.js";
import { LANDMARKS, PLACES } from "./scene.js";
import { LIT_SITES } from "./ride-sites.js";
import { WALK, FRAMES, CAMP } from "./ride-walk.js";
import { FOLK, LOCALS } from "./ride-folk-art.js";
import { happeningsOn } from "./festivals.js";
import { today } from "./calendar.js";
import { horizonOf, WATERSIDE } from "./ride.js";
import { HORIZON } from "./ride-coast.js";

const clamp = (x) => Math.min(1, Math.max(0, x));
// Seconds per stride, as in ride.js.
// Seconds a walker takes for a stride: a frame each 0.16 s, as Ride Along redraws.
const cycleOf = (look) => .16 * (WALK[look].frames ?? FRAMES);
// Six cities have their own pictures; every other town builds in the manner of its region.
export const CITIES = ["changan", "dunhuang", "khotan", "samarkand", "baghdad", "constantinople"];
const KIT = { china: "china", gobi: "china", tibet: "tibet", tarim: "tarim", pamir: "tarim", sogdiana: "persia", bactria: "persia",
  persia: "persia", gandhara: "india", india: "india", mesopotamia: "syria", syria: "syria", anatolia: "anatolia", rome: "anatolia" };
export const lookOf = (stop) => CITIES.includes(stop.id) ? stop.id : KIT[stop.land] ?? "persia";
export const localOf = (look, roll) => { const l = LOCALS[look] ?? LOCALS.persia; return l[roll % l.length]; };
// Draws a townsperson standing at x, foot, in frame f of the walk (FRAMES standing still); returns the top of the head.
export function local(scene, who, x, foot, size, east, f, alpha = 1) {
  const k = FOLK[who], u = scene.unit*size, frame = f >= FRAMES ? "still" : Math.floor(f) % FRAMES;
  const top = foot - k.oy*u;
  scene.tile(`ride/folk-${who}-${frame}${east ? "" : "-l"}`, x - (east ? k.ox : k.w - k.ox)*u, top, k.w*u, k.h*u, alpha);
  return top + k.top[1]*u;
}
const TOWNS = new Set(["city", "town", "port"]);
// km either side of a town that it reaches into the country; half the length of its walled streets.
export const REACH = 76;
const WALL = { city: 24, town: 13, port: 13 };
const COLD = new Set(["china", "gobi", "tibet", "pamir", "tarim"]);
const marks = new Map(LANDMARKS.map((m) => [m.place, m.key]));

// What the party sees of a town g km from it (negative before it): the farms, then traffic on the road, then the
// skyline, the gate, and the streets inside; leaving, the same in reverse.
export function stageAt(g, wall = WALL.city) {
  const a = Math.abs(g);
  return a < wall ? "streets" : a < wall + 8 ? "gate" : a < 46 ? "skyline" : a < 58 ? "traffic" : a < REACH ? "country" : null;
}

// The towns on the route within `reach` km, nearest first: { stop, g, look, wall, stage, departing }. A town's walls
// keep clear of its neighbour's.
export function arrivals(route, km, reach = REACH) {
  const towns = route.stops.filter((s) => TOWNS.has(s.kind)).map((stop) => ({ stop, at: stop.d * route.km }));
  return towns.map(({ stop, at }) => {
    const g = km - at, gap = Math.min(...towns.filter((o) => o.stop !== stop).map((o) => Math.abs(o.at - at)), Infinity);
    const wall = Math.max(3, Math.min(WALL[stop.kind], gap/2 - 3));
    return { stop, g, look: lookOf(stop), wall, stage: stageAt(g, wall), departing: g > 0 };
  }).filter((t) => Math.abs(t.g) < reach).sort((a, b) => Math.abs(a.g) - Math.abs(b.g));
}
export const arrival = (route, km) => arrivals(route, km)[0] ?? null;

// The town's middle is where the party's leader stands when it reaches the stop, so the party is in the streets
// there. at(c) is the x of the ground c km past the middle; it moves with groundX.
const ground = (scene, town) => {
  const middle = (scene.lead - scene.span*.68) / scene.unitsPerKm - town.g;
  return { at: (c) => scene.groundX(middle + c), delta: (c) => middle + c, km: (x) => (x - scene.groundX(middle)) / scene.unitsPerKm };
};
// The stretches of the picture over water: the land planes meet the sea at lead + km*unitsPerKm, give or take the
// winding of their edge. Nothing of a town stands on them.
const SHORE = 45;
const shores = (scene) => scene.pieces.filter((p) => !p.step && p.land.biome === "sea")
  .map((p) => [scene.lead + p.from*scene.unitsPerKm - SHORE, scene.lead + p.to*scene.unitsPerKm + SHORE]);
const waters = (scene) => scene.townWaters;
const dry = (scene, x0, x1 = x0) => waters(scene).every(([a, b]) => x1 < a || x0 > b);
// The land from x0 to x1 around x: cut short where water comes nearer.
const ashore = (scene, x, x0, x1) => {
  for (const [a, b] of waters(scene)) {
    if (a <= x && x <= b) return null;
    if (a > x) x1 = Math.min(x1, a);
    if (b < x) x0 = Math.max(x0, b);
  }
  return x1 > x0 ? [x0, x1] : null;
};
// A point c km from this town's middle belongs to it unless another town is nearer.
const owns = (scene, town, c) => scene.towns.every((o) => o === town || Math.abs(c) <= Math.abs(c + o.g - town.g));

// Festival places are named by landmark, by village or by place.
const placeOf = (key) => LANDMARKS.find((l) => l.key === key)?.place ?? PLACES.find((p) => p.id === key || p.name === key)?.id;
const DECOR = ["lanterns", "lanterns-gold", "bunting", "garland"];

// What is on today at the nearest stop within 40 km that keeps a festival: { stop, g, kit: Set, names }.
export function festivalNear(route, km, now) {
  const on = new Map();
  for (const h of happeningsOn(today(now))) for (const key of h.at) {
    const id = placeOf(key);
    if (id) on.set(id, [...(on.get(id) ?? []), h]);
  }
  let best = null;
  for (const stop of route.stops) {
    const g = km - stop.d * route.km;
    if (on.has(stop.id) && Math.abs(g) < 40 && (!best || Math.abs(g) < Math.abs(best.g))) best = { stop, g, list: on.get(stop.id) };
  }
  if (!best) return null;
  const kit = new Set();
  for (const h of best.list) for (const piece of h.kit) {
    const [name, when] = piece.split("@");
    // Before the day itself only the decorations and the stalls go up.
    if (h.eve && !DECOR.includes(name) && name !== "stalls") continue;
    kit.add(when === "night" ? `${name}@night` : name);
  }
  return { stop: best.stop, g: best.g, kit, names: best.list.map((h) => h.name) };
}

const snowy = (scene, land, stop) => land.biome === "snow"
  || scene.season === "winter" && (land.altitude > 900 || COLD.has(stop.land) || scene.weather?.kind === "snow");

export function prepare(scene) {
  scene.townWaters = shores(scene);
  scene.towns = scene.sea ? [] : arrivals(scene.route, scene.km, REACH + 30);
  scene.town = scene.towns[0] && Math.abs(scene.towns[0].g) < REACH ? scene.towns[0] : null;
  scene.fete = scene.sea ? null : festivalNear(scene.route, scene.km, scene.now);
  // The town's skyline carries its landmark.
  const site = scene.here.site;
  if (site && scene.towns.some((t) => t.stop.id === site.id)) scene.hide.add("landmark");
}

// The skyline stands far off over the valley: it moves at PARALLAX of the ground's pace, so it shows long before the
// gate and lingers after it. It grows from 60% to full size and rises out of the valley as the party nears the walls.
const PARALLAX = .45;
const rise = (town) => clamp(1 - (Math.abs(town.g) - town.wall) / 36);

function skyline(scene, town) {
  const { tile, light, night } = scene, grow = rise(town), x = scene.lead - town.g*scene.unitsPerKm*PARALLAX;
  const s = (town.stop.kind === "city" ? 1 : .8) * (.6 + .4*grow), w = 340*s, h = 110*s;
  if (x + w/2 < 0 || x - w/2 > scene.span) return;
  const d = -town.g, shown = scene.groundAt(d), land = scene.landAt(d);
  const base = horizonOf(shown) + 3 + (1 - grow)*18*s;
  const snow = snowy(scene, land, town.stop) ? "-snow" : "";
  const name = `ride/town-${town.look}-skyline`, key = marks.get(town.stop.id), far = clamp(1 - 2*(square(scene, town)?.seen ?? 0));
  const part = (src, lit, left, top, w, h, alpha = 1) => {
    tile(`${src}${snow}`, left, top, w, h, alpha);
    if (lit && night > .05) light(`${src}-lit`, left, top, w, h, night*alpha);
  };
  part(`${name}-back`, true, x - w/2, base - h, w, h);
  if (key && !OFFSHORE.has(town.stop.id) && far > 0) {
    const sw = 128*s*1.2, sh = 64*s*1.2;
    part(`ride/site-${key}`, LIT_SITES.has(key), x - sw/2, base - 9*s - sh, sw, sh, far);
  }
  part(name, true, x - w/2, base - h, w, h);
}

// Inside the walls the houses would hide the landmark, so it stands at the heart of the town in front of them,
// as wide as the walls allow. seen is how much of it is in view; the skyline's far copy fades as it comes in.
function square(scene, town) {
  const key = marks.get(town.stop.id);
  if (!key) return null;
  const { at, delta } = ground(scene, town), w = Math.min(256, 2*(town.wall*scene.unitsPerKm - 50)), x = at(0);
  if (w < 128 || !dry(scene, x - w/2, x + w/2)) return null;
  return { key, x, w, h: w/2, seen: clamp((Math.min(x + w/2, scene.span) - Math.max(x - w/2, 0)) / w), land: scene.landAt(delta(0)) };
}
function landmark(scene, town, lit) {
  const sq = square(scene, town);
  if (!sq?.seen || lit && !LIT_SITES.has(sq.key)) return;
  const suffix = lit ? "-lit" : snowy(scene, sq.land, town.stop) ? "-snow" : "";
  (lit ? scene.light : scene.tile)(`ride/site-${sq.key}-near${suffix}`, sq.x - sq.w/2, 137 - sq.h, sq.w, sq.h, lit ? scene.night : 1);
}

// A town whose landmark stands out at sea shows it on its island off the skyline, over the water, its fire lit at night
// and thrown out to sea in two beams that wax and wane in turn.
const OFFSHORE = new Set(["alexandria"]);
function lighthouse(scene, town, lit) {
  const key = marks.get(town.stop.id);
  if (!OFFSHORE.has(town.stop.id) || !key || lit && scene.night < .05) return;
  const { tile, light, unitsPerKm, lead, night, clock } = scene, grow = rise(town), s = (town.stop.kind === "city" ? 1 : .8) * (.6 + .4*grow);
  const x = lead - town.g*unitsPerKm*PARALLAX - 150*s, far = clamp(1 - 2*(square(scene, town)?.seen ?? 0));
  if (!far || [x - 75*s, x + 75*s].some((at) => scene.groundAt((at - lead) / unitsPerKm) !== "coast")) return;
  const line = HORIZON + 6 + grow*6, w = 154*s, h = 77*s, left = x - w/2, top = line - 3*s - h;
  if (!lit) {
    tile("ride/coast-islet", x - 75*s, line - 17*s, 150*s, 20*s, far);
    tile(`ride/site-${key}`, left, top, w, h, far);
    return;
  }
  const a = night*far, fx = left + w*100/192, fy = top + h*14/96, sweep = Math.sin(clock*.4);
  light(`ride/site-${key}-lit`, left, top, w, h, a);
  light("ride/coast-glitter-dusk-0", x - 30*s, line, 60*s, 14, a*.8);
  light("ride/coast-beam-r", fx, fy - 36*s, 300*s, 72*s, a*(.6 + .4*sweep));
  light("ride/coast-beam-l", fx - 300*s, fy - 36*s, 300*s, 72*s, a*(.6 - .4*sweep));
  for (const r of [70, 32, 12]) light("glow.svg", fx - r*s, fy - r*s, 2*r*s, 2*r*s, a);
  light(`ride/coast-fire-${Math.floor(clock*3) % 2}`, fx - 3.5*s*1.4, fy - 5*s*1.4, 7*s*1.4, 7*s*1.4, a);
}

// Farms, orchards, irrigation and garden walls thicken toward the town, outside its walls.
const STEP = 3, COUNTRY = ["orchard", "canal", "garden", "orchard", "farm"];
const HOUSES = { china: "tile", tibet: "tibet", india: "india", syria: "stone", anatolia: "terracotta", rome: "terracotta",
  gobi: "yurts", pamir: "yurts" };
const SIZES = { orchard: [120, 36], canal: [140, 20], garden: [110, 30] };
function country(scene, town) {
  const { tile, span, season } = scene, { delta, km } = ground(scene, town);
  for (let k = Math.floor(km(-160) / STEP); k * STEP < km(span + 160); k++) {
    const c = k*STEP, out = Math.abs(c) - town.wall - 1;
    if (out < 0 || Math.abs(c) > REACH || riverAt(town, c) || !owns(scene, town, c)) continue;
    const roll = hash(`town:${town.stop.id}:${k}`);
    if (roll % 100 >= 95 - 70*out/(REACH - town.wall)) continue;
    const d = delta(c + (roll >>> 7) % 10 / 10*STEP*.6);
    const kind = COUNTRY[(roll >>> 12) % COUNTRY.length], depth = (roll >>> 16) % 3, size = [.7, .85, 1][depth];
    const foot = [110, 114, 119][depth], x = scene.groundX(d);
    if (!dry(scene, x - 70*size, x + 70*size) || WATERSIDE.has(scene.groundAt(d))) continue;
    if (kind === "farm") {
      const land = scene.landAt(d), style = HOUSES[land.next.land] ?? "adobe";
      tile(`ride/hamlet-${style}-${(roll >>> 22) % 3}`, x - 50*size, foot - 44*size, 100*size, 44*size);
      continue;
    }
    const [w, h] = SIZES[kind];
    tile(`ride/town-${kind}-${season}`, x - w/2*size, foot - h*size, w*size, h*size);
  }
}

// Who is on the road near a town: water sellers, porters, carts, camels, riders on small mounts, pilgrims. Each
// walks its own stretch of road over LOOP seconds and fades out at its ends.
const ROAD = [["guide", "skin"], ["guide", "bundle"], ["wagon"], ["camel-pack"], ["camel-rider"], ["horse-rider", null, .52],
  ["guide", "jar"], ["monk"]];
const LOADS = { skin: [16, 14, "tail", 0, 4], bundle: [18, 16, "tail", 0, 2], jar: [9, 11, "top", 0, 3] };
const SPAN = 3.5, LOOP = 30;
function walker(scene, look, x, foot, size, east, f, alpha = 1) {
  const k = WALK[look], u = scene.unit*size;
  const left = x - (east ? k.ox : k.w - k.ox)*u, top = foot - k.oy*u;
  if (!dry(scene, left, left + k.w*u)) return null;
  // f is how far through a stride, in twelfths; a walker drawn with more frames shows the one between.
  const n = k.frames ?? FRAMES, frame = f === FRAMES ? "still" : Math.floor(f * n / FRAMES) % n;
  scene.tile(`ride/walk-${look}-${frame}${east ? "" : "-l"}`, left, top, k.w*u, k.h*u, alpha);
  return (name) => [left + (east ? k[name][0] : k.w - k[name][0])*u, top + k[name][1]*u];
}
function traffic(scene, town) {
  const { span, unitsPerKm, clock, still } = scene, { at, km } = ground(scene, town);
  for (let k = Math.floor(km(-160) / SPAN); k * SPAN < km(span + 160); k++) {
    const c0 = k*SPAN, out = Math.abs(c0) - town.wall;
    if (out < 1 || out > 36 || !owns(scene, town, c0)) continue;
    const roll = hash(`road:${town.stop.id}:${k}`);
    if (roll % 100 >= 80*(1 - out/36)) continue;
    let [look, load, size = .7] = ROAD[(roll >>> 7) % ROAD.length];
    if (town.look === "dunhuang" && (roll >>> 3) % 3 === 0) [look, load] = ["monk", null];
    const east = !!((roll >>> 11) & 1), far = (roll >>> 12) & 1, scale = size * (far ? .82 : 1), foot = far ? 129 : 137;
    const phase = (roll >>> 14) % LOOP, t = (clock + phase) % LOOP;
    const speed = WALK[look].stride * scale * scene.unit / cycleOf(look) / unitsPerKm;
    const x = at(c0 + (east ? 1 : -1) * speed * (t - LOOP/2));
    if (x < -120 || x > span + 120) continue;
    const f = still ? FRAMES : ((clock + phase) / cycleOf(look) * FRAMES) % FRAMES;
    const alpha = clamp(Math.min(t, LOOP - t) / 2.5), point = walker(scene, look, x, foot, scale, east, f, alpha);
    if (point && load) {
      const [w, h, anchor, dx, dy] = LOADS[load], [px, py] = point(anchor), u = scene.unit*scale;
      scene.tile(`ride/town-load-${load}${east ? "" : "-l"}`, px - w/2*u + (east ? -dx : dx)*u, py - h*u + dy*u, w*u, h*u, alpha);
    }
  }
}

// Townsfolk in front of the shops, each about its own stretch of the street: they walk a few seconds one way, stop,
// and walk back, or only stand. The far row stands a little up the street and smaller.
const STRIDE_S = .16 * FRAMES;
function townsfolk(scene, town) {
  const { clock, still, unitsPerKm, unit, span } = scene, { at } = ground(scene, town);
  for (const far of [1, 0]) for (let k = Math.ceil(-town.wall / 3); k * 3 < town.wall - 1; k++) {
    const roll = hash(`folk:${town.stop.id}:${k}:${far}`);
    if (roll % 10 < (far ? 6 : 4)) continue;
    const who = localOf(town.look, roll >>> 10), size = (.66 + (roll >>> 20) % 4 * .02) * (far ? .88 : 1);
    const speed = FOLK[who].stride * size * unit / STRIDE_S / unitsPerKm;
    const walk = 3 + (roll >>> 13) % 4, pause = 2 + (roll >>> 16) % 4, t = (clock + (roll >>> 5) % 97) % (2*(walk + pause));
    const idle = still || (roll >>> 24) % 4 === 0, back = !idle && t >= walk + pause;
    const moving = !idle && (t < walk || back && t < 2*walk + pause);
    const gone = idle ? 0 : back ? Math.max(0, 2*walk + pause - t) : Math.min(t, walk);
    const out = !!(roll & 1 << 9), east = out !== back;
    const x = at(k*3 + (roll >>> 4) % 10 / 10 + (out ? 1 : -1) * gone * speed - walk * speed / 2);
    if (x < -20 || x > span + 20 || !dry(scene, x)) continue;
    local(scene, who, x, far ? 134 : 139, size, east, moving ? (t % STRIDE_S) / STRIDE_S * FRAMES : FRAMES);
  }
}

// The street between the gates, in tiles of TILE units in two variants.
const TILE = 240;
function streets(scene, town, layer) {
  const { clipped, span } = scene, tile = layer === "lit" ? scene.light : scene.tile, { at, delta } = ground(scene, town);
  const land = scene.landAt(delta(0)), walls = ashore(scene, at(0), at(-town.wall), at(town.wall));
  if (!walls || walls[1] < 0 || walls[0] > span) return;
  const [l, r] = walls, suffix = layer === "lit" ? "-lit" : snowy(scene, land, town.stop) ? "-snow" : "";
  const alpha = layer === "lit" ? scene.night : 1;
  clipped(l, r, 30, 137, (box) => {
    for (let x = l, i = 0; x < r; x += TILE, i++) if (x + TILE > 0 && x < span)
      tile(`ride/town-${town.look}-street-${hash(`${town.stop.id}:${i}`) % 2 ? "b" : "a"}${suffix}`, x, 36, TILE, 100, alpha, box);
  });
}

function gates(scene, town, part) {
  const tile = part.endsWith("lit") ? scene.light : scene.tile, { at, delta } = ground(scene, town), land = scene.landAt(delta(0));
  const suffix = part.endsWith("lit") ? "-lit" : snowy(scene, land, town.stop) ? "-snow" : "";
  const name = `ride/town-${town.look}-gate${part.startsWith("front") ? "-front" : ""}${suffix}`;
  for (const c of [-town.wall, town.wall]) if (dry(scene, at(c) - 60, at(c) + 60))
    tile(name, at(c) - 100, 0, 200, 180, suffix === "-lit" ? scene.night : 1);
}

// Baghdad's road crosses the Tigris on a bridge of boats outside the walls; Khotan's fords the river where the jade
// is found, and searchers wade in it. Each takes the km [from, to] before the town's wall. The river's picture is
// 70% water where the road crosses it.
const RIVERS = { baghdad: { from: 3, to: 16, art: "tigris" }, khotan: { from: 3, to: 13, art: "jade" } };
const riverAt = (town, c) => {
  const spec = RIVERS[town.look];
  return spec && c > -town.wall - spec.to - 4 && c < -town.wall - spec.from + 4;
};
function river(scene, town, part) {
  const spec = RIVERS[town.look];
  if (!spec) return;
  const { tile, clock, still, span } = scene, { at } = ground(scene, town);
  const l = at(-town.wall - spec.to), r = at(-town.wall - spec.from), mid = (l + r)/2, w = (r - l)/.7;
  const bob = still ? 0 : Math.sin(clock*1.4);
  if (mid + w/2 < 0 || mid - w/2 > span || !dry(scene, l, r)) return;
  if (part === "verge") {
    tile(`ride/town-${spec.art}`, mid - w/2, 96, w, 84);
    if (spec.art === "tigris") {
      tile("guffa-a", mid - w*.12, 120 + bob*.4, 14, 14);
      tile("skiff-a-r", mid + w*.05, 104 + bob*.6, 20, 20);
      tile("ride/town-tigris-bridge", l - 10, 130, r - l + 20, 40);
    } else for (const [dx, y, n] of [[-.3, 126, 0], [.02, 116, 1], [.24, 168, 2]]) {
      const f = still ? "a" : Math.floor(clock*.7 + n) % 2 ? "b" : "a";
      tile(`washer-${f}${n % 2 ? "-r" : ""}`, mid + dx*w, y - 15, 22, 19);
    }
  }
  if (part === "front" && spec.art === "tigris") tile("ride/town-tigris-rail", l - 10, 130, r - l + 20, 40);
}

// A festival dresses the street of its town: decorations over the road, stalls, a crowd, a fire, lamps, a
// procession; fireworks and kites over it.
function festival(scene, depth) {
  const f = scene.fete;
  if (!f) return;
  const { tile, light, clock, still, night, unit, span } = scene, { at, delta } = ground(scene, f), dark = night > .05;
  const has = (k) => f.kit.has(k) || f.kit.has(`${k}@night`) && night > .35;
  if (at(-6) > span + 160 || at(6) < -160 || !dry(scene, at(-6), at(6))) return;
  const decor = DECOR.find((d) => has(d));
  if (depth === "verge") {
    if (has("stalls")) tile("ride/town-fete-stalls", at(2.5) - 60, 87, 120, 50);
    if (has("lamps")) {
      tile("ride/town-fete-lamps", at(-1) - 50, 124, 100, 14);
      if (dark) light("ride/town-fete-lamps-lit", at(-1) - 50, 124, 100, 14, night);
    }
    if (has("fire")) {
      tile(`ride/town-fete-fire-${still ? 0 : Math.floor(clock*2) % 2}`, at(-3.2) - 12, 108, 24, 30);
      if (dark) light("glow.svg", at(-3.2) - 45, 75, 90, 90, night*.8);
    }
    if (has("caravan")) for (const [c, name] of [[-4.5, "camp-camel"], [-3, "camp-camel-lead"]]) {
      const [w, h] = CAMP[name];
      tile(`ride/${name}`, at(c) - w*.35, 137 - h*.7, w*.7, h*.7);
    }
    // The crowd stands about, now and then one turning to look the other way.
    if (has("crowd")) for (const i of [1, 3, 0, 2, 4]) {
      const roll = hash(`fete:${f.stop.id}:${i}`), turned = !still && Math.floor(clock/5 + roll % 7) % 3 === 0;
      local(scene, localOf(lookOf(f.stop), roll >>> 3), at(-1.6 + i*.75), 140 - (i % 2)*3, (.66 + roll % 4 * .02) * (i % 2 ? .92 : 1),
        !!(i % 2) !== turned, FRAMES);
    }
    if (has("procession") || has("races")) {
      const races = has("races"), loop = races ? 10 : 40, t = still ? .5 : (clock / loop) % 1;
      const lead = -5 + 10*t, alpha = clamp(Math.min(t, 1 - t)*8), f2 = (look) => still ? FRAMES : (clock / cycleOf(look) * FRAMES * (races ? 2 : 1)) % FRAMES;
      const who = races ? ["horse-rider", "horse-rider"] : ["horse-rider", "guide", "guide", "monk"];
      who.forEach((look, i) => walker(scene, look, at(lead - i*1.1), 138 + (i % 2)*2, look === "horse-rider" ? .62 : .66, true, f2(look), alpha));
    }
  }
  if (depth === "front" && decor) {
    tile(`ride/town-fete-${decor}`, at(0) - 80, 6, 160, 44);
    if (dark && decor.startsWith("lanterns")) light(`ride/town-fete-${decor}-lit`, at(0) - 80, 6, 160, 44, night);
  }
  if (depth === "air") {
    if (has("kites")) [[-2, 34, 0], [2.6, 46, 1]].forEach(([c, y, i]) => {
      const sway = still ? 0 : Math.sin(clock*.8 + i*2)*3;
      tile(`kite-${i ? "blue" : "red"}.svg`, at(c) + sway, y + sway*.4, 9, 16);
    });
    if (has("petals")) {
      const t = still ? 0 : (clock / 14) % 1;
      tile("petals.svg", at(-1) - 60 + t*12, 30 + t*40, 120, 90, .8);
    }
    if (has("fireworks") && night > .35) ["gold", "red", "green"].forEach((col, i) => {
      const t = still ? .6 : (clock / (2.3 + i*.47) + i*.3) % 1, size = 26 + t*14;
      light(`firework-${col}.svg`, at(-3 + i*3) - size/2, 26 + i*9 - size/2, size, size, clamp(1.4 - t*1.4));
    });
    const river = scene.here.crossing;
    if (river && Math.abs(river.delta - delta(0)) < 40) {
      const x = scene.groundX(river.delta), bob = still ? 0 : Math.sin(clock*2)*.6;
      if (has("dragonboats")) tile("dragonboat-r.svg", x - 30, 108 + bob, 34, 11);
      if (has("boats")) tile("boat-r.svg", x - 12, 100 + bob, 24, 20);
      if (has("floats")) for (let i = 0; i < 3; i++) light("floatlamp.svg", x - 40 + i*30, 112 + i*4, 7, 6);
    }
  }
}

const each = (scene, draw) => { for (const town of scene.towns) draw(town); };

export function far(scene) {
  each(scene, (town) => skyline(scene, town));
}

export function field(scene) {
  each(scene, (town) => { country(scene, town); lighthouse(scene, town, false); });
}

// Each part's lights are drawn right after it, so what stands before them hides them.
export function verge(scene) {
  const dark = scene.night > .05;
  each(scene, (town) => {
    if (dark) lighthouse(scene, town, true);
    river(scene, town, "verge");
    streets(scene, town, "street");
    if (dark) streets(scene, town, "lit");
    landmark(scene, town, false);
    if (dark) landmark(scene, town, true);
    gates(scene, town, "back");
    if (dark) gates(scene, town, "back-lit");
    traffic(scene, town);
    townsfolk(scene, town);
  });
  festival(scene, "verge");
}

export function front(scene) {
  each(scene, (town) => {
    river(scene, town, "front");
    gates(scene, town, "front");
    if (scene.night > .05) gates(scene, town, "front-lit");
  });
  festival(scene, "front");
}

export function air(scene) {
  festival(scene, "air");
}
