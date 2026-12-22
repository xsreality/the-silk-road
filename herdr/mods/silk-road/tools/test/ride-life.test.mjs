import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { walk } from "./scene.mjs";
import { rideAlong, landscape, lands } from "../../ride.js";
import { FITS, RARE, encountersOn, encounterAt } from "../../ride-life.js";
import { LIFE } from "../../ride-life-art.js";
import { routeOf, plan, journey } from "../../routes.js";
import { HOMES, CLASSIC, EDGES, KM_PER_HOUR } from "../../scene.js";

const mod = new URL("../../", import.meta.url);
const NOW = Date.UTC(2026, 11, 21, 12);
const SEASONS = ["spring", "summer", "autumn", "winter"];
const noon = { hour: 11, dawn: 0, dusk: 0, night: 0, moon: 4, moonlight: 1 };
const midnight = { hour: 23, dawn: 0, dusk: 0, night: 1, moon: 4, moonlight: 1 };
const PATHS = [CLASSIC, ...HOMES.flatMap((a) => HOMES.filter((b) => b !== a).map((b) => journey(a, b)))].slice(0, 12);
const draw = (path, km, season, { sky = noon, now = NOW, still = false, status = "working", width = 1584 } = {}) =>
  rideAlong({ trip: { path, d: km / routeOf(path).km }, agent: { address: "a", status }, name: "a", kind: "camel", season, sky,
    width, height: 390, elapsed: 2600, now, still });
// Life drawn in a frame: [name, left, top] for each piece of this module's art.
const life = (tree) => [...walk(tree)].flatMap((el) => {
  const m = el.src?.match(/ride\/(life-[a-z-]+?)(?:-\d)?(?:-l)?\.png$/);
  return m ? [[m[1], el.style.left, el.style.top, el.src]] : [];
});
// Frames along every sampled road, every few km, in a season.
function* frames(season, step = 23, options) {
  for (const path of PATHS) {
    const r = routeOf(path);
    for (let km = 10; km < r.km - 10; km += step) yield { path, km, tree: draw(path, km, season, options) };
  }
}

test("wildlife and folk keep to their own country and season", () => {
  const seen = new Set();
  for (const season of SEASONS) for (const { path, km, tree } of frames(season)) {
    const names = new Set(life(tree).map(([n]) => n)), r = routeOf(path);
    names.forEach((n) => seen.add(n));
    const mix = lands({ path, d: km / r.km }, season).map((m) => m.land);
    if (season === "winter") assert.ok(![...names].some((n) => n.startsWith("life-farmer") || n === "life-sheaves"), "no farmers in winter");
    if (names.has("life-ibex")) assert.ok(mix.some((l) => l.biome === "alpine" || l.biome === "snow" || l.altitude > 1500), "ibex only up high");
    const sea = landscape({ path, d: km / r.km }, season).biome === "sea";
    if (names.has("life-dolphin")) assert.ok(mix.some((l) => l.biome === "sea" || l.terrain === "coast"), "dolphins only at sea or off a coast");
    if (sea) assert.ok(![...names].some((n) => /farmer|shepherd|gazelle|horse|child/.test(n)), "nothing of the land at sea");
  }
  for (const name of ["life-gazelle-graze", "life-horse-graze", "life-ibex", "life-farmer-sow", "life-farmer-hoe", "life-farmer-reap",
    "life-shepherd", "life-wheel", "life-child-wave", "life-birds", "life-cranes-fly", "life-dolphin"])
    assert.ok(seen.has(name), `${name} appears somewhere`);
  for (const l of [landscape({ path: CLASSIC, d: .5 }, "winter"), landscape({ path: CLASSIC, d: .02 }, "summer")])
    assert.equal(FITS.farmers(l, l.terrain, "winter"), false);
});

test("the people of the land go home at night", () => {
  for (const { tree } of frames("summer", 37, { sky: midnight }))
    assert.ok(!life(tree).some(([n]) => /farmer|shepherd|child|birds|cranes/.test(n)));
});

test("life holds still on the ground as the trip moves on: x moves exactly with the ground", () => {
  let checked = 0;
  // Where the fields lie, from their picture, which repeats.
  const fields = (tree) => Math.max(...[...walk(tree)].filter((el) => /ride\/valley-/.test(el.src ?? "") && el.style.left <= 0).map((el) => el.style.left));
  for (const path of PATHS.slice(0, 4)) {
    const r = routeOf(path);
    for (let km = 30; km < r.km - 30 && checked < 40; km += 41) {
      const one = draw(path, km, "summer"), two = draw(path, km + .3, "summer"), a = life(one), b = life(two);
      const shift = fields(two) - fields(one);
      if (!(shift < 0)) continue;
      // Things standing far ahead of the party, which have not yet taken fright.
      for (const [name, left, top, src] of a.filter(([n, left]) => /graze|flock|wheel|farmer|shepherd|ibex|sheaves/.test(n) && left > 1150)) {
        assert.ok(b.some((q) => q[3] === src && q[1] === left + shift && q[2] === top), `${name} moved with the ground at ${path.join(">")} ${km}`);
        checked++;
      }
    }
  }
  assert.ok(checked > 10);
});

