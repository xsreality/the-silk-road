// Somewhere new, the passport by region, and spaces spread over the world.
import { test } from "node:test";
import assert from "node:assert/strict";
import { empty } from "../../ledger.js";
import { found, step, spaceFor, setOut, queue } from "../../expedition.js";
import { explore, newOn } from "../../explore.js";
import { REGIONS } from "../../regions.js";
import { PLACE, plan, routeOf, homeOf } from "../../routes.js";
import { PLACES, HOMES } from "../../scene.js";

const MIN = 60000, HOUR = 60 * MIN, T0 = Date.UTC(2026, 11, 21, 9, 0);
const FINDABLE = PLACES.filter((p) => p.kind !== "edge").map((p) => p.id);
const work = (l, e, hours, from = 0) => {
  const events = [];
  for (let m = from; m <= from + hours * 60; m += 30) step(l, e, [{ address: "a", space: e.space, status: "working", since: T0 }], T0 + m * MIN, events);
  return events;
};

test("every region of the map is one of the passport's, and no place is in two", () => {
  const all = REGIONS.flatMap((r) => r.places);
  assert.equal(all.length, FINDABLE.length);
  assert.deepEqual([...new Set(all)].sort(), [...FINDABLE].sort());
});

test("somewhere new is the journey with the most new places for its length, and the same for every copy", () => {
  const found = { changan: { count: 1, first: T0, last: T0, expeditions: [] } };
  const a = explore("changan", { found, at: T0, seed: "s" }), b = explore("changan", { found, at: T0, seed: "s" });
  assert.deepEqual(a, b);
  assert.equal(a.path[0], "changan");
  assert.equal(a.path.at(-1), a.to);
  assert.ok(newOn(found, a.path).places.length >= 8, a.path.join(">"));
  // With everything in the east found, it heads west.
  const east = Object.fromEntries(PLACES.filter((p) => ["china", "gobi", "tibet", "tarim"].includes(p.land)).map((p) => [p.id, { count: 1, first: T0, last: T0 }]));
  const west = explore("changan", { found: east, at: T0 + HOUR, seed: "s" });
  assert.ok(!["china", "gobi", "tibet", "tarim"].includes(PLACE[west.to].land), west.to);
});

test("left alone, a caravan comes home and sets out somewhere new each time, and in time finds every place", () => {
  const l = empty(T0, { pace: "express" }), e = found(l, "spA", T0);
  const homes = [];
  let was = e.legs;
  for (let h = 0; h < 120 && Object.keys(l.discoveries).length < FINDABLE.length; h++) {
    work(l, e, 1, h * 60);
    if (e.legs !== was && e.path[0] === e.home) homes.push(e.journey?.mode);
    was = e.legs;
  }
  assert.ok(homes.length >= 3 && homes.every((m) => m === "discover"), homes.join());
  assert.equal(Object.keys(l.discoveries).length, FINDABLE.length, FINDABLE.filter((id) => !l.discoveries[id]).join());
});

test("the classic out-and-back road finds far fewer, which is why it is no longer the default", () => {
  const seen = new Set();
  for (let i = 0; i < 200; i++) for (const home of HOMES) for (const lap of [0, 1]) for (const id of plan(`agent-${i}`, home, lap)) seen.add(id);
  assert.ok(FINDABLE.filter((id) => !seen.has(id)).length >= 10);
});

test("a place chosen for next is ridden to once this leg ends, and the leg being ridden does not change", () => {
  const l = empty(T0, { pace: "express" }), e = found(l, "spA", T0);
  setOut(l, e, "wander", T0);
  work(l, e, 0.05);
  const path = [...e.path], km = e.km;
  assert.ok(queue(e, "persepolis"));
  assert.deepEqual(e.path, path);
  assert.equal(e.km, km);
  for (let m = 3; m < 400 && e.journey?.to !== "persepolis"; m++) step(l, e, [{ address: "a", space: "spA", status: "working", since: T0 }], T0 + m * MIN);
  assert.equal(e.journey.mode, "place");
  assert.equal(e.path.at(-1), "persepolis");
  assert.equal(e.nextJourney, null, "once, not every time");
  assert.equal(queue(e, "to_rome"), false, "not to a leaf at the map's edge");
});

test("before it sets out, a caravan can ride the Jade Road, go somewhere new or wander, and keeps its cargo", () => {
  const l = empty(T0, { pace: "express" }), e = found(l, "spA", T0);
  assert.equal(e.itinerary?.id, "jade");
  e.goods = "tea";
  setOut(l, e, "discover", T0);
  assert.equal(e.itinerary, null);
  assert.equal(e.path[0], e.home);
  assert.equal(e.path.at(-1), e.journey.to);
  setOut(l, e, "wander", T0);
  assert.deepEqual(e.path, plan(e.seed, e.home, 0));
  setOut(l, e, "jade", T0);
  assert.equal(e.path.at(-1), "khotan");
  assert.equal(e.goods, "tea");
});

test("each new space lives in a home no open space uses, and only the first rides the Jade Road", () => {
  const l = empty(T0, { pace: "express" });
  const ss = Array.from({ length: 8 }, (_, i) => spaceFor(l, { id: `sp${i}`, name: `p${i}` }, [], T0));
  assert.equal(new Set(ss.map((s) => s.home)).size, 8);
  assert.equal(ss[0].home, homeOf("sp0"), "the first keeps the home it always had");
  const es = ss.map((s) => l.expeditions[s.expedition]);
  assert.equal(es.filter((e) => e.itinerary?.id === "jade").length, 1);
  assert.ok(es.slice(1).every((e) => e.journey?.mode === "discover"));
  assert.ok(new Set(es.map((e) => PLACE[e.path.at(-1)].land)).size >= 5, es.map((e) => e.path.at(-1)).join());
  // A space closed long ago does not keep its home from a new one.
  const later = spaceFor(l, { id: "sp0b", name: "later" }, [], T0 + 10 * 86400000);
  assert.equal(later.home, homeOf("sp0b"));
});

test("a space seen before keeps its home and its road", () => {
  const l = empty(T0, { pace: "express" });
  const s = spaceFor(l, { id: "spA", name: "a" }, [], T0), path = [...l.expeditions[s.expedition].path];
  spaceFor(l, { id: "spB", name: "b" }, [], T0);
  const again = spaceFor(l, { id: "spA", name: "a" }, [], T0 + HOUR);
  assert.equal(again.home, s.home);
  assert.deepEqual(l.expeditions[again.expedition].path, path);
});
