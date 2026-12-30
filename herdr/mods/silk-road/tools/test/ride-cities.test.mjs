import { test } from "node:test";
import assert from "node:assert/strict";
import { walk, alone, hasArt } from "./scene.mjs";
import { rideAlong, landscape, lands, drying } from "../../ride.js";
import * as TOWNS from "../../ride-cities.js";
import { routeFor } from "../../journey.js";
import { EDGES, KM_PER_HOUR, PLACES, LANDMARKS } from "../../scene.js";
import { LIT_SITES, SITE_HEIGHT } from "../../ride-sites.js";
import { arrival, festivalNear, lookOf, stageAt, CITIES, REACH } from "../../ride-cities.js";

const NOON = { hour: 12, dawn: 0, dusk: 0, night: 0, moon: 4, moonlight: 1 };
const NIGHT = { hour: 23, dawn: 0, dusk: 0, night: 1, moon: 4, moonlight: 1 };
const SUMMER = Date.UTC(2026, 6, 14, 12);
const km = (path, id, g) => {
  const route = routeFor({ path }), stop = route.stops.find((s) => s.id === id);
  return { path, d: Math.max(0, Math.min(1, (stop.d * route.km + g) / route.km)) };
};
const ride = (trip, { sky = NOON, now = SUMMER, still = false, season = "summer", working = true, width = 1584, party = null } = {}) =>
  rideAlong({ trip, agent: { address: "a", status: working ? "working" : "idle" }, name: "a", kind: "camel", season, sky,
    width, height: 390, elapsed: 2600, now, still, party });
const images = (tree) => [...walk(tree)].filter((el) => el.src && el.kind !== "path");
const sources = (tree) => images(tree).map((el) => el.src.replace("mods/silk-road/art/", ""));
const has = (tree, re) => sources(tree).some((s) => re.test(s));
const count = (tree) => [...walk(tree)].length;

const ARRIVE = ["country", "traffic", "skyline", "gate", "streets"];
const sequence = (path, id, gs) => {
  const route = routeFor({ path }), at = route.stops.find((s) => s.id === id).d * route.km;
  const seen = gs.map((g) => arrival(route, at + g)?.stage).filter((s, i, all) => s !== all[i - 1]);
  return seen;
};

test("a town comes in stages by distance, and goes in the same stages reversed", () => {
  const before = Array.from({ length: 76 }, (_, i) => -75 + i);
  const after = Array.from({ length: 76 }, (_, i) => i);
  assert.deepEqual(sequence(["bukhara", "samarkand"], "samarkand", before), ARRIVE);
  assert.deepEqual(sequence(["samarkand", "bukhara"], "samarkand", after), [...ARRIVE].reverse());
  assert.deepEqual(sequence(["luoyang", "changan"], "changan", before), ARRIVE);
  const route = routeFor({ path: ["samarkand", "bukhara"] });
  assert.equal(arrival(route, 5).departing, true);
  assert.equal(arrival(routeFor({ path: ["bukhara", "samarkand"] }), route.km - 5).departing, false);
  assert.equal(stageAt(REACH + 1), null);
});

test("what is drawn follows the stage: farms, then traffic and the skyline, the gate, the streets, and back", () => {
  const path = ["bukhara", "samarkand"];
  const far = ride(km(path, "samarkand", -70));
  assert.ok(has(far, /ride\/grove-\w+-(orchard|canal|garden)-summer|ride\/hamlet-/), "farms and orchards");
  assert.ok(!has(far, /town-samarkand-(gate|street)/));
  const road = ride(km(path, "samarkand", -44));
  assert.ok(has(road, /ride\/town-load-(skin|bundle|jar)/) || images(road).filter((el) => /walk-(guide|wagon|camel|horse|monk)/.test(el.src)).length > 2,
    "people on the road");
  assert.ok(has(road, /town-samarkand-skyline-back/), "the skyline over the valley");
  const gate = ride(km(path, "samarkand", -24));
  assert.ok(has(gate, /town-samarkand-gate\.png/) && has(gate, /town-samarkand-gate-front\.png/));
  const inside = ride(km(path, "samarkand", 0));
  assert.ok(has(inside, /town-samarkand-street-[ab]\.png/));
  assert.ok(has(inside, /^ride\/folk-(sogdian|persian-woman|tarim-man)-/), "Samarkand's own townsfolk walk its street");
  assert.ok(!has(inside, /^ride\/folk-(han|byz|arab)-/));
  const gone = ride(km(["samarkand", "bukhara"], "samarkand", 70));
  assert.ok(!has(gone, /town-samarkand-(gate|street)/));
});

