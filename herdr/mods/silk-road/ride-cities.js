// Arriving at a city, passing through it and leaving it, and the festivals of the towns on the way.
import { hash } from "./encounters.js";
import { LANDMARKS, PLACES } from "./scene.js";
import { LIT_SITES, SITE_HEIGHT } from "./ride-sites.js";
import { WALK, FRAMES, CAMP } from "./ride-walk.js";
import { FOLK, LOCALS } from "./ride-folk-art.js";
import { happeningsOn } from "./festivals.js";
import { today } from "./calendar.js";
import { horizonOf, WATERSIDE, POSE_MS } from "./ride.js";
import { HORIZON } from "./ride-coast.js";

const clamp = (x) => Math.min(1, Math.max(0, x));
// Seconds a walker takes for a stride, at the party's step.
const cycleOf = (look) => POSE_MS/1000 * (WALK[look].frames ?? FRAMES);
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
// there. at(c) is the x of the ground c km past the middle, on the road, or in the fields behind it.
const placed = (toX, perKm) => (scene, town) => {
  const middle = scene.partyAt - town.g;
  return { at: (c) => scene[toX](middle + c), delta: (c) => middle + c, km: (x) => (x - scene[toX](middle)) / scene[perKm] };
};
const ground = placed("roadX", "roadPerKm"), fields = placed("groundX", "unitsPerKm");
// People keep their spacing in the picture, however much road a km takes there.
const spacing = (scene, km) => km * scene.mapPerKm / scene.roadPerKm;
// The stretches of the picture over water: the road meets the sea at lead + km*roadPerKm, give or take the
// winding of their edge. Nothing of a town stands on them.
const SHORE = 45;
const shores = (scene) => scene.pieces.filter((p) => !p.step && p.land.biome === "sea")
  .map((p) => [scene.lead + p.from*scene.roadPerKm - SHORE, scene.lead + p.to*scene.roadPerKm + SHORE]);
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
  scene.towns = scene.sea ? [] : arrivals(scene.route, scene.km, REACH + Math.max(30, scene.fieldKm(30)));
  scene.town = scene.towns[0] && Math.abs(scene.towns[0].g) < REACH ? scene.towns[0] : null;
  scene.fete = scene.sea ? null : festivalNear(scene.route, scene.km, scene.now);
  scene.river = tigris(scene);
  // The town's skyline carries its landmark.
  const site = scene.here.site;
  if (site && scene.towns.some((t) => t.stop.id === site.id)) scene.hide.add("landmark");
}

// The skyline stands far off over the valley: it moves at PARALLAX of the fields' pace, so it shows long before the
// gate and lingers after it. It grows from 60% to full size and rises out of the valley as the party nears the walls.
const PARALLAX = .45;
const rise = (town) => clamp(1 - (Math.abs(town.g) - town.wall) / 36);
// The landmark stands at the heart of the skyline from first sight to last. By the walls it has grown until its top
// is at CROWN, over the roofs of the street. A low one grows only to WIDEST, then stands on higher ground instead,
// its top at LOWEST and its foot behind the houses.
const CROWN = 14, WIDEST = 320, LOWEST = 28;

function skyline(scene, town) {
  const { tile, light, night } = scene, grow = rise(town), x = scene.farX(-town.g, PARALLAX);
  const s = (town.stop.kind === "city" ? 1 : .8) * (.6 + .4*grow), w = 340*s, h = 110*s;
  if (x + w/2 < 0 || x - w/2 > scene.span) return;
  const d = -town.g, shown = scene.groundAt(d), land = scene.landAt(d);
  const base = horizonOf(shown) + 3 + (1 - grow)*18*s;
  const snow = snowy(scene, land, town.stop) ? "-snow" : "";
  const name = `ride/town-${town.look}-skyline`, key = marks.get(town.stop.id);
  const part = (src, lit, left, top, w, h) => {
    tile(`${src}${snow}`, left, top, w, h);
    if (lit && night > .05) light(`${src}-lit`, left, top, w, h, night);
  };
  part(`${name}-back`, true, x - w/2, base - h, w, h);
  if (key && !OFFSHORE.has(town.stop.id)) {
    const tall = SITE_HEIGHT[key]/2, sw = Math.min(WIDEST, (horizonOf(shown) - 6 - CROWN) / tall) * (.6 + .4*grow);
    const foot = base - 9*s - grow*Math.max(0, base - 9*s - sw*tall - LOWEST);
    part(`ride/site-${key}-near`, LIT_SITES.has(key), x - sw/2, foot - sw/2, sw, sw/2);
  }
  part(name, true, x - w/2, base - h, w, h);
}