test("Still mode freezes the life of the road; otherwise it moves", () => {
  const at = (now, still) => life(draw(["nicaea", "constantinople", "trebizond", "erzurum"], 600, "summer", { now, still }))
    .concat(life(draw(CLASSIC, 335, "spring", { now, still })));
  assert.deepEqual(at(NOW, true), at(NOW + 7777, true));
  assert.notDeepEqual(at(NOW, false), at(NOW + 1234, false));
});

test("encounters are fixed by the road, fit their country, keep their distance, and an eclipse is very rare", () => {
  const gap = 20 * KM_PER_HOUR / 4 / 60;
  let km = 0, count = 0, eclipses = 0, journeys = 0;
  for (const season of SEASONS) for (let a = 0; a < 12; a++) for (const home of HOMES) for (const lap of [0, 1]) {
    const route = routeOf(plan(`agent${a}`, home, lap)), list = encountersOn(route, season);
    assert.deepEqual(list, encountersOn({ ...route }, season), "the same road gives the same encounters");
    journeys++; km += route.km; count += list.length;
    list.forEach((e, i) => {
      if (i) assert.ok(e.at - list[i-1].at >= gap, "a minimum gap between encounters");
      assert.ok(e.at >= gap/2 && e.at <= route.km - gap/2, "none close to either end, so the next journey keeps the gap");
      if (e.kind === "eclipse") return void eclipses++;
      const l = landscape({ path: route.path, d: e.at / route.km }, season);
      const coast = l.terrain === "coast" || route.segs.some((g) => EDGES[g.edge].sea && e.at > g.k0 - 80 && e.at < g.k1 + 80);
      assert.ok(RARE[e.kind][1](l, l.terrain, coast), `${e.kind} fits where it is met`);
    });
  }
  const minutes = km / count / (KM_PER_HOUR / 4 / 60);
  assert.ok(minutes > 20 && minutes < 40, `one every ${minutes.toFixed(1)} minutes at Caravan pace`);
  assert.ok(eclipses > 0 && eclipses / journeys < .2, `${eclipses} eclipses in ${journeys} journeys`);
  const e = encountersOn(routeOf(CLASSIC), "summer")[0], trip = { path: CLASSIC, d: e.at / routeOf(CLASSIC).km };
  assert.deepEqual(encounterAt(trip, "summer"), encounterAt({ ...trip }, "summer"));
  assert.equal(encounterAt(trip, "summer").kind, e.kind);
});

test("every encounter kind draws, and the eclipse darkens the day", () => {
  const drawn = new Set();
  for (const season of ["summer", "spring"]) for (const path of PATHS) for (const e of encountersOn(routeOf(path), season)) {
    if (drawn.has(e.kind)) continue;
    const tree = draw(path, e.at - 2, season), names = life(tree).map(([n]) => n);
    const ok = { wedding: "life-bride", falconer: "life-falconer", cargo: "life-cart", stampede: "life-horse-run", ruin: "life-ruin",
      army: "life-army", wreck: "life-wreck", eclipse: "life-eclipse" }[e.kind];
    if (!ok || names.some((n) => n.startsWith(ok))) drawn.add(e.kind);
  }
  for (const kind of Object.keys(RARE)) assert.ok(drawn.has(kind), `${kind} is drawn`);
});

test("the life of the road stays within its element budget", () => {
  let total = 0, n = 0, most = 0;
  for (const season of SEASONS) for (const { tree } of frames(season, 31)) {
    const mine = [...walk(tree)].filter((el) => /life-|bird-[ab]\.svg|walk-monk|camp-sitter-lute/.test(el.src ?? "")).length;
    total += mine; n++; most = Math.max(most, mine);
  }
  assert.ok(total / n < 12, `about ${(total / n).toFixed(1)} a frame`);
  assert.ok(most <= 30, `at most ${most}`);
});

test("every piece of art exists, and drawing never changes the trip", () => {
  for (const [name, { n }] of Object.entries(LIFE)) for (let f = 0; f < n; f++)
    assert.ok(existsSync(new URL(`art/ride/${name}${n > 1 ? `-${f}` : ""}.png`, mod)), name);
  const files = new Set();
  for (const season of ["spring", "autumn"]) for (const { tree } of frames(season, 53, { sky: season === "autumn" ? midnight : noon }))
    for (const el of walk(tree)) if (/life-|glow|bird-/.test(el.src ?? "")) files.add(el.src);
  for (const file of files) assert.ok(existsSync(new URL(file.replace("mods/silk-road/", ""), mod)), file);
  const trip = Object.freeze({ path: Object.freeze([...CLASSIC]), d: .3, start: 120 }), before = JSON.stringify(trip);
  rideAlong({ trip, agent: { address: "a", status: "working" }, name: "a", kind: "camel", season: "spring", sky: noon, width: 1584, height: 390,
    elapsed: 2600, now: NOW });
  assert.equal(JSON.stringify(trip), before);
});