test("a town's landmark stands behind it from first sight to last, its top clear of the roofs", () => {
  const path = ["tashkent", "samarkand", "bukhara"], order = (tree, re) => images(tree).findLastIndex((el) => re.test(el.src));
  for (const sky of [NOON, NIGHT]) {
    let was = null;
    for (let g = -56; g <= 56; g += 4) {
      const tree = ride(km(path, "samarkand", g), { sky }), seen = images(tree).filter((el) => /ride\/site-samarkand-near\.png/.test(el.src));
      assert.equal(seen.length, 1, `one landmark, ${g} km past`);
      const { left, top, w, h } = seen[0].style, middle = left + w/2;
      assert.ok(left + w > 0 && left < 1584, `in view ${g} km past`);
      assert.ok(was === null || middle <= was, "it falls behind little by little");
      was = middle;
      const street = order(tree, /town-samarkand-street-[ab]\.png/);
      if (street < 0 || Math.abs(g) > 24) continue;
      assert.ok(order(tree, /site-samarkand-near/) < street, "behind the houses");
      assert.ok(left >= 0 && left + w <= 1584, "the whole of it in view from the streets");
      assert.ok(top + h*.02 < 49*390/180, "over the tallest roof");
    }
  }
  const walled = LANDMARKS.filter((l) => ["city", "town", "port"].includes(PLACES.find((p) => p.id === l.place)?.kind));
  assert.ok(walled.length > 30);
  for (const { key } of walled) for (const v of ["", "-snow", ...LIT_SITES.has(key) ? ["-lit"] : []])
    assert.ok(hasArt(`art/ride/site-${key}-near${v}.png`), `${key}${v}`);
  for (const { key, place } of walled.filter((l) => l.key !== "alexandria")) {
    const e = EDGES.find((e) => !e.sea && (e.a === place || e.b === place));
    const { style } = images(ride(km([e.a === place ? e.b : e.a, place], place, -1))).find((el) => el.src.includes(`site-${key}-near`));
    const top = (style.top + style.h*(1 - SITE_HEIGHT[key])) / (390/180);
    assert.ok(top >= 10 && top <= 36, `${key} stands clear of the roofs: row ${top}`);
  }
});

test("each of the six cities has its own pictures; other towns use their region's", () => {
  const neighbour = (id) => EDGES.find((e) => !e.sea && (e.a === id || e.b === id));
  for (const id of CITIES) {
    const e = neighbour(id), path = [e.a === id ? e.b : e.a, id];
    const inside = ride(km(path, id, -3)), gate = ride(km(path, id, -(routeFor({ path }).stops.at(-1).kind === "city" ? 24 : 13)));
    assert.ok(has(inside, new RegExp(`town-${id}-street-[ab]`)), id);
    assert.ok(has(gate, new RegExp(`town-${id}-gate`)), id);
    assert.ok(has(inside, new RegExp(`town-${id}-skyline`)), id);
  }
  const place = (id) => PLACES.find((p) => p.id === id);
  assert.equal(lookOf(place("bukhara")), "persia");
  assert.equal(lookOf(place("wuwei")), "china");
  assert.equal(lookOf(place("kucha")), "tarim");
  assert.equal(lookOf(place("antioch")), "syria");
  assert.equal(lookOf(place("konya")), "anatolia");
  assert.equal(lookOf(place("lhasa")), "tibet");
  assert.equal(lookOf(place("varanasi")), "india");
  assert.ok(has(ride(km(["merv", "bukhara"], "bukhara", -3)), /town-persia-street-[ab]/));
});