// A town whose landmark stands out at sea shows it on its island off the skyline, over the water, its fire lit at night
// and thrown out to sea in two beams that wax and wane in turn.
const OFFSHORE = new Set(["alexandria"]);
function lighthouse(scene, town, lit) {
  const key = marks.get(town.stop.id);
  if (!OFFSHORE.has(town.stop.id) || !key || lit && scene.night < .05) return;
  const { tile, light, unitsPerKm, mid, night, clock } = scene, grow = rise(town), s = (town.stop.kind === "city" ? 1 : .8) * (.6 + .4*grow);
  const x = scene.farX(-town.g, PARALLAX) - 150*s;
  if ([x - 75*s, x + 75*s].some((at) => scene.groundAt((at - mid) / unitsPerKm) !== "coast")) return;
  const line = HORIZON + 6 + grow*6, w = 154*s, h = 77*s, left = x - w/2, top = line - 3*s - h;
  if (!lit) {
    tile("ride/coast-islet", x - 75*s, line - 17*s, 150*s, 20*s);
    tile(`ride/site-${key}`, left, top, w, h);
    return;
  }
  const a = night, fx = left + w*100/192, fy = top + h*14/96, sweep = Math.sin(clock*.4);
  light(`ride/site-${key}-lit`, left, top, w, h, a);
  light("ride/coast-glitter-dusk-0", x - 30*s, line + 7 - 3.55*s, 60*s, 7.1*s, a*.8);
  light("ride/coast-beam-r", fx, fy - 36*s, 300*s, 72*s, a*(.6 + .4*sweep));
  light("ride/coast-beam-l", fx - 300*s, fy - 36*s, 300*s, 72*s, a*(.6 - .4*sweep));
  for (const r of [70, 32, 12]) light("glow.svg", fx - r*s, fy - r*s, 2*r*s, 2*r*s, a);
  light(`ride/coast-fire-${Math.floor(clock*3) % 2}`, fx - 3.5*s*1.4, fy - 5*s*1.4, 7*s*1.4, 7*s*1.4, a);
}

// Farms, orchards, irrigation and garden walls thicken toward the town, outside its walls.
const STEP = 3, COUNTRY = ["orchard", "canal", "garden", "orchard", "farm"];
// How each land builds its farms and hamlets; the herders of the grasslands, the Gobi and the Pamir live in yurts.
const HOUSES = { china: "tile", tibet: "tibet", india: "india", syria: "stone", anatolia: "terracotta", rome: "terracotta",
  persia: "persia", tarim: "tarim", mesopotamia: "rivers", gobi: "yurts", pamir: "yurts" };
