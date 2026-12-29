import { test } from "node:test";
import assert from "node:assert/strict";
import { walk, hasArt } from "./scene.mjs";
import { rideAlong, landscape, WATERSIDE } from "../../ride.js";
import { LAKE_ROADS, LAND } from "../../ride-lake.js";
import { EDGES } from "../../scene.js";

const NOON = { hour: 12, dawn: 0, dusk: 0, night: 0 };
const NOW = Date.UTC(2026, 6, 14, 12);
const ride = (trip, season = "summer", sky = NOON) => rideAlong({ trip, agent: { address: "a", status: "working" }, name: "a",
  kind: "camel", season, sky, width: 1584, height: 390, elapsed: 2600, now: NOW });
const sources = (tree) => [...walk(tree)].filter((el) => el.src).map((el) => el.src.replace("mods/silk-road/art/", ""));

test("Issyk-Kul lies beside the road from Bedel to Karakol in every season, and Qinghai Lake freezes in winter", () => {
  const at = (path, d, season) => landscape({ path, d }, season);
  for (const season of ["spring", "summer", "autumn", "winter"]) {
    const l = at(["bedel", "karakol"], .6, season);
    assert.equal(l.biome, "lake");
    assert.equal(l.terrain, "lake");
    assert.equal(l.lake, "issyk");
  }
  assert.equal(at(["karakol", "bedel"], .4, "summer").lake, "issyk");
  assert.notEqual(at(["bedel", "karakol"], .1, "summer").biome, "lake");
  assert.equal(at(["riyue", "gyaring"], .2, "summer").lake, "qinghai-summer");
  assert.equal(at(["riyue", "gyaring"], .2, "autumn").lake, "qinghai");
  const ice = at(["riyue", "gyaring"], .2, "winter");
  assert.equal(ice.terrain, "lake-ice");
  assert.equal(ice.lake, "qinghai-ice");
  assert.equal(ice.valley, at(["riyue", "gyaring"], .6, "winter").valley, "it lies in the land around it");
  assert.equal(at(["qinghai", "dulan"], .12, "summer").biome, "lake");
  assert.notEqual(at(["riyue", "gyaring"], .6, "summer").biome, "lake");
  assert.ok(WATERSIDE.has("lake") && WATERSIDE.has("lake-ice"));
});

test("the lake mirrors the mountains across it, ripples by day, and lies still and white when frozen", () => {
  const open = sources(ride({ path: ["bedel", "karakol"], d: .6 }));
  assert.ok(open.includes("ride/lake-water-issyk.png"));
  assert.ok(open.some((s) => /^ride\/ridge-bedel-karakol-mirror-[01]\.png$/.test(s)));
  assert.ok(open.some((s) => /^ride\/lake-ripples-issyk-[01]\.png$/.test(s)));
  assert.ok(!open.includes("ride/river.png"), "no river tile drawn across the lake");
  assert.ok(!open.some((s) => s.startsWith("ride/village-")), "no village in the water");
  const frozen = sources(ride({ path: ["riyue", "gyaring"], d: .2 }, "winter"));
  assert.ok(frozen.includes("ride/lake-ice.png"));
  assert.ok(!frozen.some((s) => s.startsWith("ride/lake-ripples-")));
  assert.ok(frozen.some((s) => /^ride\/ridge-riyue-gyaring-mirror-[01]\.png$/.test(s)), "a dull gloss of the mountains on the ice");
  const dry = sources(ride({ path: ["riyue", "gyaring"], d: .6 }));
  assert.ok(!dry.some((s) => s.startsWith("ride/lake-") || s.includes("-mirror-")));
});

test("every lake picture is on disk, with a mirror for each ridge that can stand across a lake", () => {
  const towns = new Set(Object.keys(LAKE_ROADS).flatMap((k) => k.split(">")));
  const ridges = EDGES.filter((e) => !e.sea && (towns.has(e.a) || towns.has(e.b))).map((e) => `ridge-${e.a}-${e.b}`);
  assert.ok(ridges.length >= 3);
  const files = [...ridges.flatMap((r) => [0, 1].map((f) => `${r}-mirror-${f}`)),
    "lake-water-issyk", "lake-water-qinghai", "lake-ice", "lake-tent", "lake-flags", "lake-yak-0", "lake-yak-1-l",
    ...["issyk", "qinghai"].flatMap((l) => [0, 1].map((f) => `lake-ripples-${l}-${f}`)),
    ...Object.entries(LAND).flatMap(([l, { valley, road }]) => [`lake-shore-${l}`, `lake-hills-${l}`, `valley-${valley}`, `blend-${valley}`, `road-${road}`, `near-${road}`])];
  for (const f of files) assert.ok(hasArt(`art/ride/${f}.png`), f);
});

test("a lake stays below the hills across it in a view of any width, and its shores close at its ends", () => {
  for (const width of [900, 1728, 3440]) for (const d of [.80, .84, .87]) {
    const height = 296, tree = rideAlong({ trip: { path: ["dulan", "qinghai"], d }, agent: { address: "a", status: "working" }, name: "a",
      kind: "camel", season: "winter", sky: NOON, width, height, elapsed: 2600, now: NOW });
    const rows = tree.kids.filter((k) => [...walk(k)].some((el) => /\/lake-ice/.test(el.src ?? ""))).map((k) => k.style);
    assert.ok(rows.length, `${width} ${d}`);
    assert.ok(rows.every((r) => r.top >= 97*height/180), "no ice above the far shore");
    const ends = rows.filter((r) => r.h <= 3);
    if (width === 3440 && d === .84) assert.ok(new Set(ends.map((r) => r.left)).size > 12, "the end is a curve, not a step");
  }
});

test("only the roads by Issyk-Kul and Qinghai Lake have a lake", () => {
  assert.deepEqual(Object.keys(LAKE_ROADS).sort(), ["bedel>karakol", "qinghai>dulan", "riyue>gyaring"]);
  for (const key of Object.keys(LAKE_ROADS)) assert.ok(EDGES.some((e) => `${e.a}>${e.b}` === key && !e.sea), key);
});