test("the gates, streets and farms keep their place on the ground as the party moves", () => {
  const path = ["luoyang", "changan"];
  const left = (tree, re) => images(tree).filter((el) => re.test(el.src)).map((el) => el.style.left).sort((a, b) => a - b)[0];
  const a = ride(km(path, "changan", -26)), b = ride(km(path, "changan", -25));
  const scale = 390 / 180, perKm = (1584 / scale) * .017 + 2;
  const moved = left(a, /town-changan-gate-front\.png/) - left(b, /town-changan-gate-front\.png/);
  assert.ok(Math.abs(moved - perKm*scale) <= 2, `${moved} px for one km`);
  const halted = ride(km(path, "changan", -26), { working: false });
  assert.equal(left(halted, /town-changan-gate-front\.png/), left(a, /town-changan-gate-front\.png/));
});

test("a festival on its day dresses its own town and no other", () => {
  const christmas = Date.UTC(2026, 11, 25, 12);
  const path = ["nicaea", "constantinople"];
  const there = ride(km(path, "constantinople", -2), { now: christmas, season: "winter" });
  assert.ok(has(there, /town-fete-garland/) && has(there, /town-fete-lamps/), "garlands and lamps in Constantinople");
  assert.ok(has(there, /town-fete-poles/), "and poles for the garlands to hang from");
  const fete = festivalNear(routeFor({ path }), routeFor({ path }).km - 2, christmas);
  assert.equal(fete.stop.id, "constantinople");
  assert.ok(fete.names.includes("Christmas"));
  const route = routeFor({ path: ["bukhara", "samarkand"] });
  assert.equal(festivalNear(route, route.km - 2, christmas), null);
  assert.ok(!has(ride(km(["bukhara", "samarkand"], "samarkand", -2), { now: christmas, season: "winter" }), /town-fete-/));
  const before = ride(km(path, "constantinople", -2), { now: Date.UTC(2026, 11, 20, 12), season: "winter" });
  assert.ok(!has(before, /town-fete-(garland|lamps)/));
});

test("Still holds the townsfolk, the traffic and the festival where they are", () => {
  const trip = km(["nicaea", "constantinople"], "constantinople", -30), christmas = Date.UTC(2026, 11, 25, 12);
  const town = (tree) => images(tree).filter((el) => /walk-|folk-|town-/.test(el.src)).map((el) => `${el.src}@${el.style.left},${el.style.top}`);
  assert.deepEqual(town(ride(trip, { still: true, now: christmas })), town(ride(trip, { still: true, now: christmas + 7000 })));
  assert.notDeepEqual(town(ride(trip, { now: christmas })), town(ride(trip, { now: christmas + 7000 })));
});

// The elements this module adds to one redraw, counted on a scene built as rideAlong builds it.
const drawn = (trip, { sky = NOON, now = SUMMER, season = "winter", still = false } = {}) => {
  const span = 1584 / (390/180), unitsPerKm = span*.017 + 2, route = routeFor(trip), km = trip.d * route.km;
  const mix = lands(trip, season), pieces = drying(mix);
  let n = 0;
  const tile = (src, x, y, w, h, opacity = 1, box = null) => {
    if (opacity <= 0 || x >= span || x + w <= 0 || box && (x >= box.r || x + w <= box.l)) return;
    n++;
    if (box) box.children.push(src);
  };
  const scene = { span, scale: 390/180, unit: 1, lead: span*.46, unitsPerKm, mapPerKm: unitsPerKm, fieldKm: (d) => d, room: 30, distance: km, km, route, trip, mix, pieces, season, sky,
    here: landscape(trip, season), glow: 0, night: sky.night, now, clock: still ? 0 : now/1000, still, sea: false, working: true,
    weather: { kind: "clear", amount: 0, wind: 0 }, hide: new Set(), tile, light: tile, dim: (c) => c, veil: () => {},
    groundX: (d) => span*.68 + d*unitsPerKm, roadX: (d) => span*.68 + d*unitsPerKm, roadPerKm: unitsPerKm, mid: span*.46,
    scroll: km*unitsPerKm, travel: km*unitsPerKm, river: null, overRiver: () => false, partyAt: -span*.22/unitsPerKm, farX: (d, k) => span*.46 + d*unitsPerKm*k,
    groundAt: (d) => { const p = pieces.find((p) => d < p.to) ?? pieces.at(-1); return p.step ?? p.land.terrain; },
    landAt: (d) => (mix.find((m) => d < m.to) ?? mix.at(-1)).land,
    clipped: (l, r, y0, y1, draw) => { const box = { l, r, y0, children: [] }; draw(box); if (box.children.length) n++; } };
  for (const depth of ["prepare", "sky", "far", "field", "verge", "front", "near", "air", "night"]) TOWNS[depth]?.(scene);
  return n;
};