const GRASSLAND = new Set(["suyab", "karakol", "naryn", "xining"]);
export const pastoral = (place) => GRASSLAND.has(place.id);
export const housing = (land) => pastoral(land.next) || pastoral(land.prev) ? "yurts" : HOUSES[land.next.land] ?? "adobe";
// What is planted beside the road, by the way a land builds, at its full size in units; snow lies on it where the ground
// is white.
const GROVES = { tile: "china", rivers: "palms", india: "india", stone: "west", terracotta: "west", tibet: "tibet" };
export const PLANTED = { orchard: [240, 80], canal: [280, 64], garden: [220, 80] };
const white = (scene, d) => /^snow$|-winter$/.test(scene.groundAt(d));
export function grove(scene, kind, d, x, foot, size = 1, far = "") {
  const [w, h] = PLANTED[kind], region = GROVES[housing(scene.landAt(d))] ?? "dry";
  scene.tile(`ride/grove-${region}-${kind}-${white(scene, d) ? "snow" : scene.season}${far}`, x - w/2*size, foot - h*size, w*size, h*size);
}
// Draws a farm in the manner of its land, standing at x, foot; its roofs are white where the ground is, and its windows
// shine after dark.
export function farm(scene, style, k, d, x, foot, size, wide = 120, high = 60, kind = "hamlet") {
  const file = `ride/${kind}-${style}${kind === "hamlet" ? `-${k}` : ""}`, box = [x - wide/2*size, foot - high*size, wide*size, high*size];
  scene.tile(white(scene, d) ? `${file}-snow` : file, ...box);
  scene.light(`${file}-lit`, ...box, scene.night);
}
function country(scene, town) {
  const { span } = scene, { delta, km } = fields(scene, town), step = scene.fieldKm(STEP);
  for (let k = Math.floor(km(-160) / step); k * step < km(span + 160); k++) {
    const c = k*step, out = Math.abs(c) - town.wall - 1;
    if (out < 0 || Math.abs(c) > REACH || riverAt(scene, town, c) || !owns(scene, town, c)) continue;
    const roll = hash(`town:${town.stop.id}:${k}`);
    if (roll % 100 >= 95 - 70*out/(REACH - town.wall)) continue;
    const d = delta(c + (roll >>> 7) % 10 / 10*step*.6);
    const kind = COUNTRY[(roll >>> 12) % COUNTRY.length], depth = (roll >>> 16) % 3, size = [.7, .85, 1][depth];
    const foot = [110, 113, 116][depth], x = scene.groundX(d);
    // The shore leans, so its water can come this much nearer than where the land changes.
    const clear = (70*size + 60) / scene.unitsPerKm;
    if (!dry(scene, x - 70*size, x + 70*size) || [d - clear, d, d + clear].some((at) => WATERSIDE.has(scene.groundAt(at)))) continue;
    if (kind === "farm") {
      farm(scene, housing(scene.landAt(d)), (roll >>> 22) % 3, d, x, foot, size*1.2);
      continue;
    }
    grove(scene, kind, d, x, foot, size/2, "-far");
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
  const { span, roadPerKm, clock, still } = scene, { at, km, delta } = ground(scene, town), every = spacing(scene, SPAN);
  for (let k = Math.floor(km(-160) / every); k * every < km(span + 160); k++) {
    const c0 = k*every, out = Math.abs(c0) - town.wall;
    const aboard = scene.overRiver(delta(c0));
    if (out < 1 || out > 36 && !aboard || !owns(scene, town, c0)) continue;
    const roll = hash(`road:${town.stop.id}:${k}`);
    if (roll % 100 >= Math.max(80*(1 - out/36), aboard ? 35 : 0)) continue;
    let [look, load, size = .7] = ROAD[(roll >>> 7) % ROAD.length];
    if (town.look === "dunhuang" && (roll >>> 3) % 3 === 0) [look, load] = ["monk", null];
    const east = !!((roll >>> 11) & 1), far = (roll >>> 12) & 1 && !aboard, scale = size * (far ? .82 : 1), foot = far ? 133 : 138;
    const phase = (roll >>> 14) % LOOP, t = (clock + phase) % LOOP;
    const speed = WALK[look].stride * scale * scene.unit / cycleOf(look) / roadPerKm;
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
function townsfolk(scene, town) {
  const cycle = POSE_MS/1000 * FRAMES;
  const { clock, still, roadPerKm, unit, span } = scene, { at } = ground(scene, town), every = spacing(scene, 3);
  for (const far of [1, 0]) for (let k = Math.ceil(-town.wall / every); k * every < town.wall - every/3; k++) {
    const roll = hash(`folk:${town.stop.id}:${k}:${far}`);
    if (roll % 10 < (far ? 6 : 4)) continue;
    const who = localOf(town.look, roll >>> 10), size = (.66 + (roll >>> 20) % 4 * .02) * (far ? .88 : 1);
    const speed = FOLK[who].stride * size * unit / cycle / roadPerKm;
    const walk = 3 + (roll >>> 13) % 4, pause = 2 + (roll >>> 16) % 4, t = (clock + (roll >>> 5) % 97) % (2*(walk + pause));
    const idle = still || (roll >>> 24) % 4 === 0, back = !idle && t >= walk + pause;
    const moving = !idle && (t < walk || back && t < 2*walk + pause);
    const gone = idle ? 0 : back ? Math.max(0, 2*walk + pause - t) : Math.min(t, walk);
    const out = !!(roll & 1 << 9), east = out !== back;
    const x = at(k*every + (roll >>> 4) % 10 / 30 * every + (out ? 1 : -1) * gone * speed - walk * speed / 2);
    if (x < -20 || x > span + 20 || !dry(scene, x)) continue;
    local(scene, who, x, far ? 134 : 139, size, east, moving ? (t % cycle) / cycle * FRAMES : FRAMES);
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
      tile(`ride/town-${town.look}-street-${hash(`${town.stop.id}:${i}`) % 2 ? "b" : "a"}${suffix}`, x, 36, TILE, 100, alpha, box, .5);
  });
}

function gates(scene, town, part) {
  const tile = part.endsWith("lit") ? scene.light : scene.tile, { at, delta } = ground(scene, town), land = scene.landAt(delta(0));
  const suffix = part.endsWith("lit") ? "-lit" : snowy(scene, land, town.stop) ? "-snow" : "";
  const name = `ride/town-${town.look}-gate${part.startsWith("front") ? "-front" : ""}${suffix}`;
  for (const c of [-town.wall, town.wall]) if (dry(scene, at(c) - 60, at(c) + 60))
    tile(name, at(c) - 100, 0, 200, 180, suffix === "-lit" ? scene.night : 1);
}

// Khotan's road fords the river where the jade is found, and searchers wade in it. It takes the fields' km [from, to]
// before the town's wall. Its picture is 70% water where the road crosses it.
const JADE = { from: 3, to: 13 };
const riverAt = (scene, town, c) => town.stop.id === scene.river?.town.stop.id ? scene.river.from < scene.partyAt - town.g + c && scene.partyAt - town.g + c < scene.river.to
  : town.look === "khotan" && c > -town.wall - scene.fieldKm(JADE.to + 4) && c < -town.wall - scene.fieldKm(JADE.from - 4);
function river(scene, town) {
  if (town.look !== "khotan") return;
  const { tile, clock, still, span } = scene, wall = ground(scene, town).at(-town.wall);
  const l = wall - JADE.to*scene.mapPerKm, r = wall - JADE.from*scene.mapPerKm, mid = (l + r)/2, w = (r - l)/.7;
  if (mid + w/2 < 0 || mid - w/2 > span || !dry(scene, l, r)) return;
  tile("ride/town-jade", mid - w/2, 96, w, 84);
  for (const [dx, y, n] of [[-.3, 126, 0], [.02, 116, 1], [.24, 168, 2]]) {
    const f = still ? "a" : Math.floor(clock*.7 + n) % 2 ? "b" : "a";
    tile(`washer-${f}${n % 2 ? "-r" : ""}`, mid + dx*w, y - 15, 22, 19);
  }
}

// The Tigris lies before Baghdad's walls, BROAD units of road from bank to bank or as much of it as the last town
// leaves room for, and at most BROADEST km. l and r are where its banks
// begin and from and to the same in km from the party, or null where there is no river near.
const BROAD = 2000, BROADEST = 80, BANK = 170, NARROW = 13;
function tigris(scene) {
  if (scene.sea) return null;
  const towns = arrivals(scene.route, scene.km, Infinity), town = towns.find((t) => t.look === "baghdad");
  if (!town || Math.abs(town.g) > BROADEST + 90) return null;
  const { mapPerKm, roadPerKm } = scene, { at, delta } = ground(scene, town), gap = 3*mapPerKm/roadPerKm;
  const last = towns.filter((t) => t.g > town.g).sort((a, b) => a.g - b.g)[0];
  const room = last ? last.g - town.g - last.wall - town.wall - 2*gap : 0, c = -town.wall - gap;
  if (!last) return null;
  const wide = Math.max(NARROW*mapPerKm/roadPerKm, Math.min(BROAD/roadPerKm, BROADEST, room));
  const l = at(c - wide), r = at(c);
  return dry(scene, l, r) ? { town, l, r, from: delta(c - wide), to: delta(c) } : null;
}

// The rows of open water, each with how much of the road's pace it passes at: the far shore goes with the fields.
const REACHES = [[92, 120, .25], [120, 133, .6], [133, 180, 1]], STRETCH = 384, DECK = 240;
function broad(scene, part) {
  const { tile, clipped, clock, still, span, scroll, travel, river: { l, r } } = scene;
  if (r < 0 || l > span) return;
  const bank = Math.min(BANK, (r - l)/2), wave = still ? 0 : Math.floor(clock*.9) % 2, land = bank*.24;
  // Lays a picture w by h, its top at y, over and over from x0 on, and shows it between from and to in rows y0 to y1.
  const repeat = (src, [w, h], x0, y, from, to, y0 = y, y1 = y + h) => clipped(from, to, y0, y1, (box) => {
    for (let x = x0 + Math.floor((Math.max(0, from) - x0) / w)*w; x < Math.min(span, to); x += w) tile(src, x, y, w, h, 1, box, .5);
  });
  if (part === "front") return repeat("ride/town-tigris-rail", [DECK, 14], l + land, 144, l + land, r - land);
  for (const [y0, y1, near] of REACHES)
    repeat(`ride/town-tigris-water-${wave}`, [STRETCH, 88], -(scroll*(1 - near) + travel*near) % STRETCH, 92, l + bank, r - bank, y0, y1);
  tile(`ride/town-tigris-bank-l-${wave}`, l, 92, bank, 88, 1, null, .5);
  tile(`ride/town-tigris-bank-r-${wave}`, r - bank, 92, bank, 88, 1, null, .5);
  boats(scene, l + bank, r - bank);
  repeat("ride/town-tigris-bridge", [DECK, 44], l + land, 122, l + land, r - land);
}

// Round basket boats, skiffs and sails out on the water, drifting; one that nears the bank fades from sight.
const CRAFT = [["guffa", 13, 14], ["skiff", 20, 20], ["felucca", 26, 32], ["guffa", 13, 14]], EVERY = 105;
function boats(scene, l, r) {
  const { tile, clock, still, span, scroll, travel } = scene;
  for (const [n, [y, near]] of [[117, .3], [125, .6]].entries()) {
    const gone = scroll*(1 - near) + travel*near;
    for (let k = Math.floor((gone - 60) / EVERY); k*EVERY < gone + span + 60; k++) {
      const roll = hash(`boat:${n}:${k}`);
      if (roll % 10 < 3) continue;
      const [name, w, h] = CRAFT[(roll >>> 4) % CRAFT.length], size = n ? 1 : .78, east = (roll >>> 7) & 1, beat = clock*.7 + roll % 9;
      const x = k*EVERY - gone + (roll >>> 9) % 60 + (still ? 0 : Math.sin(clock*.05 + roll % 6)*14);
      const alpha = clamp(Math.min(x - l, r - x) / 30), foot = y + (roll >>> 13) % 4 + (still ? 0 : Math.sin(beat*2)*.4);
      if (alpha > 0) tile(`${name}-${!still && Math.floor(beat) % 2 ? "b" : "a"}${east ? "-r" : ""}`, x - w*size/2, foot - h*size, w*size, h*size, alpha);
    }
  }
}

// A festival dresses the street of its town: decorations over the road, stalls, a crowd, a fire, lamps, a
// procession; fireworks and kites over it.
function festival(scene, depth) {
  const f = scene.fete;
  if (!f) return;
  const { tile, light, clock, still, night, unit, span } = scene, { at: along, delta } = ground(scene, f), at = (c) => along(spacing(scene, c)), dark = night > .05;
  const has = (k) => f.kit.has(k) || f.kit.has(`${k}@night`) && night > .35;
  if (at(-6) > span + 160 || at(6) < -160 || !dry(scene, at(-6), at(6))) return;
  const decor = DECOR.find((d) => has(d));
  if (depth === "verge") {
    if (decor) tile("ride/town-fete-poles", at(0) - 80, 4, 160, 132);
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
  if (scene.river) broad(scene, "verge");
  each(scene, (town) => {
    if (dark) lighthouse(scene, town, true);
    river(scene, town);
    streets(scene, town, "street");
    if (dark) streets(scene, town, "lit");
    gates(scene, town, "back");
    if (dark) gates(scene, town, "back-lit");
    traffic(scene, town);
    townsfolk(scene, town);
  });
  festival(scene, "verge");
}

export function front(scene) {
  if (scene.river) broad(scene, "front");
  each(scene, (town) => {
    gates(scene, town, "front");
    if (scene.night > .05) gates(scene, town, "front-lit");
  });
  festival(scene, "front");
}

export function air(scene) {
  festival(scene, "air");
}
