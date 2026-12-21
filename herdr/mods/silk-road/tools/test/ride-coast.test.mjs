import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { walk } from "./scene.mjs";
import { rideAlong, landscape, coastal } from "../../ride.js";
import { routeFor } from "../../journey.js";
import { EDGES } from "../../scene.js";

const mod = new URL("../../", import.meta.url);
const NOON = { hour: 12, dawn: 0, dusk: 0, night: 0 };
const NIGHT = { hour: 23, dawn: 0, dusk: 0, night: 1 };
const NOW = Date.UTC(2026, 6, 14, 12);
const ride = (trip, sky = NOON, now = NOW) => rideAlong({ trip, agent: { address: "a", status: "working" }, name: "a", kind: "camel",
  season: "summer", sky, width: 1584, height: 390, elapsed: 2600, now });
const sources = (tree) => [...walk(tree)].filter((el) => el.src).map((el) => el.src.replace("mods/silk-road/art/", ""));
const near = (path, id, g) => {
  const route = routeFor({ path }), stop = route.stops.find((s) => s.id === id);
  return { path, d: (stop.d * route.km + g) / route.km };
};

test("the coast roads from Alexandria to Antioch keep the sea in sight, and the Delta road passes its lagoons", () => {
  for (const [a, b] of [["alexandria", "pelusium"], ["pelusium", "gaza"], ["gaza", "acre"], ["acre", "tyre"], ["tyre", "antioch"]]) {
    for (const path of [[a, b], [b, a]]) {
      const land = landscape({ path, d: .8 }, "winter");
      assert.equal(land.biome, "coast", path.join(">"));
      assert.ok(coastal(land.edge));
    }
  }
  assert.equal(landscape({ path: ["pelusium", "alexandria"], d: .4 }, "summer").terrain, "lagoon");
  assert.equal(landscape({ path: ["alexandria", "pelusium"], d: .6 }, "summer").terrain, "lagoon");
  assert.equal(landscape({ path: ["pelusium", "alexandria"], d: .9 }, "summer").terrain, "coast");
  assert.notEqual(landscape({ path: ["damascus", "tyre"], d: .5 }, "summer").biome, "coast");
  for (const ground of ["coast", "lagoon"]) for (const layer of ["valley", "road", "near"])
    assert.ok(existsSync(new URL(`art/ride/${layer}-${ground}.png`, mod)), `${layer}-${ground}`);
});

test("the sea takes the place of the mountains, with surf on the beach and nothing built in the water", () => {
  const shore = sources(ride({ path: ["gaza", "pelusium"], d: .5 }));
  assert.ok(shore.includes("ride/valley-coast.png"));
  assert.ok(shore.some((s) => /^ride\/coast-surf-\d\.png$/.test(s)));
  assert.ok(!shore.some((s) => s.startsWith("ride/ridge-")));
  assert.ok(!shore.some((s) => s.startsWith("ride/hamlet-") || s === "ride/river.png"));
  const inland = sources(ride({ path: ["damascus", "tyre"], d: .4 }));
  assert.ok(inland.some((s) => s.startsWith("ride/ridge-")));
  assert.ok(!inland.some((s) => s.startsWith("ride/coast-")));
});

test("the surf rolls in and slides back, and holds still when the ride is still", () => {
  const frames = new Set();
  for (let i = 0; i < 16; i++) {
    const surf = sources(ride({ path: ["gaza", "pelusium"], d: .5 }, NOON, NOW + i*550)).find((s) => s.startsWith("ride/coast-surf-"));
    frames.add(surf);
  }
  assert.equal(frames.size, 8);
  const still = rideAlong({ trip: { path: ["gaza", "pelusium"], d: .5 }, agent: { address: "a", status: "working" }, name: "a",
    kind: "camel", season: "summer", sky: NOON, width: 1584, height: 390, elapsed: 2600, now: NOW, still: true });
  assert.ok(sources(still).includes("ride/coast-surf-0.png"));
});

test("flamingos wade only in the lagoons, and every piece of the coast is drawn from art that exists", () => {
  const files = new Set();
  let flamingos = 0, ships = 0;
  for (const path of [["pelusium", "alexandria"], ["gaza", "pelusium"], ["tyre", "antioch"]]) for (let d = .02; d < 1; d += .04) {
    for (const sky of [NOON, NIGHT]) {
      const seen = sources(ride({ path, d }, sky));
      seen.forEach((s) => files.add(s));
      if (seen.some((s) => s.startsWith("ride/coast-flamingo"))) { flamingos++; assert.equal(path[0], "pelusium", `${path} ${d}`); }
      if (seen.some((s) => s.startsWith("ride/coast-ship-"))) ships++;
    }
  }
  assert.ok(flamingos > 0 && ships > 0);
  for (const file of files) assert.ok(existsSync(new URL(`art/${file}`, mod)), file);
});

test("the Pharos stands on its island off Alexandria, its fire lit only after dark", () => {
  const trip = near(["pelusium", "alexandria"], "alexandria", -57);
  const day = sources(ride(trip)), night = sources(ride(trip, NIGHT));
  assert.ok(day.includes("ride/coast-islet.png") && day.includes("ride/site-alexandria.png"));
  assert.ok(!day.some((s) => s.startsWith("ride/coast-fire-") || s.startsWith("ride/coast-beam-")));
  assert.ok(night.some((s) => s.startsWith("ride/coast-fire-")));
  assert.ok(night.includes("ride/coast-beam-l.png") && night.includes("ride/coast-beam-r.png"));
  const gaza = sources(ride(near(["pelusium", "gaza"], "gaza", -50)));
  assert.ok(!gaza.includes("ride/coast-islet.png"));
});

test("only the Mediterranean shore is coast", () => {
  const coast = EDGES.filter(coastal).map((e) => `${e.a}>${e.b}`).sort();
  assert.deepEqual(coast, ["acre>gaza", "antioch>tyre", "gaza>pelusium", "pelusium>alexandria", "tyre>acre"]);
  assert.ok(!EDGES.some((e) => e.sea && coastal(e)));
});