test("before Baghdad the party rides a bridge of boats for a minute and a half, with nothing of the land out on the water", () => {
  const path = ["kermanshah", "baghdad"], town = routeFor({ path }).km, rate = KM_PER_HOUR / 4 / 3600000, scale = 390/180;
  const at = (s, options) => { const t = { ...km(path, "baghdad", 0), rate }; return ride({ ...t, d: (town - 125 + s*rate*1000) / town }, options); };
  const lefts = (whole, re, x = 0) => {
    const el = alone(whole);
    const l = x + (typeof el.style?.left === "number" ? el.style.left : 0);
    return [...re.test(el.src ?? "") ? [[l, l + el.style.w]] : [], ...(el.kids ?? []).flatMap((k) => lefts(k, re, l))];
  };
  let aboard = 0, wide = 0;
  for (let s = 0; s < 140; s++) {
    const tree = at(s), bank = (side) => lefts(tree, new RegExp(`tigris-bank-${side}`))[0], rider = lefts(tree, /walk-camel-(lead|rider-v)/).at(-1);
    const l = bank("l")?.[0] ?? -Infinity, r = bank("r")?.[1] ?? Infinity, water = has(tree, /tigris-(water|bank)/);
    if (!water) continue;
    if (rider[0] > l && rider[1] < r) aboard++;
    if (!bank("l") && !bank("r")) wide++;
    const inner = [l + 170*scale, r - 170*scale];
    for (const [x0, x1] of lefts(tree, /ride\/grove-|life-(child|birds|cart)|near-persia/).filter(([a, b]) => b - a < 700))
      assert.ok(x1 < inner[0] || x0 > inner[1], `${s} s: on land`);
    const order = sources(tree), first = (re) => order.findIndex((x) => re.test(x));
    if (has(tree, /tigris-rail/)) assert.ok(first(/tigris-bridge/) < order.findLastIndex((x) => /walk-camel-lead|rider-v/.test(x)) && first(/tigris-rail/) > first(/tigris-bridge/));
  }
  assert.ok(aboard >= 85, `${aboard} s over the river`);
  assert.ok(wide >= 20, `${wide} s with no bank in sight`);
  const near = ride({ ...km(["ctesiphon", "baghdad"], "baghdad", -20), rate });
  assert.ok(images(near).length > 0, "a short road leaves less room for the river");
});

test("a town costs a bounded number of elements, and nothing away from towns", () => {
  const edge = EDGES.filter((e) => !e.sea && e.km > 2*REACH + 120).sort((a, b) => b.km - a.km)[0];
  assert.equal(drawn({ path: [edge.a, edge.b], d: .5 }), 0);
  const christmas = Date.UTC(2026, 11, 25, 12);
  const costs = [];
  for (const [path, id] of [[["nicaea", "constantinople"], "constantinople"], [["luoyang", "changan"], "changan"], [["kermanshah", "baghdad"], "baghdad"]])
    for (let g = -76; g <= 0; g += 4) for (const sky of [NOON, NIGHT]) costs.push(drawn(km(path, id, g), { sky, now: christmas }));
  assert.ok(Math.max(...costs) < 60, `at most ${Math.max(...costs)} elements`);
});

test("every town picture exists, by day, by night and under snow", () => {
  const looks = [...CITIES, "china", "tarim", "tibet", "persia", "india", "syria", "anatolia"];
  const files = looks.flatMap((l) => [
    ...["skyline-back", "skyline", "gate", "gate-front", "street-a", "street-b"].flatMap((p) => [p, `${p}-lit`, `${p}-snow`])].map((p) => `art/ride/town-${l}-${p}.png`));
  for (const region of ["dry", "china", "palms", "india", "west", "tibet"]) for (const k of ["orchard", "canal", "garden"])
    for (const season of ["spring", "summer", "autumn", "winter", "snow"]) files.push(`art/ride/grove-${region}-${k}-${season}.png`, `art/ride/grove-${region}-${k}-${season}-far.png`);
  for (const f of files) assert.ok(hasArt(f), f);
  for (const [path, id, g, opts] of [[["luoyang", "changan"], "changan", -3, { sky: NIGHT, season: "winter" }],
    [["kermanshah", "baghdad"], "baghdad", -36, {}], [["yarkand", "khotan"], "khotan", -36, {}],
    [["nicaea", "constantinople"], "constantinople", -1, { now: Date.UTC(2026, 11, 25, 22), sky: NIGHT }]]) {
    for (const s of sources(ride(km(path, id, g), opts))) assert.ok(hasArt(`art/${s}`), s);
  }
});

test("riding through a town leaves the trip as it was", () => {
  const trip = km(["luoyang", "changan"], "changan", -5), copy = structuredClone(trip);
  ride(trip, { now: Date.UTC(2026, 1, 16, 20), sky: NIGHT });
  assert.deepEqual(trip, copy);
});

test("after dark the lights of a town are hidden by whatever stands before them", () => {
  const crew = ["a", "b", "c"].map((address, i) => ({ address, name: address, kind: "camel", role: i ? "resting" : "scout", status: "working" }));
  const party = { name: "atlas", stage: "moving", working: 1, members: crew };
  const order = sources(ride(km(["damxung", "lhasa"], "lhasa", -1), { sky: NIGHT, party }));
  const last = (re) => order.findLastIndex((s) => re.test(s)), first = (re) => order.findIndex((s) => re.test(s));
  assert.ok(first(/town-tibet-street-/) > last(/site-lhasa-near-lit/), "the street stands before the palace");
  assert.ok(first(/^ride\/folk-/) > last(/town-tibet-street-.-lit/), "the townsfolk before the street");
  assert.ok(first(/^ride\/walk-(wagon|camel)/) > last(/(street-.|near|gate)-lit/), "the party before every window");
  for (const s of order.filter((s) => /^ride\/walk-/.test(s))) assert.ok(order.includes(s.replace("ride/", "ride/shade/")), s);
  assert.ok(!sources(ride(km(["damxung", "lhasa"], "lhasa", -1), { party })).some((s) => s.includes("/shade/")), "nothing is darkened by day");
});

test("every picture that can stand before a light has its silhouette", () => {
  const files = new Set();
  for (const e of EDGES) for (const [d, season] of [[.02, "winter"], [.5, "summer"], [.98, "autumn"]])
    for (const s of sources(ride({ path: [e.a, e.b], d }, { sky: NIGHT, season }))) files.add(s);
  assert.ok([...files].some((s) => s.includes("/shade/")));
  for (const s of files) assert.ok(hasArt(`art/${s}`), s);
});

test("the busiest streets at night ask for fewer pictures than the 128 Herdr keeps", () => {
  const crew = ["camel", "horse", "camel", "monk", "horse", "camel", "horse", "camel"].map((kind, i) =>
    ({ address: `t${i}`, name: `t${i}`, kind, role: i < 6 ? "scout" : "resting", status: i < 6 ? "working" : "idle" }));
  const party = { name: "atlas", stage: "moving", working: 6, members: crew };
  for (const [hours, most] of [[4, 118], [40, 104], [160, 80]]) for (const path of [["erzurum", "trebizond"], ["nishapur", "rayy"], ["tarsus", "ayas"]]) {
    const all = new Set(), length = routeFor({ path }).km, rate = KM_PER_HOUR / hours / 3600000;
    const gather = (el) => { if (typeof el === "object" && el) { if (el.kind === "image") all.add(el.src); el.kids.forEach(gather); } };
    for (let ms = 0; ms < 10000; ms += 200)
      gather(rideAlong({ trip: { path, d: Math.min(1, (length - 14 + ms*rate) / length), rate }, agent: { address: "t0", status: "working" }, kind: "camel",
        season: "winter", sky: NIGHT, width: 1728, height: 420, elapsed: ms, now: Date.UTC(2026, 11, 22, 20) + ms, party }));
    assert.ok(all.size <= most, `${path.join(" to ")} in ${hours} hours: ${all.size} pictures`);
  }
});
